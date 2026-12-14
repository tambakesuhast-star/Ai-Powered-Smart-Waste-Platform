import json
from typing import Dict, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.db.models import EducationalArticle, Quiz, QuizAttempt, QuizQuestion, User
from app.db.session import get_db

router = APIRouter(prefix="/education", tags=["Environmental Education & Segregation Quiz"])


class QuizSubmission(BaseModel):
    answers: Dict[str, int]  # question_id -> chosen_index


@router.get("/articles")
def list_articles(
    topic: Optional[str] = None,
    audience: Optional[str] = None,
    language: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(EducationalArticle).filter(
        EducationalArticle.is_deleted.is_(False),
        EducationalArticle.is_published.is_(True),
    )
    if topic:
        q = q.filter(EducationalArticle.topic.ilike(f"%{topic}%"))
    if audience:
        q = q.filter(EducationalArticle.audience == audience)
    if language:
        q = q.filter(EducationalArticle.language == language)
    rows = q.all()
    return [
        {
            "id": a.id,
            "slug": a.slug,
            "title": a.title,
            "topic": a.topic,
            "summary": a.summary,
            "content_markdown": a.content_markdown,
            "practical_steps": json.loads(a.practical_steps_json or "[]"),
            "language": a.language,
            "audience": a.audience,
            "reading_minutes": a.reading_minutes,
            "source_reference": a.source_reference,
        }
        for a in rows
    ]


@router.get("/quizzes")
def list_quizzes(difficulty: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Quiz).filter(Quiz.is_deleted.is_(False))
    if difficulty:
        q = q.filter(Quiz.difficulty == difficulty)
    quizzes = q.all()
    return [
        {
            "id": qz.id,
            "slug": qz.slug,
            "title": qz.title,
            "description": qz.description,
            "difficulty": qz.difficulty,
            "audience": qz.audience,
            "question_count": len(qz.questions),
            "questions": [
                {
                    "id": qq.id,
                    "prompt": qq.prompt,
                    "question_type": qq.question_type,
                    "image_hint": qq.image_hint,
                    "options": json.loads(qq.options_json or "[]"),
                    "difficulty": qq.difficulty,
                }
                for qq in qz.questions
            ],
        }
        for qz in quizzes
    ]


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(
    quiz_id: str,
    payload: QuizSubmission,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.is_deleted.is_(False)).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    questions = db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).all()
    score = 0
    breakdown = []
    for qq in questions:
        chosen = payload.answers.get(qq.id)
        is_correct = chosen is not None and int(chosen) == qq.correct_option_index
        if is_correct:
            score += 1
        breakdown.append(
            {
                "question_id": qq.id,
                "prompt": qq.prompt,
                "chosen_index": chosen,
                "correct_index": qq.correct_option_index,
                "is_correct": is_correct,
                "explanation": qq.explanation,
            }
        )

    total = len(questions)
    pct = round((score / total) * 100.0, 1) if total > 0 else 0.0

    if user:
        db.add(
            QuizAttempt(
                quiz_id=quiz.id,
                user_id=user.id,
                score=score,
                total_questions=total,
                percentage=pct,
                answers_json=json.dumps(payload.answers),
            )
        )
        db.commit()

    return {
        "quiz_id": quiz.id,
        "score": score,
        "total_questions": total,
        "percentage": pct,
        "breakdown": breakdown,
    }
