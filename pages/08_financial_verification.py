"""Module 8: Financial Verification."""
import pandas as pd
import streamlit as st

from database.connection import get_db
from services.budget_service import get_budget_request, list_budget_requests
from services.financial_review_service import (
    ALLOWED_REVIEW_TYPES,
    record_financial_review,
    run_automated_verification,
)
from utils.formatting import format_idr
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("🔍 Financial Verification")

with get_db() as session:
    requests = list_budget_requests(session)

if not requests:
    st.info("No budget requests available.")
    st.stop()

req_opts = {f"{r.request_code} - {r.request_title} ({format_idr(r.requested_amount)})": r.id for r in requests}
sel = st.selectbox("Select Budget Request to Verify", list(req_opts.keys()))
req_id = req_opts[sel]

with get_db() as session:
    req = get_budget_request(session, req_id)
    verification = run_automated_verification(session, req_id)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Requested Amount", format_idr(req.requested_amount))
c2.metric("Recomputed Total", format_idr(verification["recomputed_total"]))
c3.metric("Evaluation Score (Info Only)", f"{verification['evaluation_score']}/100")
c4.metric("Completeness", "COMPLETE" if verification["completeness_ok"] else "ISSUES FOUND")

if verification["findings"]:
    st.subheader("Automated Verification Findings & Red Flags")
    st.dataframe(pd.DataFrame(verification["findings"]), use_container_width=True, hide_index=True)
else:
    st.success("No automated verification issues detected.")

if req.reviews:
    st.subheader("Recorded Reviews")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Type": rv.review_type,
                    "Recommendation": rv.recommendation,
                    "Assessment": rv.assessment,
                    "Findings": rv.findings,
                    "Reviewed At": str(rv.reviewed_at),
                }
                for rv in req.reviews
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )

if user_can("review_budget"):
    with st.expander("Record Human Financial Review"):
        with st.form("review_form"):
            r_type = st.selectbox("Review Type", sorted(ALLOWED_REVIEW_TYPES))
            r_rec = st.selectbox("Recommendation", ["RECOMMEND_APPROVAL", "CONDITIONAL", "RETURN_FOR_REVISION", "DO_NOT_RECOMMEND"])
            r_ass = st.text_area("Assessment")
            r_find = st.text_area("Findings")
            if st.form_submit_button("Save Financial Review"):
                try:
                    with get_db() as session:
                        record_financial_review(
                            session,
                            actor_user_id=user["id"],
                            actor_role_code=user["role_code"],
                            budget_request_id=req_id,
                            review_type=r_type,
                            assessment=r_ass,
                            findings=r_find,
                            recommendation=r_rec,
                        )
                    st.success("Financial review recorded.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
