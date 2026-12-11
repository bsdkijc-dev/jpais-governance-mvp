"""Module 2: Organisation & Divisions."""
import pandas as pd
import streamlit as st

from database.connection import get_db
from services.organisation_service import create_division, list_divisions, update_division
from services.process_service import list_processes
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("🏛️ Organisation & Divisions")
st.caption("Initial proposed divisions D01–D10 are marked PROPOSED until formally verified and approved.")

with get_db() as session:
    divisions = list_divisions(session)
    processes = list_processes(session)

df = pd.DataFrame(
    [
        {
            "Code": d.division_code,
            "Division Name": d.division_name,
            "Status": d.status,
            "Mandate": d.mandate,
            "Owned Processes": sum(1 for p in processes if p.process_owner_id == d.id),
        }
        for d in divisions
    ]
)
st.dataframe(df, use_container_width=True, hide_index=True)

if user_can("manage_divisions"):
    tab_add, tab_edit = st.tabs(["Add Division", "Edit Division"])
    with tab_add:
        with st.form("add_div_form"):
            code = st.text_input("Division Code (e.g. D11)")
            name = st.text_input("Division Name")
            mandate = st.text_area("Mandate")
            resp = st.text_area("Responsibilities")
            status = st.selectbox("Status", ["PROPOSED", "ACTIVE", "APPROVED"])
            if st.form_submit_button("Create Division"):
                try:
                    with get_db() as session:
                        create_division(
                            session,
                            actor_user_id=user["id"],
                            actor_role_code=user["role_code"],
                            division_code=code,
                            division_name=name,
                            mandate=mandate,
                            responsibilities=resp,
                            status=status,
                        )
                    st.success(f"Division {code} created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    with tab_edit:
        if divisions:
            div_map = {f"{d.division_code} - {d.division_name}": d for d in divisions}
            sel = st.selectbox("Select Division", list(div_map.keys()))
            d_obj = div_map[sel]
            with st.form("edit_div_form"):
                new_name = st.text_input("Division Name", value=d_obj.division_name)
                new_mandate = st.text_area("Mandate", value=d_obj.mandate or "")
                new_resp = st.text_area("Responsibilities", value=d_obj.responsibilities or "")
                new_status = st.selectbox(
                    "Status",
                    ["PROPOSED", "ACTIVE", "APPROVED", "INACTIVE"],
                    index=["PROPOSED", "ACTIVE", "APPROVED", "INACTIVE"].index(d_obj.status)
                    if d_obj.status in ["PROPOSED", "ACTIVE", "APPROVED", "INACTIVE"]
                    else 0,
                )
                if st.form_submit_button("Update Division"):
                    try:
                        with get_db() as session:
                            update_division(
                                session,
                                actor_user_id=user["id"],
                                actor_role_code=user["role_code"],
                                division_id=d_obj.id,
                                division_name=new_name,
                                mandate=new_mandate,
                                responsibilities=new_resp,
                                status=new_status,
                            )
                        st.success("Division updated.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
