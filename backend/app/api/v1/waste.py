import json
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.db.models import (
    FacilityWasteCategory,
    RecyclingFacility,
    SegregationRule,
    User,
    WasteCategory,
    WasteClassificationFeedback,
    WasteScan,
    WasteScanItem,
)
from app.db.session import get_db
from app.services.ai_service import ai_service
from app.services.storage_service import save_validated_image

router = APIRouter(prefix="/waste", tags=["Waste Classification & Segregation"])


class ScanFeedbackRequest(BaseModel):
    scan_item_id: str | None = None
    is_accurate: bool
    corrected_category_slug: str | None = None
    corrected_object_name: str | None = None
    notes: str | None = None


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    cats = (
        db.query(WasteCategory)
        .filter(WasteCategory.is_deleted.is_(False))
        .order_by(WasteCategory.sort_order.asc())
        .all()
    )
    return [
        {
            "id": c.id,
            "slug": c.slug,
            "name": c.name,
            "bin_color": c.bin_color,
            "bin_label": c.bin_label,
            "icon_name": c.icon_name,
            "description": c.description,
            "examples": json.loads(c.examples_json or "[]"),
            "is_recyclable": c.is_recyclable,
            "is_compostable": c.is_compostable,
            "is_hazardous": c.is_hazardous,
        }
        for c in cats
    ]


@router.get("/segregation")
def get_segregation_guide(region: Optional[str] = None, db: Session = Depends(get_db)):
    cats = (
        db.query(WasteCategory)
        .filter(WasteCategory.is_deleted.is_(False))
        .order_by(WasteCategory.sort_order.asc())
        .all()
    )
    result = []
    for cat in cats:
        q = db.query(SegregationRule).filter(SegregationRule.category_id == cat.id, SegregationRule.is_deleted.is_(False))
        if region:
            matched = q.filter(SegregationRule.region.ilike(f"%{region}%")).all()
            rules = matched if matched else q.all()
        else:
            rules = q.all()

        result.append(
            {
                "category": {
                    "id": cat.id,
                    "slug": cat.slug,
                    "name": cat.name,
                    "bin_color": cat.bin_color,
                    "bin_label": cat.bin_label,
                    "description": cat.description,
                    "examples": json.loads(cat.examples_json or "[]"),
                    "is_recyclable": cat.is_recyclable,
                    "is_compostable": cat.is_compostable,
                    "is_hazardous": cat.is_hazardous,
                },
                "rules": [
                    {
                        "id": r.id,
                        "region": r.region,
                        "segregation_method": r.segregation_method,
                        "preparation_steps": json.loads(r.preparation_steps_json or "[]"),
                        "treatment_options": r.treatment_options,
                        "avoid_actions": json.loads(r.avoid_actions_json or "[]"),
                        "local_rule_note": r.local_rule_note,
                        "is_verified": r.is_verified,
                        "source_reference": r.source_reference,
                    }
                    for r in rules
                ],
            }
        )
    return result


@router.post("/scan")
async def scan_waste_image(
    file: UploadFile = File(...),
    city: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
    item_hint: Optional[str] = Form(default=None),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    try:
        rel_url, sanitized_bytes, sha = await save_validated_image(file, "scans")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    hint = f"{file.filename or ''} {item_hint or ''}".strip()
    analysis = await ai_service.analyze_waste_image(
        image_bytes=sanitized_bytes,
        filename_hint=hint,
        city=city,
        language=language,
    )

    scan = WasteScan(
        user_id=user.id if user else None,
        image_path=rel_url,
        image_hash=sha,
        inference_mode=analysis["inference_mode"],
        overall_summary=analysis["overall_summary"],
        city_context=city,
        language=language,
        low_confidence_warning=analysis["low_confidence_warning"],
    )
    db.add(scan)
    db.flush()

    cat_by_slug = {c.slug: c for c in db.query(WasteCategory).all()}
    saved_items = []
    detected_slugs = set()

    for item in analysis["items"]:
        slug = item.get("category_slug", "dry_waste")
        detected_slugs.add(slug)
        cat_obj = cat_by_slug.get(slug)
        scan_item = WasteScanItem(
            scan_id=scan.id,
            category_id=cat_obj.id if cat_obj else None,
            detected_object=item.get("detected_object", "Detected item"),
            category_slug=slug,
            confidence=float(item.get("confidence", 0.5)),
            suggested_bin=item.get("suggested_bin", cat_obj.bin_label if cat_obj else "Verify bin"),
            recyclable=bool(item.get("recyclable", False)),
            preparation_instructions_json=json.dumps(item.get("preparation_instructions", [])),
            disposal_precautions=item.get("disposal_precautions", "Confirm local municipal instructions."),
            environmental_note=item.get("environmental_note"),
        )
        db.add(scan_item)
        db.flush()
        saved_items.append(
            {
                "id": scan_item.id,
                "detected_object": scan_item.detected_object,
                "category_slug": scan_item.category_slug,
                "confidence": scan_item.confidence,
                "suggested_bin": scan_item.suggested_bin,
                "recyclable": scan_item.recyclable,
                "preparation_instructions": json.loads(scan_item.preparation_instructions_json),
                "disposal_precautions": scan_item.disposal_precautions,
                "environmental_note": scan_item.environmental_note,
            }
        )

    # Query nearby/matching facilities from DB (never fabricated)
    fac_q = (
        db.query(RecyclingFacility)
        .join(FacilityWasteCategory, FacilityWasteCategory.facility_id == RecyclingFacility.id)
        .filter(
            RecyclingFacility.is_deleted.is_(False),
            FacilityWasteCategory.category_slug.in_(list(detected_slugs)),
        )
    )
    if city:
        city_facs = fac_q.filter(RecyclingFacility.city.ilike(f"%{city}%")).distinct().limit(4).all()
        facilities = city_facs if city_facs else fac_q.distinct().limit(4).all()
    else:
        facilities = fac_q.distinct().limit(4).all()

    db.commit()

    return {
        "scan_id": scan.id,
        "image_url": rel_url,
        "inference_mode": scan.inference_mode,
        "low_confidence_warning": scan.low_confidence_warning,
        "overall_summary": scan.overall_summary,
        "safety_notice": (
            "Automated image classification may be inaccurate. Do not identify unknown hazardous chemicals from photos alone, "
            "and never open or dismantle batteries or sealed containers."
        ),
        "items": saved_items,
        "nearby_suitable_facilities": [
            {
                "id": f.id,
                "name": f.name,
                "facility_type": f.facility_type,
                "city": f.city,
                "address": f.address,
                "verification_status": f.verification_status,
                "source": f.source,
            }
            for f in facilities
        ],
    }


@router.post("/scan/{scan_id}/feedback")
def submit_scan_feedback(
    scan_id: str,
    payload: ScanFeedbackRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    scan = db.query(WasteScan).filter(WasteScan.id == scan_id, WasteScan.is_deleted.is_(False)).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Waste scan not found.")

    if payload.scan_item_id and payload.corrected_category_slug:
        item = db.query(WasteScanItem).filter(WasteScanItem.id == payload.scan_item_id).first()
        if item:
            item.user_corrected_category = payload.corrected_category_slug

    fb = WasteClassificationFeedback(
        scan_id=scan.id,
        scan_item_id=payload.scan_item_id,
        user_id=user.id if user else None,
        is_accurate=payload.is_accurate,
        corrected_category_slug=payload.corrected_category_slug,
        corrected_object_name=payload.corrected_object_name,
        notes=payload.notes,
    )
    db.add(fb)
    db.commit()
    return {"status": "recorded", "feedback_id": fb.id}
