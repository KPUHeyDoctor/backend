"""Repository for parameterized normalized hospital directory queries (zero N+1)."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.entities import Department, Hospital, HospitalDepartment, Region
from app.repositories.base import BaseRepository


class HospitalRepository(BaseRepository[Hospital]):
    """Data-access layer for querying normalized `hospitals`, `regions`, and `departments`."""

    DEFAULT_CITY_FILTER = "시흥시"

    def __init__(self, session: Session) -> None:
        """Initialize the repository with a scoped database session."""
        super().__init__(session, Hospital)

    @staticmethod
    def _with_eager_relations():
        """Return SQLAlchemy load options eagerly fetching region and M:N departments."""
        return (
            joinedload(Hospital.region),
            selectinload(Hospital.department_links).joinedload(HospitalDepartment.department),
        )

    def find_by_department_keyword(self, keyword: Optional[str] = None) -> List[Hospital]:
        """Fetch hospitals optionally filtered by normalized `departments.name`."""
        stmt = select(Hospital).options(*self._with_eager_relations())
        if keyword:
            dept_subquery = (
                select(HospitalDepartment.hospital_id)
                .join(Department, HospitalDepartment.department_id == Department.id)
                .where(Department.name.contains(keyword))
            )
            stmt = stmt.where(Hospital.id.in_(dept_subquery))
        stmt = stmt.order_by(Hospital.id)
        return list(self.session.scalars(stmt).unique().all())

    def find_by_name(
        self,
        hospital_name: str,
        *,
        city_name: str = DEFAULT_CITY_FILTER,
    ) -> List[Hospital]:
        """Fetch hospitals matching exact business name and normalized region name."""
        stmt = (
            select(Hospital)
            .join(Region, Hospital.region_id == Region.id)
            .options(*self._with_eager_relations())
            .where(
                Hospital.name == hospital_name,
                Region.name == city_name,
            )
        )
        return list(self.session.scalars(stmt).unique().all())

    def find_by_id_eager(self, hospital_id: int) -> Optional[Hospital]:
        """Fetch a single hospital by ID with region and M:N departments eagerly loaded."""
        stmt = (
            select(Hospital)
            .options(*self._with_eager_relations())
            .where(Hospital.id == hospital_id)
        )
        return self.session.scalars(stmt).unique().first()
