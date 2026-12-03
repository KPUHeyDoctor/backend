"""Generic base repository providing common CRUD primitives for ORM entities."""

from typing import Generic, List, Optional, Type, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """Generic SQLAlchemy repository encapsulating common entity persistence operations.

    Subclasses inherit type-safe CRUD helpers and add domain-specific queries
    using parameterized SQLAlchemy 2.0 `select()` statements.
    """

    def __init__(self, session: Session, model: Type[ModelT]) -> None:
        """Bind a scoped SQLAlchemy session and target ORM model class.

        Args:
            session: Active SQLAlchemy `Session` for the current request unit of work.
            model: ORM entity class managed by this repository.
        """
        self.session = session
        self.model = model

    def get_by_id(self, entity_id: int) -> Optional[ModelT]:
        """Fetch a single entity by primary key, or None if not found."""
        return self.session.get(self.model, entity_id)

    def list_all(self) -> List[ModelT]:
        """Return all rows for the managed model."""
        return list(self.session.scalars(select(self.model)).all())

    def count_all(self) -> int:
        """Return total row count via a single SQL `COUNT(*)` query."""
        stmt = select(func.count()).select_from(self.model)
        return int(self.session.scalar(stmt) or 0)

    def add(self, entity: ModelT) -> ModelT:
        """Stage a new entity and flush so generated primary keys are populated."""
        self.session.add(entity)
        self.session.flush()
        return entity

    def delete(self, entity: ModelT) -> None:
        """Mark an entity for deletion within the current transaction."""
        self.session.delete(entity)
        self.session.flush()
