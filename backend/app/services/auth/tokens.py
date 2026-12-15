"""JWT access tokens, opaque refresh tokens, and cookie helpers."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Any
import uuid

from fastapi import Response, status
import jwt
from jwt import InvalidTokenError

from app.core.config import get_settings
from app.core.errors import AppError

# Fixed in code (not configurable) to prevent algorithm-confusion attacks.
JWT_ALGORITHM = "HS256"
REFRESH_COOKIE_NAME = "rankup_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth"


def create_access_token(user_id: uuid.UUID) -> tuple[str, int]:
    """Create a short-lived HS256 JWT access token with sub, iat, exp, jti, typ='access'."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_MINUTES)
    exp = now + expires_delta

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": str(uuid.uuid4()),
        "typ": "access",
    }
    token = jwt.encode(
        payload,
        settings.JWT_SECRET.get_secret_value(),
        algorithm=JWT_ALGORITHM,
    )
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> uuid.UUID:
    """Decode and strictly validate an HS256 access token, returning the subject user UUID."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
            options={
                "require": ["exp", "sub", "typ"],
                "verify_signature": True,
                "verify_exp": True,
            },
        )
    except InvalidTokenError as exc:
        raise AppError(
            code="UNAUTHENTICATED",
            message="Invalid or expired access token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if payload.get("typ") != "access":
        raise AppError(
            code="UNAUTHENTICATED",
            message="Invalid or expired access token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )

    raw_sub = payload.get("sub")
    try:
        return uuid.UUID(str(raw_sub))
    except (ValueError, TypeError) as exc:
        raise AppError(
            code="UNAUTHENTICATED",
            message="Invalid or expired access token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def generate_refresh_token() -> tuple[str, str]:
    """Return (raw_opaque_token, sha256_hex_digest)."""
    raw = secrets.token_urlsafe(48)
    return raw, hash_refresh_token(raw)


def hash_refresh_token(raw_token: str) -> str:
    """Return SHA-256 hex digest (64 chars) of an opaque refresh token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def set_refresh_cookie(response: Response, raw_token: str) -> None:
    """Attach the HttpOnly refresh cookie scoped to /api/v1/auth."""
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_token,
        max_age=settings.REFRESH_TOKEN_DAYS * 86400,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )


def clear_refresh_cookie(response: Response) -> None:
    """Expire/clear the HttpOnly refresh cookie."""
    settings = get_settings()
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )
