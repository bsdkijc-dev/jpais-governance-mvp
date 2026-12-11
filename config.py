"""Central configuration for JPAIS Governance MVP."""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("JPAIS_DATA_DIR", BASE_DIR / "data"))
DB_PATH = Path(os.environ.get("JPAIS_DB_PATH", DATA_DIR / "jpais_governance.db"))
BACKUP_DIR = DATA_DIR / "backups"
BACKUP_DAILY_DIR = BACKUP_DIR / "daily"
BACKUP_MANUAL_DIR = BACKUP_DIR / "manual"
EXPORTS_DIR = BASE_DIR / "exports"
UPLOADS_DIR = BASE_DIR / "uploads"
REPORTS_DIR = BASE_DIR / "reports"

APP_TITLE = "JPAIS GOVERNANCE MANAGEMENT SYSTEM"
APP_SUBTITLE = "Institutional Governance, Financial Management & Executive Decision Intelligence"
APP_VERSION = "1.0.0"
SCHEMA_VERSION = "1.0.0"

ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".csv", ".xlsx", ".docx", ".txt", ".png", ".jpg", ".jpeg", ".json"}
MAX_UPLOAD_SIZE_MB = 25

# Ensure runtime directories exist
for _d in (DATA_DIR, BACKUP_DAILY_DIR, BACKUP_MANUAL_DIR, EXPORTS_DIR, UPLOADS_DIR, REPORTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)
