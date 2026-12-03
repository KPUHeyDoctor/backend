"""Pytest fixtures providing isolated normalized 3NF SQLite DB, TestClient, and SQL query counter."""

from contextlib import contextmanager
from decimal import Decimal
from typing import Generator, List

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import event

from app.core.config import Settings
from app.core.database import DatabaseManager
from app.main import create_app
from app.models.entities import (
    Department,
    Doctor,
    Enterprise,
    Hospital,
    HospitalDepartment,
    Region,
    Reservation,
    User,
)


@pytest.fixture()
def test_settings() -> Settings:
    """Return deterministic test settings backed by an in-memory SQLite database."""
    return Settings(
        APP_ENV="test",
        APP_DEBUG=False,
        DATABASE_URL="sqlite:///:memory:",
        SECRET_KEY="test-secret-key-for-unit-tests-32-chars",
        ENCRYPTION_KEY="test-encryption-key-for-unit-tests-32-chars",
        LEGACY_AES_KEY="keykey",
        ADMIN_USERNAME="admin",
        ADMIN_PASSWORD="test-admin-password",
        ADMIN_SESSION_COOKIE_SECURE=False,
    )


@pytest.fixture()
def db_manager(test_settings: Settings) -> Generator[DatabaseManager, None, None]:
    """Create a fresh normalized 3NF schema seeded with realistic HeyDoctor fixtures."""
    manager = DatabaseManager(database_url=test_settings.DATABASE_URL)
    manager.create_tables()

    with manager.session_scope() as session:
        siheung = Region(name="시흥시")
        session.add(siheung)

        dept_nae = Department(name="내과")
        dept_kids = Department(name="소아과")
        dept_ebin = Department(name="이비인후과")
        dept_bone = Department(name="정형외과")
        session.add_all([dept_nae, dept_kids, dept_ebin, dept_bone])
        session.flush()

        hos1 = Hospital(
            region_id=siheung.id,
            name="시흥성모병원",
            road_address="경기도 시흥시 정왕대로 100",
            latitude=Decimal("37.3501000"),
            longitude=Decimal("126.7301000"),
            phone_number="031-111-2222",
            open_time="09:00",
            close_time="18:00",
        )
        hos2 = Hospital(
            region_id=siheung.id,
            name="배곧이비인후과",
            road_address="경기도 시흥시 서울대학로 50",
            latitude=Decimal("37.3669000"),
            longitude=Decimal("126.7256000"),
            phone_number="031-222-3333",
            open_time="09:00",
            close_time="21:00",
        )
        hos3 = Hospital(
            region_id=siheung.id,
            name="정왕정형외과",
            road_address="경기도 시흥시 중심상가길 10",
            latitude=Decimal("37.3444000"),
            longitude=Decimal("126.7381000"),
            phone_number="031-333-4444",
            open_time="09:00",
            close_time="18:00",
        )
        session.add_all([hos1, hos2, hos3])
        session.flush()

        session.add_all(
            [
                HospitalDepartment(hospital_id=hos1.id, department_id=dept_nae.id),
                HospitalDepartment(hospital_id=hos1.id, department_id=dept_kids.id),
                HospitalDepartment(hospital_id=hos2.id, department_id=dept_ebin.id),
                HospitalDepartment(hospital_id=hos3.id, department_id=dept_bone.id),
            ]
        )

        user1 = User(name="조준호", phone_number="01011112222", resident_registration_number="9911112222333")
        user2 = User(name="박영식", phone_number="01033334444", resident_registration_number="9900224411223")
        session.add_all([user1, user2])

        ent1 = Enterprise(hospital_id=hos1.id, name="시흥배곧병원", login_id="ent1", password_hash="legacy123")
        ent2 = Enterprise(hospital_id=hos2.id, name="시화병원", login_id="ent2", password_hash="legacy456")
        session.add_all([ent1, ent2])
        session.flush()

        doc1 = Doctor(
            name="이다연",
            department_id=dept_nae.id,
            specialty="호흡기 내과",
            off_schedule="매주 일요일 휴무",
            enterprise_id=ent1.id,
        )
        doc2 = Doctor(
            name="김선혜",
            department_id=dept_ebin.id,
            specialty="비염 전문",
            off_schedule="매주 토요일 휴무",
            enterprise_id=ent2.id,
        )
        doc3 = Doctor(
            name="노성훈",
            department_id=dept_nae.id,
            specialty="소화기 내과",
            off_schedule="매주 금요일 휴무",
            enterprise_id=ent1.id,
        )
        session.add_all([doc1, doc2, doc3])
        session.flush()

        session.add_all(
            [
                Reservation(reservation_time="20:00", is_confirmed=False, user_id=user1.id, doctor_id=doc1.id),
                Reservation(reservation_time="20:30", is_confirmed=True, user_id=user2.id, doctor_id=doc2.id),
                Reservation(reservation_time="21:00", is_confirmed=False, user_id=user1.id, doctor_id=doc3.id),
            ]
        )
        session.commit()

    yield manager
    manager.dispose()


@pytest.fixture()
def client(test_settings: Settings, db_manager: DatabaseManager) -> Generator[TestClient, None, None]:
    """Yield FastAPI `TestClient` bound to the isolated normalized test database."""
    app = create_app(settings=test_settings, db_manager=db_manager)
    with TestClient(app) as test_client:
        yield test_client


@contextmanager
def count_sql_queries(db_manager: DatabaseManager) -> Generator[List[str], None, None]:
    """Context manager recording all SQL statements emitted by SQLAlchemy."""
    statements: List[str] = []

    def before_cursor_execute(_conn, _cursor, statement, _parameters, _context, _executemany):
        statements.append(statement)

    event.listen(db_manager.engine, "before_cursor_execute", before_cursor_execute)
    try:
        yield statements
    finally:
        event.remove(db_manager.engine, "before_cursor_execute", before_cursor_execute)
