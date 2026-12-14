import json
from typing import Any, Optional
from sqlalchemy.orm import Session

from app.db.models.system import AuditLog, Notification


def record_audit_log(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    actor_user_id: Optional[str] = None,
    actor_role: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details_json=json.dumps(details or {}, default=str),
            ip_address=ip_address,
        )
    )


def create_notification(
    db: Session,
    user_id: str,
    title: str,
    message: str,
    category: str = "system",
    reference_type: Optional[str] = None,
    reference_id: Optional[str] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        reference_type=reference_type,
        reference_id=reference_id,
    )
    db.add(notif)
    return notif
