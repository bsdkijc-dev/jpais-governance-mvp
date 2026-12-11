"""Delegation of Authority Validation Engine (Rule 5)."""
from datetime import date
from typing import Any, Optional


def is_authority_record_valid(
    record: Any,
    *,
    role_id: int,
    as_of_date: Optional[date] = None,
    requested_amount: Optional[float] = None,
) -> tuple[bool, str]:
    """Verify an AuthorityRecord is approved/active, matches role, is within effective dates, and covers threshold."""
    if record is None:
        return False, "No authority record provided."

    check_date = as_of_date or date.today()
    status = getattr(record, "status", "PROPOSED")
    if status not in {"APPROVED", "ACTIVE"}:
        return False, f"Authority record '{getattr(record, 'authority_code', '')}' status is '{status}' (must be APPROVED or ACTIVE)."

    if getattr(record, "approving_role_id", None) != role_id:
        return False, f"Authority record '{getattr(record, 'authority_code', '')}' does not match user's role."

    eff = getattr(record, "effective_date", None)
    exp = getattr(record, "expiry_date", None)
    if eff and check_date < eff:
        return False, f"Authority record '{getattr(record, 'authority_code', '')}' is not yet effective (starts {eff})."
    if exp and check_date > exp:
        return False, f"Authority record '{getattr(record, 'authority_code', '')}' expired on {exp}."

    threshold = getattr(record, "financial_threshold", None)
    if threshold is not None and requested_amount is not None:
        if float(requested_amount) > float(threshold):
            return False, (
                f"Amount {requested_amount:,.2f} exceeds authority threshold {threshold:,.2f}."
            )

    return True, "Authority verified."


def find_authority_issues(records: list[Any], as_of_date: Optional[date] = None) -> list[dict]:
    check_date = as_of_date or date.today()
    issues: list[dict] = []
    for rec in records:
        code = getattr(rec, "authority_code", "UNKNOWN")
        status = getattr(rec, "status", "PROPOSED")
        exp = getattr(rec, "expiry_date", None)
        eff = getattr(rec, "effective_date", None)
        threshold = getattr(rec, "financial_threshold", None)

        if exp and check_date > exp:
            issues.append({"authority_code": code, "issue": f"EXPIRED on {exp}"})
        if status == "PROPOSED":
            issues.append({"authority_code": code, "issue": "PROPOSED (not yet formally approved)"})
        if eff is None:
            issues.append({"authority_code": code, "issue": "INCOMPLETE (missing effective_date)"})
        if threshold is None:
            issues.append({"authority_code": code, "issue": "THRESHOLD_UNSET (placeholder — requires approved policy)"})
    return issues
