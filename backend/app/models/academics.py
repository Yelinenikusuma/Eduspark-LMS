from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship
from app.database import Base


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, unique=True)
    slug = Column(String(140), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(
        Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    slug = Column(String(220), nullable=False, unique=True)
    description = Column(Text, nullable=False)
    thumbnail_url = Column(String(500), nullable=True)
    level = Column(
        Enum("beginner", "intermediate", "advanced", name="course_level_enum"),
        nullable=False,
        default="beginner",
    )
    language = Column(String(60), nullable=False, default="English")
    duration_weeks = Column(Integer, nullable=False, default=12)
    duration_hours = Column(Integer, nullable=False, default=120)
    learning_objectives = Column(Text, nullable=True)
    prerequisites = Column(Text, nullable=True)
    is_free = Column(Boolean, nullable=False, default=True)
    price = Column(Numeric(10, 2), nullable=False, default=0.00)
    approval_status = Column(
        Enum("draft", "pending", "approved", "rejected", name="course_approval_enum"),
        nullable=False,
        default="draft",
        index=True,
    )
    rejection_reason = Column(Text, nullable=True)
    is_published = Column(Boolean, nullable=False, default=False)
    approved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    submitted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    modules = relationship(
        "CourseModule",
        back_populates="course",
        cascade="all, delete-orphan",
        order_by="CourseModule.sort_order",
    )


class CourseModule(Base):
    __tablename__ = "course_modules"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    sort_order = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    course = relationship("Course", back_populates="modules")
    lessons = relationship(
        "Lesson",
        back_populates="module",
        cascade="all, delete-orphan",
        order_by="Lesson.sort_order",
    )


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    module_id = Column(
        Integer,
        ForeignKey("course_modules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id = Column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = Column(String(220), nullable=False)
    description = Column(Text, nullable=True)
    lesson_type = Column(
        Enum("video", "reading", "live", "lab", name="lesson_type_enum"),
        nullable=False,
        default="video",
    )
    video_url = Column(String(600), nullable=True)
    duration_minutes = Column(Integer, nullable=False, default=45)
    content = Column(Text, nullable=True)
    sort_order = Column(Integer, nullable=False, default=1)
    is_preview = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    module = relationship("CourseModule", back_populates="lessons")


class Batch(Base):
    __tablename__ = "batches"

    id = Column(Integer, primary_key=True, index=True)
    batch_number = Column(String(50), nullable=False, unique=True)
    name = Column(String(180), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False, index=True)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    max_students = Column(Integer, nullable=False, default=60)
    status = Column(
        Enum("upcoming", "active", "completed", "archived", name="batch_status_enum"),
        nullable=False,
        default="active",
        index=True,
    )
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class BatchTeacher(Base):
    __tablename__ = "batch_teachers"
    __table_args__ = (
        UniqueConstraint("batch_id", "teacher_id", name="uq_batch_teacher"),
    )

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(
        Integer, ForeignKey("batches.id", ondelete="CASCADE"), nullable=False
    )
    teacher_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    is_primary = Column(Boolean, nullable=False, default=True)
    assigned_at = Column(DateTime, nullable=False, server_default=func.now())


class BatchStudent(Base):
    __tablename__ = "batch_students"
    __table_args__ = (
        Index("idx_bs_batch_active", "batch_id", "is_active"),
        Index("idx_bs_student_active", "student_id", "is_active"),
        Index(
            "uq_sqlite_one_active_batch",
            "student_id",
            unique=True,
            sqlite_where=(Column("is_active") == True),  # noqa: E712
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    assigned_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assigned_at = Column(DateTime, nullable=False, server_default=func.now())
    removed_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)


class CourseEnrollment(Base):
    __tablename__ = "course_enrollments"
    __table_args__ = (
        Index("idx_ce_course_status", "course_id", "status"),
        Index("idx_ce_batch_status", "batch_id", "status"),
        Index(
            "uq_sqlite_one_active_course",
            "student_id",
            unique=True,
            sqlite_where=(Column("is_active") == True),  # noqa: E712
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    status = Column(
        Enum(
            "active",
            "completed",
            "transferred",
            "dropped",
            name="enrollment_status_enum",
        ),
        nullable=False,
        default="active",
    )
    is_active = Column(Boolean, nullable=False, default=True)
    progress_percent = Column(Numeric(5, 2), nullable=False, default=0.00)
    enrolled_at = Column(DateTime, nullable=False, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    assigned_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (
        UniqueConstraint("student_id", "lesson_id", name="uq_student_lesson"),
    )

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    course_id = Column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    lesson_id = Column(
        Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False
    )
    is_completed = Column(Boolean, nullable=False, default=False)
    watched_seconds = Column(Integer, nullable=False, default=0)
    last_watched_at = Column(DateTime, nullable=False, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)
