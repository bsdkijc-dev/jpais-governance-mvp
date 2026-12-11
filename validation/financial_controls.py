"""Financial Controls Engine: Rules 6-9 (clearance, variance, evidence, separation of duties)."""
from typing import Any, Optional

APPROVED_DECISIONS = {"APPROVED", "APPROVED WITH CONDITIONS", "APPROVED REDUCED SCOPE"}


def check_expenditure_clearance(
    budget_request: Any,
    approval_record: Any | None,
    authority_verified: bool,
) -> tuple[bool, list[str]]:
    """Rule 6: Do not mark CLEARED FOR EXPENDITURE unless human approval is recorded, valid, conditions met, and authority verified."""
    reasons: list[str] = []

    if approval_record is None:
        reasons.append("No human approval record exists.")
        return False, reasons

    if getattr(approval_record, "record_status", "INACTIVE") != "ACTIVE":
        reasons.append("Approval record is not ACTIVE.")

    decision = getattr(approval_record, "decision", "")
    if decision not in APPROVED_DECISIONS:
        reasons.append(f"Approval decision '{decision}' does not authorise expenditure.")

    if not getattr(approval_record, "conditions_met", False):
        reasons.append("Conditions precedent on the approval have not been marked satisfied.")

    if not authority_verified:
        reasons.append("Decision-maker authority could not be verified.")

    if getattr(budget_request, "approval_status", "PENDING") not in APPROVED_DECISIONS:
        reasons.append(f"Budget request approval_status is '{getattr(budget_request, 'approval_status', '')}'.")

    return len(reasons) == 0, reasons


def calculate_budget_variance(approved_budget: float, actual_expenditure: float) -> dict:
    """Rule 7: variance = actual_expenditure - approved_budget; % only when approved_budget > 0."""
    approved = float(approved_budget or 0.0)
    actual = float(actual_expenditure or 0.0)
    variance = round(actual - approved, 2)
    variance_pct: Optional[float] = None
    if approved > 0:
        variance_pct = round((variance / approved) * 100.0, 2)
    over_budget = actual > approved
    return {
        "approved_budget": approved,
        "actual_expenditure": actual,
        "remaining_allocation": round(approved - actual, 2),
        "variance": variance,
        "variance_pct": variance_pct,
        "over_budget": over_budget,
        "warning": "Actual expenditure exceeds approved allocation." if over_budget else None,
    }


def check_expenditure_evidence(expenditures: list[Any]) -> list[dict]:
    """Rule 8: Flag expenditures without supporting evidence."""
    flags: list[dict] = []
    for exp in expenditures:
        ref = (getattr(exp, "supporting_evidence_reference", "") or "").strip()
        if not ref:
            flags.append(
                {
                    "expenditure_reference": getattr(exp, "expenditure_reference", ""),
                    "issue": "Missing supporting evidence reference.",
                }
            )
    return flags


def check_separation_of_duties(
    *,
    requester_user_id: int,
    decision_maker_user_id: int,
    reviewer_user_ids: list[int] | None = None,
    compensating_control_note: str | None = None,
) -> tuple[bool, list[str]]:
    """Rule 9: Detect separation-of-duties conflicts; allow only with documented compensating control."""
    conflicts: list[str] = []
    if requester_user_id == decision_maker_user_id:
        conflicts.append("Requester cannot approve their own budget request without an approved compensating control.")
    if reviewer_user_ids and decision_maker_user_id in reviewer_user_ids and len(set(reviewer_user_ids)) == 1:
        conflicts.append("Sole financial verifier cannot act as sole approver of their own verification without a compensating control.")

    if conflicts:
        if compensating_control_note and len(compensating_control_note.strip()) >= 15:
            return True, [f"COMPENSATING_CONTROL_APPLIED: {c}" for c in conflicts]
        return False, conflicts
    return True, []
