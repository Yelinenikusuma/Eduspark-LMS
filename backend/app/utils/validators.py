import re
from pathlib import Path

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[+\d\s\-()]{7,20}$")

ALLOWED_MATERIAL_EXTS = {
    ".pdf",
    ".ppt",
    ".pptx",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".txt",
    ".csv",
    ".zip",
}
ALLOWED_VIDEO_EXTS = {".mp4", ".webm", ".mov", ".mkv"}
ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_SUBMISSION_EXTS = ALLOWED_MATERIAL_EXTS | ALLOWED_IMAGE_EXTS | {".py", ".java", ".js", ".sql", ".html", ".css"}


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_RE.match(email.strip()))


def is_valid_phone(phone: str | None) -> bool:
    if not phone:
        return True
    return bool(PHONE_RE.match(phone.strip()))


def validate_filename_ext(filename: str, allowed: set[str]) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in allowed:
        raise ValueError(
            f"Unsupported file type '{ext or 'unknown'}'. Allowed: {', '.join(sorted(allowed))}"
        )
    return ext


def safe_filename(filename: str) -> str:
    name = Path(filename or "file").name
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", name)
    return cleaned[:180] or "file"
