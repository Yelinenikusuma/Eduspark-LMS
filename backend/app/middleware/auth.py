from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.academics import BatchStudent, BatchTeacher, CourseEnrollment
from app.models.auth import User
from app.services.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    payload = decode_access_token(credentials.credentials)
    sub = payload.get("sub")
    if not sub or not str(sub).isdigit():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    user = db.query(User).filter(User.id == int(sub)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )

    if int(payload.get("tv", 1)) != int(user.token_version):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session revoked. Please log in again.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact Kusuma (Admin).",
        )

    if user.status != "approved":
        messages = {
            "pending": "Your account is waiting for admin approval.",
            "rejected": f"Your account registration was rejected. {user.rejection_reason or ''}".strip(),
            "suspended": "Your account is currently suspended. Contact admin.",
        }
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=messages.get(user.status, "Account access restricted."),
        )

    return user


def require_roles(*allowed_roles: str):
    def _checker(user: User = Depends(get_current_user)) -> User:
        role_name = user.role.name if user.role else ""
        if role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )
        return user

    return _checker


require_admin = require_roles("super_admin")
require_teacher = require_roles("teacher")
require_student = require_roles("student")
require_teacher_or_admin = require_roles("teacher", "super_admin")


def get_student_active_enrollment(db: Session, student_id: int) -> CourseEnrollment | None:
    return (
        db.query(CourseEnrollment)
        .filter(
            CourseEnrollment.student_id == student_id,
            CourseEnrollment.is_active == True,  # noqa: E712
        )
        .first()
    )


def get_student_active_batch(db: Session, student_id: int) -> BatchStudent | None:
    return (
        db.query(BatchStudent)
        .filter(
            BatchStudent.student_id == student_id,
            BatchStudent.is_active == True,  # noqa: E712
        )
        .first()
    )


def teacher_owns_batch(db: Session, teacher_id: int, batch_id: int) -> bool:
    from app.models.academics import Batch

    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        return False
    if batch.teacher_id == teacher_id:
        return True
    co = (
        db.query(BatchTeacher)
        .filter(
            BatchTeacher.batch_id == batch_id,
            BatchTeacher.teacher_id == teacher_id,
        )
        .first()
    )
    return co is not None
