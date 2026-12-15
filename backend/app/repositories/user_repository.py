"""Data-access repository for User, UserSetting, and UserStat models."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.identity import User, UserSetting
from app.models.progress import UserStat


def get_user_by_id(session: Session, user_id: uuid.UUID) -> User | None:
    return session.execute(select(User).where(User.id == user_id)).scalar_one_or_none()


def get_user_with_settings(session: Session, user_id: uuid.UUID) -> User | None:
    stmt = (
        select(User)
        .options(joinedload(User.settings))
        .where(User.id == user_id)
    )
    return session.execute(stmt).scalar_one_or_none()


def get_public_user_with_stats(session: Session, user_id: uuid.UUID) -> User | None:
    stmt = (
        select(User)
        .options(joinedload(User.stats))
        .where(
            User.id == user_id,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
    )
    return session.execute(stmt).scalar_one_or_none()


def get_user_by_username_ci(session: Session, username: str) -> User | None:
    stmt = select(User).where(func.lower(User.username) == username.strip().lower())
    return session.execute(stmt).scalar_one_or_none()


def get_user_by_email_ci(session: Session, email: str) -> User | None:
    stmt = select(User).where(func.lower(User.email) == email.strip().lower())
    return session.execute(stmt).scalar_one_or_none()


def get_user_by_identifier_ci(session: Session, identifier: str) -> User | None:
    normalized = identifier.strip().lower()
    stmt = select(User).where(
        or_(
            func.lower(User.username) == normalized,
            func.lower(User.email) == normalized,
        )
    )
    return session.execute(stmt).scalar_one_or_none()


def create_user_with_defaults(
    session: Session,
    *,
    username: str,
    email: str,
    password_hash: str,
) -> User:
    """Create User, UserSetting, and UserStat rows in the caller's transaction."""
    user = User(
        id=uuid.uuid4(),
        username=username,
        email=email,
        password_hash=password_hash,
        role="user",
    )
    session.add(user)
    session.flush()

    settings_row = UserSetting(user_id=user.id)
    stats_row = UserStat(user_id=user.id)
    session.add_all([settings_row, stats_row])
    session.flush()
    return user
