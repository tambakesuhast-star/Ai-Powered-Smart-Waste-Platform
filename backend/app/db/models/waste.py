import uuid
from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampSoftDeleteMixin


def _uuid() -> str:
    return str(uuid.uuid4())


class WasteCategory(Base, TimestampSoftDeleteMixin):
    __tablename__ = "waste_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    bin_color: Mapped[str] = mapped_column(String(40), nullable=False)
    bin_label: Mapped[str] = mapped_column(String(80), nullable=False)
    icon_name: Mapped[str] = mapped_column(String(60), default="recycle", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    examples_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    is_recyclable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_compostable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_hazardous: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    segregation_rules: Mapped[list["SegregationRule"]] = relationship(back_populates="category", cascade="all, delete-orphan")


class SegregationRule(Base, TimestampSoftDeleteMixin):
    __tablename__ = "segregation_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    category_id: Mapped[str] = mapped_column(ForeignKey("waste_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    region: Mapped[str] = mapped_column(String(120), default="India (SWM Rules 2016)", nullable=False, index=True)
    segregation_method: Mapped[str] = mapped_column(Text, nullable=False)
    preparation_steps_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    treatment_options: Mapped[str] = mapped_column(Text, nullable=False)
    avoid_actions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    local_rule_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source_reference: Mapped[str | None] = mapped_column(String(300), nullable=True)

    category: Mapped["WasteCategory"] = relationship(back_populates="segregation_rules")


class WasteScan(Base, TimestampSoftDeleteMixin):
    __tablename__ = "waste_scans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    image_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    inference_mode: Mapped[str] = mapped_column(String(40), default="local_heuristic", nullable=False)
    overall_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    city_context: Mapped[str | None] = mapped_column(String(100), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    low_confidence_warning: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    items: Mapped[list["WasteScanItem"]] = relationship(back_populates="scan", cascade="all, delete-orphan")
    feedbacks: Mapped[list["WasteClassificationFeedback"]] = relationship(back_populates="scan", cascade="all, delete-orphan")


class WasteScanItem(Base, TimestampSoftDeleteMixin):
    __tablename__ = "waste_scan_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scan_id: Mapped[str] = mapped_column(ForeignKey("waste_scans.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id: Mapped[str | None] = mapped_column(ForeignKey("waste_categories.id", ondelete="SET NULL"), nullable=True, index=True)
    detected_object: Mapped[str] = mapped_column(String(150), nullable=False)
    category_slug: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    suggested_bin: Mapped[str] = mapped_column(String(80), nullable=False)
    recyclable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    preparation_instructions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    disposal_precautions: Mapped[str] = mapped_column(Text, nullable=False)
    environmental_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_corrected_category: Mapped[str | None] = mapped_column(String(60), nullable=True)

    scan: Mapped["WasteScan"] = relationship(back_populates="items")


class WasteClassificationFeedback(Base, TimestampSoftDeleteMixin):
    __tablename__ = "waste_classification_feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scan_id: Mapped[str] = mapped_column(ForeignKey("waste_scans.id", ondelete="CASCADE"), nullable=False, index=True)
    scan_item_id: Mapped[str | None] = mapped_column(ForeignKey("waste_scan_items.id", ondelete="SET NULL"), nullable=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_accurate: Mapped[bool] = mapped_column(Boolean, nullable=False)
    corrected_category_slug: Mapped[str | None] = mapped_column(String(60), nullable=True)
    corrected_object_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    scan: Mapped["WasteScan"] = relationship(back_populates="feedbacks")
