from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.middleware.auth import get_current_user, get_student_active_batch, get_student_active_enrollment
from app.models.auth import User
from app.models.learning import Assignment, AssignmentSubmission, StudyMaterial
from app.models.academics import Course, Lesson
from app.models.career import Resume
from app.services.storage import save_upload_file, validate_upload_content
from app.utils.validators import (
    ALLOWED_IMAGE_EXTS,
    ALLOWED_MATERIAL_EXTS,
    ALLOWED_SUBMISSION_EXTS,
    ALLOWED_VIDEO_EXTS,
)

router = APIRouter(prefix="/uploads", tags=["File Uploads"])

EXPECTED_CONTENT_TYPES = {
    "materials": {
        "application/pdf",
        "application/vnd.ms-powerpoint",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "text/plain",
        "text/csv",
        "application/zip",
    },
    "videos": {"video/mp4", "video/webm", "video/quicktime", "video/x-matroska"},
    "submissions": {
        "application/pdf",
        "application/zip",
        "text/plain",
        "text/csv",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "image/png",
        "image/jpeg",
        "image/webp",
    },
    "avatars": {"image/png", "image/jpeg", "image/webp"},
    "thumbnails": {"image/png", "image/jpeg", "image/webp"},
    "resumes": {
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    },
}

FOLDER_RULES = {
    "materials": ALLOWED_MATERIAL_EXTS,
    "videos": ALLOWED_VIDEO_EXTS,
    "submissions": ALLOWED_SUBMISSION_EXTS,
    "avatars": ALLOWED_IMAGE_EXTS,
    "thumbnails": ALLOWED_IMAGE_EXTS,
    "resumes": {".pdf", ".doc", ".docx"},
}


@router.post("")
async def upload_file(
    folder: str = Query("materials"),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    if folder not in FOLDER_RULES:
        raise HTTPException(status_code=400, detail=f"Invalid upload folder '{folder}'.")
    if folder in ("materials", "videos", "thumbnails") and user.role.name not in ("teacher", "super_admin"):
        raise HTTPException(status_code=403, detail="Only teachers and admins can upload course assets.")
    if folder in ("submissions", "resumes") and user.role.name != "student":
        raise HTTPException(status_code=403, detail="Only students can upload these files.")
    max_mb = 100 if folder == "videos" else settings.MAX_UPLOAD_SIZE_MB
    content_type = (file.content_type or "").lower()
    if content_type and folder in EXPECTED_CONTENT_TYPES:
        if content_type not in EXPECTED_CONTENT_TYPES[folder]:
            raise HTTPException(status_code=400, detail=f"Unsupported content type '{content_type}'.")
    return await save_upload_file(
        file, subfolder=folder, allowed_exts=FOLDER_RULES[folder], max_size_mb=max_mb
    )


@router.get("/{folder}/{filename}")
def serve_file(
    folder: str,
    filename: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if folder not in FOLDER_RULES:
        raise HTTPException(status_code=404, detail="File not found.")
    path: Path = (settings.UPLOAD_DIR / folder / filename).resolve()
    if settings.UPLOAD_DIR.resolve() not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="File not found.")

    if user.role.name != "super_admin":
        if folder == "videos":
            lesson = db.query(Lesson).filter(Lesson.video_url.contains(filename)).first()
            if not lesson:
                raise HTTPException(status_code=404, detail="Video not found.")
            if user.role.name == "teacher":
                course = db.query(Course).filter(Course.id == lesson.course_id).first()
                if not course or course.teacher_id != user.id:
                    raise HTTPException(status_code=403, detail="Unauthorized video access.")
            if user.role.name == "student":
                enrollment = get_student_active_enrollment(db, user.id)
                if not enrollment or lesson.course_id != enrollment.course_id:
                    raise HTTPException(status_code=403, detail="Unauthorized video access.")
        if folder == "materials":
            material = (
                db.query(StudyMaterial)
                .filter(StudyMaterial.file_url.contains(filename))
                .first()
            )
            if not material:
                raise HTTPException(status_code=404, detail="File not found.")
            if user.role.name == "teacher" and material.teacher_id != user.id:
                raise HTTPException(status_code=403, detail="Unauthorized file access.")
            if user.role.name == "student":
                enrollment = get_student_active_enrollment(db, user.id)
                batch = get_student_active_batch(db, user.id)
                if (
                    not enrollment
                    or material.course_id != enrollment.course_id
                    or (
                        material.batch_id
                        and (
                            not batch
                            or material.batch_id != batch.batch_id
                        )
                    )
                ):
                    raise HTTPException(status_code=403, detail="Unauthorized file access.")
        elif folder == "submissions":
            submission = (
                db.query(AssignmentSubmission)
                .filter(AssignmentSubmission.file_url.contains(filename))
                .first()
            )
            if not submission:
                raise HTTPException(status_code=404, detail="File not found.")
            if user.role.name == "student" and submission.student_id != user.id:
                raise HTTPException(status_code=403, detail="Unauthorized file access.")
            if user.role.name == "teacher":
                assignment = db.query(Assignment).filter(
                    Assignment.id == submission.assignment_id
                ).first()
                if not assignment or assignment.teacher_id != user.id:
                    raise HTTPException(status_code=403, detail="Unauthorized file access.")
        elif folder == "resumes":
            resume = db.query(Resume).filter(Resume.student_id == user.id).first()
            if not resume:
                raise HTTPException(status_code=403, detail="Unauthorized file access.")
    return FileResponse(path)
