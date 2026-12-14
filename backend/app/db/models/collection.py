import uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampSoftDeleteMixin


def _uuid() -> str:
    return str(uuid.uuid4())


class CollectionSlot(Base, TimestampSoftDeleteMixin):
    __tablename__ = "collection_slots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    provider_name: Mapped[str] = mapped_column(String(150), nullable=False)
    zone: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    slot_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # YYYY-MM-DD
    time_window: Mapped[str] = mapped_column(String(60), nullable=False)  # e.g. 08:00 AM - 11:00 AM
    supported_categories_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    capacity: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    booked_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Collector(Base, TimestampSoftDeleteMixin):
    __tablename__ = "collectors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    employee_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    vehicle_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    assigned_zone: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CollectionRequest(Base, TimestampSoftDeleteMixin):
    __tablename__ = "collection_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    tracking_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    slot_id: Mapped[str | None] = mapped_column(ForeignKey("collection_slots.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Submitted", nullable=False, index=True)
    # Submitted, Pending review, Accepted, Scheduled, Collector assigned, Picked up, Completed, Cancelled
    pickup_address: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    pin_code: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    zone: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    preferred_date: Mapped[str] = mapped_column(String(20), nullable=False)
    time_slot: Mapped[str] = mapped_column(String(60), nullable=False)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    confirmation_photo_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    missed_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    items: Mapped[list["CollectionItem"]] = relationship(back_populates="request", cascade="all, delete-orphan")
    assignments: Mapped[list["CollectionAssignment"]] = relationship(back_populates="request", cascade="all, delete-orphan")
    status_history: Mapped[list["CollectionStatusHistory"]] = relationship(back_populates="request", cascade="all, delete-orphan")


class CollectionItem(Base, TimestampSoftDeleteMixin):
    __tablename__ = "collection_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    request_id: Mapped[str] = mapped_column(ForeignKey("collection_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    waste_category: Mapped[str] = mapped_column(String(80), nullable=False)
    estimated_quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    request: Mapped["CollectionRequest"] = relationship(back_populates="items")


class CollectionAssignment(Base, TimestampSoftDeleteMixin):
    __tablename__ = "collection_assignments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    request_id: Mapped[str] = mapped_column(ForeignKey("collection_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    collector_id: Mapped[str] = mapped_column(ForeignKey("collectors.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    route_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    request: Mapped["CollectionRequest"] = relationship(back_populates="assignments")


class CollectionStatusHistory(Base, TimestampSoftDeleteMixin):
    __tablename__ = "collection_status_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    request_id: Mapped[str] = mapped_column(ForeignKey("collection_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    new_status: Mapped[str] = mapped_column(String(40), nullable=False)
    changed_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    request: Mapped["CollectionRequest"] = relationship(back_populates="status_history")
