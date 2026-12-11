"""Tests 14 & 15: Read-only restriction and SYSTEM_ADMIN approval restriction."""
from datetime import date
import pytest

from database.connection import get_db
from services.approval_service import record_executive_decision
from services.budget_service import add_budget_item, create_budget_request
from services.organisation_service import create_division


def test_14_read_only_user_cannot_modify_records(test_db):
    with get_db() as session:
        with pytest.raises(PermissionError):
            create_division(
                session,
                actor_user_id=test_db["users"]["ro_user"],
                actor_role_code="READ_ONLY",
                division_code="D99",
                division_name="Unauthorised Division",
                mandate="None",
                responsibilities="None",
            )


def test_15_system_admin_cannot_approve_budget(test_db):
    with get_db() as session:
        br = create_budget_request(
            session,
            actor_user_id=test_db["users"]["div_user"],
            actor_role_code="DIVISION_USER",
            request_code="BR-T15",
            programme_id=test_db["prog_id"],
            activity_id=None,
            requesting_division_id=test_db["div_id"],
            request_title="Admin Approval Block Test",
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
            item_description="License",
            specification="OSS",
            quantity=1,
            unit="unit",
            unit_cost=100_000,
            justification="Test item.",
        )

        with pytest.raises(PermissionError):
            record_executive_decision(
                session,
                actor_user_id=test_db["users"]["admin_user"],
                actor_role_code="SYSTEM_ADMIN",
                budget_request_id=br.id,
                decision="APPROVED",
                approved_amount=100_000,
                decision_rationale="System admin attempting financial approval.",
                authority_record_id=test_db["auth_valid_id"],
                decision_date=date.today(),
            )
