from datetime import date, datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import (
    get_student_active_batch,
    get_student_active_enrollment,
    require_student,
)
from app.models.academics import (
    Batch,
    Course,
    CourseEnrollment,
    CourseModule,
    Lesson,
    LessonProgress,
)
from app.models.auth import User
from app.models.career import JobApplication, JobDrive, Resume
from app.models.learning import (
    Assignment,
    AssignmentSubmission,
    Attendance,
    ClassSchedule,
    ClassSession,
    Quiz,
    QuizAttempt,
    StudyMaterial,
)
from app.models.platform import Certificate, Notification
from app.services.notifications import create_notification
from app.services.pdf_service import build_resume_pdf

router = APIRouter(prefix="/student", tags=["Student"])


class LessonCompletePayload(BaseModel):
    lesson_id: int
    is_completed: bool = True
    watched_seconds: int = 0


class SubmissionPayload(BaseModel):
    assignment_id: int
    submission_text: Optional[str] = None
    file_url: Optional[str] = None
    file_name: Optional[str] = None


class ResumePayload(BaseModel):
    title: str = "My Resume"
    template: str = "executive"
    data_json: dict


class JobApplyPayload(BaseModel):
    job_drive_id: int
    resume_id: Optional[int] = None
    resume_url: Optional[str] = None
    cover_note: Optional[str] = None


def _recalc_enrollment_progress(db: Session, student_id: int, course_id: int) -> float:
    total = db.query(Lesson).filter(Lesson.course_id == course_id).count()
    if total == 0:
        return 0.0
    done = (
        db.query(LessonProgress)
        .filter(
            LessonProgress.student_id == student_id,
            LessonProgress.course_id == course_id,
            LessonProgress.is_completed == True,  # noqa: E712
        )
        .count()
    )
    pct = round((done / total) * 100, 2)
    ce = (
        db.query(CourseEnrollment)
        .filter(
            CourseEnrollment.student_id == student_id,
            CourseEnrollment.course_id == course_id,
            CourseEnrollment.is_active == True,  # noqa: E712
        )
        .first()
    )
    if ce:
        ce.progress_percent = pct
        if pct >= 100.0 and not ce.completed_at:
            ce.completed_at = datetime.utcnow()
    return pct


def _attendance_summary(db: Session, student_id: int, batch_id: int | None) -> dict:
    q = db.query(Attendance).filter(Attendance.student_id == student_id)
    if batch_id:
        q = q.filter(Attendance.batch_id == batch_id)
    rows = q.all()
    total = len(rows)
    present = sum(1 for r in rows if r.status == "present")
    late = sum(1 for r in rows if r.status == "late")
    absent = sum(1 for r in rows if r.status == "absent")
    excused = sum(1 for r in rows if r.status == "excused")
    pct = round(((present + late) / total) * 100, 1) if total else 0.0
    return {
        "total_days": total,
        "present": present,
        "late": late,
        "absent": absent,
        "excused": excused,
        "percentage": pct,
    }


@router.get("/dashboard")
def student_dashboard(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    bs = get_student_active_batch(db, student.id)
    ce = get_student_active_enrollment(db, student.id)
    sp = student.student_profile

    batch_info = None
    course_info = None
    teacher_info = None
    batch_id = bs.batch_id if bs else None
    course_id = ce.course_id if ce else None

    if bs:
        b = db.query(Batch).filter(Batch.id == bs.batch_id).first()
        if b:
            batch_info = {"id": b.id, "batch_number": b.batch_number, "name": b.name}
            t = db.query(User).filter(User.id == b.teacher_id).first()
            if t:
                teacher_info = {"id": t.id, "full_name": t.full_name, "email": t.email}
    if ce:
        c = db.query(Course).filter(Course.id == ce.course_id).first()
        if c:
            course_info = {
                "id": c.id,
                "title": c.title,
                "progress_percent": float(ce.progress_percent or 0),
                "level": c.level,
            }

    total_lessons = db.query(Lesson).filter(Lesson.course_id == course_id).count() if course_id else 0
    completed_lessons = (
        db.query(LessonProgress)
        .filter(
            LessonProgress.student_id == student.id,
            LessonProgress.course_id == course_id,
            LessonProgress.is_completed == True,  # noqa: E712
        )
        .count()
        if course_id
        else 0
    )

    pending_assignments = 0
    today_classes = []
    upcoming_exams = []
    if course_id:
        all_asg = (
            db.query(Assignment)
            .filter(
                Assignment.course_id == course_id,
                Assignment.status == "active",
                (Assignment.batch_id == None) | (Assignment.batch_id == batch_id),  # noqa: E711
            )
            .all()
        )
        submitted_ids = {
            r[0]
            for r in db.query(AssignmentSubmission.assignment_id)
            .filter(AssignmentSubmission.student_id == student.id)
            .all()
        }
        pending_assignments = sum(1 for a in all_asg if a.id not in submitted_ids)

        cls_rows = (
            db.query(ClassSession)
            .filter(
                ClassSession.course_id == course_id,
                (ClassSession.batch_id == None) | (ClassSession.batch_id == batch_id),  # noqa: E711
            )
            .order_by(ClassSession.scheduled_at.desc(), ClassSession.created_at.desc())
            .limit(5)
            .all()
        )
        today_classes = [
            {
                "id": cl.id,
                "title": cl.title,
                "class_type": cl.class_type,
                "status": cl.status,
                "scheduled_at": cl.scheduled_at.isoformat() if cl.scheduled_at else None,
                "meeting_link": cl.meeting_link,
                "video_url": cl.video_url,
                "duration_minutes": cl.duration_minutes,
            }
            for cl in cls_rows
        ]

        quizzes = (
            db.query(Quiz)
            .filter(
                Quiz.course_id == course_id,
                Quiz.is_published == True,  # noqa: E712
                (Quiz.batch_id == None) | (Quiz.batch_id == batch_id),  # noqa: E711
            )
            .order_by(Quiz.scheduled_at.asc(), Quiz.created_at.desc())
            .limit(5)
            .all()
        )
        upcoming_exams = [
            {
                "id": q.id,
                "title": q.title,
                "quiz_type": q.quiz_type,
                "duration_minutes": q.duration_minutes,
                "total_marks": q.total_marks,
                "scheduled_at": q.scheduled_at.isoformat() if q.scheduled_at else None,
            }
            for q in quizzes
        ]

    att = _attendance_summary(db, student.id, batch_id)
    notifs = [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in db.query(Notification)
        .filter(Notification.user_id == student.id)
        .order_by(Notification.created_at.desc())
        .limit(6)
        .all()
    ]

    return {
        "student": {
            "id": student.id,
            "full_name": student.full_name,
            "student_code": sp.student_code if sp else None,
            "total_points": sp.total_points if sp else 0,
            "batch": batch_info,
            "course": course_info,
            "teacher": teacher_info,
        },
        "stats": {
            "completed_lessons": completed_lessons,
            "total_lessons": total_lessons,
            "progress_percent": float(ce.progress_percent) if ce else 0.0,
            "pending_assignments": pending_assignments,
            "attendance_percent": att["percentage"],
            "upcoming_exams": len(upcoming_exams),
            "certificates_count": db.query(Certificate).filter(Certificate.student_id == student.id).count(),
        },
        "today_classes": today_classes,
        "upcoming_exams": upcoming_exams,
        "recent_notifications": notifs,
    }


@router.get("/my-course")
def my_course(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ce = get_student_active_enrollment(db, student.id)
    if not ce:
        return {"enrolled": False, "message": "You have not been assigned to a batch/course yet."}
    c = db.query(Course).filter(Course.id == ce.course_id).first()
    b = db.query(Batch).filter(Batch.id == ce.batch_id).first()
    t = db.query(User).filter(User.id == b.teacher_id).first() if b else None

    prog_map = {
        lp.lesson_id: lp
        for lp in db.query(LessonProgress)
        .filter(LessonProgress.student_id == student.id, LessonProgress.course_id == c.id)
        .all()
    }
    modules = []
    for m in c.modules:
        modules.append(
            {
                "id": m.id,
                "title": m.title,
                "description": m.description,
                "lessons": [
                    {
                        "id": ls.id,
                        "title": ls.title,
                        "description": ls.description,
                        "lesson_type": ls.lesson_type,
                        "video_url": ls.video_url,
                        "duration_minutes": ls.duration_minutes,
                        "content": ls.content,
                        "is_completed": bool(prog_map[ls.id].is_completed) if ls.id in prog_map else False,
                        "watched_seconds": prog_map[ls.id].watched_seconds if ls.id in prog_map else 0,
                    }
                    for ls in m.lessons
                ],
            }
        )
    return {
        "enrolled": True,
        "batch": {"id": b.id, "batch_number": b.batch_number, "name": b.name} if b else None,
        "teacher": {"id": t.id, "full_name": t.full_name} if t else None,
        "course": {
            "id": c.id,
            "title": c.title,
            "description": c.description,
            "level": c.level,
            "language": c.language,
            "duration_weeks": c.duration_weeks,
            "progress_percent": float(ce.progress_percent or 0),
            "modules": modules,
        },
    }


@router.post("/lessons/progress")
def update_lesson_progress(
    payload: LessonCompletePayload,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ce = get_student_active_enrollment(db, student.id)
    if not ce:
        raise HTTPException(status_code=403, detail="No active course enrollment.")
    lesson = db.query(Lesson).filter(Lesson.id == payload.lesson_id).first()
    if not lesson or lesson.course_id != ce.course_id:
        raise HTTPException(
            status_code=403, detail="You can only track lessons in your assigned course."
        )
    lp = (
        db.query(LessonProgress)
        .filter(LessonProgress.student_id == student.id, LessonProgress.lesson_id == lesson.id)
        .first()
    )
    now = datetime.utcnow()
    if lp:
        lp.is_completed = payload.is_completed
        lp.watched_seconds = max(lp.watched_seconds, payload.watched_seconds)
        lp.last_watched_at = now
        if payload.is_completed and not lp.completed_at:
            lp.completed_at = now
    else:
        db.add(
            LessonProgress(
                student_id=student.id,
                course_id=ce.course_id,
                lesson_id=lesson.id,
                is_completed=payload.is_completed,
                watched_seconds=payload.watched_seconds,
                last_watched_at=now,
                completed_at=now if payload.is_completed else None,
            )
        )
    db.flush()
    pct = _recalc_enrollment_progress(db, student.id, ce.course_id)
    db.commit()
    return {"message": "Progress updated.", "progress_percent": pct}


@router.get("/classes")
def student_classes(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ce = get_student_active_enrollment(db, student.id)
    if not ce:
        return {"classes": [], "schedules": []}
    rows = (
        db.query(ClassSession)
        .filter(
            ClassSession.course_id == ce.course_id,
            (ClassSession.batch_id == None) | (ClassSession.batch_id == ce.batch_id),  # noqa: E711
        )
        .order_by(ClassSession.scheduled_at.desc(), ClassSession.created_at.desc())
        .all()
    )
    schedules = (
        db.query(ClassSchedule)
        .filter(ClassSchedule.batch_id == ce.batch_id, ClassSchedule.is_active == True)  # noqa: E712
        .all()
    )
    return {
        "classes": [
            {
                "id": cl.id,
                "title": cl.title,
                "description": cl.description,
                "class_type": cl.class_type,
                "video_url": cl.video_url,
                "meeting_link": cl.meeting_link,
                "scheduled_at": cl.scheduled_at.isoformat() if cl.scheduled_at else None,
                "duration_minutes": cl.duration_minutes,
                "status": cl.status,
            }
            for cl in rows
        ],
        "schedules": [
            {
                "id": s.id,
                "title": s.title,
                "day_of_week": s.day_of_week,
                "start_time": s.start_time.strftime("%H:%M") if s.start_time else None,
                "end_time": s.end_time.strftime("%H:%M") if s.end_time else None,
                "meeting_link": s.meeting_link,
                "room_or_mode": s.room_or_mode,
            }
            for s in schedules
        ],
    }


@router.get("/notes")
def student_notes(
    subject: Optional[str] = None,
    search: Optional[str] = None,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ce = get_student_active_enrollment(db, student.id)
    if not ce:
        return []
    q = db.query(StudyMaterial).filter(
        StudyMaterial.course_id == ce.course_id,
        (StudyMaterial.batch_id == None) | (StudyMaterial.batch_id == ce.batch_id),  # noqa: E711
    )
    if subject:
        q = q.filter(StudyMaterial.subject == subject)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter((StudyMaterial.title.ilike(term)) | (StudyMaterial.subject.ilike(term)))
    rows = q.order_by(StudyMaterial.created_at.desc()).all()
    return [
        {
            "id": m.id,
            "title": m.title,
            "subject": m.subject,
            "description": m.description,
            "file_url": m.file_url,
            "file_name": m.file_name,
            "file_type": m.file_type,
            "file_size_bytes": m.file_size_bytes,
            "download_count": m.download_count,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in rows
    ]


@router.post("/notes/{material_id}/download")
def track_note_download(
    material_id: int,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ce = get_student_active_enrollment(db, student.id)
    m = db.query(StudyMaterial).filter(StudyMaterial.id == material_id).first()
    if not m or not ce or m.course_id != ce.course_id:
        raise HTTPException(status_code=403, detail="Unauthorized access to this note.")
    m.download_count = int(m.download_count or 0) + 1
    db.commit()
    return {"file_url": m.file_url, "download_count": m.download_count}


@router.get("/assignments")
def student_assignments(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ce = get_student_active_enrollment(db, student.id)
    if not ce:
        return []
    rows = (
        db.query(Assignment)
        .filter(
            Assignment.course_id == ce.course_id,
            Assignment.status != "draft",
            (Assignment.batch_id == None) | (Assignment.batch_id == ce.batch_id),  # noqa: E711
        )
        .order_by(Assignment.due_date.desc())
        .all()
    )
    subs = {
        s.assignment_id: s
        for s in db.query(AssignmentSubmission)
        .filter(AssignmentSubmission.student_id == student.id)
        .all()
    }
    out = []
    for a in rows:
        sub = subs.get(a.id)
        out.append(
            {
                "id": a.id,
                "title": a.title,
                "description": a.description,
                "due_date": a.due_date.isoformat() if a.due_date else None,
                "max_marks": a.max_marks,
                "attachment_url": a.attachment_url,
                "attachment_name": a.attachment_name,
                "status": a.status,
                "submission": {
                    "id": sub.id,
                    "submission_text": sub.submission_text,
                    "file_url": sub.file_url,
                    "file_name": sub.file_name,
                    "status": sub.status,
                    "marks": float(sub.marks) if sub.marks is not None else None,
                    "feedback": sub.feedback,
                    "submitted_at": sub.submitted_at.isoformat() if sub.submitted_at else None,
                }
                if sub
                else None,
            }
        )
    return out


@router.post("/submissions", status_code=status.HTTP_201_CREATED)
def submit_assignment(
    payload: SubmissionPayload,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ce = get_student_active_enrollment(db, student.id)
    asg = db.query(Assignment).filter(Assignment.id == payload.assignment_id).first()
    if not asg or not ce or asg.course_id != ce.course_id:
        raise HTTPException(
            status_code=403, detail="You can only submit assignments for your assigned course."
        )
    if asg.batch_id and asg.batch_id != ce.batch_id:
        raise HTTPException(status_code=403, detail="This assignment belongs to another batch.")

    existing = (
        db.query(AssignmentSubmission)
        .filter(
            AssignmentSubmission.assignment_id == asg.id,
            AssignmentSubmission.student_id == student.id,
        )
        .first()
    )
    if existing:
        existing.submission_text = payload.submission_text
        existing.file_url = payload.file_url or existing.file_url
        existing.file_name = payload.file_name or existing.file_name
        existing.status = "submitted"
        existing.submitted_at = datetime.utcnow()
        sub = existing
    else:
        sub = AssignmentSubmission(
            assignment_id=asg.id,
            student_id=student.id,
            submission_text=payload.submission_text,
            file_url=payload.file_url,
            file_name=payload.file_name,
            status="submitted",
        )
        db.add(sub)
    create_notification(
        db,
        user_id=asg.teacher_id,
        title="New Assignment Submission",
        message=f"{student.full_name} submitted '{asg.title}'.",
        category="submission",
        link_url="/teacher/submissions",
    )
    db.commit()
    db.refresh(sub)
    return {"id": sub.id, "message": "Assignment submitted successfully.", "status": sub.status}


@router.get("/attendance")
def student_attendance(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    bs = get_student_active_batch(db, student.id)
    batch_id = bs.batch_id if bs else None
    summary = _attendance_summary(db, student.id, batch_id)
    rows = (
        db.query(Attendance)
        .filter(Attendance.student_id == student.id)
        .order_by(Attendance.attendance_date.desc())
        .all()
    )
    return {
        "summary": summary,
        "records": [
            {
                "id": r.id,
                "attendance_date": r.attendance_date.isoformat(),
                "status": r.status,
                "remarks": r.remarks,
            }
            for r in rows
        ],
    }


@router.get("/resume")
def get_my_resumes(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Resume)
        .filter(Resume.student_id == student.id)
        .order_by(Resume.updated_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "title": r.title,
            "template": r.template,
            "data_json": r.data_json,
            "is_primary": r.is_primary,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
        for r in rows
    ]


@router.post("/resume", status_code=status.HTTP_201_CREATED)
def save_resume(
    payload: ResumePayload,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(Resume)
        .filter(Resume.student_id == student.id, Resume.is_primary == True)  # noqa: E712
        .first()
    )
    if existing:
        existing.title = payload.title
        existing.template = payload.template
        existing.data_json = payload.data_json
        r = existing
    else:
        r = Resume(
            student_id=student.id,
            title=payload.title,
            template=payload.template,
            data_json=payload.data_json,
            is_primary=True,
        )
        db.add(r)
    db.commit()
    db.refresh(r)
    return {"id": r.id, "title": r.title, "template": r.template, "message": "Resume saved."}


@router.get("/resume/{resume_id}/pdf")
def download_resume_pdf(
    resume_id: int,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    r = db.query(Resume).filter(Resume.id == resume_id, Resume.student_id == student.id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Resume not found.")
    pdf_bytes = build_resume_pdf(student_name=student.full_name, data=r.data_json or {})
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="EduSpark_Resume_{student.id}.pdf"'},
    )


@router.get("/job-drives")
def student_job_drives(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    bs = get_student_active_batch(db, student.id)
    att = _attendance_summary(db, student.id, bs.batch_id if bs else None)
    grad_year = student.student_profile.graduation_year if student.student_profile else None

    drives = (
        db.query(JobDrive)
        .filter(JobDrive.status == "published")
        .order_by(JobDrive.deadline.asc())
        .all()
    )
    apps = {
        a.job_drive_id: a
        for a in db.query(JobApplication).filter(JobApplication.student_id == student.id).all()
    }
    out = []
    for d in drives:
        eligible = True
        reasons = []
        if d.min_attendance_percent and att["percentage"] < float(d.min_attendance_percent):
            eligible = False
            reasons.append(f"Minimum attendance {d.min_attendance_percent}% required (yours: {att['percentage']}%)")
        if d.min_graduation_year and grad_year and grad_year < d.min_graduation_year:
            eligible = False
            reasons.append(f"Graduation year >= {d.min_graduation_year} required")
        if d.deadline and d.deadline < date.today():
            eligible = False
            reasons.append("Application deadline has passed")
        app = apps.get(d.id)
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
                "eligible": eligible,
                "ineligibility_reasons": reasons,
                "application": {
                    "id": app.id,
                    "status": app.status,
                    "applied_at": app.applied_at.isoformat() if app.applied_at else None,
                }
                if app
                else None,
            }
        )
    return out


@router.post("/job-applications", status_code=status.HTTP_201_CREATED)
def apply_job_drive(
    payload: JobApplyPayload,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    drive = (
        db.query(JobDrive)
        .filter(JobDrive.id == payload.job_drive_id, JobDrive.status == "published")
        .first()
    )
    if not drive:
        raise HTTPException(status_code=404, detail="Job drive not found or closed.")
    if drive.deadline and drive.deadline < date.today():
        raise HTTPException(status_code=400, detail="Application deadline has passed.")
    if (
        db.query(JobApplication)
        .filter(JobApplication.job_drive_id == drive.id, JobApplication.student_id == student.id)
        .first()
    ):
        raise HTTPException(status_code=409, detail="You have already applied to this job drive.")

    app = JobApplication(
        job_drive_id=drive.id,
        student_id=student.id,
        resume_id=payload.resume_id,
        resume_url=payload.resume_url,
        cover_note=payload.cover_note,
        status="applied",
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    return {"id": app.id, "message": f"Applied to {drive.company_name} – {drive.role_title}.", "status": app.status}


@router.get("/certificates")
def student_certificates(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Certificate)
        .filter(Certificate.student_id == student.id)
        .order_by(Certificate.issued_at.desc())
        .all()
    )
    out = []
    for cert in rows:
        c = db.query(Course).filter(Course.id == cert.course_id).first()
        b = db.query(Batch).filter(Batch.id == cert.batch_id).first() if cert.batch_id else None
        out.append(
            {
                "id": cert.id,
                "certificate_code": cert.certificate_code,
                "course_title": c.title if c else None,
                "batch_number": b.batch_number if b else None,
                "grade": cert.grade,
                "completion_percent": float(cert.completion_percent or 100),
                "issued_at": cert.issued_at.isoformat() if cert.issued_at else None,
            }
        )
    ce = get_student_active_enrollment(db, student.id)
    eligible = bool(ce and float(ce.progress_percent or 0) >= 100.0)
    return {
        "certificates": out,
        "current_progress": float(ce.progress_percent) if ce else 0.0,
        "eligible_for_certificate": eligible,
        "current_course_id": ce.course_id if ce else None,
    }
