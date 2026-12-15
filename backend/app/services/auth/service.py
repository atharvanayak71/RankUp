"""Authentication service: register, login, refresh rotation, logout, password change."""

from datetime import datetime, timedelta, timezone

from fastapi import Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import get_logger
from app.models.identity import User
from app.repositories.audit_log_repository import create_audit_log
from app.repositories.refresh_token_repository import (
    create_refresh_token,
    get_refresh_token_by_hash,
    get_refresh_token_for_update,
    revoke_all_for_user,
    revoke_family,
)
from app.repositories.user_repository import (
    create_user_with_defaults,
    get_user_by_email_ci,
    get_user_by_id,
    get_user_by_identifier_ci,
    get_user_by_username_ci,
)
from app.schemas.auth import (
    AuthResponse,
    AuthUserResponse,
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from app.services.auth.passwords import (
    hash_password,
    needs_password_rehash,
    validate_password_policy,
    verify_dummy_password,
    verify_password,
)
from app.services.auth.tokens import (
    clear_refresh_cookie,
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
    set_refresh_cookie,
)
import uuid

logger = get_logger("rankup.auth")


def _truncate_user_agent(user_agent: str | None) -> str | None:
    if not user_agent:
        return None
    cleaned = user_agent.strip()
    return cleaned[:512] if cleaned else None


def _raise_conflict_from_integrity_error(exc: IntegrityError) -> None:
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None) or ""
    text_err = f"{constraint} {exc.orig}".lower()
    if "username" in text_err:
        raise AppError(
            code="CONFLICT_USERNAME",
            message="Username is already taken.",
            status_code=status.HTTP_409_CONFLICT,
        ) from exc
    if "email" in text_err:
        raise AppError(
            code="CONFLICT_EMAIL",
            message="An account with this email already exists.",
            status_code=status.HTTP_409_CONFLICT,
        ) from exc
    raise AppError(
        code="CONFLICT",
        message="Account could not be created due to a conflict.",
        status_code=status.HTTP_409_CONFLICT,
    ) from exc


def register_user(
    db: Session,
    payload: RegisterRequest,
    response: Response,
    *,
    user_agent: str | None,
) -> AuthResponse:
    settings = get_settings()
    if not settings.REGISTRATION_ENABLED:
        raise AppError(
            code="REGISTRATION_DISABLED",
            message="New user registration is currently disabled.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    validate_password_policy(
        payload.password,
        username=payload.username,
        email=payload.email,
    )

    if get_user_by_username_ci(db, payload.username) is not None:
        raise AppError(
            code="CONFLICT_USERNAME",
            message="Username is already taken.",
            status_code=status.HTTP_409_CONFLICT,
        )

    if get_user_by_email_ci(db, payload.email) is not None:
        raise AppError(
            code="CONFLICT_EMAIL",
            message="An account with this email already exists.",
            status_code=status.HTTP_409_CONFLICT,
        )

    pw_hash = hash_password(payload.password)
    now = datetime.now(timezone.utc)
    raw_refresh, refresh_hash = generate_refresh_token()
    family_id = uuid.uuid4()
    expires_at = now + timedelta(days=settings.REFRESH_TOKEN_DAYS)

    try:
        user = create_user_with_defaults(
            db,
            username=payload.username,
            email=payload.email,
            password_hash=pw_hash,
        )
        create_refresh_token(
            db,
            user_id=user.id,
            token_hash=refresh_hash,
            family_id=family_id,
            expires_at=expires_at,
            user_agent=_truncate_user_agent(user_agent),
        )
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        _raise_conflict_from_integrity_error(exc)
    except Exception:
        db.rollback()
        raise

    access_token, expires_in = create_access_token(user.id)
    set_refresh_cookie(response, raw_refresh)
    logger.info("User registered", extra={"context": {"user_id": str(user.id)}})

    return AuthResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=AuthUserResponse.model_validate(user),
    )


def login_user(
    db: Session,
    payload: LoginRequest,
    response: Response,
    *,
    user_agent: str | None,
) -> AuthResponse:
    settings = get_settings()
    user = get_user_by_identifier_ci(db, payload.identifier)

    if user is None or not user.is_active or user.deleted_at is not None:
        verify_dummy_password(payload.password)
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="Invalid credentials.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    if not verify_password(user.password_hash, payload.password):
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="Invalid credentials.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    now = datetime.now(timezone.utc)
    if needs_password_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)
    user.last_login_at = now

    raw_refresh, refresh_hash = generate_refresh_token()
    family_id = uuid.uuid4()
    expires_at = now + timedelta(days=settings.REFRESH_TOKEN_DAYS)

    try:
        create_refresh_token(
            db,
            user_id=user.id,
            token_hash=refresh_hash,
            family_id=family_id,
            expires_at=expires_at,
            user_agent=_truncate_user_agent(user_agent),
        )
        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()
        raise

    access_token, expires_in = create_access_token(user.id)
    set_refresh_cookie(response, raw_refresh)
    logger.info("User logged in", extra={"context": {"user_id": str(user.id)}})

    return AuthResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=AuthUserResponse.model_validate(user),
    )


def refresh_session(
    db: Session,
    raw_refresh_token: str | None,
    response: Response,
    *,
    user_agent: str | None,
) -> TokenResponse:
    if not raw_refresh_token:
        raise AppError(
            code="UNAUTHENTICATED",
            message="Refresh token is missing.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    settings = get_settings()
    now = datetime.now(timezone.utc)
    token_hash = hash_refresh_token(raw_refresh_token)

    try:
        row = get_refresh_token_for_update(db, token_hash)
        if row is None:
            raise AppError(
                code="UNAUTHENTICATED",
                message="Invalid refresh token.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        if row.revoked_at is not None:
            revoke_family(db, row.family_id, now)
            create_audit_log(
                db,
                actor_user_id=row.user_id,
                action="token.reuse_detected",
                entity_type="refresh_tokens",
                entity_id=row.id,
                details={
                    "family_id": str(row.family_id),
                    "token_id": str(row.id),
                },
            )
            db.commit()
            logger.warning(
                "Refresh token reuse detected",
                extra={"context": {"user_id": str(row.user_id)}},
            )
            raise AppError(
                code="UNAUTHENTICATED",
                message="Refresh token has been revoked.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        if row.expires_at <= now:
            raise AppError(
                code="UNAUTHENTICATED",
                message="Refresh token has expired.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        user = get_user_by_id(db, row.user_id)
        if user is None or not user.is_active or user.deleted_at is not None:
            revoke_family(db, row.family_id, now)
            db.commit()
            raise AppError(
                code="UNAUTHENTICATED",
                message="Account is unavailable.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        new_raw, new_hash = generate_refresh_token()
        new_token_id = uuid.uuid4()
        create_refresh_token(
            db,
            user_id=row.user_id,
            token_hash=new_hash,
            family_id=row.family_id,
            expires_at=now + timedelta(days=settings.REFRESH_TOKEN_DAYS),
            user_agent=_truncate_user_agent(user_agent),
            token_id=new_token_id,
        )
        row.revoked_at = now
        row.replaced_by_id = new_token_id
        db.commit()
    except AppError:
        raise
    except Exception:
        db.rollback()
        raise

    access_token, expires_in = create_access_token(user.id)
    set_refresh_cookie(response, new_raw)
    return TokenResponse(access_token=access_token, expires_in=expires_in)


def logout_session(
    db: Session,
    raw_refresh_token: str | None,
    response: Response,
) -> None:
    if raw_refresh_token:
        try:
            row = get_refresh_token_by_hash(db, hash_refresh_token(raw_refresh_token))
            if row is not None:
                revoke_family(db, row.family_id, datetime.now(timezone.utc))
                db.commit()
                logger.info("User logged out", extra={"context": {"user_id": str(row.user_id)}})
        except Exception:
            db.rollback()
            raise
    clear_refresh_cookie(response)


def change_password(
    db: Session,
    current_user: User,
    payload: ChangePasswordRequest,
    response: Response,
) -> None:
    if not verify_password(current_user.password_hash, payload.current_password):
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="Current password is incorrect.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    if payload.new_password == payload.current_password:
        raise AppError(
            code="VALIDATION_ERROR",
            message="New password must be different from current password.",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    validate_password_policy(
        payload.new_password,
        username=current_user.username,
        email=current_user.email,
    )

    now = datetime.now(timezone.utc)
    try:
        current_user.password_hash = hash_password(payload.new_password)
        revoke_all_for_user(db, current_user.id, now)
        create_audit_log(
            db,
            actor_user_id=current_user.id,
            action="password.changed",
            entity_type="users",
            entity_id=current_user.id,
            details={},
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    clear_refresh_cookie(response)
    logger.info("User password changed", extra={"context": {"user_id": str(current_user.id)}})
