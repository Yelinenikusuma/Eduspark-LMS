from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user, require_student
from app.models.auth import StudentProfile, User
from app.models.career import (
    Challenge,
    ChallengeSubmission,
    CodingProblem,
    CodingSubmission,
    InterviewQuestion,
    MockInterview,
)
from app.services.code_runner import evaluate_code_safely

router = APIRouter(prefix="/career", tags=["Career Development"])


class MockStartPayload(BaseModel):
    interview_type: str = "technical"  # technical | hr | mixed
    subject: str = "Python"
    duration_minutes: int = 20
    question_count: int = 5


class MockSubmitPayload(BaseModel):
    answers: list[dict]  # [{"question": "...", "answer": "..."}]


class CodeSubmitPayload(BaseModel):
    problem_id: int
    language: str
    code: str


class ChallengeSubmitPayload(BaseModel):
    solution_text: str
    solution_url: Optional[str] = None


# -------------------- Interview Kit --------------------
@router.get("/interview-kit")
def list_interview_questions(
    category: Optional[str] = None,
    difficulty: Optional[str] = None,
    search: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(InterviewQuestion)
    if category and category != "All":
        q = q.filter(InterviewQuestion.category == category)
    if difficulty and difficulty != "All":
        q = q.filter(InterviewQuestion.difficulty == difficulty)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (InterviewQuestion.question.ilike(term))
            | (InterviewQuestion.answer.ilike(term))
            | (InterviewQuestion.tags.ilike(term))
        )
    rows = q.order_by(InterviewQuestion.category.asc(), InterviewQuestion.id.asc()).all()
    categories = [r[0] for r in db.query(InterviewQuestion.category).distinct().order_by(InterviewQuestion.category.asc()).all()]
    return {
        "categories": categories,
        "items": [
            {
                "id": r.id,
                "category": r.category,
                "difficulty": r.difficulty,
                "question": r.question,
                "answer": r.answer,
                "tags": r.tags,
            }
            for r in rows
        ],
    }


# -------------------- Mock Interviews --------------------
@router.get("/mock-interviews")
def list_mock_interviews(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(MockInterview)
        .filter(MockInterview.student_id == student.id)
        .order_by(MockInterview.started_at.desc())
        .all()
    )
    return [
        {
            "id": m.id,
            "interview_type": m.interview_type,
            "subject": m.subject,
            "duration_minutes": m.duration_minutes,
            "questions_json": m.questions_json,
            "answers_json": m.answers_json,
            "score": float(m.score) if m.score is not None else None,
            "feedback": m.feedback,
            "status": m.status,
            "started_at": m.started_at.isoformat() if m.started_at else None,
            "completed_at": m.completed_at.isoformat() if m.completed_at else None,
        }
        for m in rows
    ]


@router.post("/mock-interviews/start", status_code=status.HTTP_201_CREATED)
def start_mock_interview(
    payload: MockStartPayload,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    q = db.query(InterviewQuestion)
    if payload.interview_type == "hr":
        q = q.filter(InterviewQuestion.category == "HR")
    elif payload.interview_type == "technical" and payload.subject != "All":
        q = q.filter(InterviewQuestion.category == payload.subject)
    picked = q.limit(max(3, min(10, payload.question_count))).all()
    if not picked:
        picked = db.query(InterviewQuestion).limit(5).all()
    questions = [
        {"id": item.id, "category": item.category, "difficulty": item.difficulty, "question": item.question}
        for item in picked
    ]
    mi = MockInterview(
        student_id=student.id,
        interview_type=payload.interview_type,
        subject=payload.subject,
        duration_minutes=payload.duration_minutes,
        questions_json=questions,
        status="in_progress",
    )
    db.add(mi)
    db.commit()
    db.refresh(mi)
    return {
        "id": mi.id,
        "interview_type": mi.interview_type,
        "subject": mi.subject,
        "duration_minutes": mi.duration_minutes,
        "questions_json": questions,
        "status": mi.status,
    }


@router.post("/mock-interviews/{interview_id}/submit")
def submit_mock_interview(
    interview_id: int,
    payload: MockSubmitPayload,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    mi = (
        db.query(MockInterview)
        .filter(MockInterview.id == interview_id, MockInterview.student_id == student.id)
        .first()
    )
    if not mi:
        raise HTTPException(status_code=404, detail="Mock interview not found.")
    total_q = max(len(mi.questions_json or []), 1)
    answered_score = 0.0
    for item in payload.answers:
        txt = (item.get("answer") or "").strip()
        words = len(txt.split())
        if words >= 25:
            answered_score += 100.0
        elif words >= 12:
            answered_score += 75.0
        elif words >= 4:
            answered_score += 45.0
    score = round(min(100.0, answered_score / total_q), 1)
    if score >= 80:
        fb = "Strong, well-structured responses! Keep practicing system design trade-offs and concise STAR examples."
    elif score >= 55:
        fb = "Good foundation. Expand your answers with concrete examples, edge cases, and real project impact."
    else:
        fb = "Practice elaborating clearly. Review the Interview Kit answers and try another timed round."

    mi.answers_json = payload.answers
    mi.score = score
    mi.feedback = fb
    mi.status = "completed"
    mi.completed_at = datetime.utcnow()
    db.commit()
    return {"id": mi.id, "score": score, "feedback": fb, "status": "completed"}


# -------------------- Coding Problems --------------------
@router.get("/coding-problems")
def list_coding_problems(
    language: Optional[str] = None,
    difficulty: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(CodingProblem)
    if language and language != "All":
        q = q.filter(CodingProblem.language == language)
    if difficulty and difficulty != "All":
        q = q.filter(CodingProblem.difficulty == difficulty)
    problems = q.order_by(CodingProblem.id.asc()).all()

    solved_ids = set()
    if user.role.name == "student":
        solved_ids = {
            r[0]
            for r in db.query(CodingSubmission.problem_id)
            .filter(
                CodingSubmission.student_id == user.id,
                CodingSubmission.status == "accepted",
            )
            .all()
        }
    return [
        {
            "id": p.id,
            "title": p.title,
            "slug": p.slug,
            "language": p.language,
            "difficulty": p.difficulty,
            "description": p.description,
            "input_format": p.input_format,
            "output_format": p.output_format,
            "starter_code": p.starter_code,
            "test_cases": p.test_cases_json,
            "points": p.points,
            "solved": p.id in solved_ids,
        }
        for p in problems
    ]


@router.post("/coding-problems/submit")
def submit_code(
    payload: CodeSubmitPayload,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    problem = db.query(CodingProblem).filter(CodingProblem.id == payload.problem_id).first()
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found.")

    result = evaluate_code_safely(
        language=payload.language or problem.language,
        code=payload.code,
        test_cases=problem.test_cases_json or [],
        expected_keywords=problem.expected_keywords_json or [],
        max_points=problem.points,
    )

    already_accepted = (
        db.query(CodingSubmission)
        .filter(
            CodingSubmission.problem_id == problem.id,
            CodingSubmission.student_id == student.id,
            CodingSubmission.status == "accepted",
        )
        .first()
    )
    points_to_add = result["points_awarded"] if not already_accepted and result["status"] == "accepted" else 0

    sub = CodingSubmission(
        problem_id=problem.id,
        student_id=student.id,
        language=payload.language or problem.language,
        code=payload.code,
        status=result["status"],
        passed_cases=result["passed_cases"],
        total_cases=result["total_cases"],
        points_awarded=points_to_add,
        feedback=result["feedback"],
    )
    db.add(sub)
    if points_to_add and student.student_profile:
        student.student_profile.total_points = int(student.student_profile.total_points or 0) + points_to_add
    db.commit()
    return {
        "submission_id": sub.id,
        **result,
        "points_added_to_profile": points_to_add,
    }


@router.get("/coding-submissions")
def my_coding_submissions(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(CodingSubmission, CodingProblem)
        .join(CodingProblem, CodingSubmission.problem_id == CodingProblem.id)
        .filter(CodingSubmission.student_id == student.id)
        .order_by(CodingSubmission.submitted_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": s.id,
            "problem_title": p.title,
            "language": s.language,
            "status": s.status,
            "passed_cases": s.passed_cases,
            "total_cases": s.total_cases,
            "points_awarded": s.points_awarded,
            "feedback": s.feedback,
            "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None,
        }
        for s, p in rows
    ]


# -------------------- Challenges & Leaderboard --------------------
@router.get("/challenges")
def list_challenges(
    challenge_type: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Challenge).filter(Challenge.is_active == True)  # noqa: E712
    if challenge_type and challenge_type != "all":
        q = q.filter(Challenge.challenge_type == challenge_type)
    rows = q.order_by(Challenge.deadline.asc()).all()
    sub_map = {}
    if user.role.name == "student":
        sub_map = {
            s.challenge_id: s
            for s in db.query(ChallengeSubmission).filter(ChallengeSubmission.student_id == user.id).all()
        }
    return [
        {
            "id": c.id,
            "title": c.title,
            "description": c.description,
            "challenge_type": c.challenge_type,
            "subject": c.subject,
            "difficulty": c.difficulty,
            "points": c.points,
            "deadline": c.deadline.isoformat() if c.deadline else None,
            "badge_name": c.badge_name,
            "submission": {
                "id": sub_map[c.id].id,
                "status": sub_map[c.id].status,
                "points_awarded": sub_map[c.id].points_awarded,
            }
            if c.id in sub_map
            else None,
        }
        for c in rows
    ]


@router.post("/challenges/{challenge_id}/submit", status_code=status.HTTP_201_CREATED)
def submit_challenge(
    challenge_id: int,
    payload: ChallengeSubmitPayload,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ch = db.query(Challenge).filter(Challenge.id == challenge_id, Challenge.is_active == True).first()  # noqa: E712
    if not ch:
        raise HTTPException(status_code=404, detail="Challenge not found.")
    existing = (
        db.query(ChallengeSubmission)
        .filter(
            ChallengeSubmission.challenge_id == challenge_id,
            ChallengeSubmission.student_id == student.id,
        )
        .first()
    )
    if existing:
        existing.solution_text = payload.solution_text
        existing.solution_url = payload.solution_url
        db.commit()
        return {"message": "Challenge submission updated.", "points_awarded": existing.points_awarded}
    awarded = ch.points
    sub = ChallengeSubmission(
        challenge_id=ch.id,
        student_id=student.id,
        solution_text=payload.solution_text,
        solution_url=payload.solution_url,
        status="approved",
        points_awarded=awarded,
    )
    db.add(sub)
    if student.student_profile:
        student.student_profile.total_points = int(student.student_profile.total_points or 0) + awarded
    db.commit()
    return {"message": f"Challenge completed! +{awarded} points earned.", "points_awarded": awarded}


@router.get("/leaderboard")
def leaderboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(StudentProfile, User)
        .join(User, StudentProfile.user_id == User.id)
        .filter(User.status == "approved")
        .order_by(desc(StudentProfile.total_points))
        .limit(25)
        .all()
    )
    out = []
    for idx, (sp, u) in enumerate(rows, start=1):
        solved = (
            db.query(CodingSubmission.problem_id)
            .filter(CodingSubmission.student_id == u.id, CodingSubmission.status == "accepted")
            .distinct()
            .count()
        )
        out.append(
            {
                "rank": idx,
                "student_id": u.id,
                "student_name": u.full_name,
                "student_code": sp.student_code,
                "total_points": sp.total_points,
                "solved_problems": solved,
            }
        )
    return out
