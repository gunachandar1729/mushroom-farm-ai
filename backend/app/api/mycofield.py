from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models.mycofield import Alert, Device, NotificationPreference
from ..services.agent import chat_with_agent
from ..services.alert_evaluation import evaluate_alerts, serialize_alert
from ..services.notifications import notification_configuration, notify_devices

router = APIRouter(prefix="/api/v1")


def _alert_response(alert: Alert) -> dict[str, Any]:
    return serialize_alert(alert)


@router.post("/alerts/evaluate")
def evaluate_alerts_endpoint(db: Session = Depends(get_db)) -> dict[str, Any]:
    return evaluate_alerts(db)


@router.get("/alerts")
def list_alerts(
    status: Literal["open", "read", "resolved"] | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    query = db.query(Alert)
    if status:
        query = query.filter(Alert.status == status)
    alerts = (
        query.order_by(Alert.created_at.desc(), Alert.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {"alerts": [_alert_response(alert) for alert in alerts]}


@router.post("/alerts/{alert_id}/read")
def mark_alert_read(alert_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    if alert.status == "open":
        alert.status = "read"
    alert.read_at = alert.read_at or datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return _alert_response(alert)


@router.post("/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "resolved"
    alert.resolved_at = alert.resolved_at or datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return _alert_response(alert)


@router.post("/devices")
def register_device(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    device_id = str(payload.get("device_id", "")).strip()
    push_token = str(payload.get("push_token", "")).strip()
    if not device_id or not push_token:
        raise HTTPException(status_code=422, detail="device_id and push_token are required")
    device = db.query(Device).filter(Device.device_id == device_id).first()
    if device is None:
        device = Device(device_id=device_id, push_token=push_token)
        db.add(device)
    else:
        device.push_token = push_token
        device.active = True
    device.name = payload.get("name")
    device.platform = payload.get("platform")
    device.last_seen_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(device)
    return {
        "id": device.id,
        "device_id": device.device_id,
        "name": device.name,
        "platform": device.platform,
        "active": device.active,
        "registered": True,
    }


@router.post("/notifications/register-device")
def register_notification_device(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    device_token = str(payload.get("device_token", "")).strip()
    if not device_token:
        raise HTTPException(status_code=422, detail="device_token is required")
    return register_device(
        {
            "device_id": str(payload.get("device_id") or device_token),
            "push_token": device_token,
            "platform": payload.get("platform"),
            "name": payload.get("name"),
        },
        db,
    )


@router.delete("/notifications/unregister-device")
def unregister_notification_device(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    device_token = str(payload.get("device_token", "")).strip()
    if not device_token:
        raise HTTPException(status_code=422, detail="device_token is required")
    device = db.query(Device).filter(Device.push_token == device_token).first()
    if device is None:
        return {"unregistered": False}
    device.active = False
    db.commit()
    return {"unregistered": True, "device_id": device.device_id}


@router.get("/devices")
def list_devices(db: Session = Depends(get_db)) -> dict[str, Any]:
    devices = db.query(Device).order_by(Device.created_at.desc()).all()
    return {
        "devices": [
            {
                "id": device.id,
                "device_id": device.device_id,
                "name": device.name,
                "platform": device.platform,
                "active": device.active,
                "last_seen_at": device.last_seen_at.isoformat() if device.last_seen_at else None,
            }
            for device in devices
        ]
    }


@router.get("/notification-preferences")
def get_notification_preferences(db: Session = Depends(get_db)) -> dict[str, Any]:
    preference = db.query(NotificationPreference).filter_by(preference_key="default").first()
    if preference is None:
        preference = NotificationPreference(preference_key="default")
        db.add(preference)
        db.commit()
        db.refresh(preference)
    return {
        "preference_key": preference.preference_key,
        "enabled": preference.enabled,
        "minimum_severity": preference.minimum_severity,
        "alert_notifications": preference.alert_notifications,
    }


@router.put("/notification-preferences")
def update_notification_preferences(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    preference = db.query(NotificationPreference).filter_by(preference_key="default").first()
    if preference is None:
        preference = NotificationPreference(preference_key="default")
        db.add(preference)
    for field in ("enabled", "alert_notifications", "minimum_severity"):
        if field in payload:
            setattr(preference, field, payload[field])
    db.commit()
    db.refresh(preference)
    return {
        "preference_key": preference.preference_key,
        "enabled": preference.enabled,
        "minimum_severity": preference.minimum_severity,
        "alert_notifications": preference.alert_notifications,
    }


@router.get("/notifications/preferences")
def get_notification_preferences_alias(db: Session = Depends(get_db)) -> dict[str, Any]:
    return get_notification_preferences(db)


@router.put("/notifications/preferences")
def update_notification_preferences_alias(
    payload: dict[str, Any],
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return update_notification_preferences(payload, db)


@router.get("/notifications")
def list_notifications(
    status: Literal["open", "read", "resolved"] | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return list_alerts(status=status, limit=limit, offset=offset, db=db)


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    return mark_alert_read(notification_id, db)


@router.post("/notifications/read-all")
def mark_all_notifications_read(db: Session = Depends(get_db)) -> dict[str, int]:
    alerts = db.query(Alert).filter(Alert.status == "open").all()
    now = datetime.now(timezone.utc)
    for alert in alerts:
        alert.status = "read"
        alert.read_at = alert.read_at or now
    db.commit()
    return {"updated": len(alerts)}


@router.get("/notifications/status")
def notification_status() -> dict[str, Any]:
    return notification_configuration()


@router.post("/notifications/test")
def test_notification(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    devices = db.query(Device).filter(Device.active.is_(True)).all()
    return notify_devices(
        devices,
        str(payload.get("title", "MycoField notification")),
        str(payload.get("message", "Notification test")),
    )


@router.post("/agent/chat")
def agent_chat(payload: dict[str, Any]) -> dict[str, Any]:
    return chat_with_agent(str(payload.get("message", "")))
