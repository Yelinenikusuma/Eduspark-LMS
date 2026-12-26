from datetime import date, datetime, time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_teacher, teacher_owns_batch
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
from app.models.auth import User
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
from app.services.audit import log_activity
from app.services.notifications import create_notification, notify_admins, notify_users
from app.utils.ids import slugify

router = APIRouter(prefix="/teacher", tags=["Teacher"])


# -------------------- Schemas --------------------
class CourseCreatePayload(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=10)
    category_id: Optional[int] = None
    thumbnail_url: Optional[str] = None
    level: str = "beginner"
    language: str = "English"
    duration_weeks: int = 12
    duration_hours: int = 120
    learning_objectives: Optional[str] = None
    prerequisites: Optional[str] = None
    is_free: bool = True
    price: float = 0.0


class ModulePayload(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None
    sort_order: int = 1


class LessonPayload(BaseModel):
    course_id: int
    module_id: int
    title: str = Field(..., min_length=2, max_length=220)
    description: Optional[str] = None
    lesson_type: str = "video"
    video_url: Optional[str] = None
    duration_minutes: int = 45
    content: Optional[str] = None
    sort_order: int = 1
    is_preview: bool = False


class MaterialPayload(BaseModel):
    course_id: int
    module_id: Optional[int] = None
    batch_id: Optional[int] = None
    title: str
    subject: str = "General"
    description: Optional[str] = None
    file_url: str
    file_name: str
    file_type: str = "PDF"
    file_size_bytes: int = 0


class ClassPayload(BaseModel):
    course_id: int
    module_id: Optional[int] = None
    lesson_id: Optional[int] = None
    batch_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    class_type: str = "recorded"
    video_url: Optional[str] = None
    meeting_link: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    duration_minutes: int = 60
    status: str = "scheduled"


class SchedulePayload(BaseModel):
    batch_id: int
    title: str
    day_of_week: str
    start_time: time
    end_time: time
    meeting_link: Optional[str] = None
    room_or_mode: str = "Online Live"


class AssignmentPayload(BaseModel):
    course_id: int
    module_id: Optional[int] = None
    batch_id: Optional[int] = None
    title: str
    description: str
    due_date: datetime
    max_marks: int = 100
    attachment_url: Optional[str] = None
    attachment_name: Optional[str] = None
    status: str = "active"


class GradeSubmissionPayload(BaseModel):
    marks: float = Field(..., ge=0)
    feedback: Optional[str] = ""
    status: str = "graded"


class AttendanceItem(BaseModel):
    student_id: int
    status: str
    remarks: Optional[str] = None


class BulkAttendancePayload(BaseModel):
    batch_id: int
    attendance_date: date
    records: list[AttendanceItem]


# -------------------- Helpers --------------------
def _get_teacher_batch_ids(db: Session, teacher_id: int) -> list[int]:
    primary = [b.id for b in db.query(Batch.id).filter(Batch.teacher_id == teacher_id).all()]
    co = [
        bt.batch_id
        for bt in db.query(BatchTeacher.batch_id)
        .filter(BatchTeacher.teacher_id == teacher_id)
        .all()
    ]
    return list(set(primary + co))


def _ensure_course_owner(db: Session, course_id: int, teacher_id: int) -> Course:
    c = db.query(Course).filter(Course.id == course_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Course not found.")
    if c.teacher_id != teacher_id:
        raise HTTPException(
            status_code=403, detail="You can only manage your own courses."
        )
    return c


def _batch_student_ids(db: Session, batch_id: int | None, course_id: int) -> list[int]:
    if batch_id:
        rows = (
            db.query(BatchStudent.student_id)
            .filter(BatchStudent.batch_id == batch_id, BatchStudent.is_active == True)  # noqa: E712
            .all()
        )
        return [r[0] for r in rows]
    rows = (
        db.query(CourseEnrollment.student_id)
        .filter(CourseEnrollment.course_id == course_id, CourseEnrollment.is_active == True)  # noqa: E712
        .all()
    )
    return [r[0] for r in rows]


# -------------------- Dashboard --------------------
@router.get("/dashboard")
def teacher_dashboard(
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    batch_ids = _get_teacher_batch_ids(db, teacher.id)
    total_students = (
        db.query(func.count(func.distinct(BatchStudent.student_id)))
        .filter(
            BatchStudent.batch_id.in_(batch_ids) if batch_ids else False,
            BatchStudent.is_active == True,  # noqa: E712
        )
        .scalar()
        or 0
    )
    courses = db.query(Course).filter(Course.teacher_id == teacher.id).all()
    course_ids = [c.id for c in courses]
    published_courses = sum(1 for c in courses if c.is_published)
    pending_courses = sum(1 for c in courses if c.approval_status == "pending")
    total_classes = db.query(ClassSession).filter(ClassSession.teacher_id == teacher.id).count()
    pending_submissions = (
        db.query(AssignmentSubmission)
        .join(Assignment, AssignmentSubmission.assignment_id == Assignment.id)
        .filter(
            Assignment.teacher_id == teacher.id,
            AssignmentSubmission.status == "submitted",
        )
        .count()
    )
    pending_assignments = db.query(Assignment).filter(
        Assignment.teacher_id == teacher.id, Assignment.status == "active"
    ).count()

    recent_subs_rows = (
        db.query(AssignmentSubmission, Assignment, User)
        .join(Assignment, AssignmentSubmission.assignment_id == Assignment.id)
        .join(User, AssignmentSubmission.student_id == User.id)
        .filter(Assignment.teacher_id == teacher.id)
        .order_by(AssignmentSubmission.submitted_at.desc())
        .limit(8)
        .all()
    )
    recent_submissions = [
        {
            "id": sub.id,
            "assignment_title": asg.title,
            "student_name": stu.full_name,
            "status": sub.status,
            "marks": float(sub.marks) if sub.marks is not None else None,
            "submitted_at": sub.submitted_at.isoformat() if sub.submitted_at else None,
        }
        for sub, asg, stu in recent_subs_rows
    ]

    upcoming_classes = [
        {
            "id": cl.id,
            "title": cl.title,
            "class_type": cl.class_type,
            "status": cl.status,
            "scheduled_at": cl.scheduled_at.isoformat() if cl.scheduled_at else None,
            "meeting_link": cl.meeting_link,
        }
        for cl in db.query(ClassSession)
        .filter(ClassSession.teacher_id == teacher.id)
        .order_by(ClassSession.created_at.desc())
        .limit(6)
        .all()
    ]

    return {
        "stats": {
            "assigned_batches": len(batch_ids),
            "total_students": total_students,
            "total_courses": len(course_ids),
            "published_courses": published_courses,
            "pending_course_approvals": pending_courses,
            "total_classes": total_classes,
            "pending_assignments": pending_assignments,
            "pending_submissions": pending_submissions,
        },
        "recent_submissions": recent_submissions,
        "upcoming_classes": upcoming_classes,
    }


# -------------------- Courses & Modules --------------------
@router.get("/courses")
def list_my_courses(
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    courses = (
        db.query(Course)
        .filter(Course.teacher_id == teacher.id)
        .order_by(Course.created_at.desc())
        .all()
    )
    out = []
    for c in courses:
        cat = db.query(Category).filter(Category.id == c.category_id).first() if c.category_id else None
        out.append(
            {
                "id": c.id,
                "title": c.title,
                "slug": c.slug,
                "description": c.description,
                "category_id": c.category_id,
                "category_name": cat.name if cat else None,
                "level": c.level,
                "language": c.language,
                "duration_weeks": c.duration_weeks,
                "duration_hours": c.duration_hours,
                "learning_objectives": c.learning_objectives,
                "prerequisites": c.prerequisites,
                "is_free": c.is_free,
                "price": float(c.price or 0),
                "thumbnail_url": c.thumbnail_url,
                "approval_status": c.approval_status,
                "rejection_reason": c.rejection_reason,
                "is_published": c.is_published,
                "modules": [
                    {
                        "id": m.id,
                        "title": m.title,
                        "description": m.description,
                        "sort_order": m.sort_order,
                        "lessons": [
                            {
                                "id": ls.id,
                                "title": ls.title,
                                "lesson_type": ls.lesson_type,
                                "video_url": ls.video_url,
                                "duration_minutes": ls.duration_minutes,
                                "sort_order": ls.sort_order,
                            }
                            for ls in m.lessons
                        ],
                    }
                    for m in c.modules
                ],
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
        )
    return out


@router.post("/courses", status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreatePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    c = Course(
        teacher_id=teacher.id,
        category_id=payload.category_id,
        title=payload.title.strip(),
        slug=slugify(payload.title, unique_suffix=True),
        description=payload.description.strip(),
        thumbnail_url=payload.thumbnail_url,
        level=payload.level,
        language=payload.language,
        duration_weeks=payload.duration_weeks,
        duration_hours=payload.duration_hours,
        learning_objectives=payload.learning_objectives,
        prerequisites=payload.prerequisites,
        is_free=payload.is_free,
        price=0.0 if payload.is_free else payload.price,
        approval_status="draft",
        is_published=False,
    )
    db.add(c)
    log_activity(
        db,
        user_id=teacher.id,
        action="course_created",
        entity_type="course",
        details=f"Created draft course: {c.title}",
    )
    db.commit()
    db.refresh(c)
    return {"id": c.id, "title": c.title, "approval_status": c.approval_status}


@router.put("/courses/{course_id}")
def update_course(
    course_id: int,
    payload: CourseCreatePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    c = _ensure_course_owner(db, course_id, teacher.id)
    for field in (
        "title",
        "description",
        "category_id",
        "thumbnail_url",
        "level",
        "language",
        "duration_weeks",
        "duration_hours",
        "learning_objectives",
        "prerequisites",
        "is_free",
    ):
        setattr(c, field, getattr(payload, field))
    c.price = 0.0 if payload.is_free else payload.price
    db.commit()
    return {"id": c.id, "message": "Course updated."}


@router.post("/courses/{course_id}/submit")
def submit_course_for_approval(
    course_id: int,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    c = _ensure_course_owner(db, course_id, teacher.id)
    if c.approval_status == "pending":
        raise HTTPException(status_code=400, detail="Course is already pending approval.")
    c.approval_status = "pending"
    c.submitted_at = datetime.utcnow()
    notify_admins(
        db,
        title="Course Submitted for Approval",
        message=f"{teacher.full_name} submitted '{c.title}' for review.",
        category="course_submission",
        link_url="/admin/courses",
    )
    log_activity(
        db,
        user_id=teacher.id,
        action="course_submitted",
        entity_type="course",
        entity_id=c.id,
        details=f"Submitted course for approval: {c.title}",
    )
    db.commit()
    return {"message": "Course submitted to Kusuma for approval.", "approval_status": "pending"}


@router.post("/courses/{course_id}/modules", status_code=status.HTTP_201_CREATED)
def add_module(
    course_id: int,
    payload: ModulePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    _ensure_course_owner(db, course_id, teacher.id)
    m = CourseModule(
        course_id=course_id,
        title=payload.title.strip(),
        description=payload.description,
        sort_order=payload.sort_order,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id, "title": m.title, "course_id": course_id}


@router.post("/lessons", status_code=status.HTTP_201_CREATED)
def add_lesson(
    payload: LessonPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    _ensure_course_owner(db, payload.course_id, teacher.id)
    mod = (
        db.query(CourseModule)
        .filter(CourseModule.id == payload.module_id, CourseModule.course_id == payload.course_id)
        .first()
    )
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found in this course.")
    ls = Lesson(**payload.model_dump())
    db.add(ls)
    db.commit()
    db.refresh(ls)
    return {"id": ls.id, "title": ls.title, "module_id": ls.module_id}


@router.put("/lessons/{lesson_id}")
def update_lesson(
    lesson_id: int,
    payload: LessonPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    lesson = db.query(Lesson).join(CourseModule, Lesson.module_id == CourseModule.id).join(
        Course, Lesson.course_id == Course.id
    ).filter(Lesson.id == lesson_id, Course.teacher_id == teacher.id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found or unauthorized.")
    _ensure_course_owner(db, payload.course_id, teacher.id)
    module = db.query(CourseModule).filter(
        CourseModule.id == payload.module_id,
        CourseModule.course_id == payload.course_id,
    ).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found in this course.")
    for field, value in payload.model_dump().items():
        setattr(lesson, field, value)
    db.commit()
    db.refresh(lesson)
    return {"id": lesson.id, "title": lesson.title}


@router.delete("/lessons/{lesson_id}")
def delete_lesson(
    lesson_id: int,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    lesson = db.query(Lesson).join(Course, Lesson.course_id == Course.id).filter(
        Lesson.id == lesson_id,
        Course.teacher_id == teacher.id,
    ).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found or unauthorized.")
    db.delete(lesson)
    db.commit()
    return {"message": "Lesson deleted."}


# -------------------- Study Materials --------------------
@router.get("/materials")
def list_materials(
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(StudyMaterial)
        .filter(StudyMaterial.teacher_id == teacher.id)
        .order_by(StudyMaterial.created_at.desc())
        .all()
    )
    return [
        {
            "id": m.id,
            "course_id": m.course_id,
            "module_id": m.module_id,
            "batch_id": m.batch_id,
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


@router.post("/materials", status_code=status.HTTP_201_CREATED)
def create_material(
    payload: MaterialPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    _ensure_course_owner(db, payload.course_id, teacher.id)
    if payload.batch_id:
        batch = db.query(Batch).filter(Batch.id == payload.batch_id).first()
        if not batch or batch.course_id != payload.course_id:
            raise HTTPException(status_code=400, detail="The selected batch does not belong to this course.")
        if not teacher_owns_batch(db, teacher.id, payload.batch_id):
            raise HTTPException(status_code=403, detail="You are not assigned to this batch.")
    m = StudyMaterial(**payload.model_dump(), teacher_id=teacher.id)
    db.add(m)
    uids = _batch_student_ids(db, payload.batch_id, payload.course_id)
    if uids:
        notify_users(
            db,
            user_ids=uids,
            title="New Study Material",
            message=f"'{m.title}' ({m.subject}) has been uploaded.",
            category="notes",
            link_url="/student/notes",
        )
    db.commit()
    db.refresh(m)
    return {"id": m.id, "title": m.title, "file_url": m.file_url}


@router.delete("/materials/{material_id}")
def delete_material(
    material_id: int,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    m = db.query(StudyMaterial).filter(StudyMaterial.id == material_id).first()
    if not m or m.teacher_id != teacher.id:
        raise HTTPException(status_code=404, detail="Material not found or unauthorized.")
    db.delete(m)
    db.commit()
    return {"message": "Material deleted."}


@router.put("/materials/{material_id}")
def update_material(
    material_id: int,
    payload: MaterialPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    material = db.query(StudyMaterial).filter(
        StudyMaterial.id == material_id,
        StudyMaterial.teacher_id == teacher.id,
    ).first()
    if not material:
        raise HTTPException(status_code=404, detail="Material not found or unauthorized.")
    _ensure_course_owner(db, payload.course_id, teacher.id)
    if payload.batch_id and not teacher_owns_batch(db, teacher.id, payload.batch_id):
        raise HTTPException(status_code=403, detail="You are not assigned to this batch.")
    for field, value in payload.model_dump().items():
        setattr(material, field, value)
    db.commit()
    db.refresh(material)
    return {"id": material.id, "title": material.title, "file_url": material.file_url}


# -------------------- Classes & Schedules --------------------
@router.get("/classes")
def list_classes(
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ClassSession)
        .filter(ClassSession.teacher_id == teacher.id)
        .order_by(ClassSession.created_at.desc())
        .all()
    )
    out = []
    for cl in rows:
        c = db.query(Course).filter(Course.id == cl.course_id).first()
        b = db.query(Batch).filter(Batch.id == cl.batch_id).first() if cl.batch_id else None
        out.append(
            {
                "id": cl.id,
                "course_id": cl.course_id,
                "course_title": c.title if c else None,
                "batch_id": cl.batch_id,
                "batch_number": b.batch_number if b else None,
                "title": cl.title,
                "description": cl.description,
                "class_type": cl.class_type,
                "video_url": cl.video_url,
                "meeting_link": cl.meeting_link,
                "scheduled_at": cl.scheduled_at.isoformat() if cl.scheduled_at else None,
                "duration_minutes": cl.duration_minutes,
                "status": cl.status,
            }
        )
    return out


@router.post("/classes", status_code=status.HTTP_201_CREATED)
def create_class(
    payload: ClassPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    _ensure_course_owner(db, payload.course_id, teacher.id)
    if payload.batch_id and not teacher_owns_batch(db, teacher.id, payload.batch_id):
        raise HTTPException(status_code=403, detail="You are not assigned to this batch.")
    cl = ClassSession(**payload.model_dump(), teacher_id=teacher.id)
    db.add(cl)
    uids = _batch_student_ids(db, payload.batch_id, payload.course_id)
    if uids:
        notify_users(
            db,
            user_ids=uids,
            title="New Class Scheduled" if payload.class_type == "live" else "New Recorded Class",
            message=f"Class '{cl.title}' is now available.",
            category="class",
            link_url="/student/classes",
        )
    db.commit()
    db.refresh(cl)
    return {"id": cl.id, "title": cl.title, "class_type": cl.class_type}


@router.delete("/classes/{class_id}")
def delete_class(
    class_id: int,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    cl = db.query(ClassSession).filter(ClassSession.id == class_id).first()
    if not cl or cl.teacher_id != teacher.id:
        raise HTTPException(status_code=404, detail="Class not found or unauthorized.")
    db.delete(cl)
    db.commit()
    return {"message": "Class deleted."}


@router.get("/schedules")
def list_schedules(
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ClassSchedule)
        .filter(ClassSchedule.teacher_id == teacher.id)
        .order_by(ClassSchedule.id.asc())
        .all()
    )
    out = []
    for s in rows:
        b = db.query(Batch).filter(Batch.id == s.batch_id).first()
        out.append(
            {
                "id": s.id,
                "batch_id": s.batch_id,
                "batch_number": b.batch_number if b else None,
                "title": s.title,
                "day_of_week": s.day_of_week,
                "start_time": s.start_time.strftime("%H:%M") if s.start_time else None,
                "end_time": s.end_time.strftime("%H:%M") if s.end_time else None,
                "meeting_link": s.meeting_link,
                "room_or_mode": s.room_or_mode,
            }
        )
    return out


@router.post("/schedules", status_code=status.HTTP_201_CREATED)
def create_schedule(
    payload: SchedulePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    if not teacher_owns_batch(db, teacher.id, payload.batch_id):
        raise HTTPException(status_code=403, detail="You are not assigned to this batch.")
    b = db.query(Batch).filter(Batch.id == payload.batch_id).first()
    sch = ClassSchedule(
        batch_id=b.id,
        course_id=b.course_id,
        teacher_id=teacher.id,
        title=payload.title,
        day_of_week=payload.day_of_week,
        start_time=payload.start_time,
        end_time=payload.end_time,
        meeting_link=payload.meeting_link,
        room_or_mode=payload.room_or_mode,
    )
    db.add(sch)
    db.commit()
    db.refresh(sch)
    return {"id": sch.id, "title": sch.title}


# -------------------- Batches & Students --------------------
@router.get("/batches")
def teacher_batches(
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    ids = _get_teacher_batch_ids(db, teacher.id)
    if not ids:
        return []
    batches = db.query(Batch).filter(Batch.id.in_(ids)).order_by(Batch.id.desc()).all()
    out = []
    for b in batches:
        c = db.query(Course).filter(Course.id == b.course_id).first()
        cnt = (
            db.query(BatchStudent)
            .filter(BatchStudent.batch_id == b.id, BatchStudent.is_active == True)  # noqa: E712
            .count()
        )
        out.append(
            {
                "id": b.id,
                "batch_number": b.batch_number,
                "name": b.name,
                "course_id": b.course_id,
                "course_title": c.title if c else None,
                "start_date": b.start_date.isoformat() if b.start_date else None,
                "end_date": b.end_date.isoformat() if b.end_date else None,
                "students_count": cnt,
                "max_students": b.max_students,
                "status": b.status,
            }
        )
    return out


@router.get("/students")
def teacher_students(
    batch_id: Optional[int] = None,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    ids = _get_teacher_batch_ids(db, teacher.id)
    if batch_id:
        if batch_id not in ids:
            raise HTTPException(status_code=403, detail="Unauthorized batch access.")
        ids = [batch_id]
    if not ids:
        return []
    rows = (
        db.query(BatchStudent, User, Batch)
        .join(User, BatchStudent.student_id == User.id)
        .join(Batch, BatchStudent.batch_id == Batch.id)
        .filter(BatchStudent.batch_id.in_(ids), BatchStudent.is_active == True)  # noqa: E712
        .all()
    )
    out = []
    for bs, u, b in rows:
        ce = (
            db.query(CourseEnrollment)
            .filter(CourseEnrollment.student_id == u.id, CourseEnrollment.is_active == True)  # noqa: E712
            .first()
        )
        att_total = db.query(Attendance).filter(Attendance.student_id == u.id, Attendance.batch_id == b.id).count()
        att_present = (
            db.query(Attendance)
            .filter(
                Attendance.student_id == u.id,
                Attendance.batch_id == b.id,
                Attendance.status.in_(["present", "late"]),
            )
            .count()
        )
        out.append(
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "phone": u.phone,
                "student_code": u.student_profile.student_code if u.student_profile else None,
                "batch_id": b.id,
                "batch_number": b.batch_number,
                "batch_name": b.name,
                "progress_percent": float(ce.progress_percent) if ce else 0.0,
                "attendance_percent": round((att_present / att_total) * 100, 1) if att_total else 0.0,
            }
        )
    return out


# -------------------- Assignments & Submissions --------------------
@router.get("/assignments")
def list_assignments(
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Assignment)
        .filter(Assignment.teacher_id == teacher.id)
        .order_by(Assignment.created_at.desc())
        .all()
    )
    out = []
    for a in rows:
        sub_cnt = db.query(AssignmentSubmission).filter(AssignmentSubmission.assignment_id == a.id).count()
        graded_cnt = (
            db.query(AssignmentSubmission)
            .filter(AssignmentSubmission.assignment_id == a.id, AssignmentSubmission.status == "graded")
            .count()
        )
        c = db.query(Course).filter(Course.id == a.course_id).first()
        b = db.query(Batch).filter(Batch.id == a.batch_id).first() if a.batch_id else None
        out.append(
            {
                "id": a.id,
                "title": a.title,
                "description": a.description,
                "course_id": a.course_id,
                "course_title": c.title if c else None,
                "batch_id": a.batch_id,
                "batch_number": b.batch_number if b else None,
                "due_date": a.due_date.isoformat() if a.due_date else None,
                "max_marks": a.max_marks,
                "attachment_url": a.attachment_url,
                "attachment_name": a.attachment_name,
                "status": a.status,
                "submissions_count": sub_cnt,
                "graded_count": graded_cnt,
            }
        )
    return out


@router.post("/assignments", status_code=status.HTTP_201_CREATED)
def create_assignment(
    payload: AssignmentPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    _ensure_course_owner(db, payload.course_id, teacher.id)
    a = Assignment(**payload.model_dump(), teacher_id=teacher.id)
    db.add(a)
    uids = _batch_student_ids(db, payload.batch_id, payload.course_id)
    if uids:
        notify_users(
            db,
            user_ids=uids,
            title="New Assignment Posted",
            message=f"'{a.title}' is due on {a.due_date.strftime('%d %b %Y')}.",
            category="assignment",
            link_url="/student/assignments",
        )
    db.commit()
    db.refresh(a)
    return {"id": a.id, "title": a.title}


@router.get("/submissions")
def list_submissions(
    assignment_id: Optional[int] = None,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    q = (
        db.query(AssignmentSubmission, Assignment, User)
        .join(Assignment, AssignmentSubmission.assignment_id == Assignment.id)
        .join(User, AssignmentSubmission.student_id == User.id)
        .filter(Assignment.teacher_id == teacher.id)
    )
    if assignment_id:
        q = q.filter(AssignmentSubmission.assignment_id == assignment_id)
    rows = q.order_by(AssignmentSubmission.submitted_at.desc()).all()
    return [
        {
            "id": sub.id,
            "assignment_id": asg.id,
            "assignment_title": asg.title,
            "max_marks": asg.max_marks,
            "student_id": stu.id,
            "student_name": stu.full_name,
            "student_code": stu.student_profile.student_code if stu.student_profile else None,
            "submission_text": sub.submission_text,
            "file_url": sub.file_url,
            "file_name": sub.file_name,
            "status": sub.status,
            "marks": float(sub.marks) if sub.marks is not None else None,
            "feedback": sub.feedback,
            "submitted_at": sub.submitted_at.isoformat() if sub.submitted_at else None,
            "graded_at": sub.graded_at.isoformat() if sub.graded_at else None,
        }
        for sub, asg, stu in rows
    ]


@router.put("/submissions/{submission_id}/grade")
def grade_submission(
    submission_id: int,
    payload: GradeSubmissionPayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    sub = db.query(AssignmentSubmission).filter(AssignmentSubmission.id == submission_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found.")
    asg = db.query(Assignment).filter(Assignment.id == sub.assignment_id).first()
    if not asg or asg.teacher_id != teacher.id:
        raise HTTPException(status_code=403, detail="Unauthorized to grade this submission.")
    if payload.marks > asg.max_marks:
        raise HTTPException(
            status_code=400, detail=f"Marks cannot exceed {asg.max_marks}."
        )
    sub.marks = payload.marks
    sub.feedback = payload.feedback
    sub.status = payload.status
    sub.graded_by = teacher.id
    sub.graded_at = datetime.utcnow()
    create_notification(
        db,
        user_id=sub.student_id,
        title="Assignment Evaluated",
        message=f"You scored {payload.marks}/{asg.max_marks} on '{asg.title}'.",
        category="grade",
        link_url="/student/assignments",
    )
    db.commit()
    return {"message": "Submission evaluated.", "marks": payload.marks}


# -------------------- Attendance --------------------
@router.post("/attendance")
def mark_attendance(
    payload: BulkAttendancePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    if not teacher_owns_batch(db, teacher.id, payload.batch_id):
        raise HTTPException(status_code=403, detail="You are not authorized for this batch.")
    batch = db.query(Batch).filter(Batch.id == payload.batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found.")

    saved = 0
    for rec in payload.records:
        if rec.status not in ("present", "absent", "late", "excused"):
            continue
        existing = (
            db.query(Attendance)
            .filter(
                Attendance.batch_id == batch.id,
                Attendance.student_id == rec.student_id,
                Attendance.attendance_date == payload.attendance_date,
            )
            .first()
        )
        if existing:
            existing.status = rec.status
            existing.remarks = rec.remarks
            existing.marked_by = teacher.id
        else:
            db.add(
                Attendance(
                    batch_id=batch.id,
                    course_id=batch.course_id,
                    student_id=rec.student_id,
                    attendance_date=payload.attendance_date,
                    status=rec.status,
                    remarks=rec.remarks,
                    marked_by=teacher.id,
                )
            )
            create_notification(
                db,
                user_id=rec.student_id,
                title="Attendance Marked",
                message=f"Marked {rec.status.upper()} on {payload.attendance_date.isoformat()} ({batch.batch_number}).",
                category="attendance",
                link_url="/student/attendance",
            )
        saved += 1
    db.commit()
    return {"message": f"Attendance saved for {saved} students.", "count": saved}


@router.get("/attendance")
def teacher_attendance(
    batch_id: int,
    attendance_date: Optional[date] = None,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    if not teacher_owns_batch(db, teacher.id, batch_id):
        raise HTTPException(status_code=403, detail="Unauthorized batch.")
    q = db.query(Attendance).filter(Attendance.batch_id == batch_id)
    if attendance_date:
        q = q.filter(Attendance.attendance_date == attendance_date)
    rows = q.order_by(Attendance.attendance_date.desc()).limit(300).all()
    out = []
    for a in rows:
        s = db.query(User).filter(User.id == a.student_id).first()
        out.append(
            {
                "id": a.id,
                "student_id": a.student_id,
                "student_name": s.full_name if s else None,
                "attendance_date": a.attendance_date.isoformat(),
                "status": a.status,
                "remarks": a.remarks,
            }
        )
    return out


# -------------------- Student Performance --------------------
@router.get("/performance")
def student_performance(
    batch_id: Optional[int] = None,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    ids = _get_teacher_batch_ids(db, teacher.id)
    if batch_id:
        if batch_id not in ids:
            raise HTTPException(status_code=403, detail="Unauthorized batch.")
        ids = [batch_id]
    if not ids:
        return []
    rows = (
        db.query(BatchStudent, User, Batch)
        .join(User, BatchStudent.student_id == User.id)
        .join(Batch, BatchStudent.batch_id == Batch.id)
        .filter(BatchStudent.batch_id.in_(ids), BatchStudent.is_active == True)  # noqa: E712
        .all()
    )
    out = []
    for bs, u, b in rows:
        ce = (
            db.query(CourseEnrollment)
            .filter(CourseEnrollment.student_id == u.id, CourseEnrollment.is_active == True)  # noqa: E712
            .first()
        )
        att_total = db.query(Attendance).filter(Attendance.student_id == u.id, Attendance.batch_id == b.id).count()
        att_pres = (
            db.query(Attendance)
            .filter(Attendance.student_id == u.id, Attendance.batch_id == b.id, Attendance.status.in_(["present", "late"]))
            .count()
        )
        asg_avg = (
            db.query(func.avg(AssignmentSubmission.marks))
            .filter(AssignmentSubmission.student_id == u.id, AssignmentSubmission.marks.isnot(None))
            .scalar()
        )
        quiz_avg = (
            db.query(func.avg(QuizAttempt.score))
            .filter(QuizAttempt.student_id == u.id)
            .scalar()
        )
        out.append(
            {
                "student_id": u.id,
                "student_name": u.full_name,
                "student_code": u.student_profile.student_code if u.student_profile else None,
                "batch_number": b.batch_number,
                "progress_percent": float(ce.progress_percent) if ce else 0.0,
                "attendance_percent": round((att_pres / att_total) * 100, 1) if att_total else 0.0,
                "avg_assignment_marks": round(float(asg_avg), 1) if asg_avg is not None else None,
                "avg_quiz_score": round(float(quiz_avg), 1) if quiz_avg is not None else None,
                "total_points": u.student_profile.total_points if u.student_profile else 0,
            }
        )
    return out
