"""Tests 01, 02, 03, 11: Budget arithmetic, duplicate detection, and expenditure variance."""
from datetime import date
from database.connection import get_db
from services.approval_service import record_executive_decision
from services.budget_service import add_budget_item, create_budget_request, get_budget_request
from services.monitoring_service import record_expenditure
from validation.budget_validation import calculate_item_total, detect_duplicate_items


def test_01_budget_item_multiplication():
    assert calculate_item_total(4, 250_000) == 1_000_000.0
    assert calculate_item_total(2.5, 100_000) == 250_000.0


def test_02_request_total_equals_sum_of_items(test_db):
    with get_db() as session:
        br = create_budget_request(
            session,
            actor_user_id=test_db["users"]["div_user"],
            actor_role_code="DIVISION_USER",
            request_code="BR-T02",
            programme_id=test_db["prog_id"],
            activity_id=None,
            requesting_division_id=test_db["div_id"],
            request_title="Test Request",
            strategic_justification="Strategic test justification long enough.",
            necessity_justification="Necessity test justification long enough.",
            funding_source="INTERNAL",
            funding_verification_status="VERIFIED",
        )
        add_budget_item(
            session,
            actor_user_id=test_db["users"]["div_user"],
            actor_role_code="DIVISION_USER",
            budget_request_id=br.id,
            item_description="Workstation SSD",
            specification="NVMe 1TB",
            quantity=2,
            unit="unit",
            unit_cost=1_500_000,
            justification="Required for local database storage.",
        )
        add_budget_item(
            session,
            actor_user_id=test_db["users"]["div_user"],
            actor_role_code="DIVISION_USER",
            budget_request_id=br.id,
            item_description="UPS Backup Unit",
            specification="1500VA",
            quantity=1,
            unit="unit",
            unit_cost=2_000_000,
            justification="Power protection for workstation.",
        )
        loaded = get_budget_request(session, br.id)
        assert loaded.requested_amount == 5_000_000.0


def test_03_duplicate_budget_items_generate_warning():
    items = [
        {"item_description": "Dell Monitor 27 inch", "quantity": 2, "unit_cost": 3_000_000},
        {"item_description": "Dell Monitor 27 inch", "quantity": 2, "unit_cost": 3_000_000},
    ]
    # Use simple objects with attributes
    class Obj:
        def __init__(self, d):
            self.__dict__.update(d)

    warnings = detect_duplicate_items([Obj(x) for x in items])
    assert len(warnings) == 1
    assert warnings[0]["scope"] == "INTRA_REQUEST"


def test_11_expenditure_above_approved_generates_warning(test_db):
    with get_db() as session:
        br = create_budget_request(
            session,
            actor_user_id=test_db["users"]["div_user"],
            actor_role_code="DIVISION_USER",
            request_code="BR-T11",
            programme_id=test_db["prog_id"],
            activity_id=None,
            requesting_division_id=test_db["div_id"],
            request_title="Overrun Test",
            strategic_justification="Strategic justification text.",
            necessity_justification="Necessity justification text.",
            funding_source="INTERNAL",
            funding_verification_status="VERIFIED",
        )
        add_budget_item(
            session,
            actor_user_id=test_db["users"]["div_user"],
            actor_role_code="DIVISION_USER",
            budget_request_id=br.id,
            item_description="Server Rack",
            specification="42U",
            quantity=1,
            unit="unit",
            unit_cost=1_000_000,
            justification="Local hardware housing.",
        )
        record_executive_decision(
            session,
            actor_user_id=test_db["users"]["exec_user"],
            actor_role_code="EXECUTIVE_LEADERSHIP",
            budget_request_id=br.id,
            decision="APPROVED",
            approved_amount=1_000_000,
            decision_rationale="Approved for local testing.",
            authority_record_id=test_db["auth_valid_id"],
            decision_date=date.today(),
        )
        _, variance_info = record_expenditure(
            session,
            actor_user_id=test_db["users"]["div_user"],
            actor_role_code="DIVISION_USER",
            budget_request_id=br.id,
            expenditure_reference="EXP-OVR-1",
            expenditure_description="Actual invoice exceeded quote",
            expenditure_date=date.today(),
            amount=1_250_000,
            supporting_evidence_reference="INV-001.pdf",
        )
        assert variance_info["over_budget"] is True
        assert variance_info["variance"] == 250_000.0
        assert variance_info["warning"] is not None
