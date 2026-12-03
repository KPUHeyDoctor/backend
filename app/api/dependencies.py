"""FastAPI dependency injection providers for sessions, security, auth guards, and services."""

from collections.abc import Generator
from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import DatabaseManager
from app.core.security import SecurityService
from app.repositories.auth_repository import EnterpriseRepository, UserRepository
from app.repositories.history_repository import HistoryRepository
from app.repositories.hospital_repository import HospitalRepository
from app.repositories.reservation_repository import ReservationRepository
from app.services.auth_service import AuthService
from app.services.history_service import HistoryService
from app.services.hospital_service import HospitalService
from app.services.reservation_service import ReservationService


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Verified identity extracted from a signed, non-revoked JWT access token."""

    account_id: int
    role: str
    name: str
    jti: str


def get_app_settings(request: Request) -> Settings:
    """Resolve the application-scoped `Settings` from FastAPI app state."""
    return request.app.state.settings


def get_database_manager(request: Request) -> DatabaseManager:
    """Resolve the application-scoped `DatabaseManager` from FastAPI app state."""
    return request.app.state.db_manager


def get_security_service(request: Request) -> SecurityService:
    """Resolve the application-scoped `SecurityService` from FastAPI app state."""
    return request.app.state.security_service


def extract_access_token(request: Request) -> Optional[str]:
    """Extract JWT from `Authorization: Bearer <token>` header or HttpOnly session cookie."""
    auth_header = request.headers.get("authorization", "").strip()
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token

    settings: Settings = request.app.state.settings
    cookie_token = request.cookies.get(settings.AUTH_COOKIE_NAME)
    if cookie_token:
        return cookie_token.strip()
    return None


def get_current_principal(
    request: Request,
    security_service: SecurityService = Depends(get_security_service),
) -> AuthenticatedPrincipal:
    """Authenticate the caller via JWT and return an `AuthenticatedPrincipal` or raise 401."""
    token = extract_access_token(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    claims = security_service.decode_access_token(token)
    if claims is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        account_id = int(claims["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    role = str(claims.get("role") or "")
    if role not in ("member", "enterprise"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token role.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return AuthenticatedPrincipal(
        account_id=account_id,
        role=role,
        name=str(claims.get("name") or ""),
        jti=str(claims.get("jti") or ""),
    )


def require_member(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> AuthenticatedPrincipal:
    """Ensure the authenticated principal is a patient member (`role == 'member'`)."""
    if principal.role != "member":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Member permissions required.",
        )
    return principal


def require_enterprise(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> AuthenticatedPrincipal:
    """Ensure the authenticated principal is a hospital enterprise (`role == 'enterprise'`)."""
    if principal.role != "enterprise":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Enterprise permissions required.",
        )
    return principal


def get_db_session(
    db_manager: DatabaseManager = Depends(get_database_manager),
) -> Generator[Session, None, None]:
    """Yield a request-scoped SQLAlchemy session with guaranteed cleanup."""
    yield from db_manager.get_session()


def get_hospital_service(session: Session = Depends(get_db_session)) -> HospitalService:
    """Construct a request-scoped `HospitalService`."""
    return HospitalService(HospitalRepository(session))


def get_auth_service(
    session: Session = Depends(get_db_session),
    security_service: SecurityService = Depends(get_security_service),
) -> AuthService:
    """Construct a request-scoped `AuthService`."""
    return AuthService(
        user_repository=UserRepository(session),
        enterprise_repository=EnterpriseRepository(session),
        security_service=security_service,
    )


def get_reservation_service(session: Session = Depends(get_db_session)) -> ReservationService:
    """Construct a request-scoped `ReservationService`."""
    return ReservationService(ReservationRepository(session))


def get_history_service(session: Session = Depends(get_db_session)) -> HistoryService:
    """Construct a request-scoped `HistoryService`."""
    return HistoryService(HistoryRepository(session))
