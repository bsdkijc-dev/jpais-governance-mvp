"""Module 3: Business Process Catalogue."""
import pandas as pd
import streamlit as st

from database.connection import get_db
from services.organisation_service import list_divisions
from services.process_service import create_process, list_processes
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("🔄 Business Process Catalogue")

col1, col2 = st.columns([2, 1])
search_q = col1.text_input("Search by code or name")
domain_q = col2.selectbox("Filter by Domain", ["ALL", "Governance", "Finance", "Technology", "Compliance", "Oversight"])

with get_db() as session:
    processes = list_processes(session, domain_filter=domain_q, search=search_q)
    divisions = list_divisions(session)

df = pd.DataFrame(
    [
        {
            "Code": p.process_code,
            "Process Name": p.process_name,
            "Domain": p.process_domain,
            "Owner Division": p.owner_division.division_code if p.owner_division else "",
            "Inputs": p.inputs,
            "Outputs": p.outputs,
            "Status": p.status,
            "Version": p.version,
        }
        for p in processes
    ]
)
st.dataframe(df, use_container_width=True, hide_index=True)

if user_can("manage_processes") and divisions:
    with st.expander("Register New Business Process"):
        div_opts = {f"{d.division_code} - {d.division_name}": d.id for d in divisions}
        with st.form("add_proc_form"):
            p_code = st.text_input("Process Code (e.g. PROC-021)")
            p_name = st.text_input("Process Name")
            p_dom = st.selectbox("Domain", ["Governance", "Finance", "Technology", "Compliance", "Oversight"])
            p_owner = st.selectbox("Process Owner Division", list(div_opts.keys()))
            p_trig = st.text_input("Trigger")
            p_in = st.text_input("Inputs")
            p_out = st.text_input("Outputs")
            p_desc = st.text_area("Description")
            p_stat = st.selectbox("Status", ["PROPOSED", "OPERATIONAL", "APPROVED"])
            if st.form_submit_button("Register Process"):
                try:
                    with get_db() as session:
                        create_process(
                            session,
                            actor_user_id=user["id"],
                            actor_role_code=user["role_code"],
                            process_code=p_code,
                            process_name=p_name,
                            process_domain=p_dom,
                            description=p_desc,
                            process_owner_id=div_opts[p_owner],
                            trigger=p_trig,
                            inputs=p_in,
                            outputs=p_out,
                            status=p_stat,
                        )
                    st.success("Process registered.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
