"""Business service for member and enterprise reservation history operations."""

from typing import List, Optional

from app.repositories.history_repository import HistoryRepository
from app.schemas.history import EnterpriseHistoryResponse, UserHistoryResponse


class HistoryService:
    """Coordinates reservation history queries and confirmation status updates."""

    def __init__(self, repository: HistoryRepository) -> None:
        """Initialize the service with a `HistoryRepository` instance."""
        self.repository = repository

    def list_user_histories(self, user_name: str) -> List[UserHistoryResponse]:
        """Fetch reservation history entries for a patient member."""
        clean_name = user_name.strip()
        if not clean_name:
            return []
        rows = self.repository.find_user_histories(clean_name)
        return [
            UserHistoryResponse(
                doctor_name=doctor_name,
                history_time=reservation_time,
                history_boolean=is_confirmed,
            )
            for doctor_name, reservation_time, is_confirmed in rows
        ]

    def list_enterprise_histories(self, enterprise_name: str) -> List[EnterpriseHistoryResponse]:
        """Fetch reservation history entries for a hospital enterprise."""
        clean_name = enterprise_name.strip()
        if not clean_name:
            return []
        rows = self.repository.find_enterprise_histories(clean_name)
        return [
            EnterpriseHistoryResponse(
                doctor_name=doctor_name,
                user_name=user_name,
                history_time=reservation_time,
                history_boolean=is_confirmed,
            )
            for doctor_name, user_name, reservation_time, is_confirmed in rows
        ]

    def get_reservation_owner_enterprise_id(self, reservation_id: int) -> Optional[int]:
        """Return the owning enterprise ID for a reservation, or None if not found."""
        return self.repository.get_reservation_enterprise_id(reservation_id)

    def confirm_enterprise_history(
        self,
        *,
        doctor_name: str,
        user_name: str,
        reservation_time: str,
        enterprise_id: Optional[int] = None,
    ) -> int:
        """Confirm a matching reservation entry (scoped to `enterprise_id`) and commit atomically."""
        updated_count = self.repository.mark_confirmed(
            user_name=user_name.strip(),
            doctor_name=doctor_name.strip(),
            reservation_time=reservation_time.strip(),
            enterprise_id=enterprise_id,
        )
        self.repository.session.commit()
        return updated_count

    def update_confirmation_by_id(
        self,
        *,
        reservation_id: int,
        is_confirmed: bool,
        enterprise_id: Optional[int] = None,
    ) -> bool:
        """Update confirmation status for a reservation by ID (scoped to `enterprise_id`)."""
        updated_count = self.repository.mark_confirmed_by_id(
            reservation_id=reservation_id,
            is_confirmed=is_confirmed,
            enterprise_id=enterprise_id,
        )
        self.repository.session.commit()
        return updated_count > 0
