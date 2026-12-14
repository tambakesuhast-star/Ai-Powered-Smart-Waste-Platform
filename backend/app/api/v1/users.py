import json
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import (
    CollectionItem,
    CollectionRequest,
    EventRegistration,
    MarketplaceTransaction,
    QuizAttempt,
    RecyclingFacility,
    User,
    UserPreference,
    UserProfile,
    WasteReport,
    WasteScan,
    WasteScanItem,
)
from app.db.session import get_db
from app.services.report_export import rows_to_csv_bytes

router = APIRouter(prefix="/users", tags=["Users & Activity Dashboard"])


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    pin_code: str | None = Field(default=None, max_length=10)
    ward_or_zone: str | None = Field(default=None, max_length=120)
    municipality: str | None = Field(default=None, max_length=150)


class PreferencesUpdateRequest(BaseModel):
    preferred_language: str | None = Field(default=None, max_length=10)
    location_consent: bool | None = None
    voice_enabled: bool | None = None
    high_contrast_mode: bool | None = None
    saved_facility_ids: list[str] | None = None


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        user.phone = payload.phone.strip()

    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)

    for field in ["city", "state", "pin_code", "ward_or_zone", "municipality"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    return {"status": "updated"}


@router.put("/preferences")
def update_preferences(
    payload: PreferencesUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not prefs:
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)

    if payload.preferred_language is not None:
        prefs.preferred_language = payload.preferred_language
    if payload.location_consent is not None:
        prefs.location_consent = payload.location_consent
    if payload.voice_enabled is not None:
        prefs.voice_enabled = payload.voice_enabled
    if payload.high_contrast_mode is not None:
        prefs.high_contrast_mode = payload.high_contrast_mode
    if payload.saved_facility_ids is not None:
        prefs.saved_facility_ids_json = json.dumps(payload.saved_facility_ids)

    db.commit()
    return {"status": "updated"}


@router.get("/dashboard")
def get_user_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scans_count = (
        db.query(WasteScanItem)
        .join(WasteScan, WasteScanItem.scan_id == WasteScan.id)
        .filter(WasteScan.user_id == user.id, WasteScan.is_deleted.is_(False))
        .count()
    )
    collections = (
        db.query(CollectionRequest)
        .filter(CollectionRequest.user_id == user.id, CollectionRequest.is_deleted.is_(False))
        .order_by(CollectionRequest.created_at.desc())
        .all()
    )
    pending_pickups = sum(
        1 for c in collections if c.status in {"Submitted", "Pending review", "Accepted", "Scheduled", "Collector assigned"}
    )
    completed_pickups = sum(1 for c in collections if c.status in {"Picked up", "Completed"})

    # Sum verified recorded quantities from completed collections & marketplace transactions
    completed_ids = [c.id for c in collections if c.status in {"Picked up", "Completed"}]
    recorded_collection_kg = 0.0
    if completed_ids:
        items = db.query(CollectionItem).filter(CollectionItem.request_id.in_(completed_ids)).all()
        recorded_collection_kg = sum(i.estimated_quantity_kg for i in items)

    marketplace_txs = (
        db.query(MarketplaceTransaction)
        .filter(
            MarketplaceTransaction.seller_user_id == user.id,
            MarketplaceTransaction.transaction_status == "completed",
        )
        .all()
    )
    marketplace_kg = sum(t.agreed_quantity_kg for t in marketplace_txs)

    total_recorded_recycled_kg = round(recorded_collection_kg + marketplace_kg, 2)

    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    saved_ids = []
    if prefs and prefs.saved_facility_ids_json:
        try:
            saved_ids = json.loads(prefs.saved_facility_ids_json)
        except Exception:
            saved_ids = []

    saved_facilities = []
    if saved_ids:
        facs = db.query(RecyclingFacility).filter(RecyclingFacility.id.in_(saved_ids)).all()
        saved_facilities = [{"id": f.id, "name": f.name, "city": f.city, "facility_type": f.facility_type} for f in facs]

    events_joined = (
        db.query(EventRegistration)
        .filter(EventRegistration.user_id == user.id, EventRegistration.is_deleted.is_(False))
        .count()
    )
    quiz_attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user.id, QuizAttempt.is_deleted.is_(False))
        .order_by(QuizAttempt.created_at.desc())
        .all()
    )
    avg_quiz_pct = round(sum(q.percentage for q in quiz_attempts) / len(quiz_attempts), 1) if quiz_attempts else 0.0
    reports_count = (
        db.query(WasteReport)
        .filter(WasteReport.reporter_user_id == user.id, WasteReport.is_deleted.is_(False))
        .count()
    )

    recent_scans = (
        db.query(WasteScan)
        .filter(WasteScan.user_id == user.id, WasteScan.is_deleted.is_(False))
        .order_by(WasteScan.created_at.desc())
        .limit(5)
        .all()
    )

    recent_activity = [
        {"type": "scan", "id": s.id, "summary": s.overall_summary or "Waste scan completed", "created_at": s.created_at.isoformat()}
        for s in recent_scans
    ] + [
        {"type": "collection", "id": c.id, "summary": f"Collection {c.tracking_code} — {c.status}", "created_at": c.created_at.isoformat()}
        for c in collections[:5]
    ]
    recent_activity.sort(key=lambda x: x["created_at"], reverse=True)

    return {
        "welcome_name": user.full_name,
        "total_items_scanned": scans_count,
        "collection_requests_total": len(collections),
        "pending_pickups": pending_pickups,
        "completed_pickups": completed_pickups,
        "recorded_material_diverted_kg": total_recorded_recycled_kg,
        "impact_methodology_note": (
            "Computed strictly from completed collection request weights and completed marketplace listings in your account. "
            "No unverified carbon-saving extrapolations are shown."
        ),
        "saved_facilities": saved_facilities,
        "community_events_joined": events_joined,
        "waste_reports_submitted": reports_count,
        "learning_progress": {
            "quizzes_completed": len(quiz_attempts),
            "average_score_pct": avg_quiz_pct,
        },
        "recent_activity": recent_activity[:10],
    }


@router.get("/activity/export")
def export_activity_csv(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    collections = (
        db.query(CollectionRequest)
        .filter(CollectionRequest.user_id == user.id, CollectionRequest.is_deleted.is_(False))
        .all()
    )
    scans = (
        db.query(WasteScan)
        .filter(WasteScan.user_id == user.id, WasteScan.is_deleted.is_(False))
        .all()
    )
    reports = (
        db.query(WasteReport)
        .filter(WasteReport.reporter_user_id == user.id, WasteReport.is_deleted.is_(False))
        .all()
    )
    rows = []
    for s in scans:
        rows.append(["Waste Scan", s.id, s.created_at.isoformat(), s.inference_mode, s.overall_summary or ""])
    for c in collections:
        rows.append(["Collection Request", c.tracking_code, c.created_at.isoformat(), c.status, f"{c.city} ({c.preferred_date})"])
    for r in reports:
        rows.append(["Waste Report", r.tracking_id, r.created_at.isoformat(), r.status, f"{r.category}: {r.city}"])

    csv_bytes = rows_to_csv_bytes(["Activity Type", "Reference", "Timestamp", "Status/Mode", "Details"], rows)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="wastewise-activity-history.csv"'},
    )
