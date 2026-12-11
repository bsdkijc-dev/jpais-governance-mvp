"""Tests 12 & 13: Audit logging on critical approvals and backup/restore to separate DB."""
from datetime import date

from database.connection import get_db
from database.models import AuditLog
from services.approval_service import record_executive_decision
from services.backup_service import create_backup, restore_backup_to_target
from services.budget_service import add_budget_item, create_budget_request


def test_12_critical_approval_generates_audit_record(test_db):
    with get_db() as session:
        br = create_budget_request(
            session,
            actor_user_id=test_db["users"]["div_user"],
            actor_role_code="DIVISION_USER",
            request_code="BR-T12",
            programme_id=test_db["prog_id"],
            activity_id=None,
            requesting_division_id=test_db["div_id"],
            request_title="Audit Trail Test",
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
            item_description="Audit Item",
            specification="Standard",
            quantity=1,
            unit="unit",
            unit_cost=250_000,
            justification="Audit verification test.",
        )
        rec = record_executive_decision(
            session,
            actor_user_id=test_db["users"]["exec_user"],
            actor_role_code="EXECUTIVE_LEADERSHIP",
            budget_request_id=br.id,
            decision="APPROVED",
            approved_amount=250_000,
            decision_rationale="Approved for audit verification.",
            authority_record_id=test_db["auth_valid_id"],
            decision_date=date.today(),
        )
        audit = (
            session.query(AuditLog)
            .filter_by(action="EXECUTIVE_DECISION_RECORDED", entity_type="ApprovalRecord", entity_id=str(rec.id))
            .first()
        )
        assert audit is not None
        assert audit.result == "SUCCESS"
        assert audit.user_id == test_db["users"]["exec_user"]


def test_13_backup_and_restore_to_separate_database(test_db, tmp_path):
    backup_dir = tmp_path / "backups"
    binfo = create_backup(source_db=test_db["db_path"], backup_dir=backup_dir, mode="manual")
    assert binfo["integrity_ok"] is True

    restored_db = tmp_path / "restored" / "test_restored.db"
    rinfo = restore_backup_to_target(backup_file=tmp_path / "backups" / binfo["backup_file"].split("/")[-1], target_db=restored_db)
    assert rinfo["integrity_ok"] is True
    assert restored_db.exists()
