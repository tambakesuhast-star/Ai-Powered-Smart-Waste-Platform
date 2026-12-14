import math
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.db.models import FacilityVerification, RecyclingFacility, User
from app.db.session import get_db

router = APIRouter(prefix="/facilities", tags=["Recycling Facility Discovery"])


class FacilityReportRequest(BaseModel):
    notes: str = Field(min_length=5, max_length=1000)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


@router.get("")
def search_facilities(
    city: Optional[str] = None,
    pin_code: Optional[str] = None,
    category: Optional[str] = None,
    facility_type: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    radius_km: float = 25.0,
    db: Session = Depends(get_db),
):
    q = db.query(RecyclingFacility).filter(RecyclingFacility.is_deleted.is_(False))
    if city:
        q = q.filter(RecyclingFacility.city.ilike(f"%{city}%"))
    if pin_code:
        q = q.filter(RecyclingFacility.pin_code == pin_code.strip())
    if facility_type:
        q = q.filter(RecyclingFacility.facility_type == facility_type)

    facilities = q.all()
    results = []
    for f in facilities:
        cat_slugs = [c.category_slug for c in f.categories]
        if category and category not in cat_slugs:
            continue
        distance_km = None
        if lat is not None and lng is not None:
            distance_km = _haversine_km(lat, lng, f.latitude, f.longitude)
            if distance_km > radius_km:
                continue
        results.append(
            {
                "id": f.id,
                "name": f.name,
                "facility_type": f.facility_type,
                "address": f.address,
                "city": f.city,
                "state": f.state,
                "pin_code": f.pin_code,
                "latitude": f.latitude,
                "longitude": f.longitude,
                "distance_km": distance_km,
                "accepted_categories": cat_slugs,
                "contact_phone": f.contact_phone,
                "contact_email": f.contact_email,
                "operating_hours": f.operating_hours,
                "source": f.source,
                "verification_status": f.verification_status,
                "last_verified_date": f.last_verified_date.isoformat() if f.last_verified_date else None,
                "is_sample": f.is_sample,
            }
        )

    if lat is not None and lng is not None:
        results.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 99999)
    return results


@router.get("/{facility_id}")
def get_facility(facility_id: str, db: Session = Depends(get_db)):
    f = db.query(RecyclingFacility).filter(RecyclingFacility.id == facility_id, RecyclingFacility.is_deleted.is_(False)).first()
    if not f:
        raise HTTPException(status_code=404, detail="Facility not found.")
    return {
        "id": f.id,
        "name": f.name,
        "facility_type": f.facility_type,
        "address": f.address,
        "city": f.city,
        "state": f.state,
        "pin_code": f.pin_code,
        "latitude": f.latitude,
        "longitude": f.longitude,
        "accepted_categories": [c.category_slug for c in f.categories],
        "contact_phone": f.contact_phone,
        "contact_email": f.contact_email,
        "operating_hours": f.operating_hours,
        "source": f.source,
        "verification_status": f.verification_status,
        "last_verified_date": f.last_verified_date.isoformat() if f.last_verified_date else None,
        "is_sample": f.is_sample,
    }


@router.post("/{facility_id}/report-inaccuracy")
def report_facility_inaccuracy(
    facility_id: str,
    payload: FacilityReportRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    f = db.query(RecyclingFacility).filter(RecyclingFacility.id == facility_id, RecyclingFacility.is_deleted.is_(False)).first()
    if not f:
        raise HTTPException(status_code=404, detail="Facility not found.")
    db.add(
        FacilityVerification(
            facility_id=f.id,
            reviewed_by_user_id=user.id if user else None,
            report_type="inaccuracy_report",
            status="reported_inaccurate",
            notes=payload.notes,
        )
    )
    db.commit()
    return {"status": "reported", "message": "Thank you. Facility information flagged for verification review."}
