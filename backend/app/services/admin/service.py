"""Admin management service functions (bootstrap promotion, etc.)."""

from sqlalchemy.orm import Session

from app.models.identity import User
from app.repositories.audit_log_repository import create_audit_log
from app.repositories.user_repository import get_user_by_username_ci


def promote_user_to_admin(session: Session, username: str) -> User:
    """Promote an existing active, non-deleted user to admin and log an audit entry."""
    cleaned = username.strip()
    if not cleaned:
        raise ValueError("Username must not be empty.")

    user = get_user_by_username_ci(session, cleaned)
    if user is None:
        raise LookupError(f"User '{cleaned}' not found.")
    if not user.is_active or user.deleted_at is not None:
        raise ValueError(f"User '{user.username}' is inactive or deleted and cannot be promoted.")

    user.role = "admin"
    create_audit_log(
        session,
        actor_user_id=None,
        action="admin.promoted",
        entity_type="users",
        entity_id=user.id,
        details={"username": user.username},
    )
    session.commit()
    session.refresh(user)
    return user
