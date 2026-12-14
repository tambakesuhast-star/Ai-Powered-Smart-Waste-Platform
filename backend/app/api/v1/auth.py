from datetime import datetime, timezone
import re
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_user_roles
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from app.db.models import (
    CollectionRequest,
    EventRegistration,
    NotificationPreference,
    QuizAttempt,
    User,
    UserPreference,
    UserProfile,
    UserRole,
    WasteReport,
    WasteScan,
)
from app.db.session import get_db
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication & DPDP Privacy"])

PUBLIC_SELF_REGISTER_ROLES = {"citizen", "recycler", "business"}


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)
    role: str = Field(default="citizen")
    city: str | None = Field(default=None, max_length=100)
    pin_code: str | None = Field(default=None, max_length=10)
    preferred_language: str = Field(default="en", max_length=10)
    dpdp_consent_given: bool = Field(default=True)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        val = v.strip().lower()
        if not _EMAIL_RE.match(val):
            raise ValueError("Invalid email address")
        return val


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


def _serialize_user(db: Session, user: User) -> dict:
    roles = get_user_roles(db, user.id)
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "roles": roles,
        "primary_role": roles[0] if roles else "citizen",
        "dpdp_consent_given": user.dpdp_consent_given,
        "profile": {
            "city": profile.city if profile else None,
            "state": profile.state if profile else None,
            "pin_code": profile.pin_code if profile else None,
            "ward_or_zone": profile.ward_or_zone if profile else None,
            "municipality": profile.municipality if profile else None,
        },
        "preferences": {
            "preferred_language": prefs.preferred_language if prefs else "en",
            "location_consent": prefs.location_consent if prefs else False,
            "voice_enabled": prefs.voice_enabled if prefs else True,
        },
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not payload.dpdp_consent_given:
        raise HTTPException(
            status_code=400,
            detail="Explicit DPDP Act 2023 data processing consent is required to register.",
        )
    if payload.role not in PUBLIC_SELF_REGISTER_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Self-registration is restricted to citizen, recycler, or business roles. Municipal and collector accounts are provisioned by administrators.",
        )

    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing and not existing.is_deleted:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    now = datetime.now(timezone.utc)
    user = User(
        email=payload.email.lower(),
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        dpdp_consent_given=True,
        dpdp_consent_at=now,
        last_login_at=now,
    )
    db.add(user)
    db.flush()

    db.add(UserRole(user_id=user.id, role_name=payload.role))
    db.add(UserProfile(user_id=user.id, city=payload.city, pin_code=payload.pin_code))
    db.add(UserPreference(user_id=user.id, preferred_language=payload.preferred_language))
    db.add(NotificationPreference(user_id=user.id))

    record_audit_log(
        db,
        action="user_registered",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=user.id,
        actor_role=payload.role,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    access = create_access_token(user.id, payload.role)
    refresh = create_refresh_token(user.id, payload.role)
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": _serialize_user(db, user),
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .filter(User.email == payload.email.lower(), User.is_deleted.is_(False))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated.")

    user.last_login_at = datetime.now(timezone.utc)
    roles = get_user_roles(db, user.id)
    primary_role = roles[0]

    record_audit_log(
        db,
        action="user_login",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=user.id,
        actor_role=primary_role,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    return {
        "access_token": create_access_token(user.id, primary_role, {"roles": roles}),
        "refresh_token": create_refresh_token(user.id, primary_role),
        "token_type": "bearer",
        "user": _serialize_user(db, user),
    }


@router.post("/refresh")
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_refresh_token(payload.refresh_token)
        user_id = decoded["sub"]
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")

    user = db.query(User).filter(User.id == user_id, User.is_deleted.is_(False), User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found.")
    roles = get_user_roles(db, user.id)
    primary_role = roles[0]
    return {
        "access_token": create_access_token(user.id, primary_role, {"roles": roles}),
        "refresh_token": create_refresh_token(user.id, primary_role),
        "token_type": "bearer",
    }


@router.get("/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serialize_user(db, user)


@router.get("/export-data")
def export_my_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """DPDP Act 2023 right of access & data portability export."""
    scans = db.query(WasteScan).filter(WasteScan.user_id == user.id, WasteScan.is_deleted.is_(False)).all()
    collections = db.query(CollectionRequest).filter(CollectionRequest.user_id == user.id, CollectionRequest.is_deleted.is_(False)).all()
    reports = db.query(WasteReport).filter(WasteReport.reporter_user_id == user.id, WasteReport.is_deleted.is_(False)).all()
    quizzes = db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id, QuizAttempt.is_deleted.is_(False)).all()
    events = db.query(EventRegistration).filter(EventRegistration.user_id == user.id, EventRegistration.is_deleted.is_(False)).all()

    record_audit_log(db, action="dpdp_data_export", resource_type="user", resource_id=user.id, actor_user_id=user.id)
    db.commit()

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "privacy_framework": "Digital Personal Data Protection Act, 2023 (India)",
        "account": _serialize_user(db, user),
        "waste_scans": [
            {"id": s.id, "created_at": s.created_at.isoformat(), "summary": s.overall_summary} for s in scans
        ],
        "collection_requests": [
            {"tracking_code": c.tracking_code, "status": c.status, "preferred_date": c.preferred_date, "city": c.city} for c in collections
        ],
        "waste_reports": [
            {"tracking_id": r.tracking_id, "category": r.category, "status": r.status, "city": r.city} for r in reports
        ],
        "quiz_attempts": [
            {"quiz_id": q.quiz_id, "score": q.score, "total_questions": q.total_questions, "percentage": q.percentage} for q in quizzes
        ],
        "event_registrations": [
            {"event_id": e.event_id, "status": e.participation_status} for e in events
        ],
    }


@router.delete("/account")
def delete_my_account(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """DPDP Act 2023 right to erasure: soft-deletes and anonymizes personal identifiers."""
    now = datetime.now(timezone.utc)
    user.is_deleted = True
    user.is_active = False
    user.deleted_at = now
    user.email = f"deleted-{user.id}@anonymized.wastewise.local"
    user.phone = None
    user.full_name = "Deleted User"

    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if profile:
        profile.is_deleted = True
        profile.deleted_at = now
        profile.latitude = None
        profile.longitude = None
        profile.bio = None

    record_audit_log(
        db,
        action="dpdp_account_erasure",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=user.id,
        details={"note": "Personal identifiers anonymized upon user request."},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"status": "deleted", "message": "Your account has been deleted and personal identifiers anonymized."}
