"""RACI Validation Engine."""
from typing import Any

ALLOWED_RACI_TYPES = {"R", "A", "C", "I"}


def validate_raci_set(assignments: list[Any], process_status: str = "OPERATIONAL") -> dict:
    """
    Validate RACI assignments for a process:
    - All responsibility types must be in {R, A, C, I}.
    - Exactly one 'A' (Accountable) per process assignment set.
    - At least one 'R' (Responsible) for operational/approved processes.
    """
    errors: list[str] = []
    warnings: list[str] = []

    counts = {"R": 0, "A": 0, "C": 0, "I": 0}
    seen_divisions: set[int] = set()

    for a in assignments:
        rtype = getattr(a, "responsibility_type", None) if not isinstance(a, dict) else a.get("responsibility_type")
        div_id = getattr(a, "division_id", None) if not isinstance(a, dict) else a.get("division_id")
        if rtype not in ALLOWED_RACI_TYPES:
            errors.append(f"Invalid RACI responsibility type: '{rtype}'. Allowed: R, A, C, I.")
        else:
            counts[rtype] += 1
        if div_id in seen_divisions:
            errors.append(f"Duplicate RACI assignment for division_id={div_id} in the same process.")
        if div_id is not None:
            seen_divisions.add(div_id)

    if counts["A"] == 0:
        errors.append("Missing Accountable (A) role: exactly one A is required.")
    elif counts["A"] > 1:
        errors.append(f"Multiple Accountable (A) roles ({counts['A']}): exactly one A is required.")

    if counts["R"] == 0:
        if process_status in {"APPROVED", "OPERATIONAL", "ACTIVE"}:
            errors.append("Missing Responsible (R) role: at least one R is required for operational processes.")
        else:
            warnings.append("No Responsible (R) role assigned yet.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "counts": counts,
    }
