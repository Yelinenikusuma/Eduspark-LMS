import re
import secrets
from datetime import datetime
from sqlalchemy.orm import Session


def slugify(text: str, unique_suffix: bool = False) -> str:
    base = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-") or "item"
    if unique_suffix:
        return f"{base}-{secrets.token_hex(3)}"
    return base


def generate_student_code(db: Session) -> str:
    from app.models.auth import StudentProfile

    year = datetime.utcnow().year
    prefix = f"ES-{year}-"
    existing = (
        db.query(StudentProfile.student_code)
        .filter(StudentProfile.student_code.like(f"{prefix}%"))
        .all()
    )
    max_num = 0
    for (code,) in existing:
        if code and code.startswith(prefix):
            tail = code[len(prefix) :]
            if tail.isdigit():
                max_num = max(max_num, int(tail))
    return f"{prefix}{max_num + 1:04d}"


def generate_employee_code(db: Session) -> str:
    from app.models.auth import TeacherProfile

    year = datetime.utcnow().year
    prefix = f"EST-{year}-"
    existing = (
        db.query(TeacherProfile.employee_code)
        .filter(TeacherProfile.employee_code.like(f"{prefix}%"))
        .all()
    )
    max_num = 0
    for (code,) in existing:
        if code and code.startswith(prefix):
            tail = code[len(prefix) :]
            if tail.isdigit():
                max_num = max(max_num, int(tail))
    return f"{prefix}{max_num + 1:03d}"


def generate_certificate_code() -> str:
    year = datetime.utcnow().year
    token = secrets.token_hex(4).upper()
    return f"ES-CERT-{year}-{token}"
