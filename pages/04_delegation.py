"""Module 4: Delegation of Authority."""
import pandas as pd
import streamlit as st

from database.connection import get_db
from database.models import Role
from services.authority_service import create_authority_record, list_authority_records
from utils.formatting import format_idr
from utils.ui_helpers import require_login, user_can
from validation.authority_validation import find_authority_issues

user = require_login()
st.title("📜 Delegation of Authority")
st.caption("Monetary thresholds remain unset unless explicitly populated by an approved institutional policy.")

with get_db() as session:
    records = list_authority_records(session)
    roles = session.query(Role).all()

issues = find_authority_issues(records)
if issues:
    with st.expander(f"⚠️ Authority Hygiene Warnings ({len(issues)})", expanded=False):
        st.dataframe(pd.DataFrame(issues), use_container_width=True, hide_index=True)

df = pd.DataFrame(
    [
        {
            "Code": r.authority_code,
            "Category": r.authority_category,
            "Approving Role": r.approving_role.role_code if r.approving_role else "",
            "Level": r.authority_level,
            "Threshold": format_idr(r.financial_threshold) if r.financial_threshold is not None else "UNSET (Placeholder)",
            "Status": r.status,
            "Effective": str(r.effective_date or "Unset"),
            "Expiry": str(r.expiry_date or "Unset"),
        }
        for r in records
    ]
)
st.dataframe(df, use_container_width=True, hide_index=True)

if user_can("manage_authority") and roles:
    with st.expander("Register Authority Record"):
        role_opts = {r.role_code: r.id for r in roles}
        with st.form("add_auth_form"):
            a_code = st.text_input("Authority Code (e.g. AUTH-006)")
            a_cat = st.text_input("Category")
            a_desc = st.text_area("Decision Description")
            a_role = st.selectbox("Approving Role", list(role_opts.keys()))
            a_lvl = st.text_input("Authority Level", value="TIER_1")
            use_thresh = st.checkbox("Set explicit approved financial threshold (IDR)")
            a_thresh = st.number_input("Financial Threshold (IDR)", min_value=0.0, step=1_000_000.0)
            a_eff = st.date_input("Effective Date")
            a_exp = st.date_input("Expiry Date")
            a_stat = st.selectbox("Status", ["PROPOSED", "APPROVED", "ACTIVE"])
            if st.form_submit_button("Save Authority Record"):
                try:
                    with get_db() as session:
                        create_authority_record(
                            session,
                            actor_user_id=user["id"],
                            actor_role_code=user["role_code"],
                            authority_code=a_code,
                            authority_category=a_cat,
                            decision_description=a_desc,
                            approving_role_id=role_opts[a_role],
                            authority_level=a_lvl,
                            financial_threshold=a_thresh if use_thresh else None,
                            status=a_stat,
                            effective_date=a_eff,
                            expiry_date=a_exp,
                        )
                    st.success("Authority record created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
