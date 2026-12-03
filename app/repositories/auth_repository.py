"""Repositories for normalized `users` and `enterprises` accounts."""

from typing import List, Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.entities import Enterprise, Hospital, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Data-access layer for patient member accounts with indexed blind-index lookup."""

    def __init__(self, session: Session) -> None:
        """Initialize the repository with a scoped database session."""
        super().__init__(session, User)

    def find_by_phone(self, phone_number: str) -> Optional[User]:
        """Return the member matching an indexed unique phone number, or None."""
        stmt = select(User).where(User.phone_number == phone_number)
        return self.session.scalars(stmt).first()

    def find_duplicates(
        self,
        *,
        phone_number: str,
        rr_blind_index: str,
        legacy_rr_cipher: Optional[str] = None,
        raw_rr_number: Optional[str] = None,
    ) -> List[User]:
        """Find any existing member matching phone or RRN via indexed equality in one query."""
        conditions = [
            User.phone_number == phone_number,
            User.rr_blind_index == rr_blind_index,
        ]
        if legacy_rr_cipher is not None:
            conditions.append(User.resident_registration_number == legacy_rr_cipher)
        if raw_rr_number is not None:
            conditions.append(User.resident_registration_number == raw_rr_number)

        stmt = select(User).where(or_(*conditions))
        return list(self.session.scalars(stmt).all())


class EnterpriseRepository(BaseRepository[Enterprise]):
    """Data-access layer for hospital enterprise accounts."""

    def __init__(self, session: Session) -> None:
        """Initialize the repository with a scoped database session."""
        super().__init__(session, Enterprise)

    def find_by_login_id(self, login_id: str) -> Optional[Enterprise]:
        """Return the enterprise account matching unique `login_id`, or None."""
        stmt = select(Enterprise).where(Enterprise.login_id == login_id)
        return self.session.scalars(stmt).first()

    def find_matching_hospital_id(self, enterprise_name: str) -> Optional[int]:
        """Resolve optional `hospitals.id` when an enterprise matches a directory hospital."""
        stmt = select(Hospital.id).where(Hospital.name == enterprise_name).limit(1)
        result = self.session.scalar(stmt)
        return int(result) if result is not None else None
