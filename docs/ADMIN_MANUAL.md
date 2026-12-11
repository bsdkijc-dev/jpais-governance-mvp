# JPAIS Governance MVP — Administrator Manual

## Database & Schema Management
- **Location**: `data/jpais_governance.db` (file permissions restricted to `0o600` where supported by the OS).
- **Schema Versioning**: Tracked in `system_settings` (`schema_version = 1.0.0`). `database/migrations/schema_manager.py` creates missing tables safely without dropping or overwriting existing records.

## User & Role Administration
- Roles are defined in `roles` (`SYSTEM_ADMIN`, `EXECUTIVE_LEADERSHIP`, `FINANCE_REVIEWER`, `PROGRAMME_MANAGER`, `DIVISION_USER`, `LEGAL_COMPLIANCE_REVIEWER`, `INTERNAL_OVERSIGHT`, `READ_ONLY`).
- `SYSTEM_ADMIN` can manage users, divisions, backups, and view audit logs, but **cannot** approve budgets or clear expenditures.
- Passwords are hashed using Argon2id (`argon2-cffi`). Minimum length: 8 characters.

## Backup & Recovery Procedures
1. **Create Backup**: Open **13. Administration -> Backup & Recovery** and click **Create Manual SQLite Backup**. This uses SQLite's online `Connection.backup()` API, runs `PRAGMA integrity_check`, computes a SHA-256 checksum, and appends to `data/backups/backup_log.jsonl`.
2. **Test Restore**: Use **Test Restore to Separate Verification DB** to restore into `data/backups/verified_restore_test.db` without touching the live database.
3. **Production Recovery**: Stop Streamlit, copy the verified backup over `data/jpais_governance.db` manually at the OS level, verify `chmod 600 data/jpais_governance.db`, and restart Streamlit.
