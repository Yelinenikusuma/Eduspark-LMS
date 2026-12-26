from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import (
    get_current_user,
    get_student_active_batch,
    require_teacher_or_admin,
    teacher_owns_batch,
)
from app.models.academics import Batch, BatchStudent
from app.models.auth import Role, User
from app.models.platform import Announcement
from app.services.notifications import notify_users

router = APIRouter(prefix="/announcements", tags=["Announcements"])


class AnnouncementPayload(BaseModel):
    title: str
    message: str
    audience: str = "all"  # all | teachers | students | batch
    batch_id: Optional[int] = None
    course_id: Optional[int] = None
    priority: str = "normal"


@router.get("")
def list_announcements(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role_name = user.role.name if user.role else ""
    q = db.query(Announcement)
    if role_name == "teacher":
        q = q.filter(Announcement.audience.in_(["all", "teachers", "batch"]))
    elif role_name == "student":
        bs = get_student_active_batch(db, user.id)
        if bs:
            q = q.filter(
                (Announcement.audience.in_(["all", "students"]))
                | ((Announcement.audience == "batch") & (Announcement.batch_id == bs.batch_id))
            )
        else:
            q = q.filter(Announcement.audience.in_(["all", "students"]))
    rows = q.order_by(Announcement.created_at.desc()).limit(50).all()
    out = []
    for a in rows:
        creator = db.query(User).filter(User.id == a.created_by).first()
        b = db.query(Batch).filter(Batch.id == a.batch_id).first() if a.batch_id else None
        out.append(
            {
                "id": a.id,
                "title": a.title,
                "message": a.message,
                "audience": a.audience,
                "batch_id": a.batch_id,
                "batch_number": b.batch_number if b else None,
                "priority": a.priority,
                "created_by_name": creator.full_name if creator else "EduSpark",
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
        )
    return out


@router.post("", status_code=status.HTTP_201_CREATED)
def create_announcement(
    payload: AnnouncementPayload,
    user: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
):
    role_name = user.role.name
    if role_name == "teacher":
        if payload.audience != "batch" or not payload.batch_id:
            raise HTTPException(
                status_code=403,
                detail="Teachers can only send announcements to their assigned batches.",
            )
        if not teacher_owns_batch(db, user.id, payload.batch_id):
            raise HTTPException(status_code=403, detail="Unauthorized batch.")

    ann = Announcement(
        title=payload.title.strip(),
        message=payload.message.strip(),
        audience=payload.audience,
        batch_id=payload.batch_id,
        course_id=payload.course_id,
        priority=payload.priority,
        created_by=user.id,
    )
    db.add(ann)
    db.flush()

    target_ids: list[int] = []
    if payload.audience == "all":
        target_ids = [
            u.id
            for u in db.query(User.id)
            .filter(User.status == "approved", User.id != user.id)
            .all()
        ]
    elif payload.audience == "teachers":
        tr = db.query(Role).filter(Role.name == "teacher").first()
        if tr:
            target_ids = [u.id for u in db.query(User.id).filter(User.role_id == tr.id, User.status == "approved").all()]
    elif payload.audience == "students":
        sr = db.query(Role).filter(Role.name == "student").first()
        if sr:
            target_ids = [u.id for u in db.query(User.id).filter(User.role_id == sr.id, User.status == "approved").all()]
    elif payload.audience == "batch" and payload.batch_id:
        target_ids = [
            r[0]
            for r in db.query(BatchStudent.student_id)
            .filter(BatchStudent.batch_id == payload.batch_id, BatchStudent.is_active == True)  # noqa: E712
            .all()
        ]
    if target_ids:
        notify_users(
            db,
            user_ids=target_ids,
            title=f"Announcement: {ann.title}",
            message=ann.message[:200],
            category="announcement",
            link_url="/student/notifications" if payload.audience in ("students", "batch") else "/teacher/announcements",
        )
    db.commit()
    db.refresh(ann)
    return {"id": ann.id, "title": ann.title, "notified_count": len(target_ids)}
