import uuid
from sqlalchemy import Boolean, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampSoftDeleteMixin


def _uuid() -> str:
    return str(uuid.uuid4())


class WasteReport(Base, TimestampSoftDeleteMixin):
    __tablename__ = "waste_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    tracking_id: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    reporter_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    # illegal_dumping, overflowing_bins, uncollected_garbage, open_burning, construction_dumping, public_pollution, damaged_bins
    description: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    zone: Mapped[str | None] = mapped_column(String(120), nullable=True)
    location_description: Mapped[str | None] = mapped_column(String(250), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Submitted", nullable=False, index=True)
    # Submitted, Under review, Assigned, In progress, Resolved, Rejected
    municipal_integration_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    municipal_reference_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    assigned_staff_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    images: Mapped[list["ReportImage"]] = relationship(back_populates="report", cascade="all, delete-orphan")
    status_history: Mapped[list["ReportStatusHistory"]] = relationship(back_populates="report", cascade="all, delete-orphan")


class ReportImage(Base, TimestampSoftDeleteMixin):
    __tablename__ = "report_images"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    report_id: Mapped[str] = mapped_column(ForeignKey("waste_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    caption: Mapped[str | None] = mapped_column(String(200), nullable=True)

    report: Mapped["WasteReport"] = relationship(back_populates="images")


class ReportStatusHistory(Base, TimestampSoftDeleteMixin):
    __tablename__ = "report_status_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    report_id: Mapped[str] = mapped_column(ForeignKey("waste_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    new_status: Mapped[str] = mapped_column(String(40), nullable=False)
    updated_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    report: Mapped["WasteReport"] = relationship(back_populates="status_history")
