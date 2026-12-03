"""Repository for normalized member and enterprise reservation history queries."""

from typing import List, Optional, Tuple

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.entities import Doctor, Enterprise, Reservation, User
from app.repositories.base import BaseRepository


class HistoryRepository(BaseRepository[Reservation]):
    """Data-access layer for reading and confirming normalized `reservations` records."""

    def __init__(self, session: Session) -> None:
        """Initialize the repository with a scoped database session."""
        super().__init__(session, Reservation)

    def find_user_histories(self, user_name: str) -> List[Tuple[str, str, bool]]:
        """Fetch reservation history rows for a specific member in a single JOIN query."""
        stmt = (
            select(Doctor.name, Reservation.reservation_time, Reservation.is_confirmed)
            .select_from(Reservation)
            .join(User, Reservation.user_id == User.id)
            .join(Doctor, Reservation.doctor_id == Doctor.id)
            .where(User.name == user_name)
        )
        return [(row[0], row[1], bool(row[2])) for row in self.session.execute(stmt).all()]

    def find_enterprise_histories(self, enterprise_name: str) -> List[Tuple[str, str, str, bool]]:
        """Fetch reservation history rows for a hospital enterprise in a single JOIN query."""
        stmt = (
            select(
                Doctor.name,
                User.name,
                Reservation.reservation_time,
                Reservation.is_confirmed,
            )
            .select_from(Reservation)
            .join(User, Reservation.user_id == User.id)
            .join(Doctor, Reservation.doctor_id == Doctor.id)
            .join(Enterprise, Doctor.enterprise_id == Enterprise.id)
            .where(Enterprise.name == enterprise_name)
        )
        return [(row[0], row[1], row[2], bool(row[3])) for row in self.session.execute(stmt).all()]

    def get_reservation_enterprise_id(self, reservation_id: int) -> Optional[int]:
        """Return the owning `enterprise_id` for a reservation, or None if not found."""
        stmt = (
            select(Doctor.enterprise_id)
            .select_from(Reservation)
            .join(Doctor, Reservation.doctor_id == Doctor.id)
            .where(Reservation.id == reservation_id)
        )
        result = self.session.scalar(stmt)
        return int(result) if result is not None else None

    def mark_confirmed(
        self,
        *,
        user_name: str,
        doctor_name: str,
        reservation_time: str,
        enterprise_id: Optional[int] = None,
    ) -> int:
        """Mark matching reservation entries as confirmed in one atomic, tenant-scoped UPDATE."""
        conditions = [
            User.name == user_name,
            Doctor.name == doctor_name,
            Reservation.reservation_time == reservation_time,
        ]
        if enterprise_id is not None:
            conditions.append(Doctor.enterprise_id == enterprise_id)

        matching_ids_subquery = (
            select(Reservation.id)
            .join(User, Reservation.user_id == User.id)
            .join(Doctor, Reservation.doctor_id == Doctor.id)
            .where(*conditions)
        )
        stmt = (
            update(Reservation)
            .where(Reservation.id.in_(matching_ids_subquery))
            .values(is_confirmed=True)
        )
        result = self.session.execute(stmt)
        return int(result.rowcount or 0)

    def mark_confirmed_by_id(
        self,
        *,
        reservation_id: int,
        is_confirmed: bool = True,
        enterprise_id: Optional[int] = None,
    ) -> int:
        """Update confirmation status for a single reservation, optionally scoped by enterprise."""
        if enterprise_id is not None:
            scoped_ids = (
                select(Reservation.id)
                .join(Doctor, Reservation.doctor_id == Doctor.id)
                .where(
                    Reservation.id == reservation_id,
                    Doctor.enterprise_id == enterprise_id,
                )
            )
            stmt = (
                update(Reservation)
                .where(Reservation.id.in_(scoped_ids))
                .values(is_confirmed=is_confirmed)
            )
        else:
            stmt = (
                update(Reservation)
                .where(Reservation.id == reservation_id)
                .values(is_confirmed=is_confirmed)
            )
        result = self.session.execute(stmt)
        return int(result.rowcount or 0)
