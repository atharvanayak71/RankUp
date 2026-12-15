"""Pydantic v2 request and response schemas for user account endpoints."""

from datetime import datetime
from typing import Literal
from urllib.parse import urlparse
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator


class UserSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    theme: Literal["light", "dark", "system"]
    notification_preferences: dict[str, bool]


class UserMeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    email: str
    role: str
    avatar_url: str | None
    is_email_verified: bool
    timezone: str
    created_at: datetime
    settings: UserSettingsResponse


class UserUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    avatar_url: str | None = Field(default=None, max_length=500)
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    theme: Literal["light", "dark", "system"] | None = None
    notification_preferences: dict[str, StrictBool] | None = None

    @field_validator("avatar_url")
    @classmethod
    def validate_avatar_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned or len(cleaned) > 500 or any(ch.isspace() for ch in cleaned):
            raise ValueError("avatar_url must be a valid https URL of at most 500 characters.")
        parsed = urlparse(cleaned)
        if parsed.scheme.lower() != "https" or not parsed.netloc:
            raise ValueError("avatar_url must use https and include a valid host.")
        return cleaned

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("timezone cannot be null.")
        cleaned = value.strip()
        try:
            ZoneInfo(cleaned)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError("Invalid IANA timezone name.") from exc
        return cleaned

    @field_validator("theme")
    @classmethod
    def validate_theme(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("theme cannot be null.")
        return value

    @field_validator("notification_preferences")
    @classmethod
    def validate_notification_preferences(
        cls, value: dict[str, StrictBool] | None
    ) -> dict[str, bool]:
        if value is None:
            raise ValueError("notification_preferences cannot be null.")
        if len(value) > 20:
            raise ValueError("notification_preferences may contain at most 20 keys.")
        cleaned: dict[str, bool] = {}
        for key, flag in value.items():
            if not key or len(key) > 64:
                raise ValueError("notification_preferences keys must be 1-64 characters.")
            cleaned[key] = bool(flag)
        return cleaned


class DeleteAccountRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(..., min_length=1, max_length=128)


class UserPublicProfileResponse(BaseModel):
    id: uuid.UUID
    username: str
    avatar_url: str | None
    created_at: datetime
    rating: int
    problems_solved: int
    practice_points: int
    current_streak: int
