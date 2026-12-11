"""JPAIS Governance Management System — Main Streamlit Entrypoint."""
import streamlit as st

import config
from database.connection import get_db
from database.migrations.schema_manager import ensure_schema
from security.authentication import authenticate_user
from utils.i18n import t

st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

ensure_schema()

if "lang" not in st.session_state:
    st.session_state["lang"] = "EN"

with st.sidebar:
    st.markdown(f"### ⚖️ {config.APP_TITLE}")
    st.caption(config.APP_SUBTITLE)
    st.session_state["lang"] = st.selectbox(
        t("language", st.session_state["lang"]),
        options=["EN", "ID"],
        index=0 if st.session_state["lang"] == "EN" else 1,
    )

lang = st.session_state["lang"]
user = st.session_state.get("user")

if not user:
    st.title(config.APP_TITLE)
    st.subheader(config.APP_SUBTITLE)
    st.info(
        "Local-First Governance MVP (v1.0) — Authorised local access only. "
        "Note: Application-level login does not replace operating-system security."
    )

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign In")

    if submitted:
        with get_db() as session:
            auth_user = authenticate_user(session, username, password)
        if auth_user:
            st.session_state["user"] = auth_user
            st.rerun()
        else:
            st.error("Invalid credentials or inactive account.")
    st.stop()

with st.sidebar:
    st.divider()
    st.markdown(f"**User:** {user['full_name']}")
    st.markdown(f"**Role:** `{user['role_code']}`")
    if user.get("division_code"):
        st.markdown(f"**Division:** `{user['division_code']}`")
    if st.button(t("logout", lang), use_container_width=True):
        st.session_state.pop("user", None)
        st.rerun()

pages = [
    st.Page("pages/01_executive_dashboard.py", title=t("nav_overview", lang), icon="📊"),
    st.Page("pages/02_organisation.py", title=t("nav_org", lang), icon="🏛️"),
    st.Page("pages/03_process_catalogue.py", title=t("nav_proc", lang), icon="🔄"),
    st.Page("pages/04_delegation.py", title=t("nav_auth", lang), icon="📜"),
    st.Page("pages/05_raci.py", title=t("nav_raci", lang), icon="🧩"),
    st.Page("pages/06_programmes.py", title=t("nav_prog", lang), icon="🎯"),
    st.Page("pages/07_budget_requests.py", title=t("nav_budget", lang), icon="💰"),
    st.Page("pages/08_financial_verification.py", title=t("nav_verify", lang), icon="🔍"),
    st.Page("pages/09_executive_approval.py", title=t("nav_approve", lang), icon="✅"),
    st.Page("pages/10_expenditure_monitoring.py", title=t("nav_monitor", lang), icon="📈"),
    st.Page("pages/11_risk_controls.py", title=t("nav_risk", lang), icon="🛡️"),
    st.Page("pages/12_reports.py", title=t("nav_reports", lang), icon="📄"),
    st.Page("pages/13_administration.py", title=t("nav_admin", lang), icon="⚙️"),
]

nav = st.navigation(pages)
nav.run()
