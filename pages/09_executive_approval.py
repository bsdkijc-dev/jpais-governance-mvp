"""Module 9: Executive Approval Centre (Human-in-Command)."""
from datetime import date
import pandas as pd
import streamlit as st

from database.connection import get_db
from services.approval_service import ALLOWED_DECISIONS, clear_for_expenditure, record_executive_decision
from services.authority_service import list_authority_records
from services.budget_service import get_budget_request, list_budget_requests
from services.financial_review_service import run_automated_verification
from utils.formatting import format_idr
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("✅ Executive Approval Centre")
st.caption("Human-in-Command: Only authorised human executives with verified authority records may record approval decisions.")

with get_db() as session:
    requests = list_budget_requests(session)
    authorities = list_authority_records(session)

if not requests:
    st.info("No budget requests found.")
    st.stop()

req_opts = {
    f"{r.request_code} | {r.approval_status} | {format_idr(r.requested_amount)} — {r.request_title}": r.id
    for r in requests
}
sel = st.selectbox("Select Budget Request", list(req_opts.keys()))
req_id = req_opts[sel]

with get_db() as session:
    req = get_budget_request(session, req_id)
    verification = run_automated_verification(session, req_id)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Requested Amount", format_idr(req.requested_amount))
c2.metric("Approval Status", req.approval_status)
c3.metric("Clearance Status", req.clearance_status)
c4.metric("Verification Score (Info)", f"{verification['evaluation_score']}/100")

if verification["findings"]:
    st.warning(f"{len(verification['findings'])} verification finding(s) flagged.")
    st.dataframe(pd.DataFrame(verification["findings"]), use_container_width=True, hide_index=True)

if user_can("approve_budget"):
    auth_opts = {f"{a.authority_code} ({a.status}) - {a.authority_category}": a.id for a in authorities}
    if not auth_opts:
        st.error("No authority records exist.")
    else:
        with st.form("exec_decision_form"):
            st.subheader("Record Executive Decision")
            decision = st.selectbox("Decision Action", sorted(ALLOWED_DECISIONS))
            approved_amt = st.number_input("Approved Amount (IDR)", min_value=0.0, value=float(req.requested_amount or 0.0), step=100_000.0)
            auth_sel = st.selectbox("Authority Reference", list(auth_opts.keys()))
            dec_date = st.date_input("Decision Date", value=date.today())
            rationale = st.text_area("Decision Rationale (Required)")
            conditions = st.text_area("Conditions (if applicable)")
            cond_met = st.checkbox("Conditions precedent satisfied", value=True)
            comp_ctrl = st.text_input("Compensating Control Note (only if SoD exception applies)")

            if st.form_submit_button("Confirm & Record Human Decision"):
                try:
                    with get_db() as session:
                        record_executive_decision(
                            session,
                            actor_user_id=user["id"],
                            actor_role_code=user["role_code"],
                            budget_request_id=req_id,
                            decision=decision,
                            approved_amount=approved_amt,
                            decision_rationale=rationale,
                            authority_record_id=auth_opts[auth_sel],
                            decision_date=dec_date,
                            conditions=conditions,
                            conditions_met=cond_met,
                            compensating_control_note=comp_ctrl,
                        )
                    st.success(f"Decision '{decision}' recorded and audited.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    if st.button("Clear Approved Request for Expenditure"):
        try:
            with get_db() as session:
                clear_for_expenditure(
                    session,
                    actor_user_id=user["id"],
                    actor_role_code=user["role_code"],
                    budget_request_id=req_id,
                )
            st.success("Request cleared for expenditure.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
else:
    st.info(f"Your role (`{user['role_code']}`) does not hold financial approval authority.")
