"""Delegation of Authority Service."""
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session, joinedload

from database.models import AuthorityRecord
from security.audit import record_audit
from security.permissions import require_permission


def list_authority_records(session: Session) -> list[AuthorityRecord]:
    return (
        session.query(AuthorityRecord)
        .options(joinedload(AuthorityRecord.approving_role))
        .order_by(AuthorityRecord.authority_code.asc())
        .all()
    )


def create_authority_record(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    authority_code: str,
    authority_category: str,
    decision_description: str,
    approving_role_id: int,
    authority_level: str,
    financial_threshold: Optional[float] = None,
    conditions: str = "",
    status: str = "PROPOSED",
    effective_date: Optional[date] = None,
    expiry_date: Optional[date] = None,
    initiating_division_id: Optional[int] = None,
    reviewing_division_id: Optional[int] = None,
    execution_division_id: Optional[int] = None,
    oversight_division_id: Optional[int] = None,
) -> AuthorityRecord:
    require_permission(actor_role_code, "manage_authority")
    rec = AuthorityRecord(
        authority_code=authority_code.strip().upper(),
        authority_category=authority_category.strip(),
        decision_description=decision_description.strip(),
        initiating_division_id=initiating_division_id,
        reviewing_division_id=reviewing_division_id,
        approving_role_id=approving_role_id,
        execution_division_id=execution_division_id,
        oversight_division_id=oversight_division_id,
        authority_level=authority_level.strip(),
        financial_threshold=financial_threshold,
        conditions=conditions.strip() if conditions else None,
        status=status,
        effective_date=effective_date,
        expiry_date=expiry_date,
    )
    session.add(rec)
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="AUTHORITY_CREATED",
        entity_type="AuthorityRecord",
        entity_id=str(rec.id),
        new_value=f"{rec.authority_code} ({rec.status})",
    )
    return rec
