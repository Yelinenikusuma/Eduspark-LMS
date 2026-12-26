from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import (
    get_current_user,
    get_student_active_enrollment,
    require_student,
    require_teacher,
)
from app.models.academics import Course
from app.models.auth import User
from app.models.learning import Quiz, QuizAnswer, QuizAttempt, QuizQuestion
from app.services.notifications import create_notification

router = APIRouter(prefix="/quizzes", tags=["Quizzes & Exams"])


class QuestionCreate(BaseModel):
    question_text: str
    question_type: str = "mcq"  # mcq | true_false | short_answer
    options_json: Optional[list[str]] = None
    correct_answer: Optional[str] = None
    marks: int = 5


class QuizCreatePayload(BaseModel):
    course_id: int
    module_id: Optional[int] = None
    batch_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    quiz_type: str = "quiz"
    duration_minutes: int = 30
    passing_marks: int = 40
    scheduled_at: Optional[datetime] = None
    is_published: bool = True
    questions: list[QuestionCreate] = []


class AnswerSubmit(BaseModel):
    question_id: int
    answer_text: str


class AttemptSubmitPayload(BaseModel):
    answers: list[AnswerSubmit]


class ManualGradeItem(BaseModel):
    answer_id: int
    marks_awarded: float = Field(..., ge=0)
    feedback: Optional[str] = None


class ManualGradePayload(BaseModel):
    items: list[ManualGradeItem]


@router.get("/teacher")
def teacher_quizzes(teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    rows = db.query(Quiz).filter(Quiz.teacher_id == teacher.id).order_by(Quiz.created_at.desc()).all()
    out = []
    for q in rows:
        c = db.query(Course).filter(Course.id == q.course_id).first()
        q_cnt = db.query(QuizQuestion).filter(QuizQuestion.quiz_id == q.id).count()
        a_cnt = db.query(QuizAttempt).filter(QuizAttempt.quiz_id == q.id).count()
        out.append(
            {
                "id": q.id,
                "title": q.title,
                "course_id": q.course_id,
                "course_title": c.title if c else None,
                "quiz_type": q.quiz_type,
                "duration_minutes": q.duration_minutes,
                "total_marks": q.total_marks,
                "passing_marks": q.passing_marks,
                "questions_count": q_cnt,
                "attempts_count": a_cnt,
                "is_published": q.is_published,
                "scheduled_at": q.scheduled_at.isoformat() if q.scheduled_at else None,
            }
        )
    return out


@router.post("/teacher", status_code=status.HTTP_201_CREATED)
def create_quiz(
    payload: QuizCreatePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    c = db.query(Course).filter(Course.id == payload.course_id, Course.teacher_id == teacher.id).first()
    if not c:
        raise HTTPException(status_code=403, detail="Unauthorized course.")
    total_marks = sum(q.marks for q in payload.questions) or 100
    quiz = Quiz(
        course_id=payload.course_id,
        module_id=payload.module_id,
        batch_id=payload.batch_id,
        teacher_id=teacher.id,
        title=payload.title,
        description=payload.description,
        quiz_type=payload.quiz_type,
        duration_minutes=payload.duration_minutes,
        total_marks=total_marks,
        passing_marks=payload.passing_marks,
        scheduled_at=payload.scheduled_at,
        is_published=payload.is_published,
    )
    db.add(quiz)
    db.flush()
    for idx, q in enumerate(payload.questions, start=1):
        db.add(
            QuizQuestion(
                quiz_id=quiz.id,
                question_text=q.question_text,
                question_type=q.question_type,
                options_json=q.options_json,
                correct_answer=q.correct_answer,
                marks=q.marks,
                sort_order=idx,
            )
        )
    db.commit()
    db.refresh(quiz)
    return {"id": quiz.id, "title": quiz.title, "total_marks": quiz.total_marks}


@router.get("/teacher/{quiz_id}/attempts")
def quiz_attempts_for_teacher(
    quiz_id: int,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.teacher_id == teacher.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found or unauthorized.")
    attempts = db.query(QuizAttempt).filter(QuizAttempt.quiz_id == quiz_id).order_by(QuizAttempt.submitted_at.desc()).all()
    out = []
    for att in attempts:
        stu = db.query(User).filter(User.id == att.student_id).first()
        answers = db.query(QuizAnswer).filter(QuizAnswer.attempt_id == att.id).all()
        ans_list = []
        for a in answers:
            qq = db.query(QuizQuestion).filter(QuizQuestion.id == a.question_id).first()
            ans_list.append(
                {
                    "id": a.id,
                    "question_text": qq.question_text if qq else "",
                    "question_type": qq.question_type if qq else "",
                    "max_marks": qq.marks if qq else 0,
                    "answer_text": a.answer_text,
                    "is_correct": a.is_correct,
                    "marks_awarded": float(a.marks_awarded or 0),
                    "feedback": a.feedback,
                }
            )
        out.append(
            {
                "id": att.id,
                "student_name": stu.full_name if stu else None,
                "status": att.status,
                "score": float(att.score or 0),
                "max_score": att.max_score,
                "passed": att.passed,
                "submitted_at": att.submitted_at.isoformat() if att.submitted_at else None,
                "answers": ans_list,
            }
        )
    return out


@router.put("/attempts/{attempt_id}/grade")
def grade_attempt_manual(
    attempt_id: int,
    payload: ManualGradePayload,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    att = db.query(QuizAttempt).filter(QuizAttempt.id == attempt_id).first()
    if not att:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    quiz = db.query(Quiz).filter(Quiz.id == att.quiz_id, Quiz.teacher_id == teacher.id).first()
    if not quiz:
        raise HTTPException(status_code=403, detail="Unauthorized.")
    for item in payload.items:
        ans = db.query(QuizAnswer).filter(QuizAnswer.id == item.answer_id, QuizAnswer.attempt_id == att.id).first()
        if ans:
            ans.marks_awarded = item.marks_awarded
            ans.feedback = item.feedback
            ans.is_correct = item.marks_awarded > 0
    db.flush()
    total_score = sum(
        float(a.marks_awarded or 0)
        for a in db.query(QuizAnswer).filter(QuizAnswer.attempt_id == att.id).all()
    )
    att.score = total_score
    att.passed = total_score >= quiz.passing_marks
    att.status = "graded"
    att.graded_by = teacher.id
    create_notification(
        db,
        user_id=att.student_id,
        title="Quiz Graded",
        message=f"Your attempt for '{quiz.title}' scored {total_score}/{att.max_score}.",
        category="grade",
        link_url="/student/classes",
    )
    db.commit()
    return {"message": "Quiz attempt graded.", "score": total_score, "passed": att.passed}


@router.get("/student")
def student_quizzes(student: User = Depends(require_student), db: Session = Depends(get_db)):
    ce = get_student_active_enrollment(db, student.id)
    if not ce:
        return []
    quizzes = (
        db.query(Quiz)
        .filter(
            Quiz.course_id == ce.course_id,
            Quiz.is_published == True,  # noqa: E712
            (Quiz.batch_id == None) | (Quiz.batch_id == ce.batch_id),  # noqa: E711
        )
        .order_by(Quiz.created_at.desc())
        .all()
    )
    out = []
    for q in quizzes:
        att = (
            db.query(QuizAttempt)
            .filter(QuizAttempt.quiz_id == q.id, QuizAttempt.student_id == student.id)
            .order_by(QuizAttempt.submitted_at.desc())
            .first()
        )
        out.append(
            {
                "id": q.id,
                "title": q.title,
                "description": q.description,
                "quiz_type": q.quiz_type,
                "duration_minutes": q.duration_minutes,
                "total_marks": q.total_marks,
                "passing_marks": q.passing_marks,
                "scheduled_at": q.scheduled_at.isoformat() if q.scheduled_at else None,
                "latest_attempt": {
                    "id": att.id,
                    "score": float(att.score or 0),
                    "max_score": att.max_score,
                    "passed": att.passed,
                    "status": att.status,
                }
                if att
                else None,
            }
        )
    return out


@router.get("/{quiz_id}")
def get_quiz_detail(quiz_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    is_student = user.role.name == "student"
    if is_student:
        ce = get_student_active_enrollment(db, user.id)
        if not ce or ce.course_id != q.course_id:
            raise HTTPException(status_code=403, detail="Unauthorized quiz access.")
    questions = (
        db.query(QuizQuestion)
        .filter(QuizQuestion.quiz_id == q.id)
        .order_by(QuizQuestion.sort_order.asc())
        .all()
    )
    return {
        "id": q.id,
        "title": q.title,
        "description": q.description,
        "quiz_type": q.quiz_type,
        "duration_minutes": q.duration_minutes,
        "total_marks": q.total_marks,
        "passing_marks": q.passing_marks,
        "questions": [
            {
                "id": qq.id,
                "question_text": qq.question_text,
                "question_type": qq.question_type,
                "options_json": qq.options_json,
                "marks": qq.marks,
                # Never expose correct answers to students before grading
                "correct_answer": None if is_student else qq.correct_answer,
            }
            for qq in questions
        ],
    }


@router.post("/{quiz_id}/attempt")
def submit_quiz_attempt(
    quiz_id: int,
    payload: AttemptSubmitPayload,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ce = get_student_active_enrollment(db, student.id)
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.is_published == True).first()  # noqa: E712
    if not quiz or not ce or quiz.course_id != ce.course_id:
        raise HTTPException(status_code=403, detail="Unauthorized quiz attempt.")
    questions = {
        qq.id: qq
        for qq in db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).all()
    }
    max_score = sum(qq.marks for qq in questions.values())
    has_manual = False
    auto_score = 0.0

    att = QuizAttempt(
        quiz_id=quiz.id,
        student_id=student.id,
        status="submitted",
        score=0.0,
        max_score=max_score,
        passed=False,
        submitted_at=datetime.utcnow(),
    )
    db.add(att)
    db.flush()

    for ans in payload.answers:
        qq = questions.get(ans.question_id)
        if not qq:
            continue
        is_correct = None
        awarded = 0.0
        if qq.question_type in ("mcq", "true_false"):
            expected = (qq.correct_answer or "").strip().lower()
            given = (ans.answer_text or "").strip().lower()
            is_correct = expected == given and expected != ""
            awarded = float(qq.marks) if is_correct else 0.0
            auto_score += awarded
        else:
            has_manual = True
        db.add(
            QuizAnswer(
                attempt_id=att.id,
                question_id=qq.id,
                answer_text=ans.answer_text,
                is_correct=is_correct,
                marks_awarded=awarded,
            )
        )

    att.score = auto_score
    if not has_manual:
        att.status = "graded"
        att.passed = auto_score >= quiz.passing_marks
    db.commit()
    return {
        "attempt_id": att.id,
        "score": auto_score,
        "max_score": max_score,
        "status": att.status,
        "passed": att.passed,
        "needs_manual_grading": has_manual,
    }
