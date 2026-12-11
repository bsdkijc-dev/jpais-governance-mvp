# JPAIS Governance Management System — MVP v1.0

**Institutional Governance, Financial Management & Executive Decision Intelligence**  
Local-First Modular Governance Application for Judicial Policy and AI System (JPAIS).

## Architecture Overview
- **Presentation Layer**: Streamlit 13-module dashboard (`app.py`, `pages/01_...` to `pages/13_...`)
- **Application Layer**: Modular services (`services/`) separating business logic from UI
- **Validation Layer**: Budget arithmetic, duplicate detection, RACI rules, delegation of authority, and financial controls (`validation/`)
- **Data Access & Database Layer**: SQLAlchemy ORM + local SQLite (`data/jpais_governance.db`) with 20 relational tables
- **Security & Audit Layer**: Argon2id password hashing, explicit 8-role RBAC, and immutable `audit_logs` (`security/`)

## Prerequisites (Dell Precision 7540 — Ubuntu Desktop)
- Python 3.11+ (`python3-venv` recommended on Ubuntu/Debian)
- Local storage only (no internet connection, paid APIs, or cloud services required after installation)

## Installation & Launch

```bash
cd JPAIS_GOVERNANCE_MVP
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m database.seed
python -m pytest tests/ -v
streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open `http://127.0.0.1:8501` in a local browser. Do not bind to `0.0.0.0` or expose to the public internet.

## Synthetic Pilot Dataset
Running `python -m database.seed` populates a clearly labeled `[SYNTHETIC]` pilot dataset:
- 10 proposed divisions (`D01`–`D10`, status `PROPOSED`)
- 20 synthetic processes + RACI assignments
- 10 synthetic programmes & 20 synthetic activities
- 30 synthetic budget requests & 100 synthetic budget items
- 20 synthetic risks & 10 controls
- 8 synthetic pilot user accounts (a unique pilot password is generated or read from `JPAIS_PILOT_PASSWORD`)
