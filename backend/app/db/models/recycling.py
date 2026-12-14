import uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampSoftDeleteMixin


def _uuid() -> str:
    return str(uuid.uuid4())


class RecyclingFacility(Base, TimestampSoftDeleteMixin):
    __tablename__ = "recycling_facilities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    facility_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    # recycling_centre, e_waste_point, scrap_dealer, composting_facility, municipal_centre, mrf
    address: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    pin_code: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    longitude: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    contact_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    operating_hours: Mapped[str | None] = mapped_column(String(150), nullable=True)
    source: Mapped[str] = mapped_column(String(200), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified", nullable=False, index=True)
    # verified, pending_review, sample_reference, unverified, reported_inaccurate
    last_verified_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    categories: Mapped[list["FacilityWasteCategory"]] = relationship(back_populates="facility", cascade="all, delete-orphan")
    verifications: Mapped[list["FacilityVerification"]] = relationship(back_populates="facility", cascade="all, delete-orphan")


class FacilityWasteCategory(Base, TimestampSoftDeleteMixin):
    __tablename__ = "facility_waste_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    facility_id: Mapped[str] = mapped_column(ForeignKey("recycling_facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    category_slug: Mapped[str] = mapped_column(String(60), nullable=False, index=True)

    facility: Mapped["RecyclingFacility"] = relationship(back_populates="categories")


class FacilityVerification(Base, TimestampSoftDeleteMixin):
    __tablename__ = "facility_verification"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    facility_id: Mapped[str] = mapped_column(ForeignKey("recycling_facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewed_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    report_type: Mapped[str] = mapped_column(String(40), default="verification", nullable=False)
    # verification, inaccuracy_report
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    facility: Mapped["RecyclingFacility"] = relationship(back_populates="verifications")


class RecyclerProfile(Base, TimestampSoftDeleteMixin):
    __tablename__ = "recycler_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    business_name: Mapped[str] = mapped_column(String(200), nullable=False)
    registration_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    pin_code: Mapped[str] = mapped_column(String(10), nullable=False)
    accepted_materials_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    service_radius_km: Mapped[float] = mapped_column(Float, default=15.0, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class MaterialListing(Base, TimestampSoftDeleteMixin):
    __tablename__ = "material_listings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    seller_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    material_category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    pickup_or_delivery: Mapped[str] = mapped_column(String(40), default="pickup", nullable=False)
    general_location: Mapped[str] = mapped_column(String(150), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    asking_price_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    photo_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="available", nullable=False, index=True)
    # available, offer_accepted, completed, closed, flagged
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    offers: Mapped[list["MarketplaceOffer"]] = relationship(back_populates="listing", cascade="all, delete-orphan")


class MarketplaceOffer(Base, TimestampSoftDeleteMixin):
    __tablename__ = "marketplace_offers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    listing_id: Mapped[str] = mapped_column(ForeignKey("material_listings.id", ondelete="CASCADE"), nullable=False, index=True)
    recycler_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    offered_price_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    pickup_proposed_date: Mapped[str | None] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)
    # pending, accepted, rejected, withdrawn

    listing: Mapped["MaterialListing"] = relationship(back_populates="offers")


class MarketplaceTransaction(Base, TimestampSoftDeleteMixin):
    __tablename__ = "marketplace_transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    listing_id: Mapped[str] = mapped_column(ForeignKey("material_listings.id", ondelete="CASCADE"), nullable=False, index=True)
    offer_id: Mapped[str] = mapped_column(ForeignKey("marketplace_offers.id", ondelete="CASCADE"), nullable=False)
    seller_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    buyer_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    agreed_quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    agreed_amount_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    payment_status: Mapped[str] = mapped_column(String(40), default="disabled_offline_settlement", nullable=False)
    transaction_status: Mapped[str] = mapped_column(String(40), default="scheduled", nullable=False)
    fraud_reported: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fraud_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
