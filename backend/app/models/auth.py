from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import relationship
from app.database import Base


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False, unique=True)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(190), nullable=False, unique=True, index=True)
    phone = Column(String(30), nullable=True)
    password_hash = Column(String(255), nullable=False)
    avatar_url = Column(String(500), nullable=True)
    status = Column(
        Enum("pending", "approved", "rejected", "suspended", name="user_status_enum"),
        nullable=False,
        default="pending",
        index=True,
    )
    is_active = Column(Boolean, nullable=False, default=True)
    rejection_reason = Column(Text, nullable=True)
    last_login_at = Column(DateTime, nullable=True)
    token_version = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    role = relationship("Role", back_populates="users")
    teacher_profile = relationship(
        "TeacherProfile",
        back_populates="user",
        uselist=False,
        foreign_keys="TeacherProfile.user_id",
        cascade="all, delete-orphan",
    )
    student_profile = relationship(
        "StudentProfile",
        back_populates="user",
        uselist=False,
        foreign_keys="StudentProfile.user_id",
        cascade="all, delete-orphan",
    )


class TeacherProfile(Base):
    __tablename__ = "teacher_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    employee_code = Column(String(50), nullable=True, unique=True)
    qualification = Column(String(200), nullable=False)
    years_of_experience = Column(Numeric(4, 1), nullable=False, default=0.0)
    specialization = Column(String(200), nullable=False)
    bio = Column(Text, nullable=True)
    linkedin_url = Column(String(300), nullable=True)
    approved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user = relationship("User", back_populates="teacher_profile", foreign_keys=[user_id])


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    student_code = Column(String(50), nullable=True, unique=True)
    college_name = Column(String(250), nullable=False)
    qualification = Column(String(200), nullable=False)
    graduation_year = Column(Integer, nullable=False, index=True)
    technical_background = Column(String(255), nullable=True)
    city = Column(String(120), nullable=True)
    bio = Column(Text, nullable=True)
    github_url = Column(String(300), nullable=True)
    linkedin_url = Column(String(300), nullable=True)
    enrollment_date = Column(Date, nullable=True)
    total_points = Column(Integer, nullable=False, default=0)
    approved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user = relationship("User", back_populates="student_profile", foreign_keys=[user_id])


class TeacherApprovalHistory(Base):
    __tablename__ = "teacher_approval_history"

    id = Column(Integer, primary_key=True, index=True)
    teacher_user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action = Column(
        Enum(
            "submitted",
            "approved",
            "rejected",
            "suspended",
            "reactivated",
            name="teacher_approval_action_enum",
        ),
        nullable=False,
    )
    reason = Column(Text, nullable=True)
    acted_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class StudentApprovalHistory(Base):
    __tablename__ = "student_approval_history"

    id = Column(Integer, primary_key=True, index=True)
    student_user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action = Column(
        Enum(
            "submitted",
            "approved",
            "rejected",
            "suspended",
            "reactivated",
            "assigned",
            name="student_approval_action_enum",
        ),
        nullable=False,
    )
    reason = Column(Text, nullable=True)
    batch_id = Column(Integer, nullable=True)
    course_id = Column(Integer, nullable=True)
    acted_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
