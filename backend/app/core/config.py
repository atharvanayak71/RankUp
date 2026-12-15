from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables and backend/.env."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    ENVIRONMENT: Literal["development", "staging", "test", "production"] = "development"

    # Required core secret (no default; HS256 fixed in code)
    JWT_SECRET: SecretStr = Field(..., description="Signing secret for access JWTs (min 32 chars).")
    ACCESS_TOKEN_MINUTES: int = Field(default=15, ge=1)
    REFRESH_TOKEN_DAYS: int = Field(default=14, ge=1)

    # Cookie & security settings
    COOKIE_SECURE: bool = Field(
        default=True,
        description="Set Secure flag on refresh cookie (false for local HTTP dev, true in prod).",
    )
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = Field(
        default="lax",
        description="SameSite policy for refresh cookie (lax|strict|none).",
    )
    REGISTRATION_ENABLED: bool = Field(
        default=True,
        description="Kill switch for public user registration.",
    )
    TRUST_PROXY_HEADERS: bool = Field(
        default=False,
        description="Honour X-Forwarded-For for client IP only when running behind a trusted reverse proxy.",
    )

    # Rate limits (sliding window, configurable for tests)
    RATE_LIMIT_REGISTER_PER_HOUR: int = Field(default=5, ge=1)
    RATE_LIMIT_LOGIN_IP_PER_15M: int = Field(default=10, ge=1)
    RATE_LIMIT_LOGIN_IDENTIFIER_PER_15M: int = Field(default=5, ge=1)
    RATE_LIMIT_REFRESH_PER_HOUR: int = Field(default=60, ge=1)
    RATE_LIMIT_CHANGE_PASSWORD_PER_HOUR: int = Field(default=5, ge=1)
    RATE_LIMIT_DELETE_ACCOUNT_PER_HOUR: int = Field(default=5, ge=1)

    # Database URLs (never printed/logged; optional in non-prod Phase 1/2A startup)
    DATABASE_URL: SecretStr | None = Field(default=None, description="Primary PostgreSQL connection string.")
    DIRECT_DATABASE_URL: SecretStr | None = Field(
        default=None,
        description="Optional direct/session PostgreSQL URL for Alembic migrations.",
    )
    TEST_DATABASE_URL: SecretStr | None = Field(
        default=None,
        description="Isolated PostgreSQL connection string for DB tests only.",
    )

    # CORS
    FRONTEND_ORIGIN: str = Field(
        default="http://localhost:5173",
        description="Allowed frontend origin for CORS.",
    )

    # External integrations (deferred / optional)
    JUDGE0_URL: str | None = None
    JUDGE0_AUTH_TOKEN: SecretStr | None = None
    EMAIL_API_KEY: SecretStr | None = None

    @field_validator("JWT_SECRET")
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value().strip()
        if not raw or len(raw) < 32:
            raise ValueError("JWT_SECRET must be set to at least 32 characters.")
        return value

    @field_validator("COOKIE_SAMESITE", mode="before")
    @classmethod
    def normalize_cookie_samesite(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("FRONTEND_ORIGIN")
    @classmethod
    def validate_frontend_origin(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not cleaned or cleaned == "*":
            raise ValueError("FRONTEND_ORIGIN must be an explicit origin URL and cannot be '*'.")
        return cleaned

    @model_validator(mode="after")
    def validate_production_requirements(self) -> "Settings":
        if self.ENVIRONMENT == "production":
            if self.DATABASE_URL is None or not self.DATABASE_URL.get_secret_value().strip():
                raise ValueError("DATABASE_URL is required when ENVIRONMENT=production.")
        return self

    def get_database_url(self) -> str | None:
        if self.DATABASE_URL is None:
            return None
        raw = self.DATABASE_URL.get_secret_value().strip()
        return raw or None

    def get_direct_or_database_url(self) -> str | None:
        """Prefer DIRECT_DATABASE_URL for migrations, falling back to DATABASE_URL."""
        if self.DIRECT_DATABASE_URL is not None:
            raw_direct = self.DIRECT_DATABASE_URL.get_secret_value().strip()
            if raw_direct:
                return raw_direct
        return self.get_database_url()

    def get_test_database_url(self) -> str | None:
        if self.TEST_DATABASE_URL is None:
            return None
        raw = self.TEST_DATABASE_URL.get_secret_value().strip()
        return raw or None


@lru_cache
def get_settings() -> Settings:
    """Return cached validated Settings, failing fast with a clear secret-free error."""
    try:
        return Settings()
    except Exception as exc:
        raise RuntimeError(
            "Invalid or missing backend configuration. Ensure required environment variables "
            "(such as JWT_SECRET) are set in backend/.env or the environment."
        ) from exc
