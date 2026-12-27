from datetime import date, datetime, time, timedelta
from sqlalchemy.orm import Session

from app.config import settings
from app.models.academics import (
    Batch,
    BatchStudent,
    BatchTeacher,
    Category,
    Course,
    CourseEnrollment,
    CourseModule,
    Lesson,
    LessonProgress,
)
from app.models.auth import (
    Role,
    StudentApprovalHistory,
    StudentProfile,
    TeacherApprovalHistory,
    TeacherProfile,
    User,
)
from app.models.career import (
    Challenge,
    CodingProblem,
    InterviewQuestion,
    JobDrive,
)
from app.models.learning import (
    Assignment,
    Attendance,
    ClassSchedule,
    ClassSession,
    Quiz,
    QuizQuestion,
    StudyMaterial,
)
from app.models.platform import Announcement, Notification, SystemSetting
from app.services.security import hash_password


def seed_database(db: Session) -> None:
    """Idempotently seed roles, Super Admin (Kusuma), and optional demo institute data."""
    # 1. Roles
    for name, desc in [
        ("super_admin", "Super Administrator with full platform control (Kusuma)"),
        ("teacher", "Faculty / Trainer managing assigned courses and batches"),
        ("student", "Enrolled learner in a single active batch and course"),
    ]:
        if not db.query(Role).filter(Role.name == name).first():
            db.add(Role(name=name, description=desc))
    db.flush()

    admin_role = db.query(Role).filter(Role.name == "super_admin").first()
    teacher_role = db.query(Role).filter(Role.name == "teacher").first()
    student_role = db.query(Role).filter(Role.name == "student").first()

    # 2. Super Admin – Kusuma
        # 2. Super Admin
    # Preserve an existing Super Admin account.
    kusuma = (
        db.query(User)
        .filter(User.role_id == admin_role.id)
        .first()
    )

    # Create Super Admin only when one does not already exist.
    if not kusuma:
        required_fields = {
            "ADMIN_FULL_NAME": settings.ADMIN_FULL_NAME,
            "ADMIN_EMAIL": settings.ADMIN_EMAIL,
            "ADMIN_PASSWORD": settings.ADMIN_PASSWORD,
            "ADMIN_PHONE": settings.ADMIN_PHONE,
        }

        missing_fields = [
            key for key, value in required_fields.items()
            if not value or not value.strip()
        ]

        if missing_fields:
            raise RuntimeError(
                "Missing Super Admin configuration: "
                + ", ".join(missing_fields)
            )

        kusuma = User(
            role_id=admin_role.id,
            full_name=settings.ADMIN_FULL_NAME.strip(),
            email=settings.ADMIN_EMAIL.strip().lower(),
            phone=settings.ADMIN_PHONE.strip(),
            password_hash=hash_password(settings.ADMIN_PASSWORD),
            status="approved",
            is_active=True,
        )
        db.add(kusuma)
        db.flush()

    # 3. Default system settings
    default_settings = {
        "institute_name": ("EduSpark", "Official platform name"),
        "tagline": ("Learn. Grow. Shine.", "Official platform tagline"),
        "support_email": ("support@eduspark.edu", "Support contact email"),
        "min_attendance_for_cert": ("75", "Minimum attendance % recommended for certification"),
        "allow_student_registration": ("true", "Enable student self-registration"),
        "allow_teacher_registration": ("true", "Enable teacher self-registration"),
    }
    for k, (v, d) in default_settings.items():
        if not db.query(SystemSetting).filter(SystemSetting.setting_key == k).first():
            db.add(SystemSetting(setting_key=k, setting_value=v, description=d, updated_by=kusuma.id))

    if not settings.SEED_DEMO_DATA:
        db.commit()
        return

    # Only seed rich sample institute records if no categories exist yet
    if db.query(Category).count() > 0:
        db.commit()
        return

    # 4. Categories
    cat_pfs = Category(name="Python Full Stack", slug="python-full-stack", description="End-to-end Python, FastAPI, SQL & React engineering")
    cat_jfs = Category(name="Java Full Stack", slug="java-full-stack", description="Enterprise Java, Spring Boot & frontend engineering")
    cat_ds = Category(name="Data Science & AI", slug="data-science-ai", description="Analytics, ML, Python data stack & SQL")
    db.add_all([cat_pfs, cat_jfs, cat_ds])
    db.flush()

    # 5. Teachers (2 approved + 1 pending)
    t1 = User(
        role_id=teacher_role.id,
        full_name="Arjun Reddy",
        email="arjun@eduspark.edu",
        phone="+91-9848011223",
        password_hash=hash_password("Teacher@2026"),
        status="approved",
        is_active=True,
    )
    t2 = User(
        role_id=teacher_role.id,
        full_name="Meera Nair",
        email="meera@eduspark.edu",
        phone="+91-9848044556",
        password_hash=hash_password("Teacher@2026"),
        status="approved",
        is_active=True,
    )
    t_pending = User(
        role_id=teacher_role.id,
        full_name="Karthik Varma",
        email="karthik.new@eduspark.edu",
        phone="+91-9848077889",
        password_hash=hash_password("Teacher@2026"),
        status="pending",
        is_active=True,
    )
    db.add_all([t1, t2, t_pending])
    db.flush()

    db.add_all([
        TeacherProfile(
            user_id=t1.id, employee_code="EST-2026-001", qualification="M.Tech Computer Science",
            years_of_experience=7.5, specialization="Python, FastAPI, React & MySQL",
            bio="Senior full-stack architect mentoring industry-ready engineers.",
            approved_by=kusuma.id, approved_at=datetime.utcnow(),
        ),
        TeacherProfile(
            user_id=t2.id, employee_code="EST-2026-002", qualification="M.Sc Data Science",
            years_of_experience=6.0, specialization="Java, SQL & Data Analytics",
            bio="Specialist in backend systems, algorithms, and data pipelines.",
            approved_by=kusuma.id, approved_at=datetime.utcnow(),
        ),
        TeacherProfile(
            user_id=t_pending.id, qualification="B.Tech IT",
            years_of_experience=4.0, specialization="JavaScript & React Frontend",
        ),
        TeacherApprovalHistory(teacher_user_id=t1.id, action="approved", reason="Verified credentials", acted_by=kusuma.id),
        TeacherApprovalHistory(teacher_user_id=t2.id, action="approved", reason="Verified credentials", acted_by=kusuma.id),
        TeacherApprovalHistory(teacher_user_id=t_pending.id, action="submitted", reason="New registration"),
    ])

    # 6. Courses (2 published + 1 pending approval)
    c_python = Course(
        category_id=cat_pfs.id, teacher_id=t1.id,
        title="Python Full Stack Development",
        slug="python-full-stack-development",
        description="Master Python, OOP, FastAPI, MySQL database design, REST APIs, React.js, Tailwind CSS, and deployment.",
        level="intermediate", language="English", duration_weeks=20, duration_hours=240,
        learning_objectives="Build production REST APIs with FastAPI; Design normalized MySQL schemas; Craft responsive React apps.",
        prerequisites="Basic programming aptitude and logical thinking.",
        is_free=True, price=0, approval_status="approved", is_published=True,
        approved_by=kusuma.id, approved_at=datetime.utcnow(), submitted_at=datetime.utcnow(),
    )
    c_java = Course(
        category_id=cat_jfs.id, teacher_id=t2.id,
        title="Java Full Stack Development",
        slug="java-full-stack-development",
        description="Core Java, Collections, JDBC, Spring Boot microservices, MySQL, and modern React frontends.",
        level="intermediate", language="English", duration_weeks=20, duration_hours=230,
        learning_objectives="Write clean enterprise Java; Build RESTful Spring Boot services; Integrate React UIs.",
        prerequisites="No prior Java experience required.",
        is_free=True, price=0, approval_status="approved", is_published=True,
        approved_by=kusuma.id, approved_at=datetime.utcnow(), submitted_at=datetime.utcnow(),
    )
    c_ds_pending = Course(
        category_id=cat_ds.id, teacher_id=t2.id,
        title="Applied Data Science with Python",
        slug="applied-data-science-with-python",
        description="Data wrangling, Pandas, NumPy, visualization, SQL analytics, and introductory machine learning.",
        level="beginner", language="English", duration_weeks=16, duration_hours=180,
        is_free=True, price=0, approval_status="pending", is_published=False,
        submitted_at=datetime.utcnow(),
    )
    db.add_all([c_python, c_java, c_ds_pending])
    db.flush()

    # Modules & Lessons for Python Full Stack
    m1 = CourseModule(course_id=c_python.id, title="Module 1: Python Fundamentals", description="Syntax, loops, functions, and data structures", sort_order=1)
    m2 = CourseModule(course_id=c_python.id, title="Module 2: Backend with FastAPI & MySQL", description="APIs, SQLAlchemy ORM, JWT auth, and normalization", sort_order=2)
    m3 = CourseModule(course_id=c_python.id, title="Module 3: React Frontend Mastery", description="Components, hooks, routing, and Tailwind CSS", sort_order=3)
    db.add_all([m1, m2, m3])
    db.flush()

    ls1 = Lesson(module_id=m1.id, course_id=c_python.id, title="Python Setup & Core Syntax", lesson_type="video", duration_minutes=50, sort_order=1, content="Variables, data types, input/output, and control flow.")
    ls2 = Lesson(module_id=m1.id, course_id=c_python.id, title="Functions, Lists & Dictionaries", lesson_type="video", duration_minutes=65, sort_order=2, content="Writing modular functions and mastering built-in collections.")
    ls3 = Lesson(module_id=m2.id, course_id=c_python.id, title="REST API Design with FastAPI", lesson_type="live", duration_minutes=75, sort_order=1, content="Path operations, Pydantic validation, and dependency injection.")
    ls4 = Lesson(module_id=m2.id, course_id=c_python.id, title="MySQL Schema & SQLAlchemy ORM", lesson_type="video", duration_minutes=70, sort_order=2, content="Foreign keys, indexes, transactions, and queries.")
    ls5 = Lesson(module_id=m3.id, course_id=c_python.id, title="React Hooks & State Architecture", lesson_type="video", duration_minutes=60, sort_order=1, content="useState, useEffect, Context API, and reusable components.")
    db.add_all([ls1, ls2, ls3, ls4, ls5])

    # Module for Java
    jm1 = CourseModule(course_id=c_java.id, title="Module 1: Core Java & OOP", description="Classes, inheritance, polymorphism, and collections", sort_order=1)
    db.add(jm1)
    db.flush()
    db.add(Lesson(module_id=jm1.id, course_id=c_java.id, title="Java Architecture & OOP Pillars", lesson_type="video", duration_minutes=60, sort_order=1))

    # 7. Batches
    b101 = Batch(
        batch_number="Batch 101", name="Python Full Stack – Morning",
        course_id=c_python.id, teacher_id=t1.id,
        start_date=date.today() - timedelta(days=35), end_date=date.today() + timedelta(days=105),
        max_students=50, status="active",
        description="Cohort focusing on Python, FastAPI, MySQL, and React placement readiness.",
    )
    b102 = Batch(
        batch_number="Batch 102", name="Java Full Stack – Evening",
        course_id=c_java.id, teacher_id=t2.id,
        start_date=date.today() - timedelta(days=20), end_date=date.today() + timedelta(days=120),
        max_students=50, status="active",
        description="Evening cohort covering Core Java, Spring Boot, and React.",
    )
    db.add_all([b101, b102])
    db.flush()
    db.add_all([
        BatchTeacher(batch_id=b101.id, teacher_id=t1.id, is_primary=True),
        BatchTeacher(batch_id=b102.id, teacher_id=t2.id, is_primary=True),
    ])

    # 8. Students (2 approved in Batch 101, 1 approved in Batch 102, 1 pending)
    s1 = User(role_id=student_role.id, full_name="Priya Sharma", email="priya@eduspark.edu", phone="+91-9123456701", password_hash=hash_password("Student@2026"), status="approved", is_active=True)
    s2 = User(role_id=student_role.id, full_name="Rahul Verma", email="rahul@eduspark.edu", phone="+91-9123456702", password_hash=hash_password("Student@2026"), status="approved", is_active=True)
    s3 = User(role_id=student_role.id, full_name="Sneha Kulkarni", email="sneha@eduspark.edu", phone="+91-9123456703", password_hash=hash_password("Student@2026"), status="approved", is_active=True)
    s_pending = User(role_id=student_role.id, full_name="Vikram Rao", email="vikram.new@eduspark.edu", phone="+91-9123456704", password_hash=hash_password("Student@2026"), status="pending", is_active=True)
    db.add_all([s1, s2, s3, s_pending])
    db.flush()

    db.add_all([
        StudentProfile(user_id=s1.id, student_code="ES-2026-0001", college_name="JNTU Hyderabad", qualification="B.Tech CSE", graduation_year=2025, technical_background="Python, HTML, CSS", city="Hyderabad", enrollment_date=date.today() - timedelta(days=34), total_points=185, approved_by=kusuma.id, approved_at=datetime.utcnow()),
        StudentProfile(user_id=s2.id, student_code="ES-2026-0002", college_name="CBIT Hyderabad", qualification="B.Tech IT", graduation_year=2026, technical_background="C, Python Basics", city="Hyderabad", enrollment_date=date.today() - timedelta(days=32), total_points=130, approved_by=kusuma.id, approved_at=datetime.utcnow()),
        StudentProfile(user_id=s3.id, student_code="ES-2026-0003", college_name="OU College of Engg", qualification="MCA", graduation_year=2025, technical_background="Java, SQL", city="Secunderabad", enrollment_date=date.today() - timedelta(days=19), total_points=95, approved_by=kusuma.id, approved_at=datetime.utcnow()),
        StudentProfile(user_id=s_pending.id, college_name="VNR VJIET", qualification="B.Tech ECE", graduation_year=2026, technical_background="Basic C & SQL", city="Hyderabad"),
        BatchStudent(batch_id=b101.id, student_id=s1.id, is_active=True, assigned_by=kusuma.id),
        BatchStudent(batch_id=b101.id, student_id=s2.id, is_active=True, assigned_by=kusuma.id),
        BatchStudent(batch_id=b102.id, student_id=s3.id, is_active=True, assigned_by=kusuma.id),
        CourseEnrollment(student_id=s1.id, course_id=c_python.id, batch_id=b101.id, status="active", is_active=True, progress_percent=40.0, assigned_by=kusuma.id),
        CourseEnrollment(student_id=s2.id, course_id=c_python.id, batch_id=b101.id, status="active", is_active=True, progress_percent=20.0, assigned_by=kusuma.id),
        CourseEnrollment(student_id=s3.id, course_id=c_java.id, batch_id=b102.id, status="active", is_active=True, progress_percent=20.0, assigned_by=kusuma.id),
        LessonProgress(student_id=s1.id, course_id=c_python.id, lesson_id=ls1.id, is_completed=True, watched_seconds=2800, completed_at=datetime.utcnow()),
        LessonProgress(student_id=s1.id, course_id=c_python.id, lesson_id=ls2.id, is_completed=True, watched_seconds=3800, completed_at=datetime.utcnow()),
        LessonProgress(student_id=s2.id, course_id=c_python.id, lesson_id=ls1.id, is_completed=True, watched_seconds=2700, completed_at=datetime.utcnow()),
        StudentApprovalHistory(student_user_id=s_pending.id, action="submitted", reason="Awaiting approval"),
    ])

    # 9. Classes, Schedules, Materials, Assignments, Quizzes, Attendance
    db.add_all([
        ClassSession(course_id=c_python.id, module_id=m1.id, batch_id=b101.id, teacher_id=t1.id, title="Python OOP & Decorators Deep Dive", description="Recorded session covering classes, inheritance, and decorators.", class_type="recorded", video_url="https://www.youtube.com/embed/rfscVS0vtbw", duration_minutes=65, status="completed", scheduled_at=datetime.utcnow() - timedelta(days=2)),
        ClassSession(course_id=c_python.id, module_id=m2.id, batch_id=b101.id, teacher_id=t1.id, title="Live Lab: Building JWT Auth in FastAPI", description="Interactive hands-on session implementing secure endpoints.", class_type="live", meeting_link="https://meet.google.com/eduspark-batch101", duration_minutes=75, status="scheduled", scheduled_at=datetime.utcnow() + timedelta(hours=3)),
        ClassSchedule(batch_id=b101.id, course_id=c_python.id, teacher_id=t1.id, title="Python Full Stack Live Class", day_of_week="Monday", start_time=time(9, 30), end_time=time(11, 0), meeting_link="https://meet.google.com/eduspark-batch101"),
        ClassSchedule(batch_id=b101.id, course_id=c_python.id, teacher_id=t1.id, title="SQL & API Practice Lab", day_of_week="Wednesday", start_time=time(9, 30), end_time=time(11, 0), meeting_link="https://meet.google.com/eduspark-batch101"),
        StudyMaterial(course_id=c_python.id, module_id=m1.id, batch_id=b101.id, teacher_id=t1.id, title="Python Core Cheat Sheet", subject="Python", description="Comprehensive reference for syntax, comprehensions, and OOP.", file_url="#", file_name="Python_Core_Notes.pdf", file_type="PDF", file_size_bytes=245760),
        StudyMaterial(course_id=c_python.id, module_id=m2.id, batch_id=b101.id, teacher_id=t1.id, title="MySQL Normalization & Indexing Guide", subject="SQL", description="1NF to 3NF with real LMS schema diagrams.", file_url="#", file_name="MySQL_Guide.pdf", file_type="PDF", file_size_bytes=389120),
        Assignment(course_id=c_python.id, module_id=m2.id, batch_id=b101.id, teacher_id=t1.id, title="Build a FastAPI CRUD API for Library Books", description="Design SQLAlchemy models, Pydantic schemas, and complete CRUD endpoints with validation.", due_date=datetime.utcnow() + timedelta(days=5), max_marks=100, status="active"),
    ])

    quiz = Quiz(
        course_id=c_python.id, module_id=m1.id, batch_id=b101.id, teacher_id=t1.id,
        title="Python Fundamentals Assessment", description="Test your understanding of Python core concepts.",
        quiz_type="quiz", duration_minutes=20, total_marks=20, passing_marks=10,
        scheduled_at=datetime.utcnow() + timedelta(days=2), is_published=True,
    )
    db.add(quiz)
    db.flush()
    db.add_all([
        QuizQuestion(quiz_id=quiz.id, question_text="Which keyword defines a function in Python?", question_type="mcq", options_json=["func", "def", "function", "lambda"], correct_answer="def", marks=5, sort_order=1),
        QuizQuestion(quiz_id=quiz.id, question_text="Lists in Python are immutable.", question_type="true_false", options_json=["True", "False"], correct_answer="False", marks=5, sort_order=2),
        QuizQuestion(quiz_id=quiz.id, question_text="Which HTTP status code indicates resource creation?", question_type="mcq", options_json=["200", "201", "400", "404"], correct_answer="201", marks=5, sort_order=3),
        QuizQuestion(quiz_id=quiz.id, question_text="Explain the difference between INNER JOIN and LEFT JOIN in one sentence.", question_type="short_answer", correct_answer=None, marks=5, sort_order=4),
    ])

    # Attendance history for past 6 days
    for offset in range(1, 7):
        d = date.today() - timedelta(days=offset)
        db.add(Attendance(batch_id=b101.id, course_id=c_python.id, student_id=s1.id, attendance_date=d, status="present" if offset != 4 else "late", marked_by=t1.id))
        db.add(Attendance(batch_id=b101.id, course_id=c_python.id, student_id=s2.id, attendance_date=d, status="present" if offset != 2 else "absent", marked_by=t1.id))
        db.add(Attendance(batch_id=b102.id, course_id=c_java.id, student_id=s3.id, attendance_date=d, status="present", marked_by=t2.id))

    # 10. Career Content (Job Drives, Interview Kit, Coding Problems, Challenges)
    db.add_all([
        JobDrive(company_name="Infosys", role_title="Python Backend Engineer", location="Hyderabad / Hybrid", package_ctc="6.5 – 8.5 LPA", job_type="full_time", description="Build scalable FastAPI microservices and MySQL-backed APIs.", required_skills="Python, FastAPI, SQL, Git, REST APIs", eligibility_criteria="B.Tech / MCA 2024–2026 graduates, >= 60% attendance", min_attendance_percent=60, min_graduation_year=2024, deadline=date.today() + timedelta(days=20), status="published", created_by=kusuma.id),
        JobDrive(company_name="TCS Digital", role_title="Full Stack Developer (React + Python)", location="Bangalore / Hyderabad", package_ctc="7.0 – 9.0 LPA", job_type="full_time", description="Work on modern SaaS portals using React, Tailwind, and Python.", required_skills="React, JavaScript, Python, SQL", eligibility_criteria="All active EduSpark students meeting attendance requirement", min_attendance_percent=70, min_graduation_year=2024, deadline=date.today() + timedelta(days=14), status="published", created_by=kusuma.id),
        JobDrive(company_name="Zoho Labs", role_title="Software Engineer Intern", location="Chennai", package_ctc="₹30,000 / month", job_type="internship", description="6-month product engineering internship with PPO opportunity.", required_skills="Data Structures, Python or Java, SQL", eligibility_criteria="2025–2027 batch", min_attendance_percent=50, deadline=date.today() + timedelta(days=30), status="published", created_by=kusuma.id),
    ])

    iq_seed = [
        ("Python", "easy", "What is the difference between a list and a tuple?", "Lists are mutable (can be modified in place) and use square brackets []. Tuples are immutable and use parentheses (), making them hashable if elements are immutable.", "collections,fundamentals"),
        ("Python", "medium", "How do Python decorators work?", "A decorator is a higher-order function that takes a function as input, wraps it with extra behavior, and returns the enhanced function using the @decorator syntax.", "decorators,oop"),
        ("Python", "hard", "Explain Python's GIL and how it affects concurrency.", "The Global Interpreter Lock allows only one thread to execute Python bytecode at a time in CPython. Use multiprocessing for CPU-bound tasks and asyncio/threading for I/O-bound tasks.", "concurrency,internals"),
        ("SQL", "easy", "What is the difference between WHERE and HAVING?", "WHERE filters rows before grouping (GROUP BY), whereas HAVING filters aggregated groups after GROUP BY.", "sql,aggregation"),
        ("SQL", "medium", "Explain database indexing and its trade-offs.", "Indexes speed up SELECT lookups using B-Tree structures, but add storage overhead and slightly slow down INSERT/UPDATE/DELETE writes.", "performance,mysql"),
        ("Java", "easy", "What is the difference between JDK, JRE, and JVM?", "JVM executes bytecode; JRE includes JVM + libraries to run Java apps; JDK includes JRE + development tools like javac.", "core-java"),
        ("HTML", "easy", "What is semantic HTML and why does it matter?", "Semantic tags like <header>, <nav>, <main>, <article>, and <footer> convey meaning to browsers, screen readers, and search engines, improving accessibility and SEO.", "html,a11y"),
        ("CSS", "medium", "Compare Flexbox and CSS Grid.", "Flexbox is 1D (rows OR columns), ideal for navbars and aligned items. CSS Grid is 2D (rows AND columns), ideal for full page layouts.", "layout,css"),
        ("JavaScript", "medium", "What is a closure in JavaScript?", "A closure is a function that retains access to its lexical outer scope variables even after the outer function has finished executing.", "js,scope"),
        ("React", "medium", "Why are keys important in React lists?", "Keys give elements a stable identity across renders so React's reconciliation algorithm efficiently updates, reorders, or removes only changed DOM nodes.", "react,virtual-dom"),
        ("FastAPI", "easy", "Why does FastAPI use Pydantic models?", "Pydantic enforces automatic request validation, type conversion, serialization, and generates OpenAPI/Swagger documentation seamlessly.", "fastapi,backend"),
        ("Backend", "medium", "How should JWT authentication be secured in production?", "Use strong secret keys from env vars, short expirations, HTTPS-only transport, token versioning/revocation, and verify role & account status on every protected endpoint.", "security,auth"),
        ("HR", "easy", "Tell me about yourself.", "Use the Present–Past–Future structure: summarize your current technical training at EduSpark, highlight 1–2 relevant projects, and connect your goals to the target role.", "behavioral,hr"),
        ("HR", "medium", "Describe a challenging bug you solved.", "Apply the STAR method: Situation, Task, Action (debugging approach, logs, tests), and Result (measurable fix and lesson learned).", "star,behavioral"),
    ]
    for cat, diff, q, a, tags in iq_seed:
        db.add(InterviewQuestion(category=cat, difficulty=diff, question=q, answer=a, tags=tags, created_by=kusuma.id))

    db.add_all([
        CodingProblem(
            title="Two Sum Indices", slug="two-sum-indices", language="Python", difficulty="easy",
            description="Given a list of integers `nums` and an integer `target`, return the indices of the two numbers that add up to `target`.",
            input_format="nums: list[int], target: int", output_format="list[int]",
            starter_code="def two_sum(nums, target):\n    seen = {}\n    # Write your solution here\n    return []",
            test_cases_json=[{"input": "[2,7,11,15], 9", "output": "[0, 1]"}, {"input": "[3,2,4], 6", "output": "[1, 2]"}],
            expected_keywords_json=["def two_sum", "return", "for", "if"], points=15, created_by=t1.id,
        ),
        CodingProblem(
            title="Palindrome Checker", slug="palindrome-checker", language="Python", difficulty="easy",
            description="Return True if a string reads the same forward and backward (ignoring case and spaces).",
            input_format="s: str", output_format="bool",
            starter_code="def is_palindrome(s):\n    # Write your solution here\n    pass",
            test_cases_json=[{"input": "'Race Car'", "output": "True"}, {"input": "'EduSpark'", "output": "False"}],
            expected_keywords_json=["def is_palindrome", "return", "lower"], points=10, created_by=t1.id,
        ),
        CodingProblem(
            title="Top 5 Salaries Query", slug="top-5-salaries-sql", language="SQL", difficulty="medium",
            description="Write a SQL query to fetch the top 5 highest-paid employees ordered by salary descending.",
            input_format="Table: employees(id, name, department, salary)", output_format="Result rows",
            starter_code="SELECT name, salary\nFROM employees\n-- Complete your query",
            test_cases_json=[{"input": "employees table", "output": "Top 5 rows ordered DESC"}],
            expected_keywords_json=["select", "from", "order by", "desc", "limit"], points=20, created_by=t2.id,
        ),
        CodingProblem(
            title="Reverse Array In-Place", slug="reverse-array-js", language="JavaScript", difficulty="easy",
            description="Write a JavaScript function that reverses an array without using the built-in .reverse() method.",
            input_format="arr: number[]", output_format="number[]",
            starter_code="function reverseArray(arr) {\n  // Write your solution\n}",
            test_cases_json=[{"input": "[1,2,3,4]", "output": "[4,3,2,1]"}],
            expected_keywords_json=["function", "for", "return"], points=10, created_by=t1.id,
        ),
        CodingProblem(
            title="Responsive Card Layout", slug="responsive-card-css", language="CSS", difficulty="easy",
            description="Create a responsive 3-column CSS Grid layout that collapses gracefully on smaller viewports.",
            input_format="HTML container .grid", output_format="CSS rules",
            starter_code=".grid {\n  display: grid;\n  /* Add columns and gap */\n}",
            test_cases_json=[{"input": ".grid with 6 cards", "output": "Responsive grid layout"}],
            expected_keywords_json=["display", "grid", "gap"], points=10, created_by=t1.id,
        ),
    ])

    db.add_all([
        Challenge(title="Daily Python Streak: Dictionary Grouping", description="Group a list of student records by batch number using collections.defaultdict and share your clean implementation.", challenge_type="daily", subject="Python", difficulty="easy", points=25, deadline=datetime.utcnow() + timedelta(days=1), badge_name="Python Sprinter", created_by=t1.id),
        Challenge(title="Weekly SQL Challenge: Attendance Analytics", description="Write a SQL query calculating monthly attendance percentages per batch with proper JOINs and CASE expressions.", challenge_type="weekly", subject="SQL", difficulty="medium", points=50, deadline=datetime.utcnow() + timedelta(days=6), badge_name="Query Architect", created_by=t2.id),
        Challenge(title="Frontend Craft: Accessible Modal Component", description="Build a keyboard-accessible React modal with focus trap and Escape-to-close support.", challenge_type="subject", subject="React", difficulty="medium", points=40, deadline=datetime.utcnow() + timedelta(days=10), badge_name="UI Craftsperson", created_by=t1.id),
    ])

    # 11. Announcements & Welcome Notifications
    db.add_all([
        Announcement(title="Welcome to EduSpark!", message="Learn. Grow. Shine. Explore your classes, notes, coding problems, and placement drives directly inside your portal.", audience="all", priority="important", created_by=kusuma.id),
        Announcement(title="Batch 101 Mock Interview Week", message="Book your timed technical & HR mock interview sessions before Friday to prepare for upcoming placement drives.", audience="batch", batch_id=b101.id, priority="normal", created_by=t1.id),
    ])
    db.add_all([
        Notification(user_id=kusuma.id, title="Pending Approvals Waiting", message="1 new teacher and 1 new student registration require your review.", category="admin", link_url="/admin/teacher-approvals"),
        Notification(user_id=s1.id, title="Live Class Today", message="Live Lab: Building JWT Auth in FastAPI starts shortly.", category="class", link_url="/student/classes"),
    ])

    db.commit()
