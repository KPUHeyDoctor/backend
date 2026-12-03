"""Repository for normalized doctor lookups and reservation transactions."""

from typing import List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import Doctor, Enterprise, Reservation, User
from app.repositories.base import BaseRepository


class ReservationRepository(BaseRepository[Reservation]):
    """Data-access layer for doctor listings and reservation creation/counting."""

    def __init__(self, session: Session) -> None:
        """Initialize the repository with a scoped database session."""
        super().__init__(session, Reservation)

    def find_doctors_by_enterprise_name(self, enterprise_name: str) -> List[Doctor]:
        """Fetch doctors for a hospital enterprise with normalized department eagerly loaded in 1 JOIN."""
        stmt = (
            select(Doctor)
            .join(Enterprise, Doctor.enterprise_id == Enterprise.id)
            .options(joinedload(Doctor.department))
            .where(Enterprise.name == enterprise_name)
        )
        return list(self.session.scalars(stmt).unique().all())

    def resolve_doctor_and_user_ids(
        self,
        *,
        doctor_name: str,
        user_name: str,
    ) -> Optional[Tuple[int, int]]:
        """Resolve `(doctor_id, user_id)` pair for a reservation request in one query."""
        stmt = (
            select(Doctor.id, User.id)
            .select_from(Doctor)
            .join(User, User.name == user_name)
            .where(Doctor.name == doctor_name)
            .limit(1)
        )
        row = self.session.execute(stmt).first()
        if row is None:
            return None
        return int(row[0]), int(row[1])

    def count_reservations_for_doctor_slot(self, *, doctor_name: str, reservation_time: str) -> int:
        """Count existing reservations for a doctor at a specific time slot using SQL COUNT."""
        stmt = (
            select(func.count(Reservation.id))
            .join(Doctor, Reservation.doctor_id == Doctor.id)
            .where(
                Doctor.name == doctor_name,
                Reservation.reservation_time == reservation_time,
            )
        )
        return int(self.session.scalar(stmt) or 0)
