"""End-to-end REST API v1 functional and N+1 tests for all HeyDoctor endpoints."""

from fastapi.testclient import TestClient

from app.core.database import DatabaseManager
from app.services.auth_service import AuthService
from tests.conftest import count_sql_queries


def _member_headers(client: TestClient, phone_num: str, rr_num: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/members/sessions",
        json={"phoneNum": phone_num, "rrNum": rr_num},
    )
    assert resp.status_code == 200
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def _enterprise_headers(client: TestClient, login_id: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/enterprises/sessions",
        json={"enterpriseId": login_id, "enterprisePw": password},
    )
    assert resp.status_code == 200
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_healthcheck(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_hospitals_collection_filter_and_single_resource(
    client: TestClient,
    db_manager: DatabaseManager,
) -> None:
    with count_sql_queries(db_manager) as all_queries:
        all_resp = client.get("/api/v1/hospitals", params={"category": "all"})
    assert all_resp.status_code == 200
    assert len(all_resp.json()) == 3
    assert all_resp.json()[0]["SIGUN_NM"] == "시흥시"
    assert all_resp.json()[0]["HOS_TIME"] == "09:00~18:00"
    assert "내과" in all_resp.json()[0]["TREAT_SBJECT_CONT_INFO"]
    assert len(all_queries) == 2

    nae_resp = client.get("/api/v1/hospitals", params={"category": "nae"})
    assert nae_resp.status_code == 200
    assert [h["BIZPLC_NM"] for h in nae_resp.json()] == ["시흥성모병원"]

    ebin_resp = client.get("/api/v1/hospitals", params={"category": "ebin"})
    assert [h["BIZPLC_NM"] for h in ebin_resp.json()] == ["배곧이비인후과"]

    kids_resp = client.get("/api/v1/hospitals", params={"category": "kids"})
    assert [h["BIZPLC_NM"] for h in kids_resp.json()] == ["시흥성모병원"]

    bone_resp = client.get("/api/v1/hospitals", params={"category": "bone"})
    assert [h["BIZPLC_NM"] for h in bone_resp.json()] == ["정왕정형외과"]

    by_name_resp = client.get("/api/v1/hospitals", params={"name": "배곧이비인후과"})
    assert by_name_resp.status_code == 200
    assert len(by_name_resp.json()) == 1
    assert by_name_resp.json()[0]["LOCPLC_FACLT_TELNO_DTLS"] == "031-222-3333"

    by_id_resp = client.get("/api/v1/hospitals/1")
    assert by_id_resp.status_code == 200
    assert by_id_resp.json()["BIZPLC_NM"] == "시흥성모병원"

    missing_id_resp = client.get("/api/v1/hospitals/9999")
    assert missing_id_resp.status_code == 404

    invalid_cat_resp = client.get("/api/v1/hospitals", params={"category": "unknown"})
    assert invalid_cat_resp.status_code == 400


def test_member_registration_and_session_lifecycle(client: TestClient) -> None:
    create_resp = client.post(
        "/api/v1/members",
        json={"userName": "홍길동", "phoneNum": "010-9999-8888", "rrNum": "950101-1234567"},
    )
    assert create_resp.status_code == 201
    assert create_resp.json() == {"message": "ok"}

    dup_phone = client.post(
        "/api/v1/members",
        json={"userName": "홍길동2", "phoneNum": "01099998888", "rrNum": "950101-7654321"},
    )
    assert dup_phone.status_code == 409
    assert dup_phone.json() == {"error": AuthService.MEMBER_CONFLICT_MESSAGE}

    dup_rr = client.post(
        "/api/v1/members",
        json={"userName": "홍길동3", "phoneNum": "01077776666", "rrNum": "9501011234567"},
    )
    assert dup_rr.status_code == 409
    assert dup_rr.json() == {"error": AuthService.MEMBER_CONFLICT_MESSAGE}

    login_ok = client.post(
        "/api/v1/auth/members/sessions",
        json={"phoneNum": "010-9999-8888", "rrNum": "950101-1234567"},
    )
    assert login_ok.status_code == 200
    body = login_ok.json()
    assert body["userName"] == "홍길동"
    assert isinstance(body["token"], str) and len(body["token"]) > 20

    login_bad = client.post(
        "/api/v1/auth/members/sessions",
        json={"phoneNum": "01099998888", "rrNum": "0000000000000"},
    )
    assert login_bad.status_code == 401
    assert login_bad.json() == {"message": "Invalid credentials!"}

    logout_resp = client.delete(
        "/api/v1/auth/members/sessions",
        headers={"Authorization": f"Bearer {body['token']}"},
    )
    assert logout_resp.status_code == 200
    assert logout_resp.json() == {"message": "Logout successful!"}


def test_enterprise_registration_and_session_lifecycle(client: TestClient) -> None:
    create_resp = client.post(
        "/api/v1/enterprises",
        json={"enterpriseName": "새병원", "enterpriseId": "newhos", "enterprisePw": "StrongPass!1"},
    )
    assert create_resp.status_code == 201
    assert create_resp.json() == {"message": "ok"}

    dup_resp = client.post(
        "/api/v1/enterprises",
        json={"enterpriseName": "새병원2", "enterpriseId": "newhos", "enterprisePw": "AnotherPass!1"},
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json() == {"error": AuthService.ENTERPRISE_CONFLICT_MESSAGE}

    login_ok = client.post(
        "/api/v1/auth/enterprises/sessions",
        json={"enterpriseId": "newhos", "enterprisePw": "StrongPass!1"},
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["enterpriseName"] == "새병원"
    assert login_ok.json()["token"]

    login_bad = client.post(
        "/api/v1/auth/enterprises/sessions",
        json={"enterpriseId": "newhos", "enterprisePw": "wrong"},
    )
    assert login_bad.status_code == 401

    logout_resp = client.delete(
        "/api/v1/auth/enterprises/sessions",
        headers={"Authorization": f"Bearer {login_ok.json()['token']}"},
    )
    assert logout_resp.status_code == 200
    assert logout_resp.json() == {"message": "Logout successful!"}


def test_doctors_and_reservations_without_n_plus_one(
    client: TestClient,
    db_manager: DatabaseManager,
) -> None:
    with count_sql_queries(db_manager) as queries:
        doctors_resp = client.get("/api/v1/doctors", params={"enterprise_name": "시흥배곧병원"})
    assert doctors_resp.status_code == 200
    assert len(doctors_resp.json()) == 2
    assert len(queries) == 1

    park_headers = _member_headers(client, "01033334444", "9900224411223")
    cho_headers = _member_headers(client, "01011112222", "9911112222333")
    ent1_headers = _enterprise_headers(client, "ent1", "legacy123")

    create_resp = client.post(
        "/api/v1/reservations",
        headers=park_headers,
        json={"doctorname": "이다연", "username": "박영식", "historyTime": "20:00"},
    )
    assert create_resp.status_code == 201
    assert create_resp.json() == [{"count": 2}]

    with count_sql_queries(db_manager) as user_queries:
        user_hist = client.get(
            "/api/v1/reservations",
            headers=cho_headers,
            params={"user_name": "조준호"},
        )
    assert user_hist.status_code == 200
    assert len(user_hist.json()) == 2
    assert len(user_queries) == 1

    with count_sql_queries(db_manager) as ent_queries:
        ent_hist = client.get(
            "/api/v1/reservations",
            headers=ent1_headers,
            params={"enterprise_name": "시흥배곧병원"},
        )
    assert ent_hist.status_code == 200
    assert len(ent_hist.json()) == 3
    assert len(ent_queries) == 1

    missing_filter = client.get("/api/v1/reservations", headers=cho_headers)
    assert missing_filter.status_code == 400

    confirm_resp = client.patch(
        "/api/v1/reservations/confirmation",
        headers=ent1_headers,
        json={"doctorname": "이다연", "username": "조준호", "historyTime": "20:00"},
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json() == {"message": "ok"}

    patch_by_id = client.patch(
        "/api/v1/reservations/3",
        headers=ent1_headers,
        json={"isConfirmed": True},
    )
    assert patch_by_id.status_code == 200
    assert patch_by_id.json() == {"message": "ok"}

    patch_missing = client.patch(
        "/api/v1/reservations/9999",
        headers=ent1_headers,
        json={"isConfirmed": True},
    )
    assert patch_missing.status_code == 404

    updated = client.get(
        "/api/v1/reservations",
        headers=cho_headers,
        params={"user_name": "조준호"},
    ).json()
    assert all(item["historyBoolean"] is True for item in updated)
