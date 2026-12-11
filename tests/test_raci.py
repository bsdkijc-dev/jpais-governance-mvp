"""Tests 04 & 05: RACI validation rules."""
from validation.raci_validation import validate_raci_set


def test_04_zero_accountable_fails_raci():
    assignments = [
        {"division_id": 1, "responsibility_type": "R"},
        {"division_id": 2, "responsibility_type": "C"},
    ]
    res = validate_raci_set(assignments, process_status="OPERATIONAL")
    assert res["valid"] is False
    assert any("Missing Accountable (A)" in e for e in res["errors"])


def test_05_two_accountable_fails_raci():
    assignments = [
        {"division_id": 1, "responsibility_type": "A"},
        {"division_id": 2, "responsibility_type": "A"},
        {"division_id": 3, "responsibility_type": "R"},
    ]
    res = validate_raci_set(assignments, process_status="OPERATIONAL")
    assert res["valid"] is False
    assert any("Multiple Accountable (A)" in e for e in res["errors"])
