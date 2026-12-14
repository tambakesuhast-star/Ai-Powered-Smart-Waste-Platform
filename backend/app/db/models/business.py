import uuid
from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampSoftDeleteMixin


def _uuid() -> str:
    return str(uuid.uuid4())


class Organization(Base, TimestampSoftDeleteMixin):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    org_type: Mapped[str] = mapped_column(String(60), nullable=False)
    # apartment, school, college, office, restaurant, commercial_building
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    pin_code: Mapped[str] = mapped_column(String(10), nullable=False)
    waste_officer_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    waste_officer_email: Mapped[str | None] = mapped_column(String(200), nullable=True)

    locations: Mapped[list["OrganizationLocation"]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    records: Mapped[list["WasteRecord"]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    monthly_reports: Mapped[list["WasteReportMonthly"]] = relationship(back_populates="organization", cascade="all, delete-orphan")


class OrganizationLocation(Base, TimestampSoftDeleteMixin):
    __tablename__ = "organization_locations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    location_name: Mapped[str] = mapped_column(String(150), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    pin_code: Mapped[str] = mapped_column(String(10), nullable=False)
    assigned_coordinator: Mapped[str | None] = mapped_column(String(150), nullable=True)

    organization: Mapped["Organization"] = relationship(back_populates="locations")


class WasteRecord(Base, TimestampSoftDeleteMixin):
    __tablename__ = "waste_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    location_id: Mapped[str | None] = mapped_column(ForeignKey("organization_locations.id", ondelete="SET NULL"), nullable=True)
    recorded_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    waste_category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    segregation_compliant: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    disposal_method: Mapped[str] = mapped_column(String(80), default="municipal_collection", nullable=False)
    # recycled, composted, municipal_collection, e_waste_authorized, landfill
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    organization: Mapped["Organization"] = relationship(back_populates="records")


class WasteReportMonthly(Base, TimestampSoftDeleteMixin):
    __tablename__ = "waste_reports_monthly"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    month_year: Mapped[str] = mapped_column(String(10), nullable=False, index=True)  # YYYY-MM
    total_generated_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_recycled_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_composted_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    compliance_rate_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)

    organization: Mapped["Organization"] = relationship(back_populates="monthly_reports")
