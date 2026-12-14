import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import (
    Organization,
    OrganizationLocation,
    User,
    WasteRecord,
    WasteReportMonthly,
)
from app.db.session import get_db
from app.services.report_export import build_simple_pdf, rows_to_csv_bytes

router = APIRouter(prefix="/business", tags=["Business & Institution Dashboard"])


class CreateOrgRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    org_type: str  # apartment, school, college, office, restaurant, commercial_building
    city: str
    pin_code: str
    waste_officer_name: str | None = None
    waste_officer_email: str | None = None


class AddLocationRequest(BaseModel):
    location_name: str
    address: str
    city: str
    pin_code: str
    assigned_coordinator: str | None = None


class AddWasteRecordRequest(BaseModel):
    location_id: str | None = None
    recorded_date: str  # YYYY-MM-DD
    waste_category: str
    quantity_kg: float = Field(gt=0)
    segregation_compliant: bool = True
    disposal_method: str = "recycled"
    notes: str | None = None


@router.get("/organizations")
def list_my_organizations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orgs = db.query(Organization).filter(Organization.owner_user_id == user.id, Organization.is_deleted.is_(False)).all()
    return [
        {
            "id": o.id,
            "name": o.name,
            "org_type": o.org_type,
            "city": o.city,
            "pin_code": o.pin_code,
            "waste_officer_name": o.waste_officer_name,
            "locations": [
                {
                    "id": loc.id,
                    "location_name": loc.location_name,
                    "address": loc.address,
                    "city": loc.city,
                    "assigned_coordinator": loc.assigned_coordinator,
                }
                for loc in o.locations
            ],
        }
        for o in orgs
    ]


@router.post("/organizations", status_code=201)
def create_organization(
    payload: CreateOrgRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = Organization(
        owner_user_id=user.id,
        name=payload.name,
        org_type=payload.org_type,
        city=payload.city,
        pin_code=payload.pin_code,
        waste_officer_name=payload.waste_officer_name,
        waste_officer_email=payload.waste_officer_email,
    )
    db.add(org)
    db.commit()
    return {"id": org.id, "name": org.name}


@router.post("/organizations/{org_id}/locations", status_code=201)
def add_organization_location(
    org_id: str,
    payload: AddLocationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = db.query(Organization).filter(Organization.id == org_id, Organization.owner_user_id == user.id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    loc = OrganizationLocation(
        organization_id=org.id,
        location_name=payload.location_name,
        address=payload.address,
        city=payload.city,
        pin_code=payload.pin_code,
        assigned_coordinator=payload.assigned_coordinator,
    )
    db.add(loc)
    db.commit()
    return {"id": loc.id, "location_name": loc.location_name}


@router.post("/organizations/{org_id}/records", status_code=201)
def add_waste_record(
    org_id: str,
    payload: AddWasteRecordRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = db.query(Organization).filter(Organization.id == org_id, Organization.owner_user_id == user.id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    rec = WasteRecord(
        organization_id=org.id,
        location_id=payload.location_id,
        recorded_date=payload.recorded_date,
        waste_category=payload.waste_category,
        quantity_kg=payload.quantity_kg,
        segregation_compliant=payload.segregation_compliant,
        disposal_method=payload.disposal_method,
        notes=payload.notes,
    )
    db.add(rec)
    db.commit()
    return {"id": rec.id}


@router.get("/organizations/{org_id}/records")
def list_waste_records(
    org_id: str,
    month_year: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = db.query(Organization).filter(Organization.id == org_id, Organization.owner_user_id == user.id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")

    q = db.query(WasteRecord).filter(WasteRecord.organization_id == org.id, WasteRecord.is_deleted.is_(False))
    if month_year:
        q = q.filter(WasteRecord.recorded_date.startswith(month_year))
    rows = q.order_by(WasteRecord.recorded_date.desc()).all()

    total_kg = round(sum(r.quantity_kg for r in rows), 2)
    recycled_kg = round(sum(r.quantity_kg for r in rows if r.disposal_method in {"recycled", "e_waste_authorized"}), 2)
    composted_kg = round(sum(r.quantity_kg for r in rows if r.disposal_method == "composted"), 2)
    compliant_count = sum(1 for r in rows if r.segregation_compliant)
    compliance_pct = round((compliant_count / len(rows)) * 100.0, 1) if rows else 0.0

    return {
        "organization_name": org.name,
        "summary": {
            "total_generated_kg": total_kg,
            "total_recycled_kg": recycled_kg,
            "total_composted_kg": composted_kg,
            "compliance_rate_pct": compliance_pct,
            "record_count": len(rows),
        },
        "records": [
            {
                "id": r.id,
                "recorded_date": r.recorded_date,
                "waste_category": r.waste_category,
                "quantity_kg": r.quantity_kg,
                "segregation_compliant": r.segregation_compliant,
                "disposal_method": r.disposal_method,
                "notes": r.notes,
            }
            for r in rows
        ],
    }


@router.get("/organizations/{org_id}/export/csv")
def export_org_csv(
    org_id: str,
    month_year: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = db.query(Organization).filter(Organization.id == org_id, Organization.owner_user_id == user.id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    q = db.query(WasteRecord).filter(WasteRecord.organization_id == org.id, WasteRecord.is_deleted.is_(False))
    if month_year:
        q = q.filter(WasteRecord.recorded_date.startswith(month_year))
    rows = q.order_by(WasteRecord.recorded_date.asc()).all()
    csv_bytes = rows_to_csv_bytes(
        ["Date", "Category", "Quantity (kg)", "Segregation Compliant", "Disposal Method", "Notes"],
        [
            [r.recorded_date, r.waste_category, r.quantity_kg, r.segregation_compliant, r.disposal_method, r.notes or ""]
            for r in rows
        ],
    )
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="wastewise-{org.id[:8]}-report.csv"'},
    )


@router.get("/organizations/{org_id}/export/pdf")
def export_org_pdf(
    org_id: str,
    month_year: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org = db.query(Organization).filter(Organization.id == org_id, Organization.owner_user_id == user.id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")
    q = db.query(WasteRecord).filter(WasteRecord.organization_id == org.id, WasteRecord.is_deleted.is_(False))
    if month_year:
        q = q.filter(WasteRecord.recorded_date.startswith(month_year))
    rows = q.order_by(WasteRecord.recorded_date.asc()).all()

    total_kg = round(sum(r.quantity_kg for r in rows), 2)
    recycled_kg = round(sum(r.quantity_kg for r in rows if r.disposal_method in {"recycled", "e_waste_authorized"}), 2)
    composted_kg = round(sum(r.quantity_kg for r in rows if r.disposal_method == "composted"), 2)

    if month_year:
        db.add(
            WasteReportMonthly(
                organization_id=org.id,
                month_year=month_year,
                total_generated_kg=total_kg,
                total_recycled_kg=recycled_kg,
                total_composted_kg=composted_kg,
                compliance_rate_pct=round((sum(1 for r in rows if r.segregation_compliant) / len(rows)) * 100, 1) if rows else 0.0,
                record_count=len(rows),
                summary_json=json.dumps({"generated_via": "pdf_export"}),
            )
        )
        db.commit()

    lines = [
        f"Organization: {org.name} ({org.org_type}) - {org.city} {org.pin_code}",
        f"Period Filter: {month_year or 'All Recorded Dates'}",
        f"Total Waste Recorded: {total_kg} kg | Recycled: {recycled_kg} kg | Composted: {composted_kg} kg",
        f"Total Entries: {len(rows)}",
        "--------------------------------------------------------------------------------",
    ]
    for r in rows[:32]:
        lines.append(
            f"{r.recorded_date} | {r.waste_category} | {r.quantity_kg} kg | {r.disposal_method} | Compliant: {r.segregation_compliant}"
        )

    pdf_bytes = build_simple_pdf(f"WASTEWISE Monthly Waste Report - {org.name}", lines)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="wastewise-{org.id[:8]}-report.pdf"'},
    )
