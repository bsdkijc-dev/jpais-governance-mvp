"""Formatting utilities (Indonesian Rupiah & safe file names)."""
import re
from pathlib import Path
import config


def format_idr(amount: float | int | None) -> str:
    if amount is None:
        return "Rp 0"
    val = float(amount)
    sign = "-" if val < 0 else ""
    abs_val = abs(val)
    formatted = f"{abs_val:,.0f}".replace(",", ".")
    return f"{sign}Rp {formatted}"


def sanitize_filename(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip())
    return clean.strip("._") or "file"


def validate_upload(filename: str, size_bytes: int) -> tuple[bool, str]:
    ext = Path(filename).suffix.lower()
    if ext not in config.ALLOWED_UPLOAD_EXTENSIONS:
        return False, f"File extension '{ext}' is not permitted."
    if size_bytes > config.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        return False, f"File exceeds maximum size of {config.MAX_UPLOAD_SIZE_MB} MB."
    return True, "OK"
