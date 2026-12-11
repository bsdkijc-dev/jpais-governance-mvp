"""Module 11: Risk & Internal Control."""
import pandas as pd
import streamlit as st

from database.connection import get_db
from database.models import Control, Risk
from services.monitoring_service import create_control, create_risk
from services.organisation_service import list_divisions
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("🛡️ Risk & Internal Control")

with get_db() as session:
    risks = session.query(Risk).order_by(Risk.risk_code.asc()).all()
    controls = session.query(Control).order_by(Control.control_code.asc()).all()
    divisions = list_divisions(session)

tab_r, tab_c = st.tabs(["Risk Register", "Internal Controls"])

with tab_r:
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Code": r.risk_code,
                    "Description": r.risk_description,
                    "Likelihood": r.likelihood,
                    "Impact": r.impact,
                    "Level": r.risk_level,
                    "Status": r.status,
                    "Mitigation": r.mitigation,
                }
                for r in risks
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )
    if user_can("manage_risks") and divisions:
        with st.expander("Register New Risk"):
            div_opts = {f"{d.division_code} - {d.division_name}": d.id for d in divisions}
            with st.form("add_risk_form"):
                rk_code = st.text_input("Risk Code (e.g. RSK-021)")
                rk_desc = st.text_area("Risk Description")
                rk_lik = st.selectbox("Likelihood", ["LOW", "MEDIUM", "HIGH"])
                rk_imp = st.selectbox("Impact", ["LOW", "MEDIUM", "HIGH", "CRITICAL"])
                rk_mit = st.text_area("Mitigation Plan")
                rk_div = st.selectbox("Owner Division", list(div_opts.keys()))
                if st.form_submit_button("Register Risk"):
                    try:
                        with get_db() as session:
                            create_risk(
                                session,
                                actor_user_id=user["id"],
                                actor_role_code=user["role_code"],
                                risk_code=rk_code,
                                risk_description=rk_desc,
                                likelihood=rk_lik,
                                impact=rk_imp,
                                mitigation=rk_mit,
                                owner_division_id=div_opts[rk_div],
                            )
                        st.success("Risk registered.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

with tab_c:
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Code": c.control_code,
                    "Risk ID": c.related_risk_id,
                    "Objective": c.control_objective,
                    "Frequency": c.frequency,
                    "Evidence": c.evidence_reference or "None",
                    "Status": c.status,
                }
                for c in controls
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )
    if user_can("manage_risks") and risks and divisions:
        with st.expander("Register Internal Control"):
            rk_opts = {f"{r.risk_code} - {r.risk_description[:50]}": r.id for r in risks}
            div_opts = {f"{d.division_code} - {d.division_name}": d.id for d in divisions}
            with st.form("add_ctrl_form"):
                c_code = st.text_input("Control Code (e.g. CTRL-011)")
                c_rk = st.selectbox("Related Risk", list(rk_opts.keys()))
                c_obj = st.text_input("Control Objective")
                c_desc = st.text_area("Control Description")
                c_div = st.selectbox("Control Owner Division", list(div_opts.keys()))
                c_freq = st.selectbox("Frequency", ["PER_TRANSACTION", "DAILY", "WEEKLY", "MONTHLY", "QUARTERLY"])
                c_ev = st.text_input("Evidence Reference")
                if st.form_submit_button("Register Control"):
                    try:
                        with get_db() as session:
                            create_control(
                                session,
                                actor_user_id=user["id"],
                                actor_role_code=user["role_code"],
                                control_code=c_code,
                                related_risk_id=rk_opts[c_rk],
                                control_objective=c_obj,
                                control_description=c_desc,
                                control_owner_division_id=div_opts[c_div],
                                frequency=c_freq,
                                evidence_reference=c_ev,
                            )
                        st.success("Control registered.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
