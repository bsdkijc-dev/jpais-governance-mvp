"""Tests 06, 07, 09, 10: Approval RBAC, SoD, and expenditure clearance rules."""
from datetime import date
import pytest

from database.connection import get_db
from services.approval_service import clear_for_expenditure, record_executive_decision
from services.budget_service import add_budget_item, create_budget_request


def _make_request(session, test_db, code: str, creator_key: str = "div_user") -> int:
    br = create_budget_request(
        session,
        actor_user_id=test_db["users"][creator_key],
        actor_role_code="DIVISION_USER" if creator_key == "div_user" else "EXECUTIVE_LEADERSHIP",
        request_code=code,
        programme_id=test_db["prog_id"],
        activity_id=None,
        requesting_division_id=test_db["div_id"],
        request_title=f"Request {code}",
        strategic_justification="Strategic justification text.",
        necessity_justification="Necessity justification text.",
        funding_source="INTERNAL",
        funding_verification_status="VERIFIED",
    )
    add_budget_item(
        session,
        actor_user_id=test_db["users"][creator_key],
        actor_role_code="DIVISION_USER" if creator_key == "div_user" else "EXECUTIVE_LEADERSHIP",
        budget_request_id=br.id,
        item_description="Equipment",
        specification="Standard",
        quantity=1,
        unit="unit",
        unit_cost=1_000_000,
        justification="Operational necessity.",
    )
    return br.id


def test_06_unauthorised_user_cannot_approve_budget(test_db):
    with get_db() as session:
        br_id = _make_request(session, test_db, "BR-T06")
        with pytest.raises(PermissionError):
            record_executive_decision(
                session,
                actor_user_id=test_db["users"]["fin_user"],
                actor_role_code="FINANCE_REVIEWER",
                budget_request_id=br_id,
                decision="APPROVED",
                approved_amount=1_000_000,
                decision_rationale="Finance reviewer attempting executive approval.",
                authority_record_id=test_db["auth_valid_id"],
                decision_date=date.today(),
            )


def test_07_user_cannot_approve_own_request_without_compensating_control(test_db):
    with get_db() as session:
        # Executive user creates request via submit_budget? EXECUTIVE_LEADERSHIP doesn't have submit_budget;
        # simulate same user_id as creator directly on BudgetRequest or via admin test:
        br_id = _make_request(session, test_db, "BR-T07")
        from database.models import BudgetRequest
        br = session.query(BudgetRequest).filter_by(id=br_id).first()
        br.created_by = test_db["users"]["exec_user"]
        session.flush()

        with pytest.raises(PermissionError, match="Separation of duties"):
            record_executive_decision(
                session,
                actor_user_id=test_db["users"]["exec_user"],
                actor_role_code="EXECUTIVE_LEADERSHIP",
                budget_request_id=br_id,
                decision="APPROVED",
                approved_amount=1_000_000,
                decision_rationale="Self-approval without compensating control.",
                authority_record_id=test_db["auth_valid_id"],
                decision_date=date.today(),
            )

        # With documented compensating control note, it succeeds
        rec = record_executive_decision(
            session,
            actor_user_id=test_db["users"]["exec_user"],
            actor_role_code="EXECUTIVE_LEADERSHIP",
            budget_request_id=br_id,
            decision="APPROVED",
            approved_amount=1_000_000,
            decision_rationale="Self-approval with documented compensating control.",
            authority_record_id=test_db["auth_valid_id"],
            decision_date=date.today(),
            compensating_control_note="Small-team exception countersigned by D10 oversight.",
        )
        assert rec.decision == "APPROVED"


def test_09_pending_request_cannot_be_cleared_for_expenditure(test_db):
    with get_db() as session:
        br_id = _make_request(session, test_db, "BR-T09")
        with pytest.raises(ValueError, match="Cannot clear for expenditure"):
            clear_for_expenditure(
                session,
                actor_user_id=test_db["users"]["exec_user"],
                actor_role_code="EXECUTIVE_LEADERSHIP",
                budget_request_id=br_id,
            )


def test_10_approved_request_with_unmet_conditions_cannot_be_cleared(test_db):
    with get_db() as session:
        br_id = _make_request(session, test_db, "BR-T10")
        record_executive_decision(
            session,
            actor_user_id=test_db["users"]["exec_user"],
            actor_role_code="EXECUTIVE_LEADERSHIP",
            budget_request_id=br_id,
            decision="APPROVED WITH CONDITIONS",
            approved_amount=1_000_000,
            decision_rationale="Approved subject to vendor quote verification.",
            authority_record_id=test_db["auth_valid_id"],
            decision_date=date.today(),
            conditions="Submit signed vendor quote.",
            conditions_met=False,
        )
        with pytest.raises(ValueError, match="Conditions precedent"):
            clear_for_expenditure(
                session,
                actor_user_id=test_db["users"]["exec_user"],
                actor_role_code="EXECUTIVE_LEADERSHIP",
                budget_request_id=br_id,
            )
