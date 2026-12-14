from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.models import (
    CollectionAssignment,
    CollectionRequest,
    CollectionStatusHistory,
    Collector,
    User,
)
from app.db.session import get_db
from app.services.audit_service import create_notification, record_audit_log
from app.services.storage_service import save_validated_image

router = APIRouter(prefix="/collectors", tags=["Waste Collector Operations"])


class CollectorStatusUpdate(BaseModel):
    new_status: str  # Collector assigned, Picked up, Completed, Pending review (if missed)
    note: str | None = None
    missed_reason: str | None = None


def _get_collector_for_user(db: Session, user: User) -> Collector:
    col = db.query(Collector).filter(Collector.user_id == user.id, Collector.is_deleted.is_(False)).first()
    if not col:
        raise HTTPException(status_code=403, detail="No active collector profile associated with this account.")
    return col


def _verify_assignment(db: Session, collector: Collector, request_id: str) -> tuple[CollectionAssignment, CollectionRequest]:
    assignment = (
        db.query(CollectionAssignment)
        .filter(
            CollectionAssignment.request_id == request_id,
            CollectionAssignment.collector_id == collector.id,
            CollectionAssignment.is_deleted.is_(False),
        )
        .first()
    )
    if not assignment:
        raise HTTPException(status_code=403, detail="Access denied: collection request is not assigned to you.")
    req = db.query(CollectionRequest).filter(CollectionRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Collection request not found.")
    return assignment, req


@router.get("/me")
def get_collector_profile(
    user: User = Depends(require_roles(["collector"])),
    db: Session = Depends(get_db),
):
    col = _get_collector_for_user(db, user)
    return {
        "id": col.id,
        "employee_code": col.employee_code,
        "vehicle_number": col.vehicle_number,
        "assigned_zone": col.assigned_zone,
        "city": col.city,
        "is_available": col.is_available,
        "verified": col.verified,
    }


@router.get("/assignments")
def list_my_assignments(
    user: User = Depends(require_roles(["collector"])),
    db: Session = Depends(get_db),
):
    col = _get_collector_for_user(db, user)
    rows = (
        db.query(CollectionAssignment, CollectionRequest)
        .join(CollectionRequest, CollectionAssignment.request_id == CollectionRequest.id)
        .filter(
            CollectionAssignment.collector_id == col.id,
            CollectionAssignment.is_deleted.is_(False),
            CollectionRequest.is_deleted.is_(False),
        )
        .order_by(CollectionRequest.preferred_date.asc())
        .all()
    )
    return [
        {
            "assignment_id": a.id,
            "accepted_at": a.accepted_at.isoformat() if a.accepted_at else None,
            "route_notes": a.route_notes,
            "request": {
                "id": r.id,
                "tracking_code": r.tracking_code,
                "status": r.status,
                "pickup_address": r.pickup_address,
                "city": r.city,
                "pin_code": r.pin_code,
                "zone": r.zone,
                "preferred_date": r.preferred_date,
                "time_slot": r.time_slot,
                "instructions": r.instructions,
                "confirmation_photo_url": r.confirmation_photo_path,
                "missed_reason": r.missed_reason,
                "items": [
                    {"waste_category": i.waste_category, "estimated_quantity_kg": i.estimated_quantity_kg}
                    for i in r.items
                ],
            },
        }
        for a, r in rows
    ]


@router.post("/assignments/{request_id}/accept")
def accept_assignment(
    request_id: str,
    user: User = Depends(require_roles(["collector"])),
    db: Session = Depends(get_db),
):
    col = _get_collector_for_user(db, user)
    assignment, req = _verify_assignment(db, col, request_id)
    assignment.accepted_at = datetime.now(timezone.utc)
    prev = req.status
    req.status = "Collector assigned"
    db.add(
        CollectionStatusHistory(
            request_id=req.id,
            previous_status=prev,
            new_status="Collector assigned",
            changed_by_user_id=user.id,
            note=f"Accepted by collector {col.employee_code}.",
        )
    )
    create_notification(
        db,
        user_id=req.user_id,
        title="Collector Assigned",
        message=f"Collector {col.employee_code} accepted your pickup {req.tracking_code}.",
        category="collection",
        reference_type="collection_request",
        reference_id=req.id,
    )
    db.commit()
    return {"status": "accepted", "request_status": req.status}


@router.post("/assignments/{request_id}/status")
def update_assignment_status(
    request_id: str,
    payload: CollectorStatusUpdate,
    user: User = Depends(require_roles(["collector"])),
    db: Session = Depends(get_db),
):
    allowed = {"Picked up", "Completed", "Pending review"}
    if payload.new_status not in allowed:
        raise HTTPException(status_code=400, detail=f"Collector may only transition to: {', '.join(sorted(allowed))}")

    col = _get_collector_for_user(db, user)
    _assignment, req = _verify_assignment(db, col, request_id)

    prev = req.status
    req.status = payload.new_status
    if payload.missed_reason:
        req.missed_reason = payload.missed_reason

    db.add(
        CollectionStatusHistory(
            request_id=req.id,
            previous_status=prev,
            new_status=payload.new_status,
            changed_by_user_id=user.id,
            note=payload.note or payload.missed_reason,
        )
    )
    create_notification(
        db,
        user_id=req.user_id,
        title=f"Pickup {payload.new_status}",
        message=f"Collection {req.tracking_code} updated to {payload.new_status}.",
        category="collection",
        reference_type="collection_request",
        reference_id=req.id,
    )
    record_audit_log(db, "collector_status_update", "collection_request", req.id, user.id, "collector")
    db.commit()
    return {"status": req.status, "tracking_code": req.tracking_code}


@router.post("/assignments/{request_id}/confirmation-photo")
async def upload_confirmation_photo(
    request_id: str,
    file: UploadFile = File(...),
    note: str = Form(default="Pickup confirmed"),
    user: User = Depends(require_roles(["collector"])),
    db: Session = Depends(get_db),
):
    col = _get_collector_for_user(db, user)
    _assignment, req = _verify_assignment(db, col, request_id)
    try:
        rel_url, _bytes, _sha = await save_validated_image(file, "confirmations")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    req.confirmation_photo_path = rel_url
    prev = req.status
    req.status = "Completed"
    db.add(
        CollectionStatusHistory(
            request_id=req.id,
            previous_status=prev,
            new_status="Completed",
            changed_by_user_id=user.id,
            note=note,
        )
    )
    create_notification(
        db,
        user_id=req.user_id,
        title="Collection Completed",
        message=f"Pickup {req.tracking_code} completed with confirmation photo.",
        category="collection",
        reference_type="collection_request",
        reference_id=req.id,
    )
    db.commit()
    return {"status": "Completed", "confirmation_photo_url": rel_url}
