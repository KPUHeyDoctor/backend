"""Tests for Django-style Admin on normalized 3NF schema (auth, CSRF, CRUD, inlines, bulk actions, N+1)."""

import re

from fastapi.testclient import TestClient

from app.admin.auth import AdminAuthenticator
from app.core.database import DatabaseManager
from tests.conftest import count_sql_queries


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None, "CSRF token not found in HTML form"
    return match.group(1)


def _login_admin(client: TestClient) -> str:
    login_page = client.get("/admin/login")
    assert login_page.status_code == 200
    login_csrf = _extract_csrf(login_page.text)

    resp = client.post(
        "/admin/login",
        data={"username": "admin", "password": "test-admin-password", "csrf_token": login_csrf},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "HeyDoctor administration" in resp.text
    return _extract_csrf(resp.text)


def test_admin_requires_auth_and_blocks_open_redirect(client: TestClient) -> None:
    unauth = client.get("/admin/", follow_redirects=False)
    assert unauth.status_code == 303
    assert unauth.headers["location"].startswith("/admin/login")

    stats_unauth = client.get("/api/v1/admin/stats/summary")
    assert stats_unauth.status_code == 401

    assert AdminAuthenticator.sanitize_next_url("https://evil.example/phish") == "/admin/"
    assert AdminAuthenticator.sanitize_next_url("//evil.example") == "/admin/"
    assert AdminAuthenticator.sanitize_next_url("/admin/hospital/") == "/admin/hospital/"


def test_admin_dashboard_kpis_and_stats_api(client: TestClient) -> None:
    _login_admin(client)

    stats = client.get("/api/v1/admin/stats/summary")
    assert stats.status_code == 200
    assert stats.json() == {
        "hospitals": 3,
        "departments": 4,
        "users": 2,
        "enterprises": 2,
        "doctors": 3,
        "reservations_total": 3,
        "reservations_confirmed": 1,
        "reservations_pending": 2,
    }


def test_admin_changelist_search_filter_sort_and_zero_n_plus_one(
    client: TestClient,
    db_manager: DatabaseManager,
) -> None:
    _login_admin(client)

    # HospitalAdmin displays FK region + M:N departments — eager loading prevents N+1
    with count_sql_queries(db_manager) as hos_queries:
        hos_resp = client.get("/admin/hospital/")
    assert hos_resp.status_code == 200
    assert "시흥성모병원" in hos_resp.text
    assert "시흥시" in hos_resp.text
    assert "내과" in hos_resp.text
    assert len(hos_queries) <= 7  # 2 counts + 1 hospitals+region + 1 selectinload depts + 3 filters

    # DoctorAdmin displays FK enterprise_name & department_name — joinedload prevents N+1
    with count_sql_queries(db_manager) as doc_queries:
        resp = client.get("/admin/doctor/")
    assert resp.status_code == 200
    assert "이다연" in resp.text
    assert "시흥배곧병원" in resp.text
    assert "내과" in resp.text
    assert len(doc_queries) <= 5

    # ReservationAdmin displays FK user_name & doctor_name — joinedload prevents N+1
    with count_sql_queries(db_manager) as res_queries:
        res_resp = client.get("/admin/reservation/", params={"is_confirmed": "0", "q": "조준호"})
    assert res_resp.status_code == 200
    assert "조준호" in res_resp.text
    assert "박영식" not in res_resp.text
    assert len(res_queries) <= 5


def test_admin_crud_inline_and_bulk_actions_with_csrf(client: TestClient) -> None:
    csrf = _login_admin(client)

    # CSRF failure on POST is blocked with 403
    bad_csrf = client.post(
        "/admin/hospital/add",
        data={"csrf_token": "invalid-token", "name": "테스트", "region_id": "1"},
    )
    assert bad_csrf.status_code == 403

    # Create a new normalized Hospital via Admin
    add_resp = client.post(
        "/admin/hospital/add",
        data={
            "csrf_token": csrf,
            "name": "신규테스트병원",
            "region_id": "1",
            "road_address": "경기도 시흥시 테스트로 1",
            "phone_number": "031-999-0000",
            "open_time": "09:00",
            "close_time": "20:00",
            "latitude": "37.3510000",
            "longitude": "126.7310000",
            "_save": "1",
        },
        follow_redirects=True,
    )
    assert add_resp.status_code == 200
    assert "신규테스트병원" in add_resp.text

    # Add an M:N department mapping inline inside Hospital #4
    hos_inline_resp = client.post(
        "/admin/hospital/4/change",
        data={
            "csrf_token": csrf,
            "name": "신규테스트병원",
            "region_id": "1",
            "road_address": "경기도 시흥시 테스트로 1",
            "phone_number": "031-999-0000",
            "open_time": "09:00",
            "close_time": "20:00",
            "latitude": "37.3510000",
            "longitude": "126.7310000",
            "inline_hospital_departments_new_department_id": "1",
            "_continue": "1",
        },
        follow_redirects=True,
    )
    assert hos_inline_resp.status_code == 200
    assert "#1" in hos_inline_resp.text

    # Edit Enterprise #1 and add a new Doctor inline with normalized department_id
    change_resp = client.post(
        "/admin/enterprise/1/change",
        data={
            "csrf_token": csrf,
            "name": "시흥배곧병원",
            "login_id": "ent1",
            "hospital_id": "1",
            "password_hash": "",
            "inline_doctor_new_name": "최인라인",
            "inline_doctor_new_department_id": "2",
            "inline_doctor_new_specialty": "소아 호흡기",
            "inline_doctor_new_off_schedule": "매주 수요일 휴무",
            "_continue": "1",
        },
        follow_redirects=True,
    )
    assert change_resp.status_code == 200
    assert "최인라인" in change_resp.text

    # Bulk action: mark pending reservation #1 as confirmed
    bulk_confirm = client.post(
        "/admin/reservation/action",
        data={
            "csrf_token": csrf,
            "action": "mark_confirmed",
            "_selected_action": ["1"],
        },
        follow_redirects=True,
    )
    assert bulk_confirm.status_code == 200
    assert "확인 완료" in bulk_confirm.text

    # Bulk delete confirmation step -> execute deletion
    delete_preview = client.post(
        "/admin/reservation/action",
        data={
            "csrf_token": csrf,
            "action": "delete_selected",
            "_selected_action": ["3"],
        },
    )
    assert delete_preview.status_code == 200
    assert "Are you sure?" in delete_preview.text

    delete_exec = client.post(
        "/admin/reservation/action",
        data={
            "csrf_token": csrf,
            "action": "delete_selected",
            "confirm_delete": "yes",
            "_selected_action": ["3"],
        },
        follow_redirects=True,
    )
    assert delete_exec.status_code == 200
    assert "성공적으로 삭제했습니다" in delete_exec.text
