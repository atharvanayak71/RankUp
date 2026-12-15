"""User account service: profile read/update, account anonymization, public profile."""

from datetime import datetime, timezone
import secrets
import uuid

from fastapi import Response, status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.logging import get_logger
from app.models.identity import User, UserSetting
from app.repositories.audit_log_repository import create_audit_log
from app.repositories.refresh_token_repository import revoke_all_for_user
from app.repositories.user_repository import (
    get_public_user_with_stats,
    get_user_by_username_ci,
    get_user_with_settings,
)
from app.schemas.users import (
    DeleteAccountRequest,
    UserMeResponse,
    UserPublicProfileResponse,
    UserSettingsResponse,
    UserUpdateRequest,
)
from app.services.auth.passwords import verify_password
from app.services.auth.tokens import clear_refresh_cookie

logger = get_logger("rankup.users")


def _build_me_response(user: User) -> UserMeResponse:
    settings_row = user.settings
    if settings_row is None:
        settings_payload = UserSettingsResponse(theme="system", notification_preferences={})
    else:
        settings_payload = UserSettingsResponse(
            theme=settings_row.theme,  # type: ignore[arg-type]
            notification_preferences=dict(settings_row.notification_preferences or {}),
        )
    return UserMeResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        avatar_url=user.avatar_url,
        is_email_verified=user.is_email_verified,
        timezone=user.timezone,
        created_at=user.created_at,
        settings=settings_payload,
    )


def get_me(db: Session, current_user: User) -> UserMeResponse:
    user = get_user_with_settings(db, current_user.id)
    if user is None:
        raise AppError(
            code="UNAUTHENTICATED",
            message="User account is unavailable.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return _build_me_response(user)


def update_me(
    db: Session,
    current_user: User,
    payload: UserUpdateRequest,
) -> UserMeResponse:
    user = get_user_with_settings(db, current_user.id)
    if user is None:
        raise AppError(
            code="UNAUTHENTICATED",
            message="User account is unavailable.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    fields_set = payload.model_fields_set
    try:
        if "avatar_url" in fields_set:
            user.avatar_url = payload.avatar_url
        if "timezone" in fields_set and payload.timezone is not None:
            user.timezone = payload.timezone

        if "theme" in fields_set or "notification_preferences" in fields_set:
            if user.settings is None:
                user.settings = UserSetting(user_id=user.id)
                db.add(user.settings)
            if "theme" in fields_set and payload.theme is not None:
                user.settings.theme = payload.theme
            if (
                "notification_preferences" in fields_set
                and payload.notification_preferences is not None
            ):
                user.settings.notification_preferences = dict(payload.notification_preferences)

        db.commit()
    except Exception:
        db.rollback()
        raise

    refreshed = get_user_with_settings(db, current_user.id)
    if refreshed is None:
        raise AppError(
            code="UNAUTHENTICATED",
            message="User account is unavailable.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    logger.info("User profile updated", extra={"context": {"user_id": str(refreshed.id)}})
    return _build_me_response(refreshed)


def _generate_deleted_username(db: Session) -> str:
    for _ in range(10):
        candidate = f"deleted_{secrets.token_hex(4)}"
        if get_user_by_username_ci(db, candidate) is None:
            return candidate
    return f"deleted_{secrets.token_hex(8)}"


def delete_me(
    db: Session,
    current_user: User,
    payload: DeleteAccountRequest,
    response: Response,
) -> None:
    if not verify_password(current_user.password_hash, payload.password):
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="Password is incorrect.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    now = datetime.now(timezone.utc)
    try:
        anon_username = _generate_deleted_username(db)
        current_user.deleted_at = now
        current_user.is_active = False
        current_user.username = anon_username
        current_user.email = f"deleted_{current_user.id.hex}@deleted.invalid"
        current_user.password_hash = "!deleted!"
        current_user.avatar_url = None

        revoke_all_for_user(db, current_user.id, now)
        create_audit_log(
            db,
            actor_user_id=current_user.id,
            action="account.deleted",
            entity_type="users",
            entity_id=current_user.id,
            details={},
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    clear_refresh_cookie(response)
    logger.info("User account deleted", extra={"context": {"user_id": str(current_user.id)}})


def get_public_profile(db: Session, user_id: uuid.UUID) -> UserPublicProfileResponse:
    user = get_public_user_with_stats(db, user_id)
    if user is None:
        raise AppError(
            code="RESOURCE_NOT_FOUND",
            message="User not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    stats = user.stats
    return UserPublicProfileResponse(
        id=user.id,
        username=user.username,
        avatar_url=user.avatar_url,
        created_at=user.created_at,
        rating=stats.current_rating if stats else 1200,
        problems_solved=stats.problems_solved if stats else 0,
        practice_points=stats.practice_points if stats else 0,
        current_streak=stats.current_streak if stats else 0,
    )
