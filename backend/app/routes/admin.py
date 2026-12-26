from datetime import date, datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import (
    get_student_active_batch,
    get_student_active_enrollment,
    require_admin,
)
from app.models.academics import (
    Batch,
    BatchStudent,
    BatchTeacher,
    Category,
    Course,
    CourseEnrollment,
    CourseModule,
    Lesson,
)
from app.models.auth import (
    Role,
    StudentApprovalHistory,
    StudentProfile,
    TeacherApprovalHistory,
    TeacherProfile,
    User,
)
from app.models.career import JobApplication, JobDrive
from app.models.learning import (
    Assignment,
    AssignmentSubmission,
    Attendance,
    ClassSession,
    Quiz,
    QuizAttempt,
)
from app.models.platform import ActivityLog, Announcement, Certificate, SystemSetting
from app.routes.auth import serialize_user
from app.services.audit import log_activity
from app.services.notifications import create_notification
from app.utils.ids import generate_employee_code, generate_student_code, slugify

router = APIRouter(prefix="/admin", tags=["Admin – Kusuma"])


# -------------------- Schemas --------------------
class ReasonPayload(BaseModel):
    reason: Optional[str] = ""


class ApproveStudentPayload(BaseModel):
    batch_id: Optional[int] = None
    student_code: Optional[str] = None
    reason: Optional[str] = "Approved by Kusuma"


class AssignStudentPayload(BaseModel):
    batch_id: int
    reason: Optional[str] = "Batch assignment by Kusuma"


class UserUpdatePayload(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None
    rejection_reason: Optional[str] = None


class CategoryPayload(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: Optional[str] = None
    is_active: bool = True


class BatchPayload(BaseModel):
    batch_number: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=180)
    course_id: int
    teacher_id: int
    start_date: date
    end_date: Optional[date] = None
    max_students: int = Field(60, ge=1, le=500)
    status: str = "active"
    description: Optional[str] = None


class SettingUpdatePayload(BaseModel):
    settings: dict[str, str]


class JobDrivePayload(BaseModel):
    company_name: str
    role_title: str
    location: str = "Hyderabad / Hybrid"
    package_ctc: Optional[str] = None
    job_type: str = "full_time"
    description: str
    required_skills: Optional[str] = None
    eligibility_criteria: Optional[str] = None
    min_attendance_percent: float = 0.0
    min_graduation_year: Optional[int] = None
    deadline: date
    apply_link: Optional[str] = None
    status: str = "published"


class ApplicationStatusPayload(BaseModel):
    status: str
    admin_notes: Optional[str] = None


# -------------------- Helpers --------------------
def _role_id(db: Session, role_name: str) -> int:
    r = db.query(Role).filter(Role.name == role_name).first()
    if not r:
        raise HTTPException(status_code=500, detail=f"Role '{role_name}' missing.")
    return r.id


def _assign_student_to_batch_tx(
    db: Session,
    *,
    student: User,
    batch: Batch,
    admin: User,
    reason: str = "Assigned by admin",
) -> None:
    """Atomically enforce ONE active batch & ONE active course per student."""
    course = db.query(Course).filter(Course.id == batch.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Batch course not found.")
    if course.approval_status != "approved" or not course.is_published:
        raise HTTPException(
            status_code=400,
            detail="Only approved and published courses can receive student enrollments.",
        )

    now = datetime.utcnow()

    # Check capacity if student isn't already active in this batch
    current_bs = get_student_active_batch(db, student.id)
    if not (current_bs and current_bs.batch_id == batch.id):
        active_count = (
            db.query(func.count(BatchStudent.id))
            .filter(BatchStudent.batch_id == batch.id, BatchStudent.is_active == True)  # noqa: E712
            .scalar()
            or 0
        )
        if active_count >= batch.max_students:
            raise HTTPException(
                status_code=400,
                detail=f"Batch {batch.batch_number} has reached max capacity ({batch.max_students}).",
            )

    # Deactivate prior active batch memberships (preserve history!)
    if current_bs and current_bs.batch_id != batch.id:
        current_bs.is_active = False
        current_bs.removed_at = now
        current_bs.notes = f"Transferred to {batch.batch_number}: {reason}"
        db.flush()

    if not current_bs or current_bs.batch_id != batch.id:
        db.add(
            BatchStudent(
                batch_id=batch.id,
                student_id=student.id,
                is_active=True,
                assigned_by=admin.id,
                assigned_at=now,
                notes=reason,
            )
        )

    # Deactivate prior active course enrollment (preserve history!)
    current_ce = get_student_active_enrollment(db, student.id)
    if current_ce and (current_ce.course_id != course.id or current_ce.batch_id != batch.id):
        current_ce.is_active = False
        current_ce.status = "transferred"
        current_ce.ended_at = now
        db.flush()

    if not current_ce or current_ce.course_id != course.id or current_ce.batch_id != batch.id:
        db.add(
            CourseEnrollment(
                student_id=student.id,
                course_id=course.id,
                batch_id=batch.id,
                status="active",
                is_active=True,
                progress_percent=0.0,
                enrolled_at=now,
                assigned_by=admin.id,
            )
        )

    if student.student_profile and not student.student_profile.enrollment_date:
        student.student_profile.enrollment_date = date.today()

    db.add(
        StudentApprovalHistory(
            student_user_id=student.id,
            action="assigned",
            reason=reason,
            batch_id=batch.id,
            course_id=course.id,
            acted_by=admin.id,
        )
    )
    create_notification(
        db,
        user_id=student.id,
        title="Batch & Course Assigned",
        message=f"You have been assigned to {batch.batch_number} – {batch.name} ({course.title}).",
        category="assignment_batch",
        link_url="/student/classes",
    )


# -------------------- Dashboard --------------------
@router.get("/dashboard")
def admin_dashboard(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    student_rid = _role_id(db, "student")
    teacher_rid = _role_id(db, "teacher")

    total_students = db.query(User).filter(User.role_id == student_rid).count()
    total_teachers = db.query(User).filter(User.role_id == teacher_rid).count()
    pending_students = (
        db.query(User).filter(User.role_id == student_rid, User.status == "pending").count()
    )
    pending_teachers = (
        db.query(User).filter(User.role_id == teacher_rid, User.status == "pending").count()
    )
    approved_teachers = (
        db.query(User).filter(User.role_id == teacher_rid, User.status == "approved").count()
    )
    approved_students = (
        db.query(User).filter(User.role_id == student_rid, User.status == "approved").count()
    )
    total_batches = db.query(Batch).count()
    active_batches = db.query(Batch).filter(Batch.status == "active").count()
    total_courses = db.query(Course).count()
    published_courses = db.query(Course).filter(Course.is_published == True).count()  # noqa: E712
    pending_courses = db.query(Course).filter(Course.approval_status == "pending").count()
    total_enrollments = db.query(CourseEnrollment).filter(CourseEnrollment.is_active == True).count()  # noqa: E712
    total_certificates = db.query(Certificate).count()
    open_jobs = db.query(JobDrive).filter(JobDrive.status == "published").count()

    # Student registration trend (grouped by month)
    students_all = db.query(User.created_at).filter(User.role_id == student_rid).all()
    reg_by_month: dict[str, int] = {}
    for (dt,) in students_all:
        key = dt.strftime("%Y-%m") if dt else "Unknown"
        reg_by_month[key] = reg_by_month.get(key, 0) + 1
    registration_chart = [
        {"month": k, "students": v} for k, v in sorted(reg_by_month.items())[-12:]
    ]

    # Batch-wise student chart
    batches = db.query(Batch).order_by(Batch.id.asc()).all()
    batch_chart = []
    for b in batches:
        cnt = (
            db.query(func.count(BatchStudent.id))
            .filter(BatchStudent.batch_id == b.id, BatchStudent.is_active == True)  # noqa: E712
            .scalar()
            or 0
        )
        batch_chart.append(
            {"batch": b.batch_number, "name": b.name, "students": cnt, "capacity": b.max_students}
        )

    # Course enrollment chart
    courses = db.query(Course).all()
    course_chart = []
    for c in courses:
        cnt = (
            db.query(func.count(CourseEnrollment.id))
            .filter(CourseEnrollment.course_id == c.id, CourseEnrollment.is_active == True)  # noqa: E712
            .scalar()
            or 0
        )
        course_chart.append(
            {"course": c.title[:28], "enrollments": cnt, "published": c.is_published}
        )

    # Teacher activity chart
    teachers = (
        db.query(User)
        .filter(User.role_id == teacher_rid, User.status == "approved")
        .all()
    )
    teacher_chart = []
    for t in teachers:
        c_cnt = db.query(Course).filter(Course.teacher_id == t.id).count()
        cl_cnt = db.query(ClassSession).filter(ClassSession.teacher_id == t.id).count()
        a_cnt = db.query(Assignment).filter(Assignment.teacher_id == t.id).count()
        teacher_chart.append(
            {
                "teacher": t.full_name,
                "courses": c_cnt,
                "classes": cl_cnt,
                "assignments": a_cnt,
            }
        )

    recent_registrations = [
        serialize_user(db, u)
        for u in db.query(User)
        .filter(User.role_id.in_([student_rid, teacher_rid]))
        .order_by(User.created_at.desc())
        .limit(8)
        .all()
    ]

    pending_list = [
        serialize_user(db, u)
        for u in db.query(User)
        .filter(User.status == "pending", User.role_id.in_([student_rid, teacher_rid]))
        .order_by(User.created_at.desc())
        .limit(10)
        .all()
    ]

    recent_logs = [
        {
            "id": lg.id,
            "action": lg.action,
            "entity_type": lg.entity_type,
            "details": lg.details,
            "created_at": lg.created_at.isoformat() if lg.created_at else None,
        }
        for lg in db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(10).all()
    ]

    recent_announcements = [
        {
            "id": a.id,
            "title": a.title,
            "message": a.message,
            "audience": a.audience,
            "priority": a.priority,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in db.query(Announcement).order_by(Announcement.created_at.desc()).limit(5).all()
    ]

    return {
        "stats": {
            "total_students": total_students,
            "approved_students": approved_students,
            "total_teachers": total_teachers,
            "pending_students": pending_students,
            "pending_teachers": pending_teachers,
            "approved_teachers": approved_teachers,
            "total_batches": total_batches,
            "active_batches": active_batches,
            "total_courses": total_courses,
            "published_courses": published_courses,
            "pending_courses": pending_courses,
            "total_enrollments": total_enrollments,
            "total_certificates": total_certificates,
            "open_job_drives": open_jobs,
        },
        "charts": {
            "student_registrations": registration_chart,
            "batch_students": batch_chart,
            "course_enrollments": course_chart,
            "teacher_activity": teacher_chart,
        },
        "recent_registrations": recent_registrations,
        "pending_approvals": pending_list,
        "recent_activities": recent_logs,
        "recent_announcements": recent_announcements,
    }


# -------------------- User Management --------------------
@router.get("/users")
def list_users(
    role: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if role:
        r = db.query(Role).filter(Role.name == role).first()
        if r:
            q = q.filter(User.role_id == r.id)
    if status_filter:
        q = q.filter(User.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(User.full_name.ilike(term), User.email.ilike(term), User.phone.ilike(term)))
    total = q.count()
    items = (
        q.order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [serialize_user(db, u) for u in items],
    }


@router.get("/users/{user_id}")
def get_user_detail(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")
    data = serialize_user(db, u)
    if u.role.name == "teacher":
        data["history"] = [
            {
                "id": h.id,
                "action": h.action,
                "reason": h.reason,
                "created_at": h.created_at.isoformat() if h.created_at else None,
            }
            for h in db.query(TeacherApprovalHistory)
            .filter(TeacherApprovalHistory.teacher_user_id == u.id)
            .order_by(TeacherApprovalHistory.created_at.desc())
            .all()
        ]
    elif u.role.name == "student":
        data["history"] = [
            {
                "id": h.id,
                "action": h.action,
                "reason": h.reason,
                "batch_id": h.batch_id,
                "course_id": h.course_id,
                "created_at": h.created_at.isoformat() if h.created_at else None,
            }
            for h in db.query(StudentApprovalHistory)
            .filter(StudentApprovalHistory.student_user_id == u.id)
            .order_by(StudentApprovalHistory.created_at.desc())
            .all()
        ]
        data["enrollment_history"] = [
            {
                "id": ce.id,
                "course_id": ce.course_id,
                "batch_id": ce.batch_id,
                "status": ce.status,
                "is_active": ce.is_active,
                "progress_percent": float(ce.progress_percent or 0),
                "enrolled_at": ce.enrolled_at.isoformat() if ce.enrolled_at else None,
                "ended_at": ce.ended_at.isoformat() if ce.ended_at else None,
            }
            for ce in db.query(CourseEnrollment)
            .filter(CourseEnrollment.student_id == u.id)
            .order_by(CourseEnrollment.enrolled_at.desc())
            .all()
        ]
    return data


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdatePayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")
    if u.role.name == "super_admin" and payload.is_active is False:
        raise HTTPException(status_code=400, detail="Cannot deactivate Super Admin account.")

    if payload.full_name is not None:
        u.full_name = payload.full_name.strip()
    if payload.phone is not None:
        u.phone = payload.phone.strip()
    if payload.status in ("pending", "approved", "rejected", "suspended"):
        u.status = payload.status
        if payload.status == "suspended":
            u.token_version = int(u.token_version or 1) + 1
    if payload.is_active is not None:
        u.is_active = payload.is_active
        if not payload.is_active:
            u.token_version = int(u.token_version or 1) + 1
    if payload.rejection_reason is not None:
        u.rejection_reason = payload.rejection_reason

    log_activity(
        db,
        user_id=admin.id,
        action="user_updated",
        entity_type="user",
        entity_id=u.id,
        details=f"Updated user {u.email} (status={u.status}, active={u.is_active})",
    )
    db.commit()
    return serialize_user(db, u)


# -------------------- Teacher Approvals --------------------
@router.get("/teachers/pending")
def pending_teachers(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rid = _role_id(db, "teacher")
    users = (
        db.query(User)
        .filter(User.role_id == rid, User.status == "pending")
        .order_by(User.created_at.desc())
        .all()
    )
    return [serialize_user(db, u) for u in users]


@router.get("/teachers")
def list_teachers(
    status_filter: Optional[str] = Query(None, alias="status"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rid = _role_id(db, "teacher")
    q = db.query(User).filter(User.role_id == rid)
    if status_filter:
        q = q.filter(User.status == status_filter)
    return [serialize_user(db, u) for u in q.order_by(User.created_at.desc()).all()]


@router.put("/teachers/{teacher_id}/approve")
def approve_teacher(
    teacher_id: int,
    payload: ReasonPayload = ReasonPayload(),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rid = _role_id(db, "teacher")
    t = db.query(User).filter(User.id == teacher_id, User.role_id == rid).first()
    if not t:
        raise HTTPException(status_code=404, detail="Teacher not found.")

    t.status = "approved"
    t.is_active = True
    t.rejection_reason = None
    if t.teacher_profile:
        if not t.teacher_profile.employee_code:
            t.teacher_profile.employee_code = generate_employee_code(db)
        t.teacher_profile.approved_by = admin.id
        t.teacher_profile.approved_at = datetime.utcnow()

    db.add(
        TeacherApprovalHistory(
            teacher_user_id=t.id,
            action="approved",
            reason=payload.reason or "Approved by Kusuma",
            acted_by=admin.id,
        )
    )
    create_notification(
        db,
        user_id=t.id,
        title="Account Approved!",
        message="Your EduSpark teacher account has been approved by Kusuma. You can now sign in.",
        category="teacher_approval",
        link_url="/login",
    )
    log_activity(
        db,
        user_id=admin.id,
        action="teacher_approved",
        entity_type="user",
        entity_id=t.id,
        details=f"Approved teacher {t.email}",
    )
    db.commit()
    return {"message": f"Teacher {t.full_name} approved.", "teacher": serialize_user(db, t)}


@router.put("/teachers/{teacher_id}/reject")
def reject_teacher(
    teacher_id: int,
    payload: ReasonPayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rid = _role_id(db, "teacher")
    t = db.query(User).filter(User.id == teacher_id, User.role_id == rid).first()
    if not t:
        raise HTTPException(status_code=404, detail="Teacher not found.")

    reason = (payload.reason or "Registration did not meet criteria.").strip()
    t.status = "rejected"
    t.rejection_reason = reason
    t.token_version = int(t.token_version or 1) + 1
    db.add(
        TeacherApprovalHistory(
            teacher_user_id=t.id,
            action="rejected",
            reason=reason,
            acted_by=admin.id,
        )
    )
    create_notification(
        db,
        user_id=t.id,
        title="Registration Rejected",
        message=f"Your teacher registration was rejected. Reason: {reason}",
        category="teacher_rejection",
    )
    log_activity(
        db,
        user_id=admin.id,
        action="teacher_rejected",
        entity_type="user",
        entity_id=t.id,
        details=f"Rejected teacher {t.email}: {reason}",
    )
    db.commit()
    return {"message": f"Teacher {t.full_name} rejected.", "teacher": serialize_user(db, t)}


# -------------------- Student Approvals & Assignment --------------------
@router.get("/students/pending")
def pending_students(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rid = _role_id(db, "student")
    users = (
        db.query(User)
        .filter(User.role_id == rid, User.status == "pending")
        .order_by(User.created_at.desc())
        .all()
    )
    return [serialize_user(db, u) for u in users]


@router.put("/students/{student_id}/approve")
def approve_student(
    student_id: int,
    payload: ApproveStudentPayload = ApproveStudentPayload(),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rid = _role_id(db, "student")
    s = db.query(User).filter(User.id == student_id, User.role_id == rid).first()
    if not s:
        raise HTTPException(status_code=404, detail="Student not found.")

    s.status = "approved"
    s.is_active = True
    s.rejection_reason = None

    if s.student_profile:
        if payload.student_code:
            exists = (
                db.query(StudentProfile)
                .filter(
                    StudentProfile.student_code == payload.student_code.strip(),
                    StudentProfile.user_id != s.id,
                )
                .first()
            )
            if exists:
                raise HTTPException(status_code=409, detail="Student ID already assigned.")
            s.student_profile.student_code = payload.student_code.strip()
        elif not s.student_profile.student_code:
            s.student_profile.student_code = generate_student_code(db)
        s.student_profile.approved_by = admin.id
        s.student_profile.approved_at = datetime.utcnow()

    db.add(
        StudentApprovalHistory(
            student_user_id=s.id,
            action="approved",
            reason=payload.reason or "Approved by Kusuma",
            batch_id=payload.batch_id,
            acted_by=admin.id,
        )
    )

    if payload.batch_id:
        batch = db.query(Batch).filter(Batch.id == payload.batch_id).first()
        if not batch:
            raise HTTPException(status_code=404, detail="Selected batch not found.")
        _assign_student_to_batch_tx(
            db,
            student=s,
            batch=batch,
            admin=admin,
            reason=payload.reason or "Initial batch assignment during approval",
        )

    create_notification(
        db,
        user_id=s.id,
        title="Welcome to EduSpark!",
        message=f"Your student account is approved! Student ID: {s.student_profile.student_code if s.student_profile else 'N/A'}.",
        category="student_approval",
        link_url="/student",
    )
    log_activity(
        db,
        user_id=admin.id,
        action="student_approved",
        entity_type="user",
        entity_id=s.id,
        details=f"Approved student {s.email} (code={s.student_profile.student_code if s.student_profile else ''}, batch={payload.batch_id})",
    )
    db.commit()
    return {"message": f"Student {s.full_name} approved.", "student": serialize_user(db, s)}


@router.put("/students/{student_id}/reject")
def reject_student(
    student_id: int,
    payload: ReasonPayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rid = _role_id(db, "student")
    s = db.query(User).filter(User.id == student_id, User.role_id == rid).first()
    if not s:
        raise HTTPException(status_code=404, detail="Student not found.")

    reason = (payload.reason or "Registration rejected.").strip()
    s.status = "rejected"
    s.rejection_reason = reason
    s.token_version = int(s.token_version or 1) + 1
    db.add(
        StudentApprovalHistory(
            student_user_id=s.id,
            action="rejected",
            reason=reason,
            acted_by=admin.id,
        )
    )
    create_notification(
        db,
        user_id=s.id,
        title="Registration Rejected",
        message=f"Your student registration was rejected. Reason: {reason}",
        category="student_rejection",
    )
    log_activity(
        db,
        user_id=admin.id,
        action="student_rejected",
        entity_type="user",
        entity_id=s.id,
        details=f"Rejected student {s.email}: {reason}",
    )
    db.commit()
    return {"message": f"Student {s.full_name} rejected.", "student": serialize_user(db, s)}


@router.put("/students/{student_id}/assign")
def assign_student_batch(
    student_id: int,
    payload: AssignStudentPayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rid = _role_id(db, "student")
    s = db.query(User).filter(User.id == student_id, User.role_id == rid).first()
    if not s:
        raise HTTPException(status_code=404, detail="Student not found.")
    if s.status != "approved":
        raise HTTPException(
            status_code=400, detail="Approve the student before assigning a batch."
        )
    batch = db.query(Batch).filter(Batch.id == payload.batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found.")

    _assign_student_to_batch_tx(
        db,
        student=s,
        batch=batch,
        admin=admin,
        reason=payload.reason or "Assigned by Kusuma",
    )
    log_activity(
        db,
        user_id=admin.id,
        action="student_assigned_batch",
        entity_type="batch",
        entity_id=batch.id,
        details=f"Assigned {s.email} to {batch.batch_number} (course_id={batch.course_id})",
    )
    db.commit()
    return {"message": "Student assigned to batch & course.", "student": serialize_user(db, s)}


# -------------------- Categories --------------------
@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    cats = db.query(Category).order_by(Category.name.asc()).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "slug": c.slug,
            "description": c.description,
            "is_active": c.is_active,
            "course_count": db.query(Course).filter(Course.category_id == c.id).count(),
        }
        for c in cats
    ]


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryPayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if db.query(Category).filter(func.lower(Category.name) == payload.name.strip().lower()).first():
        raise HTTPException(status_code=409, detail="Category already exists.")
    cat = Category(
        name=payload.name.strip(),
        slug=slugify(payload.name),
        description=payload.description,
        is_active=payload.is_active,
    )
    db.add(cat)
    log_activity(
        db,
        user_id=admin.id,
        action="category_created",
        entity_type="category",
        details=f"Created category {cat.name}",
    )
    db.commit()
    db.refresh(cat)
    return {"id": cat.id, "name": cat.name, "slug": cat.slug, "description": cat.description, "is_active": cat.is_active}


@router.put("/categories/{cat_id}")
def update_category(
    cat_id: int,
    payload: CategoryPayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cat = db.query(Category).filter(Category.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found.")
    cat.name = payload.name.strip()
    cat.slug = slugify(payload.name)
    cat.description = payload.description
    cat.is_active = payload.is_active
    db.commit()
    return {"id": cat.id, "name": cat.name, "slug": cat.slug, "description": cat.description, "is_active": cat.is_active}


@router.delete("/categories/{cat_id}")
def delete_category(
    cat_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cat = db.query(Category).filter(Category.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found.")
    db.delete(cat)
    db.commit()
    return {"message": "Category deleted."}


# -------------------- Course Approvals & Listing --------------------
def _serialize_course_summary(db: Session, c: Course) -> dict:
    teacher = db.query(User).filter(User.id == c.teacher_id).first()
    cat = db.query(Category).filter(Category.id == c.category_id).first() if c.category_id else None
    modules_count = db.query(CourseModule).filter(CourseModule.course_id == c.id).count()
    lessons_count = db.query(Lesson).filter(Lesson.course_id == c.id).count()
    enroll_count = (
        db.query(CourseEnrollment)
        .filter(CourseEnrollment.course_id == c.id, CourseEnrollment.is_active == True)  # noqa: E712
        .count()
    )
    return {
        "id": c.id,
        "title": c.title,
        "slug": c.slug,
        "description": c.description,
        "thumbnail_url": c.thumbnail_url,
        "category_id": c.category_id,
        "category_name": cat.name if cat else None,
        "teacher_id": c.teacher_id,
        "teacher_name": teacher.full_name if teacher else None,
        "level": c.level,
        "language": c.language,
        "duration_weeks": c.duration_weeks,
        "duration_hours": c.duration_hours,
        "learning_objectives": c.learning_objectives,
        "prerequisites": c.prerequisites,
        "is_free": c.is_free,
        "price": float(c.price or 0),
        "approval_status": c.approval_status,
        "rejection_reason": c.rejection_reason,
        "is_published": c.is_published,
        "modules_count": modules_count,
        "lessons_count": lessons_count,
        "enrollments_count": enroll_count,
        "submitted_at": c.submitted_at.isoformat() if c.submitted_at else None,
        "approved_at": c.approved_at.isoformat() if c.approved_at else None,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


@router.get("/courses")
def list_all_courses(
    approval_status: Optional[str] = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Course)
    if approval_status:
        q = q.filter(Course.approval_status == approval_status)
    return [_serialize_course_summary(db, c) for c in q.order_by(Course.created_at.desc()).all()]


@router.get("/courses/pending")
def pending_courses(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    courses = (
        db.query(Course)
        .filter(Course.approval_status == "pending")
        .order_by(Course.submitted_at.desc())
        .all()
    )
    return [_serialize_course_summary(db, c) for c in courses]


@router.put("/courses/{course_id}/approve")
def approve_course(
    course_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    c = db.query(Course).filter(Course.id == course_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Course not found.")
    c.approval_status = "approved"
    c.is_published = True
    c.rejection_reason = None
    c.approved_by = admin.id
    c.approved_at = datetime.utcnow()
    create_notification(
        db,
        user_id=c.teacher_id,
        title="Course Approved & Published",
        message=f"Your course '{c.title}' was approved and published by Kusuma.",
        category="course_approval",
        link_url="/teacher/courses",
    )
    log_activity(
        db,
        user_id=admin.id,
        action="course_approved",
        entity_type="course",
        entity_id=c.id,
        details=f"Approved course: {c.title}",
    )
    db.commit()
    return {"message": f"Course '{c.title}' approved and published.", "course": _serialize_course_summary(db, c)}


@router.put("/courses/{course_id}/reject")
def reject_course(
    course_id: int,
    payload: ReasonPayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    c = db.query(Course).filter(Course.id == course_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Course not found.")
    reason = (payload.reason or "Needs curriculum revisions.").strip()
    c.approval_status = "rejected"
    c.is_published = False
    c.rejection_reason = reason
    create_notification(
        db,
        user_id=c.teacher_id,
        title="Course Revisions Requested",
        message=f"Course '{c.title}' was rejected. Reason: {reason}",
        category="course_rejection",
        link_url="/teacher/courses",
    )
    log_activity(
        db,
        user_id=admin.id,
        action="course_rejected",
        entity_type="course",
        entity_id=c.id,
        details=f"Rejected course {c.title}: {reason}",
    )
    db.commit()
    return {"message": f"Course '{c.title}' rejected.", "course": _serialize_course_summary(db, c)}


# -------------------- Batch Management --------------------
def _serialize_batch(db: Session, b: Batch) -> dict:
    c = db.query(Course).filter(Course.id == b.course_id).first()
    t = db.query(User).filter(User.id == b.teacher_id).first()
    students_count = (
        db.query(BatchStudent)
        .filter(BatchStudent.batch_id == b.id, BatchStudent.is_active == True)  # noqa: E712
        .count()
    )
    return {
        "id": b.id,
        "batch_number": b.batch_number,
        "name": b.name,
        "course_id": b.course_id,
        "course_title": c.title if c else None,
        "teacher_id": b.teacher_id,
        "teacher_name": t.full_name if t else None,
        "start_date": b.start_date.isoformat() if b.start_date else None,
        "end_date": b.end_date.isoformat() if b.end_date else None,
        "max_students": b.max_students,
        "students_count": students_count,
        "status": b.status,
        "description": b.description,
        "created_at": b.created_at.isoformat() if b.created_at else None,
    }


@router.get("/batches")
def list_batches(
    status_filter: Optional[str] = Query(None, alias="status"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Batch)
    if status_filter:
        q = q.filter(Batch.status == status_filter)
    return [_serialize_batch(db, b) for b in q.order_by(Batch.id.desc()).all()]


@router.post("/batches", status_code=status.HTTP_201_CREATED)
def create_batch(
    payload: BatchPayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if db.query(Batch).filter(Batch.batch_number == payload.batch_number.strip()).first():
        raise HTTPException(status_code=409, detail="Batch number already exists.")
    course = db.query(Course).filter(Course.id == payload.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    teacher = db.query(User).filter(User.id == payload.teacher_id).first()
    if not teacher or teacher.role.name != "teacher" or teacher.status != "approved":
        raise HTTPException(status_code=400, detail="Assigned teacher must be an approved teacher.")

    b = Batch(
        batch_number=payload.batch_number.strip(),
        name=payload.name.strip(),
        course_id=course.id,
        teacher_id=teacher.id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        max_students=payload.max_students,
        status=payload.status,
        description=payload.description,
    )
    db.add(b)
    db.flush()
    db.add(BatchTeacher(batch_id=b.id, teacher_id=teacher.id, is_primary=True))
    create_notification(
        db,
        user_id=teacher.id,
        title="New Batch Assigned",
        message=f"You have been assigned to {b.batch_number} – {b.name} ({course.title}).",
        category="batch",
        link_url="/teacher/batches",
    )
    log_activity(
        db,
        user_id=admin.id,
        action="batch_created",
        entity_type="batch",
        entity_id=b.id,
        details=f"Created {b.batch_number} – {b.name}",
    )
    db.commit()
    db.refresh(b)
    return _serialize_batch(db, b)


@router.put("/batches/{batch_id}")
def update_batch(
    batch_id: int,
    payload: BatchPayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    b = db.query(Batch).filter(Batch.id == batch_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Batch not found.")
    b.batch_number = payload.batch_number.strip()
    b.name = payload.name.strip()
    b.course_id = payload.course_id
    b.teacher_id = payload.teacher_id
    b.start_date = payload.start_date
    b.end_date = payload.end_date
    b.max_students = payload.max_students
    b.status = payload.status
    b.description = payload.description
    if not db.query(BatchTeacher).filter(BatchTeacher.batch_id == b.id, BatchTeacher.teacher_id == b.teacher_id).first():
        db.add(BatchTeacher(batch_id=b.id, teacher_id=b.teacher_id, is_primary=True))
    db.commit()
    return _serialize_batch(db, b)


@router.delete("/batches/{batch_id}")
def delete_batch(
    batch_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found.")

    active_students = (
        db.query(BatchStudent)
        .filter(BatchStudent.batch_id == batch_id, BatchStudent.is_active == True)
        .count()
    )
    if active_students:
        raise HTTPException(
            status_code=409,
            detail="Remove all active students before deleting this batch.",
        )

    log_activity(
        db,
        user_id=admin.id,
        action="batch_deleted",
        entity_type="batch",
        entity_id=batch.id,
        details=f"Deleted batch {batch.batch_number} – {batch.name}",
    )
    db.delete(batch)
    db.commit()
    return {"message": "Batch deleted."}


@router.get("/batches/{batch_id}/students")
def batch_students(
    batch_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    b = db.query(Batch).filter(Batch.id == batch_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Batch not found.")
    rows = (
        db.query(BatchStudent)
        .filter(BatchStudent.batch_id == batch_id, BatchStudent.is_active == True)  # noqa: E712
        .all()
    )
    students = []
    for row in rows:
        u = db.query(User).filter(User.id == row.student_id).first()
        if u:
            s_data = serialize_user(db, u)
            s_data["assigned_at"] = row.assigned_at.isoformat() if row.assigned_at else None
            students.append(s_data)
    return {"batch": _serialize_batch(db, b), "students": students}


@router.delete("/batches/{batch_id}/students/{student_id}")
def remove_student_from_batch(
    batch_id: int,
    student_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    bs = (
        db.query(BatchStudent)
        .filter(
            BatchStudent.batch_id == batch_id,
            BatchStudent.student_id == student_id,
            BatchStudent.is_active == True,  # noqa: E712
        )
        .first()
    )
    if not bs:
        raise HTTPException(status_code=404, detail="Active batch enrollment not found.")
    now = datetime.utcnow()
    bs.is_active = False
    bs.removed_at = now
    bs.notes = "Removed from batch by Kusuma (history retained)."
    ce = get_student_active_enrollment(db, student_id)
    if ce and ce.batch_id == batch_id:
        ce.is_active = False
        ce.status = "dropped"
        ce.ended_at = now
    log_activity(
        db,
        user_id=admin.id,
        action="student_removed_batch",
        entity_type="batch",
        entity_id=batch_id,
        details=f"Removed student_id={student_id} from batch_id={batch_id}",
    )
    db.commit()
    return {"message": "Student removed from batch; history preserved."}


# -------------------- Admin Overview Lists --------------------
@router.get("/classes")
def admin_classes(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(ClassSession).order_by(ClassSession.created_at.desc()).limit(100).all()
    out = []
    for cl in rows:
        t = db.query(User).filter(User.id == cl.teacher_id).first()
        c = db.query(Course).filter(Course.id == cl.course_id).first()
        b = db.query(Batch).filter(Batch.id == cl.batch_id).first() if cl.batch_id else None
        out.append(
            {
                "id": cl.id,
                "title": cl.title,
                "class_type": cl.class_type,
                "status": cl.status,
                "teacher_name": t.full_name if t else None,
                "course_title": c.title if c else None,
                "batch_number": b.batch_number if b else None,
                "scheduled_at": cl.scheduled_at.isoformat() if cl.scheduled_at else None,
                "duration_minutes": cl.duration_minutes,
                "meeting_link": cl.meeting_link,
                "video_url": cl.video_url,
            }
        )
    return out


@router.get("/attendance")
def admin_attendance(
    batch_id: Optional[int] = None,
    attendance_date: Optional[date] = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Attendance)
    if batch_id:
        q = q.filter(Attendance.batch_id == batch_id)
    if attendance_date:
        q = q.filter(Attendance.attendance_date == attendance_date)
    rows = q.order_by(Attendance.attendance_date.desc()).limit(200).all()
    out = []
    for a in rows:
        s = db.query(User).filter(User.id == a.student_id).first()
        b = db.query(Batch).filter(Batch.id == a.batch_id).first()
        out.append(
            {
                "id": a.id,
                "batch_number": b.batch_number if b else None,
                "student_name": s.full_name if s else None,
                "student_code": s.student_profile.student_code if (s and s.student_profile) else None,
                "attendance_date": a.attendance_date.isoformat(),
                "status": a.status,
                "remarks": a.remarks,
            }
        )
    return out


@router.get("/assignments")
def admin_assignments(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(Assignment).order_by(Assignment.created_at.desc()).limit(100).all()
    out = []
    for a in rows:
        c = db.query(Course).filter(Course.id == a.course_id).first()
        t = db.query(User).filter(User.id == a.teacher_id).first()
        b = db.query(Batch).filter(Batch.id == a.batch_id).first() if a.batch_id else None
        sub_cnt = db.query(AssignmentSubmission).filter(AssignmentSubmission.assignment_id == a.id).count()
        out.append(
            {
                "id": a.id,
                "title": a.title,
                "course_title": c.title if c else None,
                "batch_number": b.batch_number if b else None,
                "teacher_name": t.full_name if t else None,
                "due_date": a.due_date.isoformat() if a.due_date else None,
                "max_marks": a.max_marks,
                "status": a.status,
                "submissions_count": sub_cnt,
            }
        )
    return out


@router.get("/examinations")
def admin_examinations(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(Quiz).order_by(Quiz.created_at.desc()).all()
    out = []
    for q in rows:
        c = db.query(Course).filter(Course.id == q.course_id).first()
        t = db.query(User).filter(User.id == q.teacher_id).first()
        att_cnt = db.query(QuizAttempt).filter(QuizAttempt.quiz_id == q.id).count()
        out.append(
            {
                "id": q.id,
                "title": q.title,
                "quiz_type": q.quiz_type,
                "course_title": c.title if c else None,
                "teacher_name": t.full_name if t else None,
                "duration_minutes": q.duration_minutes,
                "total_marks": q.total_marks,
                "passing_marks": q.passing_marks,
                "attempts_count": att_cnt,
                "is_published": q.is_published,
            }
        )
    return out


# -------------------- Admin Job Drives --------------------
@router.get("/job-drives")
def admin_job_drives(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    drives = db.query(JobDrive).order_by(JobDrive.created_at.desc()).all()
    out = []
    for d in drives:
        cnt = db.query(JobApplication).filter(JobApplication.job_drive_id == d.id).count()
        out.append(
            {
                "id": d.id,
                "company_name": d.company_name,
                "role_title": d.role_title,
                "location": d.location,
                "package_ctc": d.package_ctc,
                "job_type": d.job_type,
                "description": d.description,
                "required_skills": d.required_skills,
                "eligibility_criteria": d.eligibility_criteria,
                "min_attendance_percent": float(d.min_attendance_percent or 0),
                "min_graduation_year": d.min_graduation_year,
                "deadline": d.deadline.isoformat() if d.deadline else None,
                "apply_link": d.apply_link,
                "status": d.status,
                "applications_count": cnt,
            }
        )
    return out


@router.post("/job-drives", status_code=status.HTTP_201_CREATED)
def create_job_drive(
    payload: JobDrivePayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    drive = JobDrive(
        **payload.model_dump(),
        created_by=admin.id,
    )
    db.add(drive)
    log_activity(
        db,
        user_id=admin.id,
        action="job_drive_created",
        entity_type="job_drive",
        details=f"{drive.company_name} – {drive.role_title}",
    )
    db.commit()
    db.refresh(drive)
    return {"id": drive.id, "message": "Job drive created.", "company_name": drive.company_name}


@router.get("/job-drives/{drive_id}/applications")
def job_drive_applications(
    drive_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    apps = (
        db.query(JobApplication)
        .filter(JobApplication.job_drive_id == drive_id)
        .order_by(JobApplication.applied_at.desc())
        .all()
    )
    out = []
    for a in apps:
        s = db.query(User).filter(User.id == a.student_id).first()
        out.append(
            {
                "id": a.id,
                "student_id": a.student_id,
                "student_name": s.full_name if s else None,
                "student_email": s.email if s else None,
                "student_code": s.student_profile.student_code if (s and s.student_profile) else None,
                "resume_id": a.resume_id,
                "resume_url": a.resume_url,
                "cover_note": a.cover_note,
                "status": a.status,
                "admin_notes": a.admin_notes,
                "applied_at": a.applied_at.isoformat() if a.applied_at else None,
            }
        )
    return out


@router.put("/job-applications/{app_id}")
def update_job_application(
    app_id: int,
    payload: ApplicationStatusPayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    a = db.query(JobApplication).filter(JobApplication.id == app_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Application not found.")
    a.status = payload.status
    a.admin_notes = payload.admin_notes
    create_notification(
        db,
        user_id=a.student_id,
        title="Job Application Updated",
        message=f"Your application status is now: {payload.status.upper()}.",
        category="job_drive",
        link_url="/student/jobs",
    )
    db.commit()
    return {"message": "Application updated.", "status": a.status}


# -------------------- Activity Logs & Settings --------------------
@router.get("/activity-logs")
def get_activity_logs(
    limit: int = Query(100, ge=1, le=500),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()
    out = []
    for lg in logs:
        u = db.query(User).filter(User.id == lg.user_id).first() if lg.user_id else None
        out.append(
            {
                "id": lg.id,
                "user_name": u.full_name if u else "System",
                "user_role": u.role.name if (u and u.role) else "system",
                "action": lg.action,
                "entity_type": lg.entity_type,
                "entity_id": lg.entity_id,
                "details": lg.details,
                "ip_address": lg.ip_address,
                "created_at": lg.created_at.isoformat() if lg.created_at else None,
            }
        )
    return out


@router.get("/settings")
def get_settings(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(SystemSetting).order_by(SystemSetting.setting_key.asc()).all()
    return [
        {
            "key": r.setting_key,
            "value": r.setting_value,
            "description": r.description,
        }
        for r in rows
    ]


@router.put("/settings")
def update_settings(
    payload: SettingUpdatePayload,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    for k, v in payload.settings.items():
        row = db.query(SystemSetting).filter(SystemSetting.setting_key == k).first()
        if row:
            row.setting_value = v
            row.updated_by = admin.id
        else:
            db.add(SystemSetting(setting_key=k, setting_value=v, updated_by=admin.id))
    log_activity(
        db,
        user_id=admin.id,
        action="settings_updated",
        entity_type="system_setting",
        details=f"Updated {len(payload.settings)} settings",
    )
    db.commit()
    return {"message": "Settings saved."}
