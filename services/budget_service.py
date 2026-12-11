"""Budget Request Management Service."""
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session, joinedload

from database.models import BudgetItem, BudgetRequest
from security.audit import record_audit
from security.permissions import require_permission
from validation.budget_validation import calculate_item_total, calculate_request_total


def list_budget_requests(session: Session, status_filter: Optional[str] = None) -> list[BudgetRequest]:
    q = (
        session.query(BudgetRequest)
        .options(
            joinedload(BudgetRequest.programme),
            joinedload(BudgetRequest.activity),
            joinedload(BudgetRequest.requesting_division),
            joinedload(BudgetRequest.items),
            joinedload(BudgetRequest.creator),
        )
        .order_by(BudgetRequest.id.desc())
    )
    if status_filter and status_filter != "ALL":
        q = q.filter(BudgetRequest.approval_status == status_filter)
    return q.all()


def get_budget_request(session: Session, request_id: int) -> Optional[BudgetRequest]:
    return (
        session.query(BudgetRequest)
        .options(
            joinedload(BudgetRequest.programme),
            joinedload(BudgetRequest.activity),
            joinedload(BudgetRequest.requesting_division),
            joinedload(BudgetRequest.items),
            joinedload(BudgetRequest.reviews),
            joinedload(BudgetRequest.approvals),
            joinedload(BudgetRequest.expenditures),
        )
        .filter(BudgetRequest.id == request_id)
        .first()
    )


def create_budget_request(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    request_code: str,
    programme_id: int,
    activity_id: Optional[int],
    requesting_division_id: int,
    request_title: str,
    strategic_justification: str,
    necessity_justification: str,
    funding_source: str,
    funding_verification_status: str = "UNCONFIRMED",
    implementation_start: Optional[date] = None,
    implementation_end: Optional[date] = None,
) -> BudgetRequest:
    require_permission(actor_role_code, "submit_budget")
    req = BudgetRequest(
        request_code=request_code.strip().upper(),
        programme_id=programme_id,
        activity_id=activity_id,
        requesting_division_id=requesting_division_id,
        request_title=request_title.strip(),
        strategic_justification=strategic_justification.strip(),
        necessity_justification=necessity_justification.strip(),
        requested_amount=0.0,
        funding_source=funding_source.strip(),
        funding_verification_status=funding_verification_status,
        implementation_start=implementation_start,
        implementation_end=implementation_end,
        submission_date=None,
        completeness_status="INCOMPLETE",
        financial_status="DRAFT",
        risk_status="UNASSESSED",
        approval_status="PENDING",
        clearance_status="NOT_CLEARED",
        created_by=actor_user_id,
    )
    session.add(req)
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="BUDGET_REQUEST_CREATED",
        entity_type="BudgetRequest",
        entity_id=str(req.id),
        new_value=f"{req.request_code}: {req.request_title}",
    )
    return req


def add_budget_item(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    budget_request_id: int,
    item_description: str,
    specification: str,
    quantity: float,
    unit: str,
    unit_cost: float,
    justification: str,
    price_evidence_reference: str = "",
) -> BudgetItem:
    require_permission(actor_role_code, "submit_budget")
    req = session.query(BudgetRequest).filter(BudgetRequest.id == budget_request_id).first()
    if not req:
        raise ValueError("Budget request not found.")

    computed_total = calculate_item_total(quantity, unit_cost)
    item = BudgetItem(
        budget_request_id=budget_request_id,
        item_description=item_description.strip(),
        specification=specification.strip(),
        quantity=float(quantity),
        unit=unit.strip() or "unit",
        unit_cost=float(unit_cost),
        total_cost=computed_total,
        justification=justification.strip(),
        price_evidence_reference=price_evidence_reference.strip() or None,
    )
    session.add(item)
    session.flush()

    # Always recalculate request total from items
    items = session.query(BudgetItem).filter(BudgetItem.budget_request_id == budget_request_id).all()
    req.requested_amount = calculate_request_total(items)
    session.flush()

    record_audit(
        session,
        user_id=actor_user_id,
        action="BUDGET_ITEM_ADDED",
        entity_type="BudgetItem",
        entity_id=str(item.id),
        new_value=f"req={budget_request_id}, item={item.item_description}, total={computed_total}",
    )
    return item


def submit_budget_request(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    budget_request_id: int,
) -> BudgetRequest:
    require_permission(actor_role_code, "submit_budget")
    req = get_budget_request(session, budget_request_id)
    if not req:
        raise ValueError("Budget request not found.")
    if not req.items:
        raise ValueError("Cannot submit a budget request with zero items.")

    req.requested_amount = calculate_request_total(req.items)
    req.submission_date = date.today()
    req.financial_status = "SUBMITTED"
    req.approval_status = "PENDING_REVIEW"
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="BUDGET_REQUEST_SUBMITTED",
        entity_type="BudgetRequest",
        entity_id=str(req.id),
        new_value=f"requested_amount={req.requested_amount}",
    )
    return req
