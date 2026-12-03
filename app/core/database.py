"""SQLAlchemy database connection pool and session lifecycle management."""

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any, Dict

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    """Declarative base class for all HeyDoctor SQLAlchemy ORM entities."""


class DatabaseManager:
    """Manages SQLAlchemy Engine, connection pooling, and transactional sessions.

    Replaces legacy per-request PyMySQL connections and `__del__` cleanup with
    deterministic connection pooling (`pool_pre_ping=True`) and context-managed
    sessions that guarantee commit/rollback and connection return.
    """

    def __init__(
        self,
        database_url: str,
        *,
        pool_size: int = 10,
        max_overflow: int = 20,
        pool_recycle: int = 1800,
        echo: bool = False,
    ) -> None:
        """Initialize the SQLAlchemy engine and session factory.

        Args:
            database_url: RFC-1738 database URL (MySQL or SQLite).
            pool_size: Persistent connection pool size for relational DBs.
            max_overflow: Extra burst connections above `pool_size`.
            pool_recycle: Seconds before recycling idle MySQL connections.
            echo: Whether to log emitted SQL statements.
        """
        self.database_url = database_url
        engine_kwargs: Dict[str, Any] = {"echo": echo, "future": True}

        if database_url.startswith("sqlite"):
            engine_kwargs["connect_args"] = {"check_same_thread": False}
            if ":memory:" in database_url:
                engine_kwargs["poolclass"] = StaticPool
        else:
            engine_kwargs.update(
                {
                    "pool_size": pool_size,
                    "max_overflow": max_overflow,
                    "pool_recycle": pool_recycle,
                    "pool_pre_ping": True,
                }
            )

        self.engine: Engine = create_engine(database_url, **engine_kwargs)
        self.session_factory = sessionmaker(
            bind=self.engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
            class_=Session,
        )

    def create_tables(self) -> None:
        """Create all mapped tables if they do not already exist."""
        Base.metadata.create_all(bind=self.engine)

    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional scope around a series of database operations.

        Yields:
            Active SQLAlchemy `Session`. Rolls back on exception and always closes.
        """
        session = self.session_factory()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_session(self) -> Generator[Session, None, None]:
        """FastAPI dependency yielding a scoped SQLAlchemy session."""
        with self.session_scope() as session:
            yield session

    def dispose(self) -> None:
        """Close all pooled connections cleanly on application shutdown."""
        self.engine.dispose()
