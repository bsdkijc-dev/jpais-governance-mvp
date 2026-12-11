"""Reporting & Authorised Export Service (CSV, XLSX, JSON, PDF)."""
from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

import config
from database.models import (
    AuditLog,
    AuthorityRecord,
    BudgetRequest,
    Programme,
    RaciAssignment,
    Risk,
)
from security.audit import record_audit
from security.permissions import require_permission
from utils.formatting import sanitize_filename


def get_report_dataframe(session: Session, report_name: str) -> pd.DataFrame:
    if report_name == "budget_requests":
        rows = session.query(BudgetRequest).all()
        return pd.DataFrame(
            [
                {
                    "request_code": r.request_code,
                    "title": r.request_title,
                    "requested_amount": r.requested_amount,
                    "funding_source": r.funding_source,
                    "funding_status": r.funding_verification_status,
                    "completeness": r.completeness_status,
                    "financial_status": r.financial_status,
                    "approval_status": r.approval_status,
                    "clearance_status": r.clearance_status,
                }
                for r in rows
            ]
        )
    if report_name == "programmes":
        rows = session.query(Programme).all()
        return pd.DataFrame(
            [
                {
                    "programme_code": p.programme_code,
                    "programme_name": p.programme_name,
                    "status": p.status,
                    "start_date": str(p.start_date),
                    "end_date": str(p.end_date),
                    "expected_outcomes": p.expected_outcomes,
                }
                for p in rows
            ]
        )
    if report_name == "raci_matrix":
        rows = session.query(RaciAssignment).all()
        return pd.DataFrame(
            [
                {
                    "process_id": r.process_id,
                    "division_id": r.division_id,
                    "responsibility_type": r.responsibility_type,
                    "approval_status": r.approval_status,
                }
                for r in rows
            ]
        )
    if report_name == "authority_register":
        rows = session.query(AuthorityRecord).all()
        return pd.DataFrame(
            [
                {
                    "authority_code": a.authority_code,
                    "category": a.authority_category,
                    "level": a.authority_level,
                    "threshold": a.financial_threshold,
                    "status": a.status,
                    "effective_date": str(a.effective_date),
                    "expiry_date": str(a.expiry_date),
                }
                for a in rows
            ]
        )
    if report_name == "risk_register":
        rows = session.query(Risk).all()
        return pd.DataFrame(
            [
                {
                    "risk_code": rk.risk_code,
                    "description": rk.risk_description,
                    "likelihood": rk.likelihood,
                    "impact": rk.impact,
                    "risk_level": rk.risk_level,
                    "status": rk.status,
                }
                for rk in rows
            ]
        )
    if report_name == "audit_trail":
        rows = session.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(500).all()
        return pd.DataFrame(
            [
                {
                    "timestamp": str(al.timestamp),
                    "user_id": al.user_id,
                    "action": al.action,
                    "entity_type": al.entity_type,
                    "entity_id": al.entity_id,
                    "result": al.result,
                    "new_value": al.new_value,
                }
                for al in rows
            ]
        )
    raise ValueError(f"Unknown report '{report_name}'.")


def export_report(
    session: Session,
    *,
    actor_user_id: int,
    actor_role_code: str,
    report_name: str,
    fmt: str,
    output_dir: Path | None = None,
) -> Path:
    require_permission(actor_role_code, "export_reports")
    df = get_report_dataframe(session, report_name)
    target_dir = output_dir or config.EXPORTS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_name = sanitize_filename(f"jpais_{report_name}_{ts}")
    fmt_lower = fmt.lower()

    if fmt_lower == "csv":
        out = target_dir / f"{safe_name}.csv"
        df.to_csv(out, index=False)
    elif fmt_lower == "xlsx":
        out = target_dir / f"{safe_name}.xlsx"
        df.to_excel(out, index=False, engine="openpyxl")
    elif fmt_lower == "json":
        out = target_dir / f"{safe_name}.json"
        out.write_text(json.dumps(df.to_dict(orient="records"), indent=2, default=str), encoding="utf-8")
    elif fmt_lower == "pdf":
        out = target_dir / f"{safe_name}.pdf"
        c = canvas.Canvas(str(out), pagesize=A4)
        width, height = A4
        y = height - 45
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, y, f"JPAIS Governance Report: {report_name.upper()}")
        y -= 18
        c.setFont("Helvetica", 9)
        c.drawString(40, y, f"Generated UTC: {ts} | Records: {len(df)}")
        y -= 20
        for _, row in df.head(40).iterrows():
            line = " | ".join(f"{k}: {v}" for k, v in row.items())[:110]
            c.drawString(40, y, line)
            y -= 14
            if y < 50:
                c.showPage()
                c.setFont("Helvetica", 9)
                y = height - 45
        c.save()
    else:
        raise ValueError(f"Unsupported export format '{fmt}'.")

    record_audit(
        session,
        user_id=actor_user_id,
        action="REPORT_EXPORTED",
        entity_type="Report",
        entity_id=report_name,
        new_value=f"format={fmt_lower}, file={out.name}",
    )
    return out
