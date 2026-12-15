"""Pydantic v2 request and response schemas for authentication endpoints."""

from datetime import datetime
import re
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")
# Practical email syntax check (no whitespace, single @, valid local & domain with TLD)
EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
)

RESERVED_USERNAMES: frozenset[str] = frozenset(
    {
        "admin",
        "administrator",
        "root",
        "support",
        "rankup",
        "system",
        "api",
        "null",
        "none",
        "undefined",
        "me",
        "auth",
        "user",
        "users",
        "moderator",
        "mod",
        "staff",
        "help",
        "info",
        "contact",
        "security",
        "status",
        "health",
        "test",
        "guest",
        "anonymous",
        "deleted",
    }
)


def validate_email_address(value: str) -> str:
    cleaned = value.strip()
    if not cleaned or len(cleaned) > 255 or not EMAIL_RE.match(cleaned):
        raise ValueError("Invalid email address format.")
    local_part, domain = cleaned.split("@", 1)
    if len(local_part) > 64 or ".." in local_part or local_part.startswith(".") or local_part.endswith("."):
        raise ValueError("Invalid email address format.")
    if len(domain) > 255 or ".." in domain:
        raise ValueError("Invalid email address format.")
    for label in domain.split("."):
        if not label or label.startswith("-") or label.endswith("-") or len(label) > 63:
            raise ValueError("Invalid email address format.")
    return cleaned


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(..., min_length=3, max_length=32)
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=10, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        if not USERNAME_RE.match(value):
            raise ValueError(
                "Username must be 3-32 characters and contain only letters, digits, or underscores."
            )
        lowered = value.lower()
        if lowered in RESERVED_USERNAMES or lowered.startswith("deleted_"):
            raise ValueError("This username is reserved.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return validate_email_address(value)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    identifier: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("identifier")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Identifier cannot be blank.")
        return cleaned


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=10, max_length=128)


class AuthUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    email: str
    role: str
    is_email_verified: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class AuthResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: AuthUserResponse
