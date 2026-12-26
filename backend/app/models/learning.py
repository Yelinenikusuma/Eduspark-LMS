from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from app.database import Base


class ClassSession(Base):
    __tablename__ = "classes"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    module_id = Column(
        Integer, ForeignKey("course_modules.id", ondelete="SET NULL"), nullable=True
    )
    lesson_id = Column(
        Integer, ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True
    )
    batch_id = Column(
        Integer, ForeignKey("batches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(220), nullable=False)
    description = Column(Text, nullable=True)
    class_type = Column(
        Enum("recorded", "live", name="class_type_enum"),
        nullable=False,
        default="recorded",
    )
    video_url = Column(String(600), nullable=True)
    meeting_link = Column(String(600), nullable=True)
    scheduled_at = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, nullable=False, default=60)
    status = Column(
        Enum("scheduled", "live", "completed", "cancelled", name="class_status_enum"),
        nullable=False,
        default="scheduled",
    )
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class ClassSchedule(Base):
    __tablename__ = "class_schedules"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(
        Integer, ForeignKey("batches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id = Column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    day_of_week = Column(
        Enum(
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
            name="dow_enum",
        ),
        nullable=False,
    )
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    meeting_link = Column(String(600), nullable=True)
    room_or_mode = Column(String(120), nullable=False, default="Online Live")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class StudyMaterial(Base):
    __tablename__ = "study_materials"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    module_id = Column(
        Integer, ForeignKey("course_modules.id", ondelete="SET NULL"), nullable=True
    )
    batch_id = Column(
        Integer, ForeignKey("batches.id", ondelete="SET NULL"), nullable=True
    )
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(220), nullable=False)
    subject = Column(String(120), nullable=False, default="General", index=True)
    description = Column(Text, nullable=True)
    file_url = Column(String(600), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(40), nullable=False)
    file_size_bytes = Column(Integer, nullable=False, default=0)
    download_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    module_id = Column(
        Integer, ForeignKey("course_modules.id", ondelete="SET NULL"), nullable=True
    )
    batch_id = Column(
        Integer, ForeignKey("batches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(220), nullable=False)
    description = Column(Text, nullable=False)
    due_date = Column(DateTime, nullable=False)
    max_marks = Column(Integer, nullable=False, default=100)
    attachment_url = Column(String(600), nullable=True)
    attachment_name = Column(String(255), nullable=True)
    status = Column(
        Enum("active", "closed", "draft", name="assignment_status_enum"),
        nullable=False,
        default="active",
    )
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class AssignmentSubmission(Base):
    __tablename__ = "assignment_submissions"
    __table_args__ = (
        UniqueConstraint("assignment_id", "student_id", name="uq_assignment_student"),
    )

    id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(
        Integer, ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False
    )
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    submission_text = Column(Text, nullable=True)
    file_url = Column(String(600), nullable=True)
    file_name = Column(String(255), nullable=True)
    status = Column(
        Enum(
            "submitted",
            "graded",
            "resubmit_requested",
            name="submission_status_enum",
        ),
        nullable=False,
        default="submitted",
    )
    marks = Column(Numeric(6, 2), nullable=True)
    feedback = Column(Text, nullable=True)
    graded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    submitted_at = Column(DateTime, nullable=False, server_default=func.now())
    graded_at = Column(DateTime, nullable=True)


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    module_id = Column(
        Integer, ForeignKey("course_modules.id", ondelete="SET NULL"), nullable=True
    )
    batch_id = Column(
        Integer, ForeignKey("batches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(220), nullable=False)
    description = Column(Text, nullable=True)
    quiz_type = Column(
        Enum("quiz", "exam", name="quiz_type_enum"), nullable=False, default="quiz"
    )
    duration_minutes = Column(Integer, nullable=False, default=30)
    total_marks = Column(Integer, nullable=False, default=100)
    passing_marks = Column(Integer, nullable=False, default=40)
    scheduled_at = Column(DateTime, nullable=True)
    is_published = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(
        Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_text = Column(Text, nullable=False)
    question_type = Column(
        Enum("mcq", "true_false", "short_answer", name="question_type_enum"),
        nullable=False,
        default="mcq",
    )
    options_json = Column(JSON, nullable=True)
    correct_answer = Column(Text, nullable=True)
    marks = Column(Integer, nullable=False, default=5)
    sort_order = Column(Integer, nullable=False, default=1)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(
        Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status = Column(
        Enum("in_progress", "submitted", "graded", name="attempt_status_enum"),
        nullable=False,
        default="submitted",
    )
    score = Column(Numeric(6, 2), nullable=False, default=0.00)
    max_score = Column(Integer, nullable=False, default=0)
    passed = Column(Boolean, nullable=False, default=False)
    started_at = Column(DateTime, nullable=False, server_default=func.now())
    submitted_at = Column(DateTime, nullable=True)
    graded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class QuizAnswer(Base):
    __tablename__ = "quiz_answers"

    id = Column(Integer, primary_key=True, index=True)
    attempt_id = Column(
        Integer,
        ForeignKey("quiz_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id = Column(
        Integer, ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False
    )
    answer_text = Column(Text, nullable=True)
    is_correct = Column(Boolean, nullable=True)
    marks_awarded = Column(Numeric(6, 2), nullable=False, default=0.00)
    feedback = Column(Text, nullable=True)


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint(
            "batch_id", "student_id", "attendance_date", name="uq_batch_student_date"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(
        Integer, ForeignKey("batches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id = Column(
        Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    attendance_date = Column(Date, nullable=False, index=True)
    status = Column(
        Enum("present", "absent", "late", "excused", name="attendance_status_enum"),
        nullable=False,
        default="present",
    )
    remarks = Column(String(255), nullable=True)
    marked_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
