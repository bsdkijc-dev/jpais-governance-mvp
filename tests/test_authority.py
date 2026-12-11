"""Test 08: Unverified authority record cannot authorise a decision."""
from datetime import date
import pytest

from database.connection import get_db
from services.approval_service import record_executive_decision
from services.budget_service import add_budget_item, create_budget_request


def test_08_unverified_authority_cannot_authorise_decision(test_db):
    with get_db() as session:
        br = create_budget_request(
            session,
            actor_user_id=test_db["users"]["div_user"],
            actor_role_code="DIVISION_USER",
            request_code="BR-T08",
            programme_id=test_db["prog_id"],
            activity_id=None,
            requesting_division_id=test_db["div_id"],
            request_title="Authority Test",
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
            item_description="Test Item",
            specification="Spec",
            quantity=1,
            unit="unit",
            unit_cost=500_000,
            justification="Justification for item.",
        )

        with pytest.raises(PermissionError, match="Authority verification failed"):
            record_executive_decision(
                session,
                actor_user_id=test_db["users"]["exec_user"],
                actor_role_code="EXECUTIVE_LEADERSHIP",
                budget_request_id=br.id,
                decision="APPROVED",
                approved_amount=500_000,
                decision_rationale="Attempting approval with proposed authority.",
                authority_record_id=test_db["auth_proposed_id"],
                decision_date=date.today(),
            )
