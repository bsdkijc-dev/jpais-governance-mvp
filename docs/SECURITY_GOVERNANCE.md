# Security & Data Governance Notes

## Local-First & Data Sovereignty
- All data resides locally in `data/jpais_governance.db` and `exports/` on the authorised workstation.
- Zero external API calls, cloud telemetry, or external LLM transmissions occur during normal operation.

## Separation of Duties & Human-in-Command
- Automated verification scores and red-flag checks are strictly advisory and **cannot** trigger an approval or expenditure clearance.
- `SYSTEM_ADMIN` and `READ_ONLY` are programmatically blocked from executing `approve_budget` or `clear_expenditure`.
- Self-approval (requester == decision-maker) and sole-verifier self-approval are blocked unless a documented compensating control note is recorded.

## Streamlit Session & Authentication Limitations
- **Important**: Application-level login in Streamlit (`st.session_state`) is designed for a single-workstation local MVP. It is **not** a substitute for operating-system user accounts, full-disk encryption (LUKS), host firewall rules, or an enterprise identity provider (SSO/MFA).
- Always bind Streamlit to `127.0.0.1` (`--server.address 127.0.0.1`) and protect the Ubuntu workstation with OS-level authentication and encrypted storage.
