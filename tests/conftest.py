"""Pytest fixtures using an isolated temporary SQLite database per test session."""
from datetime import date, timedelta
import json
import pytest

from database.connection import get_db, init_engine
from database.migrations.schema_manager import ensure_schema
from database.models import (
    AuthorityRecord,
    Division,
    Process,
    Programme,
    Role,
    User,
)
from security.authentication import hash_password
from security.permissions import ROLE_PERMISSIONS


@pytest.fixture()
def test_db(tmp_path):
    db_file = tmp_path / "test_jpais.db"
    init_engine(db_file)
    ensure_schema(db_file)

    with get_db() as session:
        roles = {}
        for code, perms in ROLE_PERMISSIONS.items():
            r = Role(
                role_code=code,
                role_name=code,
                permissions=json.dumps(perms),
                status="ACTIVE",
            )
            session.add(r)
            session.flush()
            roles[code] = r

        div = Division(
            division_code="D01",
            division_name="Test Division",
            mandate="Testing",
            responsibilities="Testing",
            status="PROPOSED",
        )
        session.add(div)
        session.flush()

        pw = hash_password("TestPass123!")
        users = {}
        for uname, rcode in [
            ("exec_user", "EXECUTIVE_LEADERSHIP"),
            ("admin_user", "SYSTEM_ADMIN"),
            ("div_user", "DIVISION_USER"),
            ("ro_user", "READ_ONLY"),
            ("fin_user", "FINANCE_REVIEWER"),
        ]:
            u = User(
                username=uname,
                password_hash=pw,
                full_name=uname,
                role_id=roles[rcode].id,
                division_id=div.id,
                active=True,
            )
            session.add(u)
            session.flush()
            users[uname] = u

        prog = Programme(
            programme_code="TEST-PROG-01",
            programme_name="Test Programme",
            owner_division_id=div.id,
            status="ACTIVE",
        )
        session.add(prog)
        session.flush()

        proc = Process(
            process_code="TEST-PROC-01",
            process_name="Test Process",
            process_domain="Governance",
            process_owner_id=div.id,
            status="OPERATIONAL",
        )
        session.add(proc)
        session.flush()

        today = date.today()
        auth_valid = AuthorityRecord(
            authority_code="TEST-AUTH-VALID",
            authority_category="EXECUTIVE_BUDGET_APPROVAL",
            decision_description="Valid executive authority",
            approving_role_id=roles["EXECUTIVE_LEADERSHIP"].id,
            authority_level="TIER_1",
            financial_threshold=None,
            status="APPROVED",
            effective_date=today - timedelta(days=5),
            expiry_date=today + timedelta(days=30),
        )
        auth_proposed = AuthorityRecord(
            authority_code="TEST-AUTH-PROPOSED",
            authority_category="EXECUTIVE_BUDGET_APPROVAL",
            decision_description="Unverified proposed authority",
            approving_role_id=roles["EXECUTIVE_LEADERSHIP"].id,
            authority_level="TIER_1",
            status="PROPOSED",
        )
        session.add_all([auth_valid, auth_proposed])
        session.flush()

        ctx = {
            "db_path": db_file,
            "roles": {k: v.id for k, v in roles.items()},
            "users": {k: v.id for k, v in users.items()},
            "div_id": div.id,
            "prog_id": prog.id,
            "proc_id": proc.id,
            "auth_valid_id": auth_valid.id,
            "auth_proposed_id": auth_proposed.id,
        }

    yield ctx
