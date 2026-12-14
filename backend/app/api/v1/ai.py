import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.db.models import (
    AIChatMessage,
    AIChatSession,
    AIFeedback,
    KnowledgeDocument,
    User,
)
from app.db.session import get_db
from app.services.ai_service import ai_service
from app.services.rag_service import retrieve_relevant_chunks

router = APIRouter(prefix="/ai", tags=["WasteWise AI Assistant & RAG"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = None
    language: str = Field(default="en", max_length=10)
    city: str | None = Field(default=None, max_length=100)


class AIFeedbackRequest(BaseModel):
    message_id: str
    helpful: bool
    comment: str | None = None


@router.post("/chat")
async def chat_with_assistant(
    payload: ChatRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    session = None
    if payload.session_id:
        session = db.query(AIChatSession).filter(AIChatSession.id == payload.session_id).first()

    if not session:
        session = AIChatSession(
            user_id=user.id if user else None,
            title=payload.message[:60],
            language=payload.language,
            city_context=payload.city,
        )
        db.add(session)
        db.flush()

    prev_msgs = (
        db.query(AIChatMessage)
        .filter(AIChatMessage.session_id == session.id)
        .order_by(AIChatMessage.created_at.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in prev_msgs]

    user_msg = AIChatMessage(
        session_id=session.id,
        role="user",
        content=payload.message,
        language=payload.language,
    )
    db.add(user_msg)
    db.flush()

    result = await ai_service.chat(
        db=db,
        message=payload.message,
        language=payload.language,
        city=payload.city,
        history=history,
    )

    assistant_msg = AIChatMessage(
        session_id=session.id,
        role="assistant",
        content=result["reply"],
        language=payload.language,
        sources_json=json.dumps(result["sources"]),
        follow_ups_json=json.dumps(result["follow_up_questions"]),
        inference_mode=result["inference_mode"],
    )
    db.add(assistant_msg)
    db.commit()

    return {
        "session_id": session.id,
        "message_id": assistant_msg.id,
        "reply": result["reply"],
        "inference_mode": result["inference_mode"],
        "sources": result["sources"],
        "recommended_facilities": result["recommended_facilities"],
        "follow_up_questions": result["follow_up_questions"],
        "disclaimer": "AI guidance supports responsible segregation; confirm municipal schedules and regulations locally.",
    }


@router.get("/sessions")
def list_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = (
        db.query(AIChatSession)
        .filter(AIChatSession.user_id == user.id, AIChatSession.is_deleted.is_(False))
        .order_by(AIChatSession.updated_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": s.id,
            "title": s.title,
            "language": s.language,
            "city_context": s.city_context,
            "created_at": s.created_at.isoformat(),
        }
        for s in sessions
    ]


@router.get("/sessions/{session_id}")
def get_session_messages(session_id: str, db: Session = Depends(get_db)):
    session = db.query(AIChatSession).filter(AIChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    msgs = (
        db.query(AIChatMessage)
        .filter(AIChatMessage.session_id == session.id)
        .order_by(AIChatMessage.created_at.asc())
        .all()
    )
    return {
        "session_id": session.id,
        "title": session.title,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "language": m.language,
                "sources": json.loads(m.sources_json or "[]"),
                "follow_up_questions": json.loads(m.follow_ups_json or "[]"),
                "inference_mode": m.inference_mode,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
    }


@router.post("/identify")
async def identify_text_item(
    query: str,
    city: Optional[str] = None,
    language: str = "en",
    db: Session = Depends(get_db),
):
    result = await ai_service.chat(db=db, message=f"How should I identify and dispose of: {query}", language=language, city=city)
    return result


@router.post("/feedback")
def submit_ai_feedback(
    payload: AIFeedbackRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    fb = AIFeedback(
        message_id=payload.message_id,
        user_id=user.id if user else None,
        helpful=payload.helpful,
        comment=payload.comment,
    )
    db.add(fb)
    db.commit()
    return {"status": "recorded"}


@router.get("/knowledge")
def search_knowledge(q: str, city: Optional[str] = None, db: Session = Depends(get_db)):
    hits = retrieve_relevant_chunks(db, q, city=city, top_k=5)
    return [
        {
            "document_id": doc.id,
            "title": doc.title,
            "publisher": doc.publisher,
            "applicable_region": doc.applicable_region,
            "waste_category": doc.waste_category,
            "verification_status": doc.verification_status,
            "source_url": doc.source_url,
            "excerpt": chunk.content,
            "score": score,
        }
        for chunk, doc, score in hits
    ]
