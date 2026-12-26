from datetime import datetime
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_admin
from app.models.academics import Batch, BatchStudent, Course, CourseEnrollment
from app.models.auth import Role, User
from app.models.career import JobApplication, JobDrive
from app.models.learning import Attendance
from app.models.platform import Certificate
from app.services.excel_service import build_report_excel
from app.services.pdf_service import build_report_pdf

router = APIRouter(prefix="/admin/reports", tags=["Reports & Analytics"])


def _build_dataset(db: Session, report_type: str) -> tuple[str, list[str], list[list]]:
    if report_type == "batches":
        headers = ["Batch #", "Batch Name", "Course", "Teacher", "Students", "Capacity", "Status"]
        rows = []
        for b in db.query(Batch).all():
            c = db.query(Course).filter(Course.id == b.course_id).first()
            t = db.query(User).filter(User.id == b.teacher_id).first()
            cnt = db.query(BatchStudent).filter(BatchStudent.batch_id == b.id, BatchStudent.is_active == True).count()  # noqa: E712
            rows.append([b.batch_number, b.name, c.title if c else "", t.full_name if t else "", cnt, b.max_students, b.status])
        return "Batch-wise Student Report", headers, rows

    if report_type == "attendance":
        headers = ["Student", "Batch #", "Date", "Status", "Remarks"]
        rows = []
        for a in db.query(Attendance).order_by(Attendance.attendance_date.desc()).limit(500).all():
            s = db.query(User).filter(User.id == a.student_id).first()
            b = db.query(Batch).filter(Batch.id == a.batch_id).first()
            rows.append([s.full_name if s else "", b.batch_number if b else "", a.attendance_date.isoformat(), a.status, a.remarks or ""])
        return "Attendance Report", headers, rows

    if report_type == "placements":
        headers = ["Company", "Role", "Location", "Package", "Deadline", "Applications", "Status"]
        rows = []
        for d in db.query(JobDrive).order_by(JobDrive.deadline.desc()).all():
            cnt = db.query(JobApplication).filter(JobApplication.job_drive_id == d.id).count()
            rows.append([d.company_name, d.role_title, d.location, d.package_ctc or "", d.deadline.isoformat(), cnt, d.status])
        return "Placement & Job Drives Report", headers, rows

    if report_type == "courses":
        headers = ["Course Title", "Teacher", "Level", "Approval", "Published", "Active Enrollments"]
        rows = []
        for c in db.query(Course).all():
            t = db.query(User).filter(User.id == c.teacher_id).first()
            cnt = db.query(CourseEnrollment).filter(CourseEnrollment.course_id == c.id, CourseEnrollment.is_active == True).count()  # noqa: E712
            rows.append([c.title, t.full_name if t else "", c.level, c.approval_status, "Yes" if c.is_published else "No", cnt])
        return "Course Enrollment Report", headers, rows

    # default: users
    headers = ["Name", "Email", "Role", "Status", "Active", "Registered"]
    rows = []
    for u in db.query(User).order_by(User.created_at.desc()).all():
        rows.append([u.full_name, u.email, u.role.name if u.role else "", u.status, "Yes" if u.is_active else "No", u.created_at.strftime("%Y-%m-%d") if u.created_at else ""])
    return "Users Registration Report", headers, rows


@router.get("")
def get_admin_reports(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    student_rid = db.query(Role.id).filter(Role.name == "student").scalar()
    teacher_rid = db.query(Role.id).filter(Role.name == "teacher").scalar()
    att_total = db.query(Attendance).count()
    att_present = db.query(Attendance).filter(Attendance.status.in_(["present", "late"])).count()
    avg_progress = db.query(func.avg(CourseEnrollment.progress_percent)).scalar() or 0.0

    return {
        "summary": {
            "total_users": db.query(User).count(),
            "students": db.query(User).filter(User.role_id == student_rid).count() if student_rid else 0,
            "teachers": db.query(User).filter(User.role_id == teacher_rid).count() if teacher_rid else 0,
            "batches": db.query(Batch).count(),
            "courses": db.query(Course).count(),
            "enrollments": db.query(CourseEnrollment).filter(CourseEnrollment.is_active == True).count(),  # noqa: E712
            "certificates": db.query(Certificate).count(),
            "job_drives": db.query(JobDrive).count(),
            "job_applications": db.query(JobApplication).count(),
            "overall_attendance_percent": round((att_present / att_total) * 100, 1) if att_total else 0.0,
            "avg_course_completion": round(float(avg_progress), 1),
        },
        "datasets": {
            key: {"title": t, "headers": h, "rows": r[:50]}
            for key in ("users", "batches", "courses", "attendance", "placements")
            for t, h, r in [_build_dataset(db, key)]
        },
    }


@router.get("/export")
def export_report(
    report_type: str = Query("users"),
    fmt: str = Query("excel"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    title, headers, rows = _build_dataset(db, report_type)
    if fmt.lower() == "pdf":
        data = build_report_pdf(
            title=title,
            subtitle=f"Generated on {datetime.utcnow().strftime('%d %b %Y %H:%M UTC')} by Kusuma (Super Admin)",
            headers=headers,
            rows=rows,
        )
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="EduSpark_{report_type}.pdf"'},
        )
    data = build_report_excel(title=title, headers=headers, rows=rows)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="EduSpark_{report_type}.xlsx"'},
    )
