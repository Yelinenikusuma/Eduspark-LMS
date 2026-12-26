from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import (
    get_current_user,
    get_student_active_batch,
    get_student_active_enrollment,
)
from app.models.academics import Batch, Course
from app.models.auth import (
    Role,
    StudentApprovalHistory,
    StudentProfile,
    TeacherApprovalHistory,
    TeacherProfile,
    User,
)
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    StudentRegisterRequest,
    TeacherRegisterRequest,
)
from app.services.audit import log_activity
from app.services.notifications import notify_admins
from app.services.security import (
    create_access_token,
    enforce_rate_limit,
    hash_password,
    verify_password,
)
from app.utils.validators import is_valid_email, is_valid_phone

router = APIRouter(prefix="/auth", tags=["Authentication"])


def serialize_user(db: Session, user: User) -> dict:
    role_name = user.role.name if user.role else ""
    data = {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "avatar_url": user.avatar_url,
        "role": role_name,
        "status": user.status,
        "is_active": user.is_active,
        "rejection_reason": user.rejection_reason,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
    if role_name == "teacher" and user.teacher_profile:
        tp = user.teacher_profile
        data["teacher_profile"] = {
            "employee_code": tp.employee_code,
            "qualification": tp.qualification,
            "years_of_experience": float(tp.years_of_experience or 0),
            "specialization": tp.specialization,
            "bio": tp.bio,
            "linkedin_url": tp.linkedin_url,
            "approved_at": tp.approved_at.isoformat() if tp.approved_at else None,
        }
    elif role_name == "student" and user.student_profile:
        sp = user.student_profile
        bs = get_student_active_batch(db, user.id)
        ce = get_student_active_enrollment(db, user.id)
        batch_info = None
        course_info = None
        teacher_info = None
        if bs:
            b = db.query(Batch).filter(Batch.id == bs.batch_id).first()
            if b:
                batch_info = {
                    "id": b.id,
                    "batch_number": b.batch_number,
                    "name": b.name,
                    "status": b.status,
                }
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
                    "status": ce.status,
                }
        data["student_profile"] = {
            "student_code": sp.student_code,
            "college_name": sp.college_name,
            "qualification": sp.qualification,
            "graduation_year": sp.graduation_year,
            "technical_background": sp.technical_background,
            "city": sp.city,
            "bio": sp.bio,
            "github_url": sp.github_url,
            "linkedin_url": sp.linkedin_url,
            "enrollment_date": sp.enrollment_date.isoformat() if sp.enrollment_date else None,
            "total_points": sp.total_points,
            "batch": batch_info,
            "course": course_info,
            "teacher": teacher_info,
        }
    return data


@router.post("/register/student", status_code=status.HTTP_201_CREATED)
def register_student(
    payload: StudentRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "register_student", max_requests=15, window_seconds=60)
    if not is_valid_email(payload.email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    if not is_valid_phone(payload.phone):
        raise HTTPException(status_code=400, detail="Please enter a valid phone number.")
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    role = db.query(Role).filter(Role.name == "student").first()
    if not role:
        raise HTTPException(status_code=500, detail="Student role not configured.")

    user = User(
        role_id=role.id,
        full_name=payload.full_name.strip(),
        email=payload.email,
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        status="pending",
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(
        StudentProfile(
            user_id=user.id,
            college_name=payload.college_name.strip(),
            qualification=payload.qualification.strip(),
            graduation_year=payload.graduation_year,
            technical_background=(payload.technical_background or "").strip() or None,
        )
    )
    db.add(
        StudentApprovalHistory(
            student_user_id=user.id,
            action="submitted",
            reason="Student self-registration submitted.",
        )
    )
    notify_admins(
        db,
        title="New Student Registration",
        message=f"{user.full_name} ({user.email}) registered and is awaiting approval.",
        category="student_registration",
        link_url="/admin/student-approvals",
    )
    log_activity(
        db,
        user_id=user.id,
        action="student_registered",
        entity_type="user",
        entity_id=user.id,
        details=f"Student registered: {user.email}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return {
        "message": "Your registration is successful. Your account is waiting for admin approval.",
        "status": "pending",
        "email": user.email,
    }


@router.post("/register/teacher", status_code=status.HTTP_201_CREATED)
def register_teacher(
    payload: TeacherRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "register_teacher", max_requests=15, window_seconds=60)
    if not is_valid_email(payload.email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    if not is_valid_phone(payload.phone):
        raise HTTPException(status_code=400, detail="Please enter a valid phone number.")
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    role = db.query(Role).filter(Role.name == "teacher").first()
    if not role:
        raise HTTPException(status_code=500, detail="Teacher role not configured.")

    user = User(
        role_id=role.id,
        full_name=payload.full_name.strip(),
        email=payload.email,
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        status="pending",
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(
        TeacherProfile(
            user_id=user.id,
            qualification=payload.qualification.strip(),
            years_of_experience=payload.years_of_experience,
            specialization=payload.specialization.strip(),
        )
    )
    db.add(
        TeacherApprovalHistory(
            teacher_user_id=user.id,
            action="submitted",
            reason="Teacher self-registration submitted.",
        )
    )
    notify_admins(
        db,
        title="New Teacher Registration",
        message=f"{user.full_name} ({payload.specialization}) registered and is awaiting approval.",
        category="teacher_registration",
        link_url="/admin/teacher-approvals",
    )
    log_activity(
        db,
        user_id=user.id,
        action="teacher_registered",
        entity_type="user",
        entity_id=user.id,
        details=f"Teacher registered: {user.email}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return {
        "message": "Your teacher registration is successful. Your account requires approval by Kusuma (Super Admin) before accessing the dashboard.",
        "status": "pending",
        "email": user.email,
    }


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "login", max_requests=25, window_seconds=60)
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email address or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Please contact Kusuma (Admin).",
        )

    if user.status == "pending":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is waiting for admin approval.",
        )
    if user.status == "rejected":
        detail = "Your registration was rejected by the admin."
        if user.rejection_reason:
            detail += f" Reason: {user.rejection_reason}"
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)
    if user.status == "suspended":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is suspended. Please contact Kusuma (Admin).",
        )

    user.last_login_at = datetime.utcnow()
    role_name = user.role.name if user.role else ""
    token = create_access_token(user.id, role_name, user.token_version)
    log_activity(
        db,
        user_id=user.id,
        action="login",
        entity_type="user",
        entity_id=user.id,
        details=f"{role_name} logged in",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(db, user),
    }


@router.post("/logout")
def logout(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user.token_version = int(user.token_version or 1) + 1
    log_activity(
        db,
        user_id=user.id,
        action="logout",
        entity_type="user",
        entity_id=user.id,
        details="User logged out",
    )
    db.commit()
    return {"message": "Logged out successfully."}


@router.get("/me")
def me(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return serialize_user(db, user)


@router.put("/me")
def update_me(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        if not is_valid_phone(payload.phone):
            raise HTTPException(status_code=400, detail="Invalid phone number.")
        user.phone = payload.phone.strip()
    if payload.avatar_url is not None:
        user.avatar_url = payload.avatar_url.strip() or None

    role_name = user.role.name if user.role else ""
    if role_name == "student" and user.student_profile:
        sp = user.student_profile
        for field in ("college_name", "qualification", "city", "technical_background", "bio", "github_url", "linkedin_url"):
            val = getattr(payload, field)
            if val is not None:
                setattr(sp, field, val.strip() if isinstance(val, str) else val)
    elif role_name == "teacher" and user.teacher_profile:
        tp = user.teacher_profile
        if payload.qualification is not None:
            tp.qualification = payload.qualification.strip()
        if payload.specialization is not None:
            tp.specialization = payload.specialization.strip()
        if payload.years_of_experience is not None:
            tp.years_of_experience = payload.years_of_experience
        if payload.bio is not None:
            tp.bio = payload.bio.strip()
        if payload.linkedin_url is not None:
            tp.linkedin_url = payload.linkedin_url.strip() or None

    log_activity(
        db,
        user_id=user.id,
        action="profile_updated",
        entity_type="user",
        entity_id=user.id,
        details="User updated own profile",
    )
    db.commit()
    db.refresh(user)
    return serialize_user(db, user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="New passwords do not match.")
    user.password_hash = hash_password(payload.new_password)
    user.token_version = int(user.token_version or 1) + 1
    new_token = create_access_token(user.id, user.role.name, user.token_version)
    db.commit()
    return {"message": "Password updated successfully.", "access_token": new_token}
