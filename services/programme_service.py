"""Programme & Activity Management Service."""
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session, joinedload

from database.models import Activity, Programme
from security.audit import record_audit
from security.permissions import require_permission


def list_programmes(session: Session) -> list[Programme]:
    return (
        session.query(Programme)
        .options(joinedload(Programme.owner_division), joinedload(Programme.activities))
        .order_by(Programme.programme_code.asc())
        .all()
    )


def create_programme(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    programme_code: str,
    programme_name: str,
    strategic_objective: str,
    programme_description: str,
    owner_division_id: int,
    start_date: Optional[date],
    end_date: Optional[date],
    expected_outcomes: str,
    status: str = "PROPOSED",
) -> Programme:
    require_permission(actor_role_code, "manage_programmes")
    prog = Programme(
        programme_code=programme_code.strip().upper(),
        programme_name=programme_name.strip(),
        strategic_objective=strategic_objective.strip(),
        programme_description=programme_description.strip(),
        owner_division_id=owner_division_id,
        start_date=start_date,
        end_date=end_date,
        expected_outcomes=expected_outcomes.strip(),
        status=status,
    )
    session.add(prog)
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="PROGRAMME_CREATED",
        entity_type="Programme",
        entity_id=str(prog.id),
        new_value=f"{prog.programme_code} ({prog.status})",
    )
    return prog


def list_activities(session: Session, programme_id: Optional[int] = None) -> list[Activity]:
    q = session.query(Activity).options(joinedload(Activity.programme), joinedload(Activity.owner_division))
    if programme_id:
        q = q.filter(Activity.programme_id == programme_id)
    return q.order_by(Activity.activity_code.asc()).all()


def create_activity(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    activity_code: str,
    programme_id: int,
    activity_name: str,
    description: str,
    owner_division_id: int,
    start_date: Optional[date],
    end_date: Optional[date],
    expected_outputs: str,
    performance_indicators: str,
    status: str = "PLANNED",
) -> Activity:
    require_permission(actor_role_code, "manage_programmes")
    act = Activity(
        activity_code=activity_code.strip().upper(),
        programme_id=programme_id,
        activity_name=activity_name.strip(),
        description=description.strip(),
        owner_division_id=owner_division_id,
        start_date=start_date,
        end_date=end_date,
        expected_outputs=expected_outputs.strip(),
        performance_indicators=performance_indicators.strip(),
        status=status,
    )
    session.add(act)
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="ACTIVITY_CREATED",
        entity_type="Activity",
        entity_id=str(act.id),
        new_value=f"{act.activity_code} ({act.status})",
    )
    return act
