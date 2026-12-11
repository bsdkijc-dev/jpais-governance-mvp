"""Financial Review & Verification Service."""
from sqlalchemy.orm import Session, joinedload

from database.models import BudgetItem, BudgetRequest, FinancialReview
from security.audit import record_audit
from security.permissions import require_permission
from validation.budget_validation import validate_budget_request

ALLOWED_REVIEW_TYPES = {
    "ADMINISTRATIVE",
    "STRATEGIC",
    "TECHNICAL",
    "FINANCIAL",
    "LEGAL",
    "RISK",
    "CONSOLIDATED",
}


def run_automated_verification(session: Session, budget_request_id: int) -> dict:
    req = (
        session.query(BudgetRequest)
        .options(joinedload(BudgetRequest.items))
        .filter(BudgetRequest.id == budget_request_id)
        .first()
    )
    if not req:
        raise ValueError("Budget request not found.")

    other_items = session.query(BudgetItem).filter(BudgetItem.budget_request_id != budget_request_id).all()
    result = validate_budget_request(req, other_items=other_items)
    return result


def record_financial_review(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    budget_request_id: int,
    review_type: str,
    assessment: str,
    findings: str,
    recommendation: str,
) -> FinancialReview:
    require_permission(actor_role_code, "review_budget")
    if review_type not in ALLOWED_REVIEW_TYPES:
        raise ValueError(f"Invalid review_type '{review_type}'.")

    req = session.query(BudgetRequest).filter(BudgetRequest.id == budget_request_id).first()
    if not req:
        raise ValueError("Budget request not found.")

    verification = run_automated_verification(session, budget_request_id)
    req.completeness_status = "COMPLETE" if verification["completeness_ok"] else "ISSUES_FOUND"
    req.financial_status = "REVIEWED"
    req.recommendation = recommendation
    if req.approval_status in {"PENDING", "PENDING_REVIEW", "RETURNED FOR REVISION"}:
        req.approval_status = "AWAITING_EXECUTIVE_DECISION"

    review = FinancialReview(
        budget_request_id=budget_request_id,
        reviewer_user_id=actor_user_id,
        review_type=review_type,
        assessment=assessment.strip(),
        findings=findings.strip(),
        recommendation=recommendation.strip(),
    )
    session.add(review)
    session.flush()

    record_audit(
        session,
        user_id=actor_user_id,
        action="FINANCIAL_REVIEW_RECORDED",
        entity_type="FinancialReview",
        entity_id=str(review.id),
        new_value=f"req={budget_request_id}, type={review_type}, rec={recommendation}",
    )
    return review
