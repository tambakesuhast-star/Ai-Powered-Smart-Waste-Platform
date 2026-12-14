from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.models import (
    Campaign,
    CommunityPost,
    CommunityReport,
    Event,
    EventRegistration,
    User,
)
from app.db.session import get_db

router = APIRouter(tags=["Community & Cleanliness Campaigns"])


class CreateEventRequest(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    description: str = Field(min_length=10, max_length=2000)
    event_date: str
    event_time: str
    location: str = Field(min_length=4, max_length=250)
    city: str = Field(min_length=2, max_length=100)
    max_volunteers: int = Field(default=50, ge=5, le=2000)


class CreatePostRequest(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    content: str = Field(min_length=5, max_length=2000)
    post_type: str = Field(default="tip")
    city: str | None = None


class ReportContentRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)


@router.get("/campaigns")
def list_campaigns(city: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Campaign).filter(Campaign.is_deleted.is_(False))
    if city:
        q = q.filter(Campaign.city.ilike(f"%{city}%"))
    rows = q.order_by(Campaign.created_at.desc()).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "campaign_type": c.campaign_type,
            "description": c.description,
            "city": c.city,
            "organizer_name": c.organizer_name,
            "status": c.status,
            "is_sample": c.is_sample,
        }
        for c in rows
    ]


@router.get("/community/events")
def list_events(city: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Event).filter(Event.is_deleted.is_(False))
    if city:
        q = q.filter(Event.city.ilike(f"%{city}%"))
    events = q.order_by(Event.event_date.asc()).all()
    return [
        {
            "id": e.id,
            "title": e.title,
            "description": e.description,
            "event_date": e.event_date,
            "event_time": e.event_time,
            "location": e.location,
            "city": e.city,
            "organizer_name": e.organizer_name,
            "max_volunteers": e.max_volunteers,
            "registered_count": len([r for r in e.registrations if not r.is_deleted]),
            "status": e.status,
            "completion_update": e.completion_update,
            "is_sample": e.is_sample,
        }
        for e in events
    ]


@router.post("/community/events", status_code=201)
def create_event(
    payload: CreateEventRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ev = Event(
        title=payload.title,
        description=payload.description,
        event_date=payload.event_date,
        event_time=payload.event_time,
        location=payload.location,
        city=payload.city,
        organizer_user_id=user.id,
        organizer_name=user.full_name,
        max_volunteers=payload.max_volunteers,
        status="upcoming",
    )
    db.add(ev)
    db.commit()
    return {"id": ev.id, "title": ev.title}


@router.post("/community/events/{event_id}/register")
def register_for_event(
    event_id: str,
    role: str = "volunteer",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ev = db.query(Event).filter(Event.id == event_id, Event.is_deleted.is_(False)).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found.")
    existing = (
        db.query(EventRegistration)
        .filter(EventRegistration.event_id == ev.id, EventRegistration.user_id == user.id)
        .first()
    )
    if existing:
        return {"status": "already_registered", "participation_status": existing.participation_status}

    reg = EventRegistration(event_id=ev.id, user_id=user.id, role=role, participation_status="registered")
    db.add(reg)
    db.commit()
    return {"status": "registered", "event_id": ev.id}


@router.get("/community/posts")
def list_posts(city: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(CommunityPost).filter(
        CommunityPost.is_deleted.is_(False),
        CommunityPost.moderation_status == "approved",
    )
    if city:
        q = q.filter(CommunityPost.city.ilike(f"%{city}%"))
    rows = q.order_by(CommunityPost.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "author_name": p.author_name,
            "title": p.title,
            "content": p.content,
            "post_type": p.post_type,
            "city": p.city,
            "is_sample": p.is_sample,
            "created_at": p.created_at.isoformat(),
        }
        for p in rows
    ]


@router.post("/community/posts", status_code=201)
def create_post(
    payload: CreatePostRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = CommunityPost(
        author_user_id=user.id,
        author_name=user.full_name,
        title=payload.title,
        content=payload.content,
        post_type=payload.post_type,
        city=payload.city,
        moderation_status="approved",
    )
    db.add(post)
    db.commit()
    return {"id": post.id, "status": "published"}


@router.post("/community/posts/{post_id}/report")
def report_post(
    post_id: str,
    payload: ReportContentRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found.")
    db.add(CommunityReport(post_id=post.id, reporter_user_id=user.id, reason=payload.reason))
    db.commit()
    return {"status": "reported", "message": "Content reported for moderator review."}


@router.patch("/community/posts/{post_id}/moderate")
def moderate_post(
    post_id: str,
    moderation_status: str,
    _admin: User = Depends(require_roles(["admin", "municipal"])),
    db: Session = Depends(get_db),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found.")
    post.moderation_status = moderation_status
    db.commit()
    return {"id": post.id, "moderation_status": post.moderation_status}
