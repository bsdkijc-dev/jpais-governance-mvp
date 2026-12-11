"""Financial Validation Engine: Rules 1-4 (arithmetic, completeness, duplicates, funding)."""
from difflib import SequenceMatcher
from typing import Any

ALLOWED_FUNDING_STATUSES = {"VERIFIED", "UNCONFIRMED", "RESTRICTED", "NOT AVAILABLE"}


def calculate_item_total(quantity: float, unit_cost: float) -> float:
    if quantity is None or unit_cost is None:
        return 0.0
    if quantity < 0 or unit_cost < 0:
        raise ValueError("Quantity and unit_cost must be non-negative.")
    return round(float(quantity) * float(unit_cost), 2)


def calculate_request_total(items: list[Any]) -> float:
    total = 0.0
    for item in items:
        qty = getattr(item, "quantity", None) if not isinstance(item, dict) else item.get("quantity", 0.0)
        cost = getattr(item, "unit_cost", None) if not isinstance(item, dict) else item.get("unit_cost", 0.0)
        total += calculate_item_total(qty or 0.0, cost or 0.0)
    return round(total, 2)


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def detect_duplicate_items(items: list[Any], other_items: list[Any] | None = None) -> list[dict]:
    """Rule 3: Identify similar descriptions, specs, quantities, and costs as review warnings."""
    warnings: list[dict] = []
    n = len(items)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = items[i], items[j]
            desc_a = getattr(a, "item_description", "")
            desc_b = getattr(b, "item_description", "")
            sim = _similarity(desc_a, desc_b)
            same_cost = abs((getattr(a, "unit_cost", 0.0) or 0.0) - (getattr(b, "unit_cost", 0.0) or 0.0)) < 1e-2
            same_qty = abs((getattr(a, "quantity", 0.0) or 0.0) - (getattr(b, "quantity", 0.0) or 0.0)) < 1e-2
            if sim >= 0.80 or (sim >= 0.60 and same_cost and same_qty):
                warnings.append(
                    {
                        "scope": "INTRA_REQUEST",
                        "item_a": desc_a,
                        "item_b": desc_b,
                        "similarity": round(sim, 2),
                        "message": f"Potential duplicate item within request: '{desc_a}' vs '{desc_b}' (review warning).",
                    }
                )

    if other_items:
        for a in items:
            desc_a = getattr(a, "item_description", "")
            cost_a = getattr(a, "unit_cost", 0.0) or 0.0
            for b in other_items:
                desc_b = getattr(b, "item_description", "")
                cost_b = getattr(b, "unit_cost", 0.0) or 0.0
                sim = _similarity(desc_a, desc_b)
                if sim >= 0.85 and abs(cost_a - cost_b) < 1e-2:
                    warnings.append(
                        {
                            "scope": "CROSS_REQUEST",
                            "item_a": desc_a,
                            "item_b": desc_b,
                            "similarity": round(sim, 2),
                            "message": f"Similar item found in another request: '{desc_a}' (review warning).",
                        }
                    )
    return warnings


def validate_budget_request(budget_request: Any, other_items: list[Any] | None = None) -> dict:
    """Run full verification checks on a BudgetRequest and its BudgetItems."""
    findings: list[dict] = []
    items = list(getattr(budget_request, "items", []) or [])

    if not items:
        findings.append({"severity": "HIGH", "code": "NO_ITEMS", "message": "Budget request has no itemised budget items."})

    recomputed_total = 0.0
    for idx, item in enumerate(items, start=1):
        desc = (getattr(item, "item_description", "") or "").strip()
        just = (getattr(item, "justification", "") or "").strip()
        qty = getattr(item, "quantity", 0.0) or 0.0
        unit_cost = getattr(item, "unit_cost", 0.0) or 0.0
        stored_total = getattr(item, "total_cost", 0.0) or 0.0
        evidence = (getattr(item, "price_evidence_reference", "") or "").strip()

        expected_total = calculate_item_total(qty, unit_cost)
        recomputed_total += expected_total

        if not desc:
            findings.append({"severity": "HIGH", "code": "MISSING_DESCRIPTION", "message": f"Item #{idx} is missing a description."})
        if len(just) < 10:
            findings.append({"severity": "MEDIUM", "code": "MISSING_JUSTIFICATION", "message": f"Item '{desc or idx}' lacks a meaningful justification."})
        if unit_cost <= 0 or qty <= 0:
            findings.append({"severity": "HIGH", "code": "INVALID_COST_OR_QTY", "message": f"Item '{desc or idx}' has zero or negative quantity/unit cost."})
        if abs(expected_total - stored_total) > 0.01:
            findings.append({"severity": "HIGH", "code": "ARITHMETIC_MISMATCH", "message": f"Item '{desc or idx}' stored total ({stored_total}) != quantity*unit_cost ({expected_total})."})
        if not evidence:
            findings.append({"severity": "LOW", "code": "MISSING_PRICE_EVIDENCE", "message": f"Item '{desc or idx}' has no price evidence reference."})

    recomputed_total = round(recomputed_total, 2)
    req_amount = round(float(getattr(budget_request, "requested_amount", 0.0) or 0.0), 2)
    if abs(recomputed_total - req_amount) > 0.01:
        findings.append({"severity": "HIGH", "code": "REQUEST_TOTAL_MISMATCH", "message": f"Request total ({req_amount}) != sum of items ({recomputed_total})."})

    # Funding verification (Rule 4)
    funding_source = (getattr(budget_request, "funding_source", "") or "").strip()
    funding_status = getattr(budget_request, "funding_verification_status", "UNCONFIRMED")
    if not funding_source or funding_status != "VERIFIED":
        findings.append(
            {
                "severity": "HIGH" if funding_status in {"NOT AVAILABLE", "UNCONFIRMED"} else "MEDIUM",
                "code": "UNVERIFIED_FUNDING",
                "message": f"Funding source '{funding_source or 'UNSPECIFIED'}' status is {funding_status}.",
            }
        )

    # Justifications on request
    if len((getattr(budget_request, "strategic_justification", "") or "").strip()) < 15:
        findings.append({"severity": "MEDIUM", "code": "WEAK_STRATEGIC_JUSTIFICATION", "message": "Strategic justification is missing or too brief."})
    if len((getattr(budget_request, "necessity_justification", "") or "").strip()) < 15:
        findings.append({"severity": "MEDIUM", "code": "WEAK_NECESSITY_JUSTIFICATION", "message": "Necessity justification is missing or too brief."})

    # Duplicate detection (Rule 3)
    dup_warnings = detect_duplicate_items(items, other_items=other_items)
    for w in dup_warnings:
        findings.append({"severity": "MEDIUM", "code": "POTENTIAL_DUPLICATE", "message": w["message"]})

    # Score (informational only; never triggers approval)
    high_cnt = sum(1 for f in findings if f["severity"] == "HIGH")
    med_cnt = sum(1 for f in findings if f["severity"] == "MEDIUM")
    low_cnt = sum(1 for f in findings if f["severity"] == "LOW")
    score = max(0, 100 - high_cnt * 25 - med_cnt * 10 - low_cnt * 3)

    return {
        "recomputed_total": recomputed_total,
        "findings": findings,
        "duplicate_warnings": dup_warnings,
        "high_count": high_cnt,
        "medium_count": med_cnt,
        "low_count": low_cnt,
        "completeness_ok": high_cnt == 0 and len(items) > 0,
        "evaluation_score": score,
    }
