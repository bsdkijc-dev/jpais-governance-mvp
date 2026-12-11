"""Module 6: Programme & Activity Management."""
import pandas as pd
import streamlit as st

from database.connection import get_db
from services.organisation_service import list_divisions
from services.programme_service import create_activity, create_programme, list_activities, list_programmes
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("🎯 Programmes & Activities")

with get_db() as session:
    programmes = list_programmes(session)
    activities = list_activities(session)
    divisions = list_divisions(session)

tab_prog, tab_act = st.tabs(["Programmes", "Activities"])

with tab_prog:
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Code": p.programme_code,
                    "Programme Name": p.programme_name,
                    "Owner": p.owner_division.division_code if p.owner_division else "",
                    "Start": str(p.start_date),
                    "End": str(p.end_date),
                    "Status": p.status,
                    "Expected Outcomes": p.expected_outcomes,
                }
                for p in programmes
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )
    if user_can("manage_programmes") and divisions:
        with st.expander("Create Programme"):
            div_opts = {f"{d.division_code} - {d.division_name}": d.id for d in divisions}
            with st.form("add_prog_form"):
                p_code = st.text_input("Programme Code")
                p_name = st.text_input("Programme Name")
                p_obj = st.text_area("Strategic Objective")
                p_desc = st.text_area("Description")
                p_div = st.selectbox("Owner Division", list(div_opts.keys()))
                p_start = st.date_input("Start Date")
                p_end = st.date_input("End Date")
                p_out = st.text_area("Expected Outcomes")
                if st.form_submit_button("Create Programme"):
                    try:
                        with get_db() as session:
                            create_programme(
                                session,
                                actor_user_id=user["id"],
                                actor_role_code=user["role_code"],
                                programme_code=p_code,
                                programme_name=p_name,
                                strategic_objective=p_obj,
                                programme_description=p_desc,
                                owner_division_id=div_opts[p_div],
                                start_date=p_start,
                                end_date=p_end,
                                expected_outcomes=p_out,
                            )
                        st.success("Programme created.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

with tab_act:
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Code": a.activity_code,
                    "Programme": a.programme.programme_code if a.programme else "",
                    "Activity Name": a.activity_name,
                    "Owner": a.owner_division.division_code if a.owner_division else "",
                    "Outputs": a.expected_outputs,
                    "KPIs": a.performance_indicators,
                    "Status": a.status,
                }
                for a in activities
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )
    if user_can("manage_programmes") and programmes and divisions:
        with st.expander("Register Activity"):
            prog_opts = {f"{p.programme_code} - {p.programme_name}": p.id for p in programmes}
            div_opts = {f"{d.division_code} - {d.division_name}": d.id for d in divisions}
            with st.form("add_act_form"):
                a_code = st.text_input("Activity Code")
                a_prog = st.selectbox("Programme", list(prog_opts.keys()))
                a_name = st.text_input("Activity Name")
                a_desc = st.text_area("Description")
                a_div = st.selectbox("Owner Division", list(div_opts.keys()))
                a_start = st.date_input("Activity Start")
                a_end = st.date_input("Activity End")
                a_out = st.text_input("Expected Outputs")
                a_kpi = st.text_input("Performance Indicators")
                if st.form_submit_button("Register Activity"):
                    try:
                        with get_db() as session:
                            create_activity(
                                session,
                                actor_user_id=user["id"],
                                actor_role_code=user["role_code"],
                                activity_code=a_code,
                                programme_id=prog_opts[a_prog],
                                activity_name=a_name,
                                description=a_desc,
                                owner_division_id=div_opts[a_div],
                                start_date=a_start,
                                end_date=a_end,
                                expected_outputs=a_out,
                                performance_indicators=a_kpi,
                            )
                        st.success("Activity registered.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
