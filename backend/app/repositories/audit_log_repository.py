"""Data-access repository for immutable security and admin audit logs."""

from typing import Any
import uuid

from sqlalchemy.orm import Session

from app.models.identity import AuditLog


def create_audit_log(
    session: Session,
    *,
    actor_user_id: uuid.UUID | None,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
    )
    session.add(entry)
    session.flush()
    return entry
