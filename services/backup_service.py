"""Database Backup, Integrity Verification, and Safe Restore Service."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

import config


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def create_backup(
    source_db: Path | None = None,
    backup_dir: Path | None = None,
    mode: str = "manual",
) -> dict:
    src = Path(source_db or config.DB_PATH)
    if not src.exists():
        raise FileNotFoundError(f"Source database not found: {src}")

    dest_dir = Path(backup_dir) if backup_dir else (config.BACKUP_DAILY_DIR if mode == "daily" else config.BACKUP_MANUAL_DIR)
    dest_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    dest_file = dest_dir / f"jpais_governance_backup_{ts}.db"

    with sqlite3.connect(src) as src_conn, sqlite3.connect(dest_file) as dst_conn:
        src_conn.backup(dst_conn)

    integrity_ok = verify_sqlite_integrity(dest_file)
    checksum = _sha256_file(dest_file)

    log_entry = {
        "timestamp_utc": ts,
        "mode": mode,
        "source": str(src),
        "backup_file": str(dest_file),
        "sha256": checksum,
        "integrity_ok": integrity_ok,
        "size_bytes": dest_file.stat().st_size,
    }
    log_path = dest_dir.parent / "backup_log.jsonl"
    with log_path.open("a", encoding="utf-8") as lf:
        lf.write(json.dumps(log_entry) + "\n")

    return log_entry


def verify_sqlite_integrity(db_path: Path) -> bool:
    with sqlite3.connect(db_path) as conn:
        res = conn.execute("PRAGMA integrity_check;").fetchone()
        return bool(res and res[0] == "ok")


def restore_backup_to_target(backup_file: Path, target_db: Path) -> dict:
    """Restore a backup into a separate target database path (never silently overwrite live DB)."""
    if not backup_file.exists():
        raise FileNotFoundError(f"Backup file not found: {backup_file}")
    if not verify_sqlite_integrity(backup_file):
        raise ValueError("Backup file failed SQLite integrity_check.")

    target_db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(backup_file) as src_conn, sqlite3.connect(target_db) as dst_conn:
        src_conn.backup(dst_conn)

    ok = verify_sqlite_integrity(target_db)
    return {"restored_to": str(target_db), "integrity_ok": ok}


def list_backups() -> list[dict]:
    files = sorted(list(config.BACKUP_MANUAL_DIR.glob("*.db")) + list(config.BACKUP_DAILY_DIR.glob("*.db")), reverse=True)
    return [
        {
            "filename": f.name,
            "path": str(f),
            "size_kb": round(f.stat().st_size / 1024, 2),
        }
        for f in files
    ]
