"""Module 10: Expenditure Monitoring."""
from datetime import date
import pandas as pd
import streamlit as st

from database.connection import get_db
from services.budget_service import get_budget_request, list_budget_requests
from services.monitoring_service import record_expenditure, verify_expenditure
from utils.formatting import format_idr
from utils.ui_helpers import require_login, user_can
from validation.financial_controls import calculate_budget_variance, check_expenditure_evidence

user = require_login()
st.title("📈 Expenditure Monitoring")

with get_db() as session:
    requests = list_budget_requests(session)

if not requests:
    st.info("No budget requests found.")
    st.stop()

req_opts = {f"{r.request_code} - {r.request_title}": r.id for r in requests}
sel = st.selectbox("Select Budget Request", list(req_opts.keys()))
req_id = req_opts[sel]

with get_db() as session:
    req = get_budget_request(session, req_id)

active_app = next((a for a in req.approvals if a.record_status == "ACTIVE"), None)
approved_amt = active_app.approved_amount if active_app else 0.0
actual_amt = sum(e.amount for e in req.expenditures)
var = calculate_budget_variance(approved_amt, actual_amt)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Approved Allocation", format_idr(var["approved_budget"]))
c2.metric("Actual Expenditure", format_idr(var["actual_expenditure"]))
c3.metric("Remaining Allocation", format_idr(var["remaining_allocation"]))
c4.metric("Variance (%)", f"{var['variance_pct']}%" if var["variance_pct"] is not None else "N/A")

if var["over_budget"]:
    st.error("⚠️ Actual expenditure exceeds approved allocation!")

ev_flags = check_expenditure_evidence(req.expenditures)
if ev_flags:
    st.warning(f"{len(ev_flags)} expenditure(s) missing supporting evidence.")

if req.expenditures:
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "ID": e.id,
                    "Reference": e.expenditure_reference,
                    "Description": e.expenditure_description,
                    "Date": str(e.expenditure_date),
                    "Amount (IDR)": format_idr(e.amount),
                    "Evidence": e.supporting_evidence_reference or "MISSING",
                    "Verification": e.verification_status,
                }
                for e in req.expenditures
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )

if user_can("enter_expenditure"):
    with st.expander("Record New Expenditure"):
        with st.form("add_exp_form"):
            e_ref = st.text_input("Expenditure Reference (e.g. EXP-101)")
            e_desc = st.text_input("Description")
            e_date = st.date_input("Date", value=date.today())
            e_amt = st.number_input("Amount (IDR)", min_value=0.0, step=100_000.0)
            e_ev = st.text_input("Supporting Evidence Reference")
            if st.form_submit_button("Record Expenditure"):
                try:
                    with get_db() as session:
                        _, vinfo = record_expenditure(
                            session,
                            actor_user_id=user["id"],
                            actor_role_code=user["role_code"],
                            budget_request_id=req_id,
                            expenditure_reference=e_ref,
                            expenditure_description=e_desc,
                            expenditure_date=e_date,
                            amount=e_amt,
                            supporting_evidence_reference=e_ev,
                        )
                    if vinfo["over_budget"]:
                        st.warning("Recorded, but expenditure now exceeds approved allocation!")
                    else:
                        st.success("Expenditure recorded (pending independent verification).")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

if user_can("verify_expenditure") and req.expenditures:
    pending_exps = {f"{e.expenditure_reference} ({format_idr(e.amount)})": e.id for e in req.expenditures if e.verification_status == "PENDING_VERIFICATION"}
    if pending_exps:
        with st.expander("Verify Pending Expenditure"):
            exp_sel = st.selectbox("Select Expenditure", list(pending_exps.keys()))
            v_stat = st.selectbox("Verification Status", ["VERIFIED", "REJECTED"])
            if st.button("Confirm Verification"):
                try:
                    with get_db() as session:
                        verify_expenditure(
                            session,
                            actor_user_id=user["id"],
                            actor_role_code=user["role_code"],
                            expenditure_id=pending_exps[exp_sel],
                            verification_status=v_stat,
                        )
                    st.success("Expenditure verification updated.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
