"""Shared FastAPI dependencies for authentication, RBAC, and CSRF validation."""

from fastapi import Depends, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models.identity import User
from app.repositories.user_repository import get_user_by_id
from app.services.auth.tokens import REFRESH_COOKIE_NAME, decode_access_token


def _extract_bearer_token(request: Request) -> str:
    auth_header = request.headers.get("authorization")
    if not auth_header:
        raise AppError(
            code="UNAUTHENTICATED",
            message="Authentication required.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )
    scheme, _, token = auth_header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AppError(
            code="UNAUTHENTICATED",
            message="Invalid authorization header.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token.strip()


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT and load the active, non-deleted User from PostgreSQL."""
    token = _extract_bearer_token(request)
    user_id = decode_access_token(token)
    user = get_user_by_id(db, user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise AppError(
            code="UNAUTHENTICATED",
            message="Invalid or expired access token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Authorize strictly from the database-backed user.role column."""
    if current_user.role != "admin":
        raise AppError(
            code="FORBIDDEN",
            message="Administrator privileges required.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return current_user


def verify_csrf_for_cookie_endpoint(request: Request) -> None:
    """Enforce custom-header and Origin checks on cookie-authenticated auth routes."""
    x_requested_with = request.headers.get("x-requested-with")
    if x_requested_with != "rankup":
        raise AppError(
            code="FORBIDDEN",
            message="Missing or invalid CSRF header.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    origin = request.headers.get("origin")
    if origin is not None:
        settings = get_settings()
        if origin.strip().rstrip("/") != settings.FRONTEND_ORIGIN:
            raise AppError(
                code="FORBIDDEN",
                message="Request origin is not allowed.",
                status_code=status.HTTP_403_FORBIDDEN,
            )


def get_refresh_cookie(request: Request) -> str | None:
    """Read the HttpOnly refresh cookie if present."""
    return request.cookies.get(REFRESH_COOKIE_NAME)
