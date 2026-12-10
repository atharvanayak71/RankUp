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

    # Required core secret (no default)
    JWT_SECRET: SecretStr = Field(..., description="Signing secret for access JWTs.")
    ACCESS_TOKEN_MINUTES: int = Field(default=15, ge=1)
    REFRESH_TOKEN_DAYS: int = Field(default=14, ge=1)

    # Database (optional in local/test Phase 1 so /health/db safe 503 can be tested; required in production)
    DATABASE_URL: SecretStr | None = Field(default=None, description="PostgreSQL connection string.")

    # CORS
    FRONTEND_ORIGIN: str = Field(
        default="http://localhost:5173",
        description="Allowed frontend origin for CORS.",
    )

    # External integrations (deferred / optional in Phase 1)
    JUDGE0_URL: str | None = None
    JUDGE0_AUTH_TOKEN: SecretStr | None = None
    EMAIL_API_KEY: SecretStr | None = None

    @field_validator("JWT_SECRET")
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value().strip()
        if not raw:
            raise ValueError("JWT_SECRET must be set to a non-empty value.")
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
