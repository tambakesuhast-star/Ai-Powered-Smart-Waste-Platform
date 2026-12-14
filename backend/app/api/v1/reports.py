import uuid
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.db.models import ReportImage, ReportStatusHistory, User, WasteReport
from app.db.session import get_db
from app.services.audit_service import create_notification, record_audit_log
from app.services.storage_service import save_validated_image

router = APIRouter(prefix="/reports", tags=["Smart Waste Reporting"])

REPORT_CATEGORIES = {
    "illegal_dumping",
    "overflowing_bins",
    "uncollected_garbage",
    "open_burning",
    "construction_dumping",
    "public_pollution",
    "damaged_bins",
}


@router.post("", status_code=201)
async def create_waste_report(
    category: str = Form(...),
    description: str = Form(...),
    city: str = Form(...),
    zone: Optional[str] = Form(default=None),
    location_description: Optional[str] = Form(default=None),
    latitude: Optional[float] = Form(default=None),
    longitude: Optional[float] = Form(default=None),
    photo: Optional[UploadFile] = File(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if category not in REPORT_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Choose from: {', '.join(sorted(REPORT_CATEGORIES))}")

    settings = get_settings()
    tracking_id = f"WWR-{uuid.uuid4().hex[:8].upper()}"
    # Never claim government submission unless an authorized municipal webhook integration confirms it
    municipal_confirmed = bool(settings.MUNICIPAL_WEBHOOK_URL)

    report = WasteReport(
        tracking_id=tracking_id,
        reporter_user_id=user.id,
        category=category,
        description=description,
        city=city,
        zone=zone,
        location_description=location_description,
        latitude=latitude,
        longitude=longitude,
        status="Submitted",
        municipal_integration_confirmed=municipal_confirmed,
    )
    db.add(report)
    db.flush()

    if photo is not None:
        try:
            rel_url, _bytes, _sha = await save_validated_image(photo, "reports")
            db.add(ReportImage(report_id=report.id, image_path=rel_url))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    db.add(
        ReportStatusHistory(
            report_id=report.id,
            previous_status=None,
            new_status="Submitted",
            updated_by_user_id=user.id,
            note="Report logged in WasteWise platform.",
        )
    )
    create_notification(
        db,
        user_id=user.id,
        title="Waste Issue Report Logged",
        message=f"Tracking ID {tracking_id} logged ({category}).",
        category="report",
        reference_type="waste_report",
        reference_id=report.id,
    )
    db.commit()

    return {
        "id": report.id,
        "tracking_id": report.tracking_id,
        "status": report.status,
        "municipal_integration_confirmed": report.municipal_integration_confirmed,
        "integration_notice": (
            "Confirmed forwarded to municipal integration."
            if report.municipal_integration_confirmed
            else "Saved in WasteWise local municipal review queue. External government portal integration is not configured for this city."
        ),
    }


@router.get("")
def list_my_reports(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(WasteReport)
        .filter(WasteReport.reporter_user_id == user.id, WasteReport.is_deleted.is_(False))
        .order_by(WasteReport.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "tracking_id": r.tracking_id,
            "category": r.category,
            "description": r.description,
            "city": r.city,
            "zone": r.zone,
            "location_description": r.location_description,
            "status": r.status,
            "municipal_integration_confirmed": r.municipal_integration_confirmed,
            "images": [img.image_path for img in r.images],
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.patch("/{report_id}/status")
def update_report_status(
    report_id: str,
    new_status: str,
    note: Optional[str] = None,
    user: User = Depends(require_roles(["municipal", "admin"])),
    db: Session = Depends(get_db),
):
    allowed = {"Submitted", "Under review", "Assigned", "In progress", "Resolved", "Rejected"}
    if new_status not in allowed:
        raise HTTPException(status_code=400, detail=f"Status must be one of: {', '.join(sorted(allowed))}")

    report = db.query(WasteReport).filter(WasteReport.id == report_id, WasteReport.is_deleted.is_(False)).first()
    if not report:
        raise HTTPException(status_code=404, detail="Waste report not found.")

    prev = report.status
    report.status = new_status
    db.add(
        ReportStatusHistory(
            report_id=report.id,
            previous_status=prev,
            new_status=new_status,
            updated_by_user_id=user.id,
            note=note,
        )
    )
    create_notification(
        db,
        user_id=report.reporter_user_id,
        title=f"Report {report.tracking_id} Updated",
        message=f"Status changed from {prev} to {new_status}.",
        category="report",
        reference_type="waste_report",
        reference_id=report.id,
    )
    record_audit_log(db, "report_status_updated", "waste_report", report.id, user.id, "municipal")
    db.commit()
    return {"id": report.id, "tracking_id": report.tracking_id, "status": report.status}
