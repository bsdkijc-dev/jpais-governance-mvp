"""Organisation & Divisions Service."""
from sqlalchemy.orm import Session

from database.models import Division
from security.audit import record_audit
from security.permissions import require_permission


def list_divisions(session: Session) -> list[Division]:
    return session.query(Division).order_by(Division.division_code.asc()).all()


def create_division(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    division_code: str,
    division_name: str,
    mandate: str,
    responsibilities: str,
    status: str = "PROPOSED",
) -> Division:
    require_permission(actor_role_code, "manage_divisions")
    div = Division(
        division_code=division_code.strip().upper(),
        division_name=division_name.strip(),
        mandate=mandate.strip(),
        responsibilities=responsibilities.strip(),
        status=status,
    )
    session.add(div)
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="DIVISION_CREATED",
        entity_type="Division",
        entity_id=str(div.id),
        new_value=f"{div.division_code} ({div.status})",
    )
    return div


def update_division(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    division_id: int,
    division_name: str,
    mandate: str,
    responsibilities: str,
    status: str,
) -> Division:
    require_permission(actor_role_code, "manage_divisions")
    div = session.query(Division).filter(Division.id == division_id).first()
    if not div:
        raise ValueError("Division not found.")

    # Protect approved organisational records against unauthorised changes
    if div.status == "APPROVED" and actor_role_code != "EXECUTIVE_LEADERSHIP":
        raise PermissionError("Approved organisational divisions can only be modified by EXECUTIVE_LEADERSHIP.")

    old_val = f"name={div.division_name}, status={div.status}"
    div.division_name = division_name.strip()
    div.mandate = mandate.strip()
    div.responsibilities = responsibilities.strip()
    div.status = status
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="DIVISION_UPDATED",
        entity_type="Division",
        entity_id=str(div.id),
        old_value=old_val,
        new_value=f"name={div.division_name}, status={div.status}",
    )
    return div
