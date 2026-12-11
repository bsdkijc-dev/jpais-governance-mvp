"""Module 7: Budget Request Management."""
import pandas as pd
import streamlit as st

from database.connection import get_db
from services.budget_service import (
    add_budget_item,
    create_budget_request,
    list_budget_requests,
    submit_budget_request,
)
from services.organisation_service import list_divisions
from services.programme_service import list_activities, list_programmes
from utils.formatting import format_idr
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("💰 Budget Request Management")

with get_db() as session:
    requests = list_budget_requests(session)
    programmes = list_programmes(session)
    activities = list_activities(session)
    divisions = list_divisions(session)

st.dataframe(
    pd.DataFrame(
        [
            {
                "Code": r.request_code,
                "Title": r.request_title,
                "Division": r.requesting_division.division_code if r.requesting_division else "",
                "Requested (IDR)": format_idr(r.requested_amount),
                "Funding Status": r.funding_verification_status,
                "Completeness": r.completeness_status,
                "Approval Status": r.approval_status,
                "Clearance": r.clearance_status,
            }
            for r in requests
        ]
    ),
    use_container_width=True,
    hide_index=True,
)

if user_can("submit_budget"):
    tab_new, tab_items = st.tabs(["Create Budget Request", "Add Budget Items & Submit"])
    with tab_new:
        if programmes and divisions:
            prog_opts = {f"{p.programme_code} - {p.programme_name}": p.id for p in programmes}
            act_opts = {"(None)": None, **{f"{a.activity_code} - {a.activity_name}": a.id for a in activities}}
            div_opts = {f"{d.division_code} - {d.division_name}": d.id for d in divisions}
            with st.form("new_br_form"):
                r_code = st.text_input("Request Code (e.g. BR-031)")
                r_title = st.text_input("Request Title")
                r_prog = st.selectbox("Programme", list(prog_opts.keys()))
                r_act = st.selectbox("Activity", list(act_opts.keys()))
                r_div = st.selectbox("Requesting Division", list(div_opts.keys()))
                r_strat = st.text_area("Strategic Justification")
                r_nec = st.text_area("Necessity Justification")
                r_fund = st.text_input("Funding Source")
                r_fstat = st.selectbox("Funding Verification Status", ["UNCONFIRMED", "VERIFIED", "RESTRICTED", "NOT AVAILABLE"])
                if st.form_submit_button("Create Draft Request"):
                    try:
                        with get_db() as session:
                            create_budget_request(
                                session,
                                actor_user_id=user["id"],
                                actor_role_code=user["role_code"],
                                request_code=r_code,
                                programme_id=prog_opts[r_prog],
                                activity_id=act_opts[r_act],
                                requesting_division_id=div_opts[r_div],
                                request_title=r_title,
                                strategic_justification=r_strat,
                                necessity_justification=r_nec,
                                funding_source=r_fund,
                                funding_verification_status=r_fstat,
                            )
                        st.success("Draft budget request created.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

    with tab_items:
        if requests:
            req_opts = {f"{r.request_code} - {r.request_title} ({format_idr(r.requested_amount)})": r.id for r in requests}
            sel_req = st.selectbox("Select Request", list(req_opts.keys()))
            req_id = req_opts[sel_req]
            with st.form("add_item_form"):
                i_desc = st.text_input("Item Description")
                i_spec = st.text_input("Specification")
                c1, c2, c3 = st.columns(3)
                i_qty = c1.number_input("Quantity", min_value=0.0, value=1.0, step=1.0)
                i_unit = c2.text_input("Unit", value="unit")
                i_cost = c3.number_input("Unit Cost (IDR)", min_value=0.0, value=100000.0, step=50000.0)
                i_just = st.text_area("Item Justification")
                i_ev = st.text_input("Price Evidence Reference")
                if st.form_submit_button("Add Item (Auto-Recalculates Total)"):
                    try:
                        with get_db() as session:
                            add_budget_item(
                                session,
                                actor_user_id=user["id"],
                                actor_role_code=user["role_code"],
                                budget_request_id=req_id,
                                item_description=i_desc,
                                specification=i_spec,
                                quantity=i_qty,
                                unit=i_unit,
                                unit_cost=i_cost,
                                justification=i_just,
                                price_evidence_reference=i_ev,
                            )
                        st.success("Item added and request total recalculated.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

            if st.button("Submit Selected Request for Verification"):
                try:
                    with get_db() as session:
                        submit_budget_request(
                            session,
                            actor_user_id=user["id"],
                            actor_role_code=user["role_code"],
                            budget_request_id=req_id,
                        )
                    st.success("Request submitted for verification.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
