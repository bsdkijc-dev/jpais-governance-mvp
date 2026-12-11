"""Risk classification and financial red-flag aggregation."""

LIKELIHOOD_SCORE = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}
IMPACT_SCORE = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def compute_risk_level(likelihood: str, impact: str) -> str:
    l_val = LIKELIHOOD_SCORE.get(likelihood.upper(), 1)
    i_val = IMPACT_SCORE.get(impact.upper(), 1)
    product = l_val * i_val
    if product >= 9:
        return "CRITICAL"
    if product >= 6:
        return "HIGH"
    if product >= 3:
        return "MEDIUM"
    return "LOW"
