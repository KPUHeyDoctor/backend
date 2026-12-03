"""FastAPI application factory assembling HeyDoctor REST APIs and Django-style Admin."""

from contextlib import asynccontextmanager
import logging
from typing import Optional

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.admin.registry import get_default_model_admins
from app.admin.site import AdminSite
from app.api.routers.auth import auth_router
from app.api.routers.hospitals import hospital_router
from app.api.routers.reservations import reservation_router
from app.core.config import Settings, get_settings
from app.core.database import DatabaseManager
from app.core.middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from app.core.security import SecurityService

logger = logging.getLogger(__name__)


class HeyDoctorApplication:
    """Object-oriented FastAPI application builder for HeyDoctor backend."""

    def __init__(
        self,
        *,
        settings: Optional[Settings] = None,
        db_manager: Optional[DatabaseManager] = None,
    ) -> None:
        """Configure settings, database manager, security service, and admin site."""
        self.settings = settings or get_settings()
        self.db_manager = db_manager or DatabaseManager(
            database_url=self.settings.DATABASE_URL,
            pool_size=self.settings.DB_POOL_SIZE,
            max_overflow=self.settings.DB_MAX_OVERFLOW,
            pool_recycle=self.settings.DB_POOL_RECYCLE,
            echo=self.settings.DB_ECHO,
        )
        self.security_service = SecurityService(
            secret_key=self.settings.SECRET_KEY,
            encryption_key=self.settings.ENCRYPTION_KEY,
            legacy_aes_key=self.settings.LEGACY_AES_KEY,
            jwt_algorithm=self.settings.JWT_ALGORITHM,
            jwt_expire_minutes=self.settings.JWT_EXPIRE_MINUTES,
            allow_legacy_crypto=self.settings.ALLOW_LEGACY_CRYPTO,
        )
        self.admin_site = AdminSite(
            settings=self.settings,
            security_service=self.security_service,
        )
        self.admin_site.register_many(get_default_model_admins())

    def build(self) -> FastAPI:
        """Assemble and return the configured `FastAPI` ASGI application."""

        @asynccontextmanager
        async def lifespan(_app: FastAPI):
            yield
            self.db_manager.dispose()

        is_prod = self.settings.is_production
        app = FastAPI(
            title=self.settings.APP_NAME,
            version=self.settings.APP_VERSION,
            debug=self.settings.APP_DEBUG,
            docs_url=None if is_prod else "/docs",
            redoc_url=None if is_prod else "/redoc",
            openapi_url=None if is_prod else "/openapi.json",
            lifespan=lifespan,
        )

        app.state.settings = self.settings
        app.state.db_manager = self.db_manager
        app.state.security_service = self.security_service
        app.state.admin_site = self.admin_site

        app.add_middleware(
            SecurityHeadersMiddleware,
            enable_hsts=is_prod,
        )
        app.add_middleware(
            RateLimitMiddleware,
            max_requests=self.settings.RATE_LIMIT_AUTH_MAX_REQUESTS,
            window_seconds=self.settings.RATE_LIMIT_WINDOW_SECONDS,
            enabled=self.settings.RATE_LIMIT_ENABLED,
            trust_proxy_headers=self.settings.TRUST_PROXY_HEADERS,
        )
        app.add_middleware(
            CORSMiddleware,
            allow_origins=self.settings.cors_origins_list,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
        )

        @app.exception_handler(Exception)
        async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
            """Catch unexpected errors without leaking stack traces or SQL details."""
            logger.exception("Unhandled backend error: %s", type(exc).__name__)
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Internal server error."},
            )

        @app.get("/health", tags=["Health"])
        def healthcheck() -> dict[str, str]:
            """Lightweight liveness check for Docker and Nginx probes."""
            return {"status": "ok"}

        app.include_router(hospital_router)
        app.include_router(auth_router)
        app.include_router(reservation_router)
        self.admin_site.mount_to(app)

        return app


def create_app(
    *,
    settings: Optional[Settings] = None,
    db_manager: Optional[DatabaseManager] = None,
) -> FastAPI:
    """Factory function creating a fresh HeyDoctor FastAPI instance."""
    return HeyDoctorApplication(settings=settings, db_manager=db_manager).build()


app = create_app()
