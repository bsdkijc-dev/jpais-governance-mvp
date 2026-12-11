"""RACI Management Service."""
from sqlalchemy.orm import Session, joinedload

from database.models import Process, RaciAssignment
from security.audit import record_audit
from security.permissions import require_permission
from validation.raci_validation import validate_raci_set


def get_process_raci(session: Session, process_id: int) -> list[RaciAssignment]:
    return (
        session.query(RaciAssignment)
        .options(joinedload(RaciAssignment.division))
        .filter(RaciAssignment.process_id == process_id)
        .all()
    )


def upsert_raci_assignment(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    process_id: int,
    division_id: int,
    responsibility_type: str,
    justification: str = "",
    approval_status: str = "PROPOSED",
) -> RaciAssignment:
    require_permission(actor_role_code, "manage_raci")
    existing = (
        session.query(RaciAssignment)
        .filter(RaciAssignment.process_id == process_id, RaciAssignment.division_id == division_id)
        .first()
    )
    if existing:
        old = existing.responsibility_type
        existing.responsibility_type = responsibility_type
        existing.justification = justification
        existing.approval_status = approval_status
        session.flush()
        record_audit(
            session,
            user_id=actor_user_id,
            action="RACI_UPDATED",
            entity_type="RaciAssignment",
            entity_id=str(existing.id),
            old_value=old,
            new_value=responsibility_type,
        )
        return existing

    rec = RaciAssignment(
        process_id=process_id,
        division_id=division_id,
        responsibility_type=responsibility_type,
        justification=justification,
        approval_status=approval_status,
    )
    session.add(rec)
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="RACI_CREATED",
        entity_type="RaciAssignment",
        entity_id=str(rec.id),
        new_value=f"process={process_id}, div={division_id}, type={responsibility_type}",
    )
    return rec


def validate_all_processes_raci(session: Session) -> list[dict]:
    processes = session.query(Process).options(joinedload(Process.raci_assignments)).all()
    results = []
    for p in processes:
        res = validate_raci_set(p.raci_assignments, process_status=p.status)
        results.append(
            {
                "process_id": p.id,
                "process_code": p.process_code,
                "process_name": p.process_name,
                "status": p.status,
                **res,
            }
        )
    return results
