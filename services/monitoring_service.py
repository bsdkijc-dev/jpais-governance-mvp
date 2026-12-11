"""Expenditure Monitoring, Executive KPIs, and Risk & Control Service."""
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session, joinedload

from database.models import (
    Activity,
    ApprovalRecord,
    BudgetRequest,
    Control,
    Expenditure,
    Programme,
    Risk,
)
from security.audit import record_audit
from security.permissions import require_permission
from validation.financial_controls import APPROVED_DECISIONS, calculate_budget_variance
from validation.risk_detection import compute_risk_level


def get_executive_metrics(session: Session) -> dict:
    """Strictly separate requested, recommended, approved, committed, and actual figures."""
    total_programmes = session.query(Programme).count()
    total_activities = session.query(Activity).count()
    requests = (
        session.query(BudgetRequest)
        .options(joinedload(BudgetRequest.approvals), joinedload(BudgetRequest.expenditures))
        .all()
    )
    total_requests = len(requests)
    pending_reviews = sum(1 for r in requests if r.approval_status in {"PENDING", "PENDING_REVIEW"})
    pending_decisions = sum(1 for r in requests if r.approval_status == "AWAITING_EXECUTIVE_DECISION")

    total_requested = round(sum(r.requested_amount or 0.0 for r in requests), 2)
    total_recommended = round(
        sum(r.requested_amount or 0.0 for r in requests if (r.recommendation or "").upper().startswith("RECOMMEND")),
        2,
    )

    total_approved = 0.0
    total_committed = 0.0
    total_actual = 0.0
    outstanding_conditions = 0

    for r in requests:
        active_app = next((a for a in r.approvals if a.record_status == "ACTIVE"), None)
        if active_app and active_app.decision in APPROVED_DECISIONS:
            total_approved += active_app.approved_amount or 0.0
            if not active_app.conditions_met:
                outstanding_conditions += 1
            if r.clearance_status == "CLEARED_FOR_EXPENDITURE":
                total_committed += active_app.approved_amount or 0.0

        for exp in r.expenditures:
            total_actual += exp.amount or 0.0

    critical_risks = session.query(Risk).filter(Risk.risk_level.in_(["HIGH", "CRITICAL"]), Risk.status == "OPEN").count()

    return {
        "total_programmes": total_programmes,
        "total_activities": total_activities,
        "total_requests": total_requests,
        "pending_reviews": pending_reviews,
        "pending_decisions": pending_decisions,
        "total_requested": round(total_requested, 2),
        "total_recommended": round(total_recommended, 2),
        "total_approved": round(total_approved, 2),
        "total_committed": round(total_committed, 2),
        "total_actual_expenditure": round(total_actual, 2),
        "remaining_approved_allocation": round(total_approved - total_actual, 2),
        "outstanding_conditions": outstanding_conditions,
        "critical_risks": critical_risks,
    }


def record_expenditure(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    budget_request_id: int,
    expenditure_reference: str,
    expenditure_description: str,
    expenditure_date: date,
    amount: float,
    supporting_evidence_reference: str = "",
) -> tuple[Expenditure, dict]:
    require_permission(actor_role_code, "enter_expenditure")
    req = (
        session.query(BudgetRequest)
        .options(joinedload(BudgetRequest.approvals), joinedload(BudgetRequest.expenditures))
        .filter(BudgetRequest.id == budget_request_id)
        .first()
    )
    if not req:
        raise ValueError("Budget request not found.")
    if amount <= 0:
        raise ValueError("Expenditure amount must be positive.")

    exp = Expenditure(
        budget_request_id=budget_request_id,
        expenditure_reference=expenditure_reference.strip().upper(),
        expenditure_description=expenditure_description.strip(),
        expenditure_date=expenditure_date,
        amount=float(amount),
        supporting_evidence_reference=supporting_evidence_reference.strip() or None,
        verification_status="PENDING_VERIFICATION",
        entered_by=actor_user_id,
    )
    session.add(exp)
    session.flush()

    active_app = next((a for a in req.approvals if a.record_status == "ACTIVE"), None)
    approved_amt = active_app.approved_amount if active_app else 0.0
    total_spent = sum(e.amount for e in req.expenditures) + float(amount)
    variance_info = calculate_budget_variance(approved_amt, total_spent)

    record_audit(
        session,
        user_id=actor_user_id,
        action="EXPENDITURE_ENTERED",
        entity_type="Expenditure",
        entity_id=str(exp.id),
        new_value=f"ref={exp.expenditure_reference}, amount={exp.amount}, over_budget={variance_info['over_budget']}",
    )
    return exp, variance_info


def verify_expenditure(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    expenditure_id: int,
    verification_status: str,
) -> Expenditure:
    require_permission(actor_role_code, "verify_expenditure")
    exp = session.query(Expenditure).filter(Expenditure.id == expenditure_id).first()
    if not exp:
        raise ValueError("Expenditure record not found.")
    if exp.entered_by == actor_user_id:
        raise PermissionError("Separation of duties: user cannot independently verify an expenditure they entered.")
    if not exp.supporting_evidence_reference and verification_status == "VERIFIED":
        raise ValueError("Cannot mark expenditure VERIFIED without supporting evidence reference.")

    old = exp.verification_status
    exp.verification_status = verification_status
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="EXPENDITURE_VERIFIED",
        entity_type="Expenditure",
        entity_id=str(exp.id),
        old_value=old,
        new_value=verification_status,
    )
    return exp


def create_risk(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    risk_code: str,
    risk_description: str,
    likelihood: str,
    impact: str,
    mitigation: str,
    owner_division_id: int,
    related_process_id: Optional[int] = None,
    related_budget_request_id: Optional[int] = None,
) -> Risk:
    require_permission(actor_role_code, "manage_risks")
    level = compute_risk_level(likelihood, impact)
    risk = Risk(
        risk_code=risk_code.strip().upper(),
        related_process_id=related_process_id,
        related_budget_request_id=related_budget_request_id,
        risk_description=risk_description.strip(),
        likelihood=likelihood.upper(),
        impact=impact.upper(),
        risk_level=level,
        mitigation=mitigation.strip(),
        owner_division_id=owner_division_id,
        status="OPEN",
    )
    session.add(risk)
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="RISK_CREATED",
        entity_type="Risk",
        entity_id=str(risk.id),
        new_value=f"{risk.risk_code} ({level})",
    )
    return risk


def create_control(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    control_code: str,
    related_risk_id: int,
    control_objective: str,
    control_description: str,
    control_owner_division_id: int,
    frequency: str,
    evidence_reference: str = "",
) -> Control:
    require_permission(actor_role_code, "manage_risks")
    ctrl = Control(
        control_code=control_code.strip().upper(),
        related_risk_id=related_risk_id,
        control_objective=control_objective.strip(),
        control_description=control_description.strip(),
        control_owner_division_id=control_owner_division_id,
        frequency=frequency.strip(),
        evidence_reference=evidence_reference.strip() or None,
        status="ACTIVE",
    )
    session.add(ctrl)
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="CONTROL_CREATED",
        entity_type="Control",
        entity_id=str(ctrl.id),
        new_value=f"{ctrl.control_code} -> risk={related_risk_id}",
    )
    return ctrl
