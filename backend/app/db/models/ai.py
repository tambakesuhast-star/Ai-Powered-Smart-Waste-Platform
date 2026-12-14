import uuid
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampSoftDeleteMixin


def _uuid() -> str:
    return str(uuid.uuid4())


class AIChatSession(Base, TimestampSoftDeleteMixin):
    __tablename__ = "ai_chat_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200), default="WasteWise AI Chat", nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    city_context: Mapped[str | None] = mapped_column(String(100), nullable=True)

    messages: Mapped[list["AIChatMessage"]] = relationship(back_populates="session", cascade="all, delete-orphan")


class AIChatMessage(Base, TimestampSoftDeleteMixin):
    __tablename__ = "ai_chat_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(ForeignKey("ai_chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user, assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    sources_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    follow_ups_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    inference_mode: Mapped[str] = mapped_column(String(40), default="rag_local", nullable=False)

    session: Mapped["AIChatSession"] = relationship(back_populates="messages")


class AIFeedback(Base, TimestampSoftDeleteMixin):
    __tablename__ = "ai_feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    message_id: Mapped[str] = mapped_column(ForeignKey("ai_chat_messages.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    helpful: Mapped[bool] = mapped_column(Boolean, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)


class KnowledgeDocument(Base, TimestampSoftDeleteMixin):
    __tablename__ = "knowledge_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    publisher: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    publication_date: Mapped[str | None] = mapped_column(String(30), nullable=True)
    last_checked_date: Mapped[str | None] = mapped_column(String(30), nullable=True)
    applicable_region: Mapped[str] = mapped_column(String(120), default="India", nullable=False, index=True)
    waste_category: Mapped[str] = mapped_column(String(80), default="general", nullable=False, index=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="verified_reference", nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)

    chunks: Mapped[list["KnowledgeChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class KnowledgeChunk(Base, TimestampSoftDeleteMixin):
    __tablename__ = "knowledge_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    document: Mapped["KnowledgeDocument"] = relationship(back_populates="chunks")
