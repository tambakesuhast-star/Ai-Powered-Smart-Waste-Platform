import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.models import (
    MarketplaceOffer,
    MarketplaceTransaction,
    MaterialListing,
    RecyclerProfile,
    User,
)
from app.db.session import get_db
from app.services.audit_service import create_notification

router = APIRouter(prefix="/marketplace", tags=["Recycling & Scrap Marketplace"])


class RecyclerRegisterRequest(BaseModel):
    business_name: str = Field(min_length=2, max_length=200)
    registration_number: str | None = Field(default=None, max_length=100)
    city: str = Field(min_length=2, max_length=100)
    pin_code: str = Field(min_length=4, max_length=10)
    accepted_materials: List[str] = Field(min_length=1)
    service_radius_km: float = Field(default=15.0, ge=1.0, le=200.0)


class CreateListingRequest(BaseModel):
    material_category: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=4, max_length=180)
    description: str = Field(min_length=5, max_length=2000)
    estimated_quantity_kg: float = Field(gt=0, le=50000)
    pickup_or_delivery: str = Field(default="pickup")
    general_location: str = Field(min_length=2, max_length=150)
    city: str = Field(min_length=2, max_length=100)
    asking_price_inr: float | None = Field(default=None, ge=0)


class CreateOfferRequest(BaseModel):
    offered_price_inr: float | None = Field(default=None, ge=0)
    message: str = Field(min_length=3, max_length=1000)
    pickup_proposed_date: str | None = None


class FraudReportRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=1000)


@router.get("/recyclers")
def list_recyclers(city: Optional[str] = None, verified_only: bool = False, db: Session = Depends(get_db)):
    q = db.query(RecyclerProfile).filter(RecyclerProfile.is_deleted.is_(False))
    if city:
        q = q.filter(RecyclerProfile.city.ilike(f"%{city}%"))
    if verified_only:
        q = q.filter(RecyclerProfile.is_verified.is_(True))
    rows = q.all()
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "business_name": r.business_name,
            "city": r.city,
            "pin_code": r.pin_code,
            "accepted_materials": json.loads(r.accepted_materials_json or "[]"),
            "service_radius_km": r.service_radius_km,
            "is_verified": r.is_verified,
            "verification_badge": "Verified Recycler" if r.is_verified else "Pending Verification",
        }
        for r in rows
    ]


@router.post("/recyclers/profile", status_code=201)
def upsert_recycler_profile(
    payload: RecyclerRegisterRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.query(RecyclerProfile).filter(RecyclerProfile.user_id == user.id).first()
    if existing:
        existing.business_name = payload.business_name
        existing.registration_number = payload.registration_number
        existing.city = payload.city
        existing.pin_code = payload.pin_code
        existing.accepted_materials_json = json.dumps(payload.accepted_materials)
        existing.service_radius_km = payload.service_radius_km
        db.commit()
        return {"id": existing.id, "is_verified": existing.is_verified}

    prof = RecyclerProfile(
        user_id=user.id,
        business_name=payload.business_name,
        registration_number=payload.registration_number,
        city=payload.city,
        pin_code=payload.pin_code,
        accepted_materials_json=json.dumps(payload.accepted_materials),
        service_radius_km=payload.service_radius_km,
        is_verified=False,  # Must be verified by admin before badge displays
    )
    db.add(prof)
    db.commit()
    return {"id": prof.id, "is_verified": False, "message": "Profile submitted for verification review."}


@router.get("/listings")
def list_listings(
    city: Optional[str] = None,
    material_category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(MaterialListing).filter(MaterialListing.is_deleted.is_(False), MaterialListing.status != "flagged")
    if city:
        q = q.filter(MaterialListing.city.ilike(f"%{city}%"))
    if material_category:
        q = q.filter(MaterialListing.material_category.ilike(f"%{material_category}%"))
    rows = q.order_by(MaterialListing.created_at.desc()).all()
    settings = get_settings()
    return {
        "payment_processing_enabled": settings.PAYMENT_GATEWAY_ENABLED,
        "pricing_disclaimer": "WasteWise does not guarantee or promise scrap market prices. Prices shown are seller-submitted only.",
        "listings": [
            {
                "id": l.id,
                "seller_user_id": l.seller_user_id,
                "material_category": l.material_category,
                "title": l.title,
                "description": l.description,
                "estimated_quantity_kg": l.estimated_quantity_kg,
                "pickup_or_delivery": l.pickup_or_delivery,
                "general_location": l.general_location,
                "city": l.city,
                "asking_price_inr": l.asking_price_inr,
                "status": l.status,
                "is_sample": l.is_sample,
                "offer_count": len(l.offers),
                "created_at": l.created_at.isoformat(),
            }
            for l in rows
        ],
    }


@router.post("/listings", status_code=201)
def create_listing(
    payload: CreateListingRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = MaterialListing(
        seller_user_id=user.id,
        material_category=payload.material_category,
        title=payload.title,
        description=payload.description,
        estimated_quantity_kg=payload.estimated_quantity_kg,
        pickup_or_delivery=payload.pickup_or_delivery,
        general_location=payload.general_location,
        city=payload.city,
        asking_price_inr=payload.asking_price_inr,
        status="available",
    )
    db.add(listing)
    db.commit()
    return {"id": listing.id, "status": listing.status}


@router.get("/listings/{listing_id}/offers")
def list_offers_for_listing(
    listing_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = db.query(MaterialListing).filter(MaterialListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found.")

    offers = db.query(MarketplaceOffer).filter(MarketplaceOffer.listing_id == listing_id).all()
    out = []
    for o in offers:
        if listing.seller_user_id != user.id and o.recycler_user_id != user.id:
            continue
        rec = db.query(RecyclerProfile).filter(RecyclerProfile.user_id == o.recycler_user_id).first()
        out.append(
            {
                "id": o.id,
                "offered_price_inr": o.offered_price_inr,
                "message": o.message,
                "pickup_proposed_date": o.pickup_proposed_date,
                "status": o.status,
                "recycler_name": rec.business_name if rec else "Registered Buyer",
                "recycler_verified": rec.is_verified if rec else False,
            }
        )
    return out


@router.post("/listings/{listing_id}/offers", status_code=201)
def submit_offer(
    listing_id: str,
    payload: CreateOfferRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = db.query(MaterialListing).filter(MaterialListing.id == listing_id, MaterialListing.is_deleted.is_(False)).first()
    if not listing or listing.status != "available":
        raise HTTPException(status_code=404, detail="Available listing not found.")
    if listing.seller_user_id == user.id:
        raise HTTPException(status_code=400, detail="Cannot submit an offer on your own listing.")

    offer = MarketplaceOffer(
        listing_id=listing.id,
        recycler_user_id=user.id,
        offered_price_inr=payload.offered_price_inr,
        message=payload.message,
        pickup_proposed_date=payload.pickup_proposed_date,
        status="pending",
    )
    db.add(offer)
    create_notification(
        db,
        user_id=listing.seller_user_id,
        title="New Marketplace Offer",
        message=f"You received a new offer on '{listing.title}'.",
        category="marketplace",
        reference_type="material_listing",
        reference_id=listing.id,
    )
    db.commit()
    return {"id": offer.id, "status": offer.status}


@router.post("/offers/{offer_id}/accept")
def accept_offer(
    offer_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    offer = db.query(MarketplaceOffer).filter(MarketplaceOffer.id == offer_id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found.")
    listing = db.query(MaterialListing).filter(MaterialListing.id == offer.listing_id).first()
    if not listing or listing.seller_user_id != user.id:
        raise HTTPException(status_code=403, detail="Only the listing seller can accept an offer.")

    offer.status = "accepted"
    listing.status = "offer_accepted"
    tx = MarketplaceTransaction(
        listing_id=listing.id,
        offer_id=offer.id,
        seller_user_id=listing.seller_user_id,
        buyer_user_id=offer.recycler_user_id,
        agreed_quantity_kg=listing.estimated_quantity_kg,
        agreed_amount_inr=offer.offered_price_inr,
        payment_status="disabled_offline_settlement",
        transaction_status="scheduled",
    )
    db.add(tx)
    create_notification(
        db,
        user_id=offer.recycler_user_id,
        title="Marketplace Offer Accepted",
        message=f"Your offer for '{listing.title}' was accepted.",
        category="marketplace",
        reference_type="marketplace_transaction",
        reference_id=tx.id,
    )
    db.commit()
    return {"transaction_id": tx.id, "status": tx.transaction_status, "payment_status": tx.payment_status}


@router.post("/listings/{listing_id}/report-fraud")
def report_listing_fraud(
    listing_id: str,
    payload: FraudReportRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    listing = db.query(MaterialListing).filter(MaterialListing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found.")
    listing.status = "flagged"
    db.commit()
    return {"status": "flagged", "message": "Listing flagged for safety review."}
