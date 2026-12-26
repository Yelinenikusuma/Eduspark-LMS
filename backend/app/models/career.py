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
    UniqueConstraint,
    func,
)
from app.database import Base


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = Column(String(180), nullable=False, default="My Resume")
    template = Column(String(60), nullable=False, default="executive")
    data_json = Column(JSON, nullable=False)
    is_primary = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class JobDrive(Base):
    __tablename__ = "job_drives"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String(180), nullable=False)
    role_title = Column(String(180), nullable=False)
    location = Column(String(150), nullable=False, default="Hyderabad / Hybrid")
    package_ctc = Column(String(100), nullable=True)
    job_type = Column(
        Enum("full_time", "internship", "contract", name="job_type_enum"),
        nullable=False,
        default="full_time",
    )
    description = Column(Text, nullable=False)
    required_skills = Column(Text, nullable=True)
    eligibility_criteria = Column(Text, nullable=True)
    min_attendance_percent = Column(Numeric(5, 2), nullable=False, default=0.00)
    min_graduation_year = Column(Integer, nullable=True)
    deadline = Column(Date, nullable=False, index=True)
    apply_link = Column(String(500), nullable=True)
    status = Column(
        Enum("draft", "published", "closed", name="job_drive_status_enum"),
        nullable=False,
        default="published",
        index=True,
    )
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class JobApplication(Base):
    __tablename__ = "job_applications"
    __table_args__ = (
        UniqueConstraint("job_drive_id", "student_id", name="uq_job_student"),
    )

    id = Column(Integer, primary_key=True, index=True)
    job_drive_id = Column(
        Integer, ForeignKey("job_drives.id", ondelete="CASCADE"), nullable=False
    )
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    resume_id = Column(
        Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True
    )
    resume_url = Column(String(600), nullable=True)
    cover_note = Column(Text, nullable=True)
    status = Column(
        Enum(
            "applied",
            "shortlisted",
            "interview",
            "selected",
            "rejected",
            name="job_app_status_enum",
        ),
        nullable=False,
        default="applied",
    )
    admin_notes = Column(Text, nullable=True)
    applied_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(80), nullable=False, index=True)
    difficulty = Column(
        Enum("easy", "medium", "hard", name="iq_diff_enum"),
        nullable=False,
        default="medium",
        index=True,
    )
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    tags = Column(String(255), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class MockInterview(Base):
    __tablename__ = "mock_interviews"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    interview_type = Column(
        Enum("technical", "hr", "mixed", name="mock_type_enum"),
        nullable=False,
        default="technical",
    )
    subject = Column(String(100), nullable=False)
    duration_minutes = Column(Integer, nullable=False, default=20)
    questions_json = Column(JSON, nullable=False)
    answers_json = Column(JSON, nullable=True)
    score = Column(Numeric(5, 2), nullable=True)
    feedback = Column(Text, nullable=True)
    status = Column(
        Enum("in_progress", "completed", name="mock_status_enum"),
        nullable=False,
        default="in_progress",
    )
    started_at = Column(DateTime, nullable=False, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)


class CodingProblem(Base):
    __tablename__ = "coding_problems"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    slug = Column(String(220), nullable=False, unique=True)
    language = Column(String(60), nullable=False, index=True)
    difficulty = Column(
        Enum("easy", "medium", "hard", name="cp_diff_enum"),
        nullable=False,
        default="easy",
        index=True,
    )
    description = Column(Text, nullable=False)
    input_format = Column(Text, nullable=True)
    output_format = Column(Text, nullable=True)
    starter_code = Column(Text, nullable=True)
    test_cases_json = Column(JSON, nullable=False)
    expected_keywords_json = Column(JSON, nullable=True)
    points = Column(Integer, nullable=False, default=10)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"

    id = Column(Integer, primary_key=True, index=True)
    problem_id = Column(
        Integer,
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    language = Column(String(60), nullable=False)
    code = Column(Text, nullable=False)
    status = Column(
        Enum("accepted", "needs_review", "attempted", name="csub_status_enum"),
        nullable=False,
        default="attempted",
    )
    passed_cases = Column(Integer, nullable=False, default=0)
    total_cases = Column(Integer, nullable=False, default=0)
    points_awarded = Column(Integer, nullable=False, default=0)
    feedback = Column(Text, nullable=True)
    submitted_at = Column(DateTime, nullable=False, server_default=func.now())


class Challenge(Base):
    __tablename__ = "challenges"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(220), nullable=False)
    description = Column(Text, nullable=False)
    challenge_type = Column(
        Enum("daily", "weekly", "subject", name="ch_type_enum"),
        nullable=False,
        default="daily",
    )
    subject = Column(String(100), nullable=False, default="Python")
    difficulty = Column(
        Enum("easy", "medium", "hard", name="ch_diff_enum"),
        nullable=False,
        default="easy",
    )
    points = Column(Integer, nullable=False, default=25)
    deadline = Column(DateTime, nullable=False)
    badge_name = Column(String(120), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class ChallengeSubmission(Base):
    __tablename__ = "challenge_submissions"
    __table_args__ = (
        UniqueConstraint("challenge_id", "student_id", name="uq_challenge_student"),
    )

    id = Column(Integer, primary_key=True, index=True)
    challenge_id = Column(
        Integer, ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False
    )
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    solution_text = Column(Text, nullable=False)
    solution_url = Column(String(500), nullable=True)
    status = Column(
        Enum("submitted", "approved", "rejected", name="chs_status_enum"),
        nullable=False,
        default="submitted",
    )
    points_awarded = Column(Integer, nullable=False, default=0)
    feedback = Column(Text, nullable=True)
    submitted_at = Column(DateTime, nullable=False, server_default=func.now())
