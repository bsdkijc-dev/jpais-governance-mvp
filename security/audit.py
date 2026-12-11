"""Immutable audit logging for critical governance and financial actions."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from database.models import AuditLog


def record_audit(
    session: Session,
    *,
    user_id: Optional[int],
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    old_value: Optional[str] = None,
    new_value: Optional[str] = None,
    result: str = "SUCCESS",
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        old_value=old_value,
        new_value=new_value,
        timestamp=datetime.now(timezone.utc),
        result=result,
    )
    session.add(entry)
    session.flush()
    return entry


def list_audit_logs(session: Session, limit: int = 200, action_filter: Optional[str] = None) -> list[AuditLog]:
    q = session.query(AuditLog).order_by(AuditLog.timestamp.desc(), AuditLog.id.desc())
    if action_filter:
        q = q.filter(AuditLog.action == action_filter)
    return q.limit(limit).all()
