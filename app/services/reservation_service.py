"""Business service for normalized doctor listing and appointment reservation creation."""

from typing import List

from app.models.entities import Reservation
from app.repositories.reservation_repository import ReservationRepository
from app.schemas.reservation import DoctorResponse, ReservationCountResponse


class ReservationService:
    """Handles doctor queries and transactional appointment reservations."""

    def __init__(self, repository: ReservationRepository) -> None:
        """Initialize the service with a `ReservationRepository` instance."""
        self.repository = repository

    def list_doctors_by_enterprise(self, enterprise_name: str) -> List[DoctorResponse]:
        """Return doctors registered under the specified hospital enterprise."""
        clean_name = enterprise_name.strip()
        if not clean_name:
            return []
        doctors = self.repository.find_doctors_by_enterprise_name(clean_name)
        return [DoctorResponse.from_entity(doctor) for doctor in doctors]

    def create_reservation_and_count(
        self,
        *,
        doctor_name: str,
        user_name: str,
        reservation_time: str,
    ) -> List[ReservationCountResponse]:
        """Create a normalized `Reservation` row and return updated slot occupancy count."""
        ids = self.repository.resolve_doctor_and_user_ids(
            doctor_name=doctor_name.strip(),
            user_name=user_name.strip(),
        )
        if ids is not None:
            doctor_id, user_id = ids
            entry = Reservation(
                reservation_time=reservation_time.strip(),
                is_confirmed=False,
                user_id=user_id,
                doctor_id=doctor_id,
            )
            self.repository.add(entry)
            self.repository.session.commit()

        count = self.repository.count_reservations_for_doctor_slot(
            doctor_name=doctor_name.strip(),
            reservation_time=reservation_time.strip(),
        )
        return [ReservationCountResponse(count=count)]
