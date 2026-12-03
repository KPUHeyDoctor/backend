"""Application configuration loaded cleanly from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime settings for the HeyDoctor FastAPI backend.

    All secrets and connection parameters are sourced from environment variables
    (or a local `.env` file excluded from version control). In production mode,
    unsafe development defaults are rejected at startup (fail-fast).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "HeyDoctor API"
    APP_VERSION: str = "2.0.0"
    APP_ENV: str = Field(
        default="development",
        description="Runtime environment (development/test/production).",
    )
    APP_DEBUG: bool = Field(default=False, description="Never enable in production.")
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 28419

    DATABASE_URL: str = Field(
        default="mysql+pymysql://heydoctor:change_me@db:3306/HeyDoctor?charset=utf8mb4",
        description="SQLAlchemy database connection URL.",
    )
    DB_PORT: int = Field(default=41627, ge=10000, le=65535)
    POSTGRES_PORT: int = Field(default=41627, ge=10000, le=65535)
    REDIS_PORT: int = Field(default=39284, ge=10000, le=65535)
    REDIS_URL: str = Field(
        default="redis://redis:39284/0",
        description="Redis connection URL for caching/sessions.",
    )
    DB_POOL_SIZE: int = Field(default=10, ge=1, le=100)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0, le=100)
    DB_POOL_RECYCLE: int = Field(default=1800, ge=60)
    DB_ECHO: bool = False

    SECRET_KEY: str = Field(
        default="dev-only-insecure-secret-key-replace-in-prod",
        min_length=16,
        description="Secret key for JWT signing and admin session cookies.",
    )
    ENCRYPTION_KEY: str = Field(
        default="dev-only-insecure-encryption-key-replace-in-prod",
        min_length=16,
        description="Key material for AES-256-GCM PII encryption and HMAC blind indexing.",
    )
    LEGACY_AES_KEY: str = Field(
        default="keykey",
        description="Legacy AES-CBC key used solely for verifying pre-migration rows in dev/test.",
    )
    ALLOW_LEGACY_CRYPTO: bool = Field(
        default=True,
        description="Allow plaintext/legacy AES-CBC fallback verification (MUST be False in production).",
    )
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = Field(default=60, ge=5, le=1440)

    AUTH_COOKIE_NAME: str = "heydoctor_access_token"
    AUTH_COOKIE_SECURE: bool = False

    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_AUTH_MAX_REQUESTS: int = Field(default=20, ge=1, le=1000)
    RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1, le=3600)
    TRUST_PROXY_HEADERS: bool = False

    CORS_ALLOWED_ORIGINS: str = Field(
        default="https://tukdoctor.shop,http://localhost:34812",
        description="Comma-separated list of permitted CORS origins.",
    )

    ADMIN_USERNAME: str = Field(default="admin", min_length=1)
    ADMIN_PASSWORD: str = Field(default="heydoctor-admin-dev", min_length=8)
    ADMIN_SESSION_COOKIE_NAME: str = "heydoctor_admin_session"
    ADMIN_SESSION_MAX_AGE_SECONDS: int = 3600 * 8
    ADMIN_SESSION_COOKIE_SECURE: bool = False

    @property
    def is_production(self) -> bool:
        """Return True when running in production environment."""
        return self.APP_ENV.lower() == "production"

    @property
    def cors_origins_list(self) -> List[str]:
        """Return parsed list of non-empty allowed CORS origin strings."""
        return [origin.strip() for origin in self.CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        """Fail fast if unsafe development defaults are used in production."""
        if self.is_production:
            if self.APP_DEBUG:
                raise ValueError("APP_DEBUG must be False in production.")
            if "dev-only-insecure" in self.SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "SECRET_KEY must be overridden with a strong secret (>=32 chars) in production."
                )
            if "dev-only-insecure" in self.ENCRYPTION_KEY or len(self.ENCRYPTION_KEY) < 32:
                raise ValueError(
                    "ENCRYPTION_KEY must be overridden with a strong secret (>=32 chars) in production."
                )
            if self.ADMIN_PASSWORD == "heydoctor-admin-dev" or len(self.ADMIN_PASSWORD) < 12:
                raise ValueError(
                    "ADMIN_PASSWORD must be overridden (>=12 chars) in production."
                )
            if not self.ADMIN_SESSION_COOKIE_SECURE:
                raise ValueError("ADMIN_SESSION_COOKIE_SECURE must be True in production.")
            if not self.AUTH_COOKIE_SECURE:
                raise ValueError("AUTH_COOKIE_SECURE must be True in production.")
            if self.ALLOW_LEGACY_CRYPTO:
                raise ValueError("ALLOW_LEGACY_CRYPTO must be False in production.")
            if ":password@" in self.DATABASE_URL or ":change_me@" in self.DATABASE_URL:
                raise ValueError("DATABASE_URL must not use default placeholder passwords in production.")
            if "*" in self.cors_origins_list:
                raise ValueError("CORS_ALLOWED_ORIGINS must not contain wildcard '*' in production.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
