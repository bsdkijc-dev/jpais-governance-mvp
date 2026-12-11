"""Module 12: Reports & Authorised Exports."""
import streamlit as st

from database.connection import get_db
from services.reporting_service import export_report, get_report_dataframe
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("📄 Reports & Export")

REPORTS = [
    "budget_requests",
    "programmes",
    "raci_matrix",
    "authority_register",
    "risk_register",
    "audit_trail",
]

rep_name = st.selectbox("Select Report", REPORTS)
with get_db() as session:
    df = get_report_dataframe(session, rep_name)

st.dataframe(df, use_container_width=True, hide_index=True)

if user_can("export_reports"):
    fmt = st.selectbox("Export Format", ["csv", "xlsx", "json", "pdf"])
    if st.button("Generate Authorised Export"):
        try:
            with get_db() as session:
                out_path = export_report(
                    session,
                    actor_user_id=user["id"],
                    actor_role_code=user["role_code"],
                    report_name=rep_name,
                    fmt=fmt,
                )
            st.success(f"Export generated: {out_path.name}")
            st.download_button(
                label=f"Download {out_path.name}",
                data=out_path.read_bytes(),
                file_name=out_path.name,
            )
        except Exception as exc:
            st.error(str(exc))
else:
    st.info(f"Your role (`{user['role_code']}`) does not have export permissions.")
