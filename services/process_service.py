"""Business Process Catalogue Service."""
from typing import Optional
from sqlalchemy.orm import Session, joinedload

from database.models import Process
from security.audit import record_audit
from security.permissions import require_permission


def list_processes(session: Session, domain_filter: Optional[str] = None, search: Optional[str] = None) -> list[Process]:
    q = session.query(Process).options(joinedload(Process.owner_division)).order_by(Process.process_code.asc())
    if domain_filter and domain_filter != "ALL":
        q = q.filter(Process.process_domain == domain_filter)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter((Process.process_name.ilike(term)) | (Process.process_code.ilike(term)))
    return q.all()


def create_process(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    process_code: str,
    process_name: str,
    process_domain: str,
    description: str,
    process_owner_id: int,
    trigger: str,
    inputs: str,
    outputs: str,
    status: str = "PROPOSED",
    version: str = "1.0",
) -> Process:
    require_permission(actor_role_code, "manage_processes")
    proc = Process(
        process_code=process_code.strip().upper(),
        process_name=process_name.strip(),
        process_domain=process_domain.strip(),
        description=description.strip(),
        process_owner_id=process_owner_id,
        trigger=trigger.strip(),
        inputs=inputs.strip(),
        outputs=outputs.strip(),
        status=status,
        version=version,
    )
    session.add(proc)
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="PROCESS_CREATED",
        entity_type="Process",
        entity_id=str(proc.id),
        new_value=f"{proc.process_code} ({proc.status})",
    )
    return proc
