"""Synthetic Pilot Dataset Seeder for JPAIS Governance MVP.

All seeded organisational, process, programme, budget, and risk records are
clearly labeled SYNTHETIC for pilot demonstration and testing only.
"""
import argparse
from datetime import date, timedelta
import json
import os
import secrets

from database.connection import get_db
from database.migrations.schema_manager import ensure_schema
from database.models import (
    Activity,
    ApprovalRecord,
    AuthorityRecord,
    BudgetItem,
    BudgetRequest,
    Control,
    Division,
    Expenditure,
    FinancialReview,
    Process,
    Programme,
    RaciAssignment,
    Risk,
    Role,
    SystemSetting,
    User,
)
from security.audit import record_audit
from security.authentication import hash_password
from security.permissions import ROLE_PERMISSIONS
from validation.budget_validation import calculate_item_total
from validation.risk_detection import compute_risk_level

PROPOSED_DIVISIONS = [
    ("D01", "Strategic Planning & Institutional Development", "Institutional strategy, roadmap, and governance architecture.", "Strategic planning, organisational design, institutional KPIs."),
    ("D02", "Programme & Project Management", "Portfolio delivery and activity coordination.", "Programme lifecycle, milestone tracking, cross-division delivery."),
    ("D03", "Finance, Budgeting & Resource Management", "Budget formulation, financial verification, and treasury control.", "Budget review, cost reasonableness, expenditure verification."),
    ("D04", "Legal, Ethics & Regulatory Compliance", "Legal advisory, regulatory alignment, and AI ethics.", "Statutory compliance, delegation legality, ethics review."),
    ("D05", "Technology, AI & Infrastructure Engineering", "Local-first systems, software engineering, and hardware.", "Application engineering, local infrastructure, cybersecurity."),
    ("D06", "Data Governance & Knowledge Management", "Data sovereignty, taxonomy, and institutional knowledge.", "Data quality, metadata standards, archival governance."),
    ("D07", "Research, Policy & Evaluation", "Judicial policy research and empirical impact analysis.", "Policy briefs, evaluation frameworks, empirical studies."),
    ("D08", "Operations, Procurement & Administration", "Daily operations, procurement compliance, and logistics.", "Procurement administration, vendor verification, facility ops."),
    ("D09", "Partnership, Funding & Business Development", "External partnerships and non-commercial grant alignment.", "Grant coordination, institutional MOUs, funding verification."),
    ("D10", "Monitoring, Evaluation, Risk & Internal Audit", "Independent oversight, risk register, and internal audit.", "Risk monitoring, internal controls, audit trail assurance."),
]


def seed_database(pilot_password: str | None = None) -> dict:
    """Populate schema with roles, proposed divisions, and synthetic pilot dataset."""
    ensure_schema()

    generated_pw = pilot_password or os.environ.get("JPAIS_PILOT_PASSWORD") or secrets.token_urlsafe(12)

    with get_db() as session:
        if session.query(Role).count() > 0 and session.query(Division).count() > 0:
            return {"status": "skipped", "message": "Database already contains roles and divisions."}

        # 1. Roles
        role_map: dict[str, Role] = {}
        for code, perms in ROLE_PERMISSIONS.items():
            role = Role(
                role_code=code,
                role_name=code.replace("_", " ").title(),
                description=f"JPAIS Governance RBAC Role: {code}",
                permissions=json.dumps(perms),
                status="ACTIVE",
            )
            session.add(role)
            session.flush()
            role_map[code] = role

        # 2. Divisions (D01-D10, all PROPOSED)
        div_map: dict[str, Division] = {}
        for dcode, dname, mandate, resp in PROPOSED_DIVISIONS:
            div = Division(
                division_code=dcode,
                division_name=dname,
                mandate=mandate,
                responsibilities=resp,
                status="PROPOSED",
            )
            session.add(div)
            session.flush()
            div_map[dcode] = div

        # 3. Synthetic Pilot Users
        pw_hash = hash_password(generated_pw)
        pilot_users_spec = [
            ("exec_lead", "Synthetic Executive Lead", "EXECUTIVE_LEADERSHIP", "D01"),
            ("finance_rev", "Synthetic Finance Reviewer", "FINANCE_REVIEWER", "D03"),
            ("prog_mgr", "Synthetic Programme Manager", "PROGRAMME_MANAGER", "D02"),
            ("div_user", "Synthetic Division Requester", "DIVISION_USER", "D05"),
            ("legal_rev", "Synthetic Legal Compliance Reviewer", "LEGAL_COMPLIANCE_REVIEWER", "D04"),
            ("audit_lead", "Synthetic Internal Oversight", "INTERNAL_OVERSIGHT", "D10"),
            ("sys_admin", "Synthetic System Administrator", "SYSTEM_ADMIN", "D05"),
            ("observer", "Synthetic Read-Only Observer", "READ_ONLY", "D07"),
        ]
        user_map: dict[str, User] = {}
        for uname, fname, rcode, dcode in pilot_users_spec:
            u = User(
                username=uname,
                password_hash=pw_hash,
                full_name=fname,
                role_id=role_map[rcode].id,
                division_id=div_map[dcode].id,
                active=True,
            )
            session.add(u)
            session.flush()
            user_map[uname] = u

        # 4. Authority Records (5 synthetic records; financial_threshold unset unless explicitly approved)
        today = date.today()
        auth_exec = AuthorityRecord(
            authority_code="SYN-AUTH-001",
            authority_category="EXECUTIVE_BUDGET_APPROVAL",
            decision_description="[SYNTHETIC] Executive leadership authority for pilot budget approvals.",
            initiating_division_id=div_map["D02"].id,
            reviewing_division_id=div_map["D03"].id,
            approving_role_id=role_map["EXECUTIVE_LEADERSHIP"].id,
            execution_division_id=div_map["D08"].id,
            oversight_division_id=div_map["D10"].id,
            authority_level="TIER_1_EXECUTIVE",
            financial_threshold=None,
            conditions="Requires completed financial verification and verified funding source.",
            status="APPROVED",
            effective_date=today - timedelta(days=30),
            expiry_date=today + timedelta(days=335),
        )
        session.add(auth_exec)
        for idx in range(2, 6):
            session.add(
                AuthorityRecord(
                    authority_code=f"SYN-AUTH-00{idx}",
                    authority_category="GOVERNANCE_POLICY_DECISION",
                    decision_description=f"[SYNTHETIC] Proposed delegation record #{idx} awaiting formal threshold approval.",
                    approving_role_id=role_map["EXECUTIVE_LEADERSHIP"].id,
                    authority_level="PROPOSED_TIER",
                    financial_threshold=None,
                    status="PROPOSED",
                    effective_date=None,
                    expiry_date=None,
                )
            )

        # 5. 20 Synthetic Business Processes + RACI
        domains = ["Governance", "Finance", "Technology", "Compliance", "Oversight"]
        div_codes = list(div_map.keys())
        processes: list[Process] = []
        for i in range(1, 21):
            owner_code = div_codes[(i - 1) % len(div_codes)]
            proc = Process(
                process_code=f"SYN-PROC-{i:03d}",
                process_name=f"[SYNTHETIC] Institutional Process {i:02d}",
                process_domain=domains[(i - 1) % len(domains)],
                description=f"Synthetic pilot governance workflow #{i} for testing process catalogue and RACI.",
                process_owner_id=div_map[owner_code].id,
                trigger="Scheduled governance cycle or formal request",
                inputs="Verified request dossier, division mandate",
                outputs="Approved governance record & audit entry",
                status="OPERATIONAL" if i <= 18 else "PROPOSED",
                version="1.0",
            )
            session.add(proc)
            session.flush()
            processes.append(proc)

            # RACI: 18 valid sets, 2 incomplete for validation demo
            if i <= 18:
                a_div = div_map[owner_code].id
                r_div = div_map[div_codes[i % len(div_codes)]].id
                c_div = div_map[div_codes[(i + 1) % len(div_codes)]].id
                session.add(RaciAssignment(process_id=proc.id, division_id=a_div, responsibility_type="A", justification="Primary owner", approval_status="PROPOSED"))
                if r_div != a_div:
                    session.add(RaciAssignment(process_id=proc.id, division_id=r_div, responsibility_type="R", justification="Execution lead", approval_status="PROPOSED"))
                if c_div not in {a_div, r_div}:
                    session.add(RaciAssignment(process_id=proc.id, division_id=c_div, responsibility_type="C", justification="Technical/legal review", approval_status="PROPOSED"))
            else:
                # Intentionally missing Accountable (A) for validation testing
                session.add(RaciAssignment(process_id=proc.id, division_id=div_map[owner_code].id, responsibility_type="R", justification="Pending A assignment", approval_status="PROPOSED"))

        # 6. 10 Synthetic Programmes & 20 Synthetic Activities
        programmes: list[Programme] = []
        for i in range(1, 11):
            dcode = div_codes[(i - 1) % len(div_codes)]
            prog = Programme(
                programme_code=f"SYN-PROG-{i:03d}",
                programme_name=f"[SYNTHETIC] Governance Pilot Programme {i:02d}",
                strategic_objective=f"Demonstrate local-first governance capability area {i}.",
                programme_description=f"Synthetic pilot programme #{i} for testing budget and monitoring workflows.",
                owner_division_id=div_map[dcode].id,
                start_date=today - timedelta(days=15),
                end_date=today + timedelta(days=180),
                status="ACTIVE" if i <= 7 else "PROPOSED",
                expected_outcomes=f"Measurable governance output set #{i}",
            )
            session.add(prog)
            session.flush()
            programmes.append(prog)

        activities: list[Activity] = []
        for i in range(1, 21):
            prog = programmes[(i - 1) % len(programmes)]
            act = Activity(
                activity_code=f"SYN-ACT-{i:03d}",
                programme_id=prog.id,
                activity_name=f"[SYNTHETIC] Pilot Activity {i:02d}",
                description=f"Synthetic operational activity #{i} under {prog.programme_code}.",
                owner_division_id=prog.owner_division_id,
                start_date=today,
                end_date=today + timedelta(days=90),
                expected_outputs=f"Completed deliverable package #{i}",
                performance_indicators="100% documented verification",
                status="IN_PROGRESS" if i <= 12 else "PLANNED",
            )
            session.add(act)
            session.flush()
            activities.append(act)

        # 7. 30 Synthetic Budget Requests & 100 Synthetic Budget Items
        item_counter = 0
        budget_requests: list[BudgetRequest] = []
        for i in range(1, 31):
            act = activities[(i - 1) % len(activities)]
            funding_status = "VERIFIED" if i <= 22 else ("UNCONFIRMED" if i <= 27 else "RESTRICTED")
            br = BudgetRequest(
                request_code=f"SYN-BR-{i:03d}",
                programme_id=act.programme_id,
                activity_id=act.id,
                requesting_division_id=act.owner_division_id,
                request_title=f"[SYNTHETIC] Pilot Budget Request {i:02d}",
                strategic_justification="Supports institutional local-first governance pilot objective.",
                necessity_justification="Required to test end-to-end budget verification and control.",
                requested_amount=0.0,
                funding_source="SYNTHETIC_INTERNAL_ALLOCATION",
                funding_verification_status=funding_status,
                implementation_start=today,
                implementation_end=today + timedelta(days=60),
                submission_date=today - timedelta(days=5),
                completeness_status="COMPLETE" if i <= 20 else "INCOMPLETE",
                financial_status="REVIEWED" if i <= 18 else "SUBMITTED",
                risk_status="LOW" if i <= 20 else "MEDIUM",
                recommendation="RECOMMEND_APPROVAL" if i <= 15 else "REQUIRES_REVIEW",
                approval_status="PENDING_REVIEW",
                clearance_status="NOT_CLEARED",
                created_by=user_map["div_user"].id,
            )
            session.add(br)
            session.flush()
            budget_requests.append(br)

            # Distribute 100 items across 30 requests (first 10 get 4 items = 40; next 20 get 3 items = 60 -> 100 total)
            n_items = 4 if i <= 10 else 3
            req_total = 0.0
            for j in range(1, n_items + 1):
                item_counter += 1
                qty = float((item_counter % 5) + 1)
                unit_cost = float(((item_counter % 8) + 2) * 500_000)
                total = calculate_item_total(qty, unit_cost)
                req_total += total
                session.add(
                    BudgetItem(
                        budget_request_id=br.id,
                        item_description=f"[SYNTHETIC] Line Item {item_counter:03d}",
                        specification=f"Standard local specification #{j}",
                        quantity=qty,
                        unit="unit",
                        unit_cost=unit_cost,
                        total_cost=total,
                        justification="Synthetic item justification for cost reasonableness check.",
                        price_evidence_reference=f"SYN-QUOTE-{item_counter:03d}.pdf" if item_counter <= 90 else None,
                    )
                )
            br.requested_amount = round(req_total, 2)

            # Add reviews / approvals / expenditures for subset
            if i <= 18:
                session.add(
                    FinancialReview(
                        budget_request_id=br.id,
                        reviewer_user_id=user_map["finance_rev"].id,
                        review_type="FINANCIAL",
                        assessment="Arithmetic and unit costs verified against synthetic reference.",
                        findings="No critical arithmetic discrepancy.",
                        recommendation="RECOMMEND_APPROVAL" if i <= 15 else "CONDITIONAL",
                    )
                )
                br.approval_status = "AWAITING_EXECUTIVE_DECISION"

            if i <= 8:
                br.approval_status = "APPROVED"
                br.financial_status = "APPROVED"
                br.clearance_status = "CLEARED_FOR_EXPENDITURE"
                session.add(
                    ApprovalRecord(
                        budget_request_id=br.id,
                        decision="APPROVED",
                        approved_amount=br.requested_amount,
                        decision_rationale="Synthetic pilot approval by Executive Leadership.",
                        decision_maker_user_id=user_map["exec_lead"].id,
                        authority_reference=auth_exec.authority_code,
                        decision_date=today - timedelta(days=2),
                        conditions=None,
                        conditions_met=True,
                        record_status="ACTIVE",
                    )
                )
                session.add(
                    Expenditure(
                        budget_request_id=br.id,
                        expenditure_reference=f"SYN-EXP-{i:03d}",
                        expenditure_description=f"[SYNTHETIC] Initial disbursement for {br.request_code}",
                        expenditure_date=today - timedelta(days=1),
                        amount=round(br.requested_amount * 0.4, 2),
                        supporting_evidence_reference=f"SYN-INV-{i:03d}.pdf",
                        verification_status="VERIFIED",
                        entered_by=user_map["div_user"].id,
                    )
                )

        # 8. 20 Synthetic Risks + Controls
        likelihoods = ["LOW", "MEDIUM", "HIGH"]
        impacts = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        for i in range(1, 21):
            lik = likelihoods[(i - 1) % len(likelihoods)]
            imp = impacts[(i - 1) % len(impacts)]
            level = compute_risk_level(lik, imp)
            rk = Risk(
                risk_code=f"SYN-RSK-{i:03d}",
                related_process_id=processes[(i - 1) % len(processes)].id,
                related_budget_request_id=budget_requests[(i - 1) % len(budget_requests)].id,
                risk_description=f"[SYNTHETIC] Governance/financial control risk #{i:02d}",
                likelihood=lik,
                impact=imp,
                risk_level=level,
                mitigation="Enforce dual review, evidence attachment, and audit logging.",
                owner_division_id=div_map[div_codes[(i - 1) % len(div_codes)]].id,
                status="OPEN",
            )
            session.add(rk)
            session.flush()
            if i <= 10:
                session.add(
                    Control(
                        control_code=f"SYN-CTRL-{i:03d}",
                        related_risk_id=rk.id,
                        control_objective=f"Mitigate {rk.risk_code}",
                        control_description="Automated validation + human sign-off control.",
                        control_owner_division_id=rk.owner_division_id,
                        frequency="PER_TRANSACTION",
                        evidence_reference=f"SYN-CTRL-EV-{i:03d}",
                        status="ACTIVE",
                    )
                )

        session.add(
            SystemSetting(
                setting_key="pilot_data_seeded",
                setting_value="TRUE",
                description="Synthetic pilot dataset seeded flag",
            )
        )

        record_audit(
            session,
            user_id=user_map["sys_admin"].id,
            action="PILOT_DATASET_SEEDED",
            entity_type="System",
            entity_id="jpais_governance",
            new_value="10 divisions, 20 processes, 10 programmes, 20 activities, 30 budget requests, 100 items, 20 risks",
        )

    return {
        "status": "seeded",
        "pilot_password": generated_pw,
        "usernames": [u[0] for u in pilot_users_spec],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed JPAIS Governance MVP with synthetic pilot data.")
    parser.add_argument("--password", help="Optional password for synthetic pilot accounts", default=None)
    args = parser.parse_args()
    res = seed_database(pilot_password=args.password)
    print(json.dumps(res, indent=2))
