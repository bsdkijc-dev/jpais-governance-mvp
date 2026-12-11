"""Module 13: Administration, Audit Trail & Backup/Recovery."""
from pathlib import Path
import pandas as pd
import streamlit as st

import config
from database.connection import get_db
from database.migrations.schema_manager import get_schema_info
from database.models import Role, User
from security.audit import list_audit_logs, record_audit
from security.authentication import hash_password, set_user_active_status
from services.backup_service import create_backup, list_backups, restore_backup_to_target
from utils.ui_helpers import require_login, user_can

user = require_login()
st.title("⚙️ Administration, Audit & Backup")

tab_audit, tab_backup, tab_users = st.tabs(["Audit Trail", "Backup & Recovery", "User Management"])

with tab_audit:
    if user_can("view_audit"):
        with get_db() as session:
            logs = list_audit_logs(session, limit=200)
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Timestamp": str(l.timestamp),
                        "User ID": l.user_id,
                        "Action": l.action,
                        "Entity": f"{l.entity_type}:{l.entity_id}",
                        "Result": l.result,
                        "Details": l.new_value,
                    }
                    for l in logs
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Audit trail viewing requires SYSTEM_ADMIN, EXECUTIVE_LEADERSHIP, or INTERNAL_OVERSIGHT role.")

with tab_backup:
    info = get_schema_info()
    st.markdown(f"**Schema Version:** `{info['schema_version']}` | **Tables:** {info['table_count']}")
    if user_can("manage_backups"):
        if st.button("Create Manual SQLite Backup"):
            try:
                res = create_backup(mode="manual")
                with get_db() as session:
                    record_audit(
                        session,
                        user_id=user["id"],
                        action="MANUAL_BACKUP_CREATED",
                        entity_type="Database",
                        entity_id="jpais_governance",
                        new_value=res["backup_file"],
                    )
                st.success(f"Backup created & verified (integrity_ok={res['integrity_ok']}): {Path(res['backup_file']).name}")
            except Exception as exc:
                st.error(str(exc))

        backups = list_backups()
        if backups:
            st.dataframe(pd.DataFrame(backups), use_container_width=True, hide_index=True)
            b_opts = {b["filename"]: b["path"] for b in backups}
            sel_b = st.selectbox("Select Backup to Test-Restore (to separate copy)", list(b_opts.keys()))
            if st.button("Test Restore to Separate Verification DB"):
                try:
                    test_target = config.DATA_DIR / "backups" / "verified_restore_test.db"
                    rres = restore_backup_to_target(Path(b_opts[sel_b]), test_target)
                    st.success(f"Restored to separate copy ({rres['restored_to']}), integrity_ok={rres['integrity_ok']}")
                except Exception as exc:
                    st.error(str(exc))
    else:
        st.info("Backup operations require SYSTEM_ADMIN role.")

with tab_users:
    if user_can("manage_users"):
        with get_db() as session:
            users = session.query(User).all()
            roles = session.query(Role).all()
            user_rows = [
                {
                    "ID": u.id,
                    "Username": u.username,
                    "Full Name": u.full_name,
                    "Role ID": u.role_id,
                    "Active": u.active,
                    "Last Login": str(u.last_login or "Never"),
                }
                for u in users
            ]
        st.dataframe(pd.DataFrame(user_rows), use_container_width=True, hide_index=True)

        with st.expander("Create New User"):
            role_opts = {r.role_code: r.id for r in roles}
            with st.form("create_user_form"):
                u_name = st.text_input("Username")
                u_full = st.text_input("Full Name")
                u_role = st.selectbox("Role", list(role_opts.keys()))
                u_pw = st.text_input("Initial Password (min 8 chars)", type="password")
                if st.form_submit_button("Create User"):
                    try:
                        with get_db() as session:
                            new_u = User(
                                username=u_name.strip(),
                                password_hash=hash_password(u_pw),
                                full_name=u_full.strip(),
                                role_id=role_opts[u_role],
                                active=True,
                            )
                            session.add(new_u)
                            session.flush()
                            record_audit(
                                session,
                                user_id=user["id"],
                                action="USER_CREATED",
                                entity_type="User",
                                entity_id=str(new_u.id),
                                new_value=f"{new_u.username} ({u_role})",
                            )
                        st.success(f"User '{u_name}' created.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
    else:
        st.info("User management requires SYSTEM_ADMIN role.")
