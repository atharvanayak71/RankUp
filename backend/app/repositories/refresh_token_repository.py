"""Data-access repository for RefreshToken rotation and revocation."""

from datetime import datetime
import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.identity import RefreshToken


def create_refresh_token(
    session: Session,
    *,
    user_id: uuid.UUID,
    token_hash: str,
    family_id: uuid.UUID,
    expires_at: datetime,
    user_agent: str | None,
    token_id: uuid.UUID | None = None,
) -> RefreshToken:
    token_row = RefreshToken(
        id=token_id or uuid.uuid4(),
        user_id=user_id,
        token_hash=token_hash,
        family_id=family_id,
        expires_at=expires_at,
        user_agent=user_agent,
    )
    session.add(token_row)
    session.flush()
    return token_row


def get_refresh_token_for_update(session: Session, token_hash: str) -> RefreshToken | None:
    stmt = (
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )
    return session.execute(stmt).scalar_one_or_none()


def get_refresh_token_by_hash(session: Session, token_hash: str) -> RefreshToken | None:
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    return session.execute(stmt).scalar_one_or_none()


def revoke_family(session: Session, family_id: uuid.UUID, revoked_at: datetime) -> None:
    stmt = (
        update(RefreshToken)
        .where(
            RefreshToken.family_id == family_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=revoked_at)
    )
    session.execute(stmt)


def revoke_all_for_user(session: Session, user_id: uuid.UUID, revoked_at: datetime) -> None:
    stmt = (
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=revoked_at)
    )
    session.execute(stmt)
