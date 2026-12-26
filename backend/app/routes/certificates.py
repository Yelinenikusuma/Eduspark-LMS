from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user, require_admin
from app.models.academics import Batch, Course, CourseEnrollment
from app.models.auth import User
from app.models.platform import Certificate
from app.services.notifications import create_notification
from app.services.pdf_service import build_certificate_pdf
from app.utils.ids import generate_certificate_code

router = APIRouter(prefix="/certificates", tags=["Certificates"])


class IssueCertificatePayload(BaseModel):
    student_id: int
    course_id: int
    grade: str = "Distinction"


@router.get("")
def list_all_certificates(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(Certificate).order_by(Certificate.issued_at.desc()).all()
    out = []
    for cert in rows:
        s = db.query(User).filter(User.id == cert.student_id).first()
        c = db.query(Course).filter(Course.id == cert.course_id).first()
        b = db.query(Batch).filter(Batch.id == cert.batch_id).first() if cert.batch_id else None
        out.append(
            {
                "id": cert.id,
                "certificate_code": cert.certificate_code,
                "student_id": cert.student_id,
                "student_name": s.full_name if s else None,
                "student_code": s.student_profile.student_code if (s and s.student_profile) else None,
                "course_title": c.title if c else None,
                "batch_number": b.batch_number if b else None,
                "grade": cert.grade,
                "completion_percent": float(cert.completion_percent or 100),
                "issued_at": cert.issued_at.isoformat() if cert.issued_at else None,
            }
        )
    return out


@router.post("/issue", status_code=status.HTTP_201_CREATED)
def issue_certificate(
    payload: IssueCertificatePayload,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    is_admin = user.role.name == "super_admin"
    if not is_admin and user.id != payload.student_id:
        raise HTTPException(status_code=403, detail="Unauthorized to issue this certificate.")

    existing = (
        db.query(Certificate)
        .filter(
            Certificate.student_id == payload.student_id,
            Certificate.course_id == payload.course_id,
        )
        .first()
    )
    if existing:
        return {
            "id": existing.id,
            "certificate_code": existing.certificate_code,
            "message": "Certificate already issued.",
        }

    ce = (
        db.query(CourseEnrollment)
        .filter(
            CourseEnrollment.student_id == payload.student_id,
            CourseEnrollment.course_id == payload.course_id,
        )
        .order_by(CourseEnrollment.enrolled_at.desc())
        .first()
    )
    progress = float(ce.progress_percent or 0) if ce else 0.0
    if not is_admin and progress < 100.0:
        raise HTTPException(
            status_code=400,
            detail=f"Course must be 100% completed to generate a certificate (current: {progress}%).",
        )

    cert = Certificate(
        certificate_code=generate_certificate_code(),
        student_id=payload.student_id,
        course_id=payload.course_id,
        batch_id=ce.batch_id if ce else None,
        grade=payload.grade if is_admin else "Pass",
        completion_percent=max(progress, 100.0 if is_admin else progress),
        issued_by=user.id if is_admin else None,
        issued_at=datetime.utcnow(),
    )
    db.add(cert)
    if ce:
        ce.status = "completed"
        if not ce.completed_at:
            ce.completed_at = datetime.utcnow()
    create_notification(
        db,
        user_id=payload.student_id,
        title="Certificate Issued!",
        message=f"Congratulations! Your EduSpark certificate ({cert.certificate_code}) is ready to download.",
        category="certificate",
        link_url="/student/certificates",
    )
    db.commit()
    db.refresh(cert)
    return {
        "id": cert.id,
        "certificate_code": cert.certificate_code,
        "message": "Certificate issued successfully.",
    }


@router.get("/verify/{code}")
def verify_certificate(code: str, db: Session = Depends(get_db)):
    cert = db.query(Certificate).filter(Certificate.certificate_code == code.strip().upper()).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate ID not found.")
    s = db.query(User).filter(User.id == cert.student_id).first()
    c = db.query(Course).filter(Course.id == cert.course_id).first()
    b = db.query(Batch).filter(Batch.id == cert.batch_id).first() if cert.batch_id else None
    return {
        "valid": True,
        "certificate_code": cert.certificate_code,
        "student_name": s.full_name if s else None,
        "student_code": s.student_profile.student_code if (s and s.student_profile) else None,
        "course_title": c.title if c else None,
        "batch_number": b.batch_number if b else None,
        "grade": cert.grade,
        "issued_at": cert.issued_at.isoformat() if cert.issued_at else None,
    }


@router.get("/{certificate_id}/pdf")
def download_certificate_pdf(
    certificate_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cert = db.query(Certificate).filter(Certificate.id == certificate_id).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found.")
    if user.role.name == "student" and cert.student_id != user.id:
        raise HTTPException(status_code=403, detail="Unauthorized certificate access.")
    s = db.query(User).filter(User.id == cert.student_id).first()
    c = db.query(Course).filter(Course.id == cert.course_id).first()
    b = db.query(Batch).filter(Batch.id == cert.batch_id).first() if cert.batch_id else None
    pdf = build_certificate_pdf(
        certificate_code=cert.certificate_code,
        student_name=s.full_name if s else "Student",
        student_code=s.student_profile.student_code if (s and s.student_profile) else None,
        course_title=c.title if c else "EduSpark Program",
        batch_label=f"{b.batch_number} – {b.name}" if b else None,
        grade=cert.grade,
        issued_at=cert.issued_at or datetime.utcnow(),
    )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{cert.certificate_code}.pdf"'
        },
    )
