import json
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import (
    CollectionItem,
    CollectionRequest,
    CollectionSlot,
    CollectionStatusHistory,
    User,
)
from app.db.session import get_db
from app.services.audit_service import create_notification, record_audit_log
from app.services.storage_service import save_validated_image

router = APIRouter(prefix="/collections", tags=["Waste Collection Scheduling"])


class CollectionItemInput(BaseModel):
    waste_category: str = Field(min_length=2, max_length=80)
    estimated_quantity_kg: float = Field(gt=0, le=10000)
    notes: str | None = Field(default=None, max_length=255)


class CreateCollectionRequest(BaseModel):
    slot_id: str
    pickup_address: str = Field(min_length=5, max_length=500)
    city: str = Field(min_length=2, max_length=100)
    pin_code: str = Field(min_length=4, max_length=10)
    zone: str | None = Field(default=None, max_length=120)
    latitude: float | None = None
    longitude: float | None = None
    instructions: str | None = Field(default=None, max_length=1000)
    items: List[CollectionItemInput] = Field(min_length=1)


def _serialize_request(req: CollectionRequest) -> dict:
    return {
        "id": req.id,
        "tracking_code": req.tracking_code,
        "slot_id": req.slot_id,
        "status": req.status,
        "pickup_address": req.pickup_address,
        "city": req.city,
        "pin_code": req.pin_code,
        "zone": req.zone,
        "preferred_date": req.preferred_date,
        "time_slot": req.time_slot,
        "instructions": req.instructions,
        "photo_url": req.photo_path,
        "confirmation_photo_url": req.confirmation_photo_path,
        "missed_reason": req.missed_reason,
        "is_sample": req.is_sample,
        "created_at": req.created_at.isoformat(),
        "items": [
            {
                "id": i.id,
                "waste_category": i.waste_category,
                "estimated_quantity_kg": i.estimated_quantity_kg,
                "notes": i.notes,
            }
            for i in req.items
        ],
        "status_history": [
            {
                "previous_status": h.previous_status,
                "new_status": h.new_status,
                "note": h.note,
                "created_at": h.created_at.isoformat(),
            }
            for h in req.status_history
        ],
    }


@router.get("/slots")
def list_available_slots(
    city: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(CollectionSlot).filter(
        CollectionSlot.is_deleted.is_(False),
        CollectionSlot.is_active.is_(True),
        CollectionSlot.booked_count < CollectionSlot.capacity,
    )
    if city:
        q = q.filter(CollectionSlot.city.ilike(f"%{city}%"))
    slots = q.order_by(CollectionSlot.slot_date.asc()).all()

    results = []
    for s in slots:
        cats = json.loads(s.supported_categories_json or "[]")
        if category and not any(category.lower() in c.lower() for c in cats):
            continue
        results.append(
            {
                "id": s.id,
                "provider_name": s.provider_name,
                "zone": s.zone,
                "city": s.city,
                "slot_date": s.slot_date,
                "time_window": s.time_window,
                "supported_categories": cats,
                "remaining_capacity": s.capacity - s.booked_count,
                "is_sample": s.is_sample,
            }
        )
    return results


@router.post("", status_code=201)
def create_collection_request(
    payload: CreateCollectionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    slot = (
        db.query(CollectionSlot)
        .filter(
            CollectionSlot.id == payload.slot_id,
            CollectionSlot.is_deleted.is_(False),
            CollectionSlot.is_active.is_(True),
        )
        .first()
    )
    if not slot:
        raise HTTPException(status_code=404, detail="Configured collection slot not found.")
    if slot.booked_count >= slot.capacity:
        raise HTTPException(status_code=409, detail="Selected collection slot is full.")

    tracking_code = f"WWC-{uuid.uuid4().hex[:8].upper()}"
    req = CollectionRequest(
        tracking_code=tracking_code,
        user_id=user.id,
        slot_id=slot.id,
        status="Submitted",
        pickup_address=payload.pickup_address,
        city=payload.city,
        pin_code=payload.pin_code,
        zone=payload.zone or slot.zone,
        latitude=payload.latitude,
        longitude=payload.longitude,
        preferred_date=slot.slot_date,
        time_slot=slot.time_window,
        instructions=payload.instructions,
        is_sample=slot.is_sample,
    )
    db.add(req)
    db.flush()

    for item in payload.items:
        db.add(
            CollectionItem(
                request_id=req.id,
                waste_category=item.waste_category,
                estimated_quantity_kg=item.estimated_quantity_kg,
                notes=item.notes,
            )
        )

    db.add(
        CollectionStatusHistory(
            request_id=req.id,
            previous_status=None,
            new_status="Submitted",
            changed_by_user_id=user.id,
            note=f"Scheduled with {slot.provider_name} for {slot.slot_date} ({slot.time_window}).",
        )
    )
    slot.booked_count += 1

    create_notification(
        db,
        user_id=user.id,
        title="Collection Request Submitted",
        message=f"Tracking code {tracking_code} created for {slot.slot_date} ({slot.time_window}).",
        category="collection",
        reference_type="collection_request",
        reference_id=req.id,
    )
    record_audit_log(db, "collection_created", "collection_request", req.id, user.id, "citizen")
    db.commit()
    db.refresh(req)
    return _serialize_request(req)


@router.post("/{request_id}/photo")
async def upload_collection_photo(
    request_id: str,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(CollectionRequest).filter(CollectionRequest.id == request_id, CollectionRequest.user_id == user.id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Collection request not found.")
    try:
        rel_url, _bytes, _sha = await save_validated_image(file, "collections")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    req.photo_path = rel_url
    db.commit()
    return {"photo_url": rel_url}


@router.get("")
def list_my_collections(
    status_filter: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(CollectionRequest).filter(
        CollectionRequest.user_id == user.id,
        CollectionRequest.is_deleted.is_(False),
    )
    if status_filter:
        q = q.filter(CollectionRequest.status == status_filter)
    reqs = q.order_by(CollectionRequest.created_at.desc()).all()
    return [_serialize_request(r) for r in reqs]


@router.post("/{request_id}/cancel")
def cancel_collection(
    request_id: str,
    reason: str = Form(default="Cancelled by user"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(CollectionRequest).filter(
        CollectionRequest.id == request_id,
        CollectionRequest.user_id == user.id,
        CollectionRequest.is_deleted.is_(False),
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Collection request not found.")
    if req.status in {"Picked up", "Completed", "Cancelled"}:
        raise HTTPException(status_code=400, detail=f"Cannot cancel request in status '{req.status}'.")

    prev = req.status
    req.status = "Cancelled"
    if req.slot_id:
        slot = db.query(CollectionSlot).filter(CollectionSlot.id == req.slot_id).first()
        if slot and slot.booked_count > 0:
            slot.booked_count -= 1

    db.add(
        CollectionStatusHistory(
            request_id=req.id,
            previous_status=prev,
            new_status="Cancelled",
            changed_by_user_id=user.id,
            note=reason,
        )
    )
    db.commit()
    return {"status": "Cancelled", "tracking_code": req.tracking_code}
