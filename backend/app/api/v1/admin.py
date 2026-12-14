from datetime import datetime, timezone
from collections import Counter
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.models import (
    AuditLog,
    CollectionAssignment,
    CollectionItem,
    CollectionRequest,
    CollectionSlot,
    CollectionStatusHistory,
    Collector,
    CommunityPost,
    FacilityWasteCategory,
    KnowledgeDocument,
    RecyclerProfile,
    RecyclingFacility,
    User,
    WasteReport,
    WasteScan,
)
from app.db.session import get_db
from app.services.audit_service import create_notification, record_audit_log
from app.services.rag_service import index_document_chunks

router = APIRouter(tags=["Municipal & Admin Dashboards"])


class AssignCollectorRequest(BaseModel):
    collector_id: str
    route_notes: str | None = None


class CreateSlotRequest(BaseModel):
    provider_name: str
    zone: str
    city: str
    slot_date: str
    time_window: str
    supported_categories: list[str]
    capacity: int = Field(default=20, ge=1, le=500)


class CreateFacilityRequest(BaseModel):
    name: str
    facility_type: str
    address: str
    city: str
    state: str
    pin_code: str
    latitude: float
    longitude: float
    accepted_categories: list[str]
    contact_phone: str | None = None
    operating_hours: str | None = None
    source: str
    verification_status: str = "verified"


class CreateKnowledgeDocRequest(BaseModel):
    title: str
    publisher: str
    source_url: str | None = None
    applicable_region: str = "India"
    waste_category: str = "general"
    raw_text: str


@router.get("/analytics/municipal")
def municipal_analytics(
    _staff: User = Depends(require_roles(["municipal", "admin"])),
    db: Session = Depends(get_db),
):
    requests = db.query(CollectionRequest).filter(CollectionRequest.is_deleted.is_(False)).all()
    items = db.query(CollectionItem).filter(CollectionItem.is_deleted.is_(False)).all()
    reports = db.query(WasteReport).filter(WasteReport.is_deleted.is_(False)).all()
    scans_count = db.query(WasteScan).filter(WasteScan.is_deleted.is_(False)).count()

    total_reqs = len(requests)
    pending_reqs = sum(1 for r in requests if r.status in {"Submitted", "Pending review", "Accepted", "Scheduled", "Collector assigned"})
    completed_reqs = sum(1 for r in requests if r.status in {"Picked up", "Completed"})
    missed_reqs = sum(1 for r in requests if r.missed_reason)

    cat_dist = Counter(i.waste_category for i in items)
    area_dist = Counter(r.zone or r.city for r in requests)
    report_status_dist = Counter(r.status for r in reports)
    sample_count = sum(1 for r in requests if r.is_sample)

    return {
        "data_integrity_note": "Computed strictly from live WasteWise database records.",
        "sample_records_included": sample_count,
        "collections": {
            "total": total_reqs,
            "pending": pending_reqs,
            "completed": completed_reqs,
            "missed": missed_reqs,
            "completion_rate_pct": round((completed_reqs / total_reqs) * 100.0, 1) if total_reqs else 0.0,
        },
        "waste_category_distribution": dict(cat_dist),
        "area_wise_requests": dict(area_dist),
        "waste_reports_summary": {
            "total": len(reports),
            "by_status": dict(report_status_dist),
        },
        "total_ai_scans_logged": scans_count,
    }


@router.get("/admin/collections")
def admin_list_collections(
    status_filter: Optional[str] = None,
    _staff: User = Depends(require_roles(["municipal", "admin"])),
    db: Session = Depends(get_db),
):
    q = db.query(CollectionRequest).filter(CollectionRequest.is_deleted.is_(False))
    if status_filter:
        q = q.filter(CollectionRequest.status == status_filter)
    reqs = q.order_by(CollectionRequest.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "tracking_code": r.tracking_code,
            "status": r.status,
            "city": r.city,
            "zone": r.zone,
            "pin_code": r.pin_code,
            "preferred_date": r.preferred_date,
            "time_slot": r.time_slot,
            "is_sample": r.is_sample,
        }
        for r in reqs
    ]


@router.get("/admin/collectors")
def admin_list_collectors(
    _staff: User = Depends(require_roles(["municipal", "admin"])),
    db: Session = Depends(get_db),
):
    rows = db.query(Collector).filter(Collector.is_deleted.is_(False)).all()
    out = []
    for c in rows:
        u = db.query(User).filter(User.id == c.user_id).first()
        out.append(
            {
                "id": c.id,
                "employee_code": c.employee_code,
                "name": u.full_name if u else "Collector",
                "vehicle_number": c.vehicle_number,
                "assigned_zone": c.assigned_zone,
                "city": c.city,
                "is_available": c.is_available,
            }
        )
    return out


@router.post("/admin/collections/{request_id}/assign")
def admin_assign_collector(
    request_id: str,
    payload: AssignCollectorRequest,
    staff: User = Depends(require_roles(["municipal", "admin"])),
    db: Session = Depends(get_db),
):
    req = db.query(CollectionRequest).filter(CollectionRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Collection request not found.")
    col = db.query(Collector).filter(Collector.id == payload.collector_id).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collector not found.")

    assignment = CollectionAssignment(
        request_id=req.id,
        collector_id=col.id,
        assigned_by_user_id=staff.id,
        route_notes=payload.route_notes,
    )
    db.add(assignment)
    prev = req.status
    req.status = "Scheduled"
    db.add(
        CollectionStatusHistory(
            request_id=req.id,
            previous_status=prev,
            new_status="Scheduled",
            changed_by_user_id=staff.id,
            note=f"Assigned to collector {col.employee_code}.",
        )
    )
    create_notification(
        db,
        user_id=col.user_id,
        title="New Pickup Assignment",
        message=f"You have been assigned pickup {req.tracking_code} in {req.city}.",
        category="collection",
        reference_type="collection_request",
        reference_id=req.id,
    )
    record_audit_log(db, "collector_assigned", "collection_request", req.id, staff.id, "municipal")
    db.commit()
    return {"status": "assigned", "assignment_id": assignment.id}


@router.post("/admin/slots", status_code=201)
def admin_create_slot(
    payload: CreateSlotRequest,
    staff: User = Depends(require_roles(["municipal", "admin"])),
    db: Session = Depends(get_db),
):
    slot = CollectionSlot(
        provider_name=payload.provider_name,
        zone=payload.zone,
        city=payload.city,
        slot_date=payload.slot_date,
        time_window=payload.time_window,
        supported_categories_json=json.dumps(payload.supported_categories),
        capacity=payload.capacity,
        is_sample=False,
    )
    db.add(slot)
    record_audit_log(db, "collection_slot_created", "collection_slot", slot.id, staff.id, "municipal")
    db.commit()
    return {"id": slot.id}


@router.get("/admin/reports")
def admin_list_reports(
    _staff: User = Depends(require_roles(["municipal", "admin"])),
    db: Session = Depends(get_db),
):
    rows = db.query(WasteReport).filter(WasteReport.is_deleted.is_(False)).order_by(WasteReport.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "tracking_id": r.tracking_id,
            "category": r.category,
            "description": r.description,
            "city": r.city,
            "zone": r.zone,
            "status": r.status,
            "municipal_integration_confirmed": r.municipal_integration_confirmed,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/admin/facilities", status_code=201)
def admin_create_facility(
    payload: CreateFacilityRequest,
    staff: User = Depends(require_roles(["municipal", "admin"])),
    db: Session = Depends(get_db),
):
    fac = RecyclingFacility(
        name=payload.name,
        facility_type=payload.facility_type,
        address=payload.address,
        city=payload.city,
        state=payload.state,
        pin_code=payload.pin_code,
        latitude=payload.latitude,
        longitude=payload.longitude,
        contact_phone=payload.contact_phone,
        operating_hours=payload.operating_hours,
        source=payload.source,
        verification_status=payload.verification_status,
        last_verified_date=datetime.now(timezone.utc) if payload.verification_status == "verified" else None,
        is_sample=False,
    )
    db.add(fac)
    db.flush()
    for c in payload.accepted_categories:
        db.add(FacilityWasteCategory(facility_id=fac.id, category_slug=c))
    record_audit_log(db, "facility_created", "recycling_facility", fac.id, staff.id, "admin")
    db.commit()
    return {"id": fac.id}


@router.post("/admin/recyclers/{recycler_id}/verify")
def admin_verify_recycler(
    recycler_id: str,
    verified: bool = True,
    admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    prof = db.query(RecyclerProfile).filter(RecyclerProfile.id == recycler_id).first()
    if not prof:
        raise HTTPException(status_code=404, detail="Recycler profile not found.")
    prof.is_verified = verified
    record_audit_log(db, "recycler_verification_updated", "recycler_profile", prof.id, admin.id, "admin", {"verified": verified})
    db.commit()
    return {"id": prof.id, "is_verified": prof.is_verified}


@router.get("/admin/users")
def admin_list_users(
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    users = db.query(User).filter(User.is_deleted.is_(False)).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "is_active": u.is_active,
            "roles": [r.role_name for r in u.roles],
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.post("/admin/knowledge", status_code=201)
def admin_add_knowledge_document(
    payload: CreateKnowledgeDocRequest,
    admin: User = Depends(require_roles(["admin", "municipal"])),
    db: Session = Depends(get_db),
):
    doc = KnowledgeDocument(
        title=payload.title,
        publisher=payload.publisher,
        source_url=payload.source_url,
        applicable_region=payload.applicable_region,
        waste_category=payload.waste_category,
        verification_status="verified_reference",
        raw_text=payload.raw_text,
    )
    db.add(doc)
    db.flush()
    chunks_count = index_document_chunks(db, doc)
    record_audit_log(db, "knowledge_document_added", "knowledge_document", doc.id, admin.id, "admin")
    db.commit()
    return {"id": doc.id, "chunks_indexed": chunks_count}


@router.get("/admin/audit-logs")
def admin_get_audit_logs(
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return [
        {
            "id": l.id,
            "actor_user_id": l.actor_user_id,
            "actor_role": l.actor_role,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.get("/admin/moderation/posts")
def admin_list_all_posts(
    _staff: User = Depends(require_roles(["admin", "municipal"])),
    db: Session = Depends(get_db),
):
    rows = db.query(CommunityPost).filter(CommunityPost.is_deleted.is_(False)).order_by(CommunityPost.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "title": p.title,
            "author_name": p.author_name,
            "moderation_status": p.moderation_status,
            "created_at": p.created_at.isoformat(),
        }
        for p in rows
    ]
