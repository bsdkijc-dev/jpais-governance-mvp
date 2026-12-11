"""Module 5: RACI Management."""
import pandas as pd
import streamlit as st

from database.connection import get_db
from services.organisation_service import list_divisions
from services.process_service import list_processes
from services.raci_service import get_process_raci, upsert_raci_assignment, validate_all_processes_raci
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("🧩 RACI Matrix Management")
st.caption("Validation rule: exactly one Accountable (A) per process and at least one Responsible (R) for operational processes.")

with get_db() as session:
    val_summary = validate_all_processes_raci(session)
    processes = list_processes(session)
    divisions = list_divisions(session)

invalid = [v for v in val_summary if not v["valid"]]
if invalid:
    st.warning(f"{len(invalid)} process(es) have RACI validation issues.")

st.dataframe(
    pd.DataFrame(
        [
            {
                "Code": v["process_code"],
                "Process": v["process_name"],
                "Status": v["status"],
                "R": v["counts"]["R"],
                "A": v["counts"]["A"],
                "C": v["counts"]["C"],
                "I": v["counts"]["I"],
                "Valid": "PASS" if v["valid"] else "FAIL",
                "Errors": "; ".join(v["errors"]),
            }
            for v in val_summary
        ]
    ),
    use_container_width=True,
    hide_index=True,
)

if processes and divisions and user_can("manage_raci"):
    with st.expander("Assign / Update RACI Role"):
        proc_opts = {f"{p.process_code} - {p.process_name}": p.id for p in processes}
        div_opts = {f"{d.division_code} - {d.division_name}": d.id for d in divisions}
        with st.form("raci_form"):
            sel_proc = st.selectbox("Process", list(proc_opts.keys()))
            sel_div = st.selectbox("Division", list(div_opts.keys()))
            rtype = st.selectbox("Responsibility Type", ["R", "A", "C", "I"])
            just = st.text_input("Justification")
            if st.form_submit_button("Save RACI Assignment"):
                try:
                    with get_db() as session:
                        upsert_raci_assignment(
                            session,
                            actor_user_id=user["id"],
                            actor_role_code=user["role_code"],
                            process_id=proc_opts[sel_proc],
                            division_id=div_opts[sel_div],
                            responsibility_type=rtype,
                            justification=just,
                        )
                    st.success("RACI assignment saved.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
