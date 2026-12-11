"""Executive Approval & Expenditure Clearance Service (Human-in-Command)."""
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session, joinedload

from database.models import ApprovalRecord, AuthorityRecord, BudgetRequest, User
from security.audit import record_audit
from security.permissions import require_permission
from validation.authority_validation import is_authority_record_valid
from validation.financial_controls import (
    APPROVED_DECISIONS,
    check_expenditure_clearance,
    check_separation_of_duties,
)

ALLOWED_DECISIONS = {
    "APPROVED",
    "APPROVED WITH CONDITIONS",
    "APPROVED REDUCED SCOPE",
    "DEFERRED",
    "RETURNED FOR REVISION",
    "NOT APPROVED",
}


def record_executive_decision(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    budget_request_id: int,
    decision: str,
    approved_amount: float,
    decision_rationale: str,
    authority_record_id: int,
    decision_date: Optional[date] = None,
    conditions: str = "",
    conditions_met: bool = True,
    compensating_control_note: str = "",
) -> ApprovalRecord:
    """
    Record a human executive decision.
    Enforces:
    1. RBAC permission 'approve_budget' (SYSTEM_ADMIN and READ_ONLY are blocked).
    2. Verified, active, non-expired AuthorityRecord matching the user's role.
    3. Separation of duties (requester != approver unless documented compensating control).
    4. Audit trail on both success and denial.
    """
    try:
        require_permission(actor_role_code, "approve_budget")
    except PermissionError as exc:
        record_audit(
            session,
            user_id=actor_user_id,
            action="APPROVAL_DENIED_RBAC",
            entity_type="BudgetRequest",
            entity_id=str(budget_request_id),
            new_value=str(exc),
            result="DENIED",
        )
        raise

    if decision not in ALLOWED_DECISIONS:
        raise ValueError(f"Invalid decision '{decision}'.")
    if not decision_rationale or len(decision_rationale.strip()) < 10:
        raise ValueError("Decision rationale must be at least 10 characters.")

    req = (
        session.query(BudgetRequest)
        .options(joinedload(BudgetRequest.reviews))
        .filter(BudgetRequest.id == budget_request_id)
        .first()
    )
    if not req:
        raise ValueError("Budget request not found.")

    user = session.query(User).filter(User.id == actor_user_id).first()
    if not user or not user.active:
        raise PermissionError("Decision-maker user account is not active.")

    auth_rec = session.query(AuthorityRecord).filter(AuthorityRecord.id == authority_record_id).first()
    eff_date = decision_date or date.today()
    auth_ok, auth_msg = is_authority_record_valid(
        auth_rec,
        role_id=user.role_id,
        as_of_date=eff_date,
        requested_amount=approved_amount,
    )
    if not auth_ok:
        record_audit(
            session,
            user_id=actor_user_id,
            action="APPROVAL_BLOCKED_AUTHORITY",
            entity_type="BudgetRequest",
            entity_id=str(budget_request_id),
            new_value=auth_msg,
            result="DENIED",
        )
        raise PermissionError(f"Authority verification failed: {auth_msg}")

    reviewer_ids = [r.reviewer_user_id for r in req.reviews]
    sod_ok, sod_msgs = check_separation_of_duties(
        requester_user_id=req.created_by,
        decision_maker_user_id=actor_user_id,
        reviewer_user_ids=reviewer_ids,
        compensating_control_note=compensating_control_note,
    )
    if not sod_ok:
        record_audit(
            session,
            user_id=actor_user_id,
            action="APPROVAL_BLOCKED_SOD",
            entity_type="BudgetRequest",
            entity_id=str(budget_request_id),
            new_value="; ".join(sod_msgs),
            result="DENIED",
        )
        raise PermissionError("Separation of duties violation: " + "; ".join(sod_msgs))

    # Supersede any prior active approval record for this request
    for prev in session.query(ApprovalRecord).filter_by(budget_request_id=budget_request_id, record_status="ACTIVE"):
        prev.record_status = "SUPERSEDED"

    final_amount = float(approved_amount) if decision in APPROVED_DECISIONS else 0.0
    if decision == "APPROVED WITH CONDITIONS" and conditions.strip() and conditions_met:
        # Conditions exist; caller must explicitly verify if conditions are met
        pass

    record = ApprovalRecord(
        budget_request_id=budget_request_id,
        decision=decision,
        approved_amount=final_amount,
        decision_rationale=decision_rationale.strip(),
        decision_maker_user_id=actor_user_id,
        authority_reference=auth_rec.authority_code,
        decision_date=eff_date,
        conditions=conditions.strip() or None,
        conditions_met=bool(conditions_met),
        record_status="ACTIVE",
        compensating_control_note=compensating_control_note.strip() or None,
    )
    session.add(record)

    req.approval_status = decision
    req.financial_status = "APPROVED" if decision in APPROVED_DECISIONS else decision
    req.clearance_status = "NOT_CLEARED"
    session.flush()

    record_audit(
        session,
        user_id=actor_user_id,
        action="EXECUTIVE_DECISION_RECORDED",
        entity_type="ApprovalRecord",
        entity_id=str(record.id),
        new_value=f"req={req.request_code}, decision={decision}, amount={final_amount}, auth={auth_rec.authority_code}",
    )
    return record


def clear_for_expenditure(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    budget_request_id: int,
) -> BudgetRequest:
    require_permission(actor_role_code, "clear_expenditure")
    req = (
        session.query(BudgetRequest)
        .options(joinedload(BudgetRequest.approvals))
        .filter(BudgetRequest.id == budget_request_id)
        .first()
    )
    if not req:
        raise ValueError("Budget request not found.")

    active_approval = next((a for a in req.approvals if a.record_status == "ACTIVE"), None)
    auth_verified = False
    if active_approval:
        auth_rec = session.query(AuthorityRecord).filter_by(authority_code=active_approval.authority_reference).first()
        dm = session.query(User).filter_by(id=active_approval.decision_maker_user_id).first()
        if auth_rec and dm:
            auth_verified, _ = is_authority_record_valid(
                auth_rec,
                role_id=dm.role_id,
                as_of_date=active_approval.decision_date,
                requested_amount=active_approval.approved_amount,
            )

    ok, reasons = check_expenditure_clearance(req, active_approval, auth_verified)
    if not ok:
        record_audit(
            session,
            user_id=actor_user_id,
            action="EXPENDITURE_CLEARANCE_BLOCKED",
            entity_type="BudgetRequest",
            entity_id=str(req.id),
            new_value="; ".join(reasons),
            result="DENIED",
        )
        raise ValueError("Cannot clear for expenditure: " + "; ".join(reasons))

    req.clearance_status = "CLEARED_FOR_EXPENDITURE"
    session.flush()
    record_audit(
        session,
        user_id=actor_user_id,
        action="EXPENDITURE_CLEARED",
        entity_type="BudgetRequest",
        entity_id=str(req.id),
        new_value=f"{req.request_code} cleared for expenditure",
    )
    return req
