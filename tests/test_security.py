"""Security regression tests covering SQLi, IDOR/authz, JWT revocation, rate limiting, crypto, headers, and admin flash."""

import re

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from sqlalchemy import select

from app.admin.auth import AdminAuthenticator
from app.core.config import Settings
from app.core.database import DatabaseManager
from app.core.security import SecurityService
from app.main import create_app
from app.models.entities import Enterprise, User


def test_sql_injection_payloads_cannot_bypass_login_or_search(client: TestClient) -> None:
    sqli_member = client.post(
        "/api/v1/auth/members/sessions",
        json={"phoneNum": "' OR '1'='1", "rrNum": "' OR '1'='1"},
    )
    assert sqli_member.status_code == 401

    sqli_enterprise = client.post(
        "/api/v1/auth/enterprises/sessions",
        json={"enterpriseId": "ent1' -- ", "enterprisePw": "anything"},
    )
    assert sqli_enterprise.status_code == 401

    sqli_hospital = client.get(
        "/api/v1/hospitals",
        params={"name": 'x" OR "1"="1'},
    )
    assert sqli_hospital.status_code == 200
    assert sqli_hospital.json() == []


def test_get_method_is_rejected_on_credential_endpoints(client: TestClient) -> None:
    assert client.get("/api/v1/auth/members/sessions").status_code == 405
    assert client.get("/api/v1/auth/enterprises/sessions").status_code == 405
    assert client.get("/api/v1/members").status_code == 405
    assert client.get("/api/v1/enterprises").status_code == 405


def test_pii_encryption_uses_unique_random_nonce_and_upgrades_legacy_rows(
    client: TestClient,
    db_manager: DatabaseManager,
    test_settings: Settings,
) -> None:
    sec = SecurityService(
        secret_key=test_settings.SECRET_KEY,
        encryption_key=test_settings.ENCRYPTION_KEY,
        legacy_aes_key=test_settings.LEGACY_AES_KEY,
    )
    enc1 = sec.encrypt_pii("9901011234567")
    enc2 = sec.encrypt_pii("9901011234567")
    assert enc1.startswith("v2:")
    assert enc1 != enc2
    assert sec.decrypt_pii(enc1) == "9901011234567"

    login_resp = client.post(
        "/api/v1/auth/members/sessions",
        json={"phoneNum": "01011112222", "rrNum": "9911112222333"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["userName"] == "조준호"

    with db_manager.session_scope() as session:
        user = session.scalars(select(User).where(User.phone_number == "01011112222")).first()
        assert user is not None
        assert user.resident_registration_number.startswith("v2:")
        assert user.rr_blind_index is not None and len(user.rr_blind_index) == 64


def test_legacy_crypto_fallback_is_rejected_when_disabled(test_settings: Settings) -> None:
    strict_sec = SecurityService(
        secret_key=test_settings.SECRET_KEY,
        encryption_key=test_settings.ENCRYPTION_KEY,
        legacy_aes_key=test_settings.LEGACY_AES_KEY,
        allow_legacy_crypto=False,
    )
    legacy_cbc = strict_sec.encrypt_legacy_aes_cbc("9901011234567")

    assert strict_sec.verify_pii("9901011234567", "9901011234567") == (False, False)
    assert strict_sec.verify_pii("9901011234567", legacy_cbc) == (False, False)
    assert strict_sec.verify_password("legacy123", "legacy123") == (False, False)

    # Modern v2 AES-256-GCM and PBKDF2-SHA256 still verify cleanly
    v2_rrn = strict_sec.encrypt_pii("9901011234567")
    pbkdf2_pw = strict_sec.hash_password("StrongPassword!99")
    assert strict_sec.verify_pii("9901011234567", v2_rrn) == (True, False)
    assert strict_sec.verify_password("StrongPassword!99", pbkdf2_pw) == (True, False)


def test_enterprise_seed_password_is_transparently_upgraded_to_pbkdf2(
    client: TestClient,
    db_manager: DatabaseManager,
) -> None:
    login_resp = client.post(
        "/api/v1/auth/enterprises/sessions",
        json={"enterpriseId": "ent1", "enterprisePw": "legacy123"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["enterpriseName"] == "시흥배곧병원"

    with db_manager.session_scope() as session:
        ent = session.scalars(select(Enterprise).where(Enterprise.login_id == "ent1")).first()
        assert ent is not None
        assert ent.password_hash.startswith("pbkdf2_sha256$")
        assert ent.password_hash != "legacy123"


def test_reservations_enforce_jwt_auth_and_block_idor(client: TestClient) -> None:
    # 1) Unauthenticated calls rejected with 401
    assert client.get("/api/v1/reservations", params={"user_name": "조준호"}).status_code == 401
    assert (
        client.post(
            "/api/v1/reservations",
            json={"doctorname": "이다연", "username": "조준호", "historyTime": "20:00"},
        ).status_code
        == 401
    )
    assert (
        client.patch(
            "/api/v1/reservations/confirmation",
            json={"doctorname": "이다연", "username": "조준호", "historyTime": "20:00"},
        ).status_code
        == 401
    )
    assert client.patch("/api/v1/reservations/1", json={"isConfirmed": True}).status_code == 401

    # 2) Member cross-user IDOR & role escalation blocked with 403
    cho_login = client.post(
        "/api/v1/auth/members/sessions",
        json={"phoneNum": "01011112222", "rrNum": "9911112222333"},
    )
    assert cho_login.status_code == 200
    assert "httponly" in cho_login.headers.get("set-cookie", "").lower()
    cho_headers = {"Authorization": f"Bearer {cho_login.json()['token']}"}

    assert (
        client.get("/api/v1/reservations", headers=cho_headers, params={"user_name": "박영식"}).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/reservations",
            headers=cho_headers,
            params={"enterprise_name": "시흥배곧병원"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/reservations",
            headers=cho_headers,
            json={"doctorname": "이다연", "username": "박영식", "historyTime": "20:00"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/reservations/1",
            headers=cho_headers,
            json={"isConfirmed": True},
        ).status_code
        == 403
    )

    # 3) Enterprise cross-tenant IDOR blocked with 403 / 404
    ent1_token = client.post(
        "/api/v1/auth/enterprises/sessions",
        json={"enterpriseId": "ent1", "enterprisePw": "legacy123"},
    ).json()["token"]
    ent1_headers = {"Authorization": f"Bearer {ent1_token}"}

    assert (
        client.get(
            "/api/v1/reservations",
            headers=ent1_headers,
            params={"enterprise_name": "시화병원"},
        ).status_code
        == 403
    )
    # Reservation #2 belongs to doc2 (ent2 / 시화병원)
    assert (
        client.patch(
            "/api/v1/reservations/2",
            headers=ent1_headers,
            json={"isConfirmed": False},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/reservations/confirmation",
            headers=ent1_headers,
            json={"doctorname": "김선혜", "username": "박영식", "historyTime": "20:30"},
        ).status_code
        == 404
    )


def test_logout_revokes_jwt_token_immediately(client: TestClient) -> None:
    login_resp = client.post(
        "/api/v1/auth/members/sessions",
        json={"phoneNum": "01011112222", "rrNum": "9911112222333"},
    )
    token = login_resp.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert (
        client.get("/api/v1/reservations", headers=headers, params={"user_name": "조준호"}).status_code
        == 200
    )

    logout_resp = client.delete("/api/v1/auth/members/sessions", headers=headers)
    assert logout_resp.status_code == 200

    # Replaying revoked Bearer token must fail immediately with 401
    replay_resp = client.get(
        "/api/v1/reservations",
        headers=headers,
        params={"user_name": "조준호"},
    )
    assert replay_resp.status_code == 401


def test_registration_validates_input_formats_and_avoids_enumeration(client: TestClient) -> None:
    bad_phone = client.post(
        "/api/v1/members",
        json={"userName": "테스터", "phoneNum": "123", "rrNum": "9501011234567"},
    )
    assert bad_phone.status_code == 422

    bad_rrn = client.post(
        "/api/v1/members",
        json={"userName": "테스터", "phoneNum": "01012345678", "rrNum": "12345"},
    )
    assert bad_rrn.status_code == 422

    weak_pw = client.post(
        "/api/v1/enterprises",
        json={"enterpriseName": "약한병원", "enterpriseId": "weakhos", "enterprisePw": "short"},
    )
    assert weak_pw.status_code == 422

    dup_phone = client.post(
        "/api/v1/members",
        json={"userName": "다른사람", "phoneNum": "01011112222", "rrNum": "9801011234567"},
    )
    dup_rrn = client.post(
        "/api/v1/members",
        json={"userName": "다른사람", "phoneNum": "01088887777", "rrNum": "9911112222333"},
    )
    assert dup_phone.status_code == 409
    assert dup_rrn.status_code == 409
    assert dup_phone.json() == dup_rrn.json()


def test_security_headers_and_cache_control(client: TestClient) -> None:
    api_resp = client.get("/api/v1/hospitals", params={"category": "all"})
    assert api_resp.headers["x-content-type-options"] == "nosniff"
    assert api_resp.headers["x-frame-options"] == "DENY"
    assert api_resp.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "frame-ancestors 'none'" in api_resp.headers["content-security-policy"]

    auth_resp = client.post(
        "/api/v1/auth/members/sessions",
        json={"phoneNum": "01011112222", "rrNum": "wrong"},
    )
    assert "no-store" in auth_resp.headers["cache-control"]


def test_auth_rate_limiting_blocks_excessive_attempts(db_manager: DatabaseManager) -> None:
    limited_settings = Settings(
        APP_ENV="test",
        DATABASE_URL="sqlite:///:memory:",
        SECRET_KEY="test-secret-key-for-unit-tests-32-chars",
        ENCRYPTION_KEY="test-encryption-key-for-unit-tests-32-chars",
        ADMIN_PASSWORD="test-admin-password",
        RATE_LIMIT_ENABLED=True,
        RATE_LIMIT_AUTH_MAX_REQUESTS=3,
        RATE_LIMIT_WINDOW_SECONDS=60,
        TRUST_PROXY_HEADERS=False,
    )
    app = create_app(settings=limited_settings, db_manager=db_manager)
    with TestClient(app) as limited_client:
        for attempt in range(3):
            resp = limited_client.post(
                "/api/v1/auth/members/sessions",
                # Spoofed X-Forwarded-For must be ignored when TRUST_PROXY_HEADERS=False
                headers={"X-Forwarded-For": f"203.0.113.{attempt}"},
                json={"phoneNum": "01000000000", "rrNum": "0000000000000"},
            )
            assert resp.status_code == 401

        blocked = limited_client.post(
            "/api/v1/auth/members/sessions",
            headers={"X-Forwarded-For": "203.0.113.99"},
            json={"phoneNum": "01000000000", "rrNum": "0000000000000"},
        )
        assert blocked.status_code == 429
        assert int(blocked.headers["retry-after"]) >= 1


def test_admin_ignores_spoofed_query_flash_and_blocks_backslash_redirects(client: TestClient) -> None:
    assert AdminAuthenticator.sanitize_next_url("/admin\\evil.example") == "/admin/"
    assert AdminAuthenticator.sanitize_next_url("/admin\r\nSet-Cookie: a=b") == "/admin/"
    assert AdminAuthenticator.sanitize_next_url("/administrator") == "/admin/"

    login_page = client.get("/admin/login")
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', login_page.text)
    assert match is not None
    client.post(
        "/admin/login",
        data={"username": "admin", "password": "test-admin-password", "csrf_token": match.group(1)},
        follow_redirects=True,
    )

    spoofed = client.get("/admin/", params={"msg": "SPOOFED_PHISHING_BANNER", "level": "evil"})
    assert spoofed.status_code == 200
    assert "SPOOFED_PHISHING_BANNER" not in spoofed.text


def test_production_settings_reject_insecure_defaults_and_disable_docs(
    db_manager: DatabaseManager,
) -> None:
    valid_prod_kwargs = {
        "APP_ENV": "production",
        "APP_DEBUG": False,
        "DATABASE_URL": "mysql+pymysql://heydoctor:Sup3rStr0ngDbP@ss!@db:3306/HeyDoctor",
        "SECRET_KEY": "a" * 40,
        "ENCRYPTION_KEY": "b" * 40,
        "ALLOW_LEGACY_CRYPTO": False,
        "AUTH_COOKIE_SECURE": True,
        "ADMIN_PASSWORD": "StrongAdminPassword!123",
        "ADMIN_SESSION_COOKIE_SECURE": True,
        "CORS_ALLOWED_ORIGINS": "https://tukdoctor.shop",
    }
    prod_settings = Settings(**valid_prod_kwargs)
    prod_app = create_app(settings=prod_settings, db_manager=db_manager)
    with TestClient(prod_app) as prod_client:
        assert prod_client.get("/docs").status_code == 404
        assert prod_client.get("/openapi.json").status_code == 404
        health = prod_client.get("/health")
        assert "strict-transport-security" in health.headers

    for override in (
        {"ALLOW_LEGACY_CRYPTO": True},
        {"ADMIN_SESSION_COOKIE_SECURE": False},
        {"AUTH_COOKIE_SECURE": False},
        {"DATABASE_URL": "mysql+pymysql://heydoctor:password@db:3306/HeyDoctor"},
        {"CORS_ALLOWED_ORIGINS": "*"},
        {"ADMIN_PASSWORD": "short"},
    ):
        with pytest.raises(ValidationError):
            Settings(**{**valid_prod_kwargs, **override})
