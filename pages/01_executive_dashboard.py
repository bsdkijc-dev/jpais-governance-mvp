"""Module 1: Executive Overview."""
import pandas as pd
import plotly.express as px
import streamlit as st

from database.connection import get_db
from services.budget_service import list_budget_requests
from services.monitoring_service import get_executive_metrics
from utils.formatting import format_idr
from utils.ui_helpers import require_login

require_login()
st.title("📊 Executive Dashboard")
st.caption("All financial categories (Requested, Recommended, Approved, Committed, Actual) are strictly separated.")

with get_db() as session:
    metrics = get_executive_metrics(session)
    requests = list_budget_requests(session)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Programmes", metrics["total_programmes"])
c2.metric("Activities", metrics["total_activities"])
c3.metric("Budget Requests", metrics["total_requests"])
c4.metric("Pending Reviews", metrics["pending_reviews"])
c5.metric("Pending Decisions", metrics["pending_decisions"])

st.divider()
f1, f2, f3, f4, f5 = st.columns(5)
f1.metric("Requested Total", format_idr(metrics["total_requested"]))
f2.metric("Recommended Total", format_idr(metrics["total_recommended"]))
f3.metric("Approved Budgets", format_idr(metrics["total_approved"]))
f4.metric("Cleared / Committed", format_idr(metrics["total_committed"]))
f5.metric("Actual Expenditure", format_idr(metrics["total_actual_expenditure"]))

r1, r2, r3 = st.columns(3)
r1.metric("Remaining Approved Allocation", format_idr(metrics["remaining_approved_allocation"]))
r2.metric("Outstanding Conditions", metrics["outstanding_conditions"])
r3.metric("High/Critical Open Risks", metrics["critical_risks"])

st.divider()
col_left, col_right = st.columns(2)
with col_left:
    fin_df = pd.DataFrame(
        {
            "Category": ["Requested", "Recommended", "Approved", "Committed", "Actual"],
            "Amount (IDR)": [
                metrics["total_requested"],
                metrics["total_recommended"],
                metrics["total_approved"],
                metrics["total_committed"],
                metrics["total_actual_expenditure"],
            ],
        }
    )
    fig = px.bar(fin_df, x="Category", y="Amount (IDR)", title="Financial Pipeline Comparison (IDR)", text_auto=True)
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    if requests:
        status_df = pd.DataFrame([{"Status": r.approval_status} for r in requests]).value_counts().reset_index(name="Count")
        fig2 = px.pie(status_df, names="Status", values="Count", title="Budget Requests by Approval Status")
        st.plotly_chart(fig2, use_container_width=True)
