from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from ..api import dashboard
from ..core.config import settings
from ..models.mycofield import Alert


def _as_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    else:
        raise ValueError("Dashboard timestamp is not a datetime or ISO-8601 string")
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _serialize(alert: Alert) -> dict[str, Any]:
    return {
        "id": alert.id,
        "rule": alert.rule,
        "severity": alert.severity,
        "title": alert.title,
        "message": alert.message,
        "source": alert.source,
        "value": alert.value,
        "threshold": alert.threshold,
        "status": alert.status,
        "read_at": alert.read_at.isoformat() if alert.read_at else None,
        "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
        "created_at": alert.created_at.isoformat() if alert.created_at else None,
    }


def evaluate_alerts(
    db: Session,
    snapshot: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Evaluate stable rules against one dashboard snapshot.

    The dashboard endpoint already represents the safest available Supabase state.
    Errors returned by it are reported to callers instead of becoming empty alerts.
    """
    if snapshot is None:
        snapshot = dashboard.dashboard_live()
    if not isinstance(snapshot, dict):
        raise ValueError("Dashboard live response must be an object")
    if snapshot.get("error"):
        return {"available": False, "created": [], "existing": [], "errors": [str(snapshot["error"])]}
    if not snapshot.get("configured", True):
        return {
            "available": False,
            "created": [],
            "existing": [],
            "errors": ["Dashboard data is not configured"],
        }

    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    sensor = snapshot.get("sensor") or {}
    observation = snapshot.get("observation") or {}
    temperature = _as_float(sensor.get("temperature", sensor.get("temp")))
    humidity = _as_float(sensor.get("humidity", sensor.get("relative_humidity")))
    candidates: list[dict[str, Any]] = []

    if temperature is None:
        candidates.append({
            "rule": "sensor_missing",
            "severity": "warning",
            "title": "Sensor data unavailable",
            "message": "No temperature reading is available from the latest dashboard data.",
        })
    elif temperature < settings.temperature_min_c:
        candidates.append({
            "rule": "temperature_low",
            "severity": "warning",
            "title": "Temperature is too low",
            "message": f"Temperature is {temperature:g}°C, below {settings.temperature_min_c:g}°C.",
            "value": temperature,
            "threshold": settings.temperature_min_c,
        })
    elif temperature > settings.temperature_max_c:
        candidates.append({
            "rule": "temperature_high",
            "severity": "warning",
            "title": "Temperature is too high",
            "message": f"Temperature is {temperature:g}°C, above {settings.temperature_max_c:g}°C.",
            "value": temperature,
            "threshold": settings.temperature_max_c,
        })

    if humidity is None:
        candidates.append({
            "rule": "humidity_missing",
            "severity": "warning",
            "title": "Humidity data unavailable",
            "message": "No humidity reading is available from the latest dashboard data.",
        })
    elif humidity < settings.humidity_min_percent:
        candidates.append({
            "rule": "humidity_low",
            "severity": "warning",
            "title": "Humidity is too low",
            "message": f"Humidity is {humidity:g}%, below {settings.humidity_min_percent:g}%.",
            "value": humidity,
            "threshold": settings.humidity_min_percent,
        })
    elif humidity > settings.humidity_max_percent:
        candidates.append({
            "rule": "humidity_high",
            "severity": "warning",
            "title": "Humidity is too high",
            "message": f"Humidity is {humidity:g}%, above {settings.humidity_max_percent:g}%.",
            "value": humidity,
            "threshold": settings.humidity_max_percent,
        })

    observation_time = observation.get("timestamp") or observation.get("captured_at")
    if not observation_time:
        candidates.append({
            "rule": "camera_stale",
            "severity": "warning",
            "title": "Camera data is stale",
            "message": "No camera observation is available.",
        })
    else:
        try:
            captured_at = _as_datetime(observation_time)
        except (TypeError, ValueError):
            captured_at = None
        if captured_at is None or current - captured_at > timedelta(minutes=settings.camera_stale_minutes):
            candidates.append({
                "rule": "camera_stale",
                "severity": "warning",
                "title": "Camera data is stale",
                "message": (
                    "The latest camera frame timestamp is invalid."
                    if captured_at is None
                    else f"The latest camera frame is older than {settings.camera_stale_minutes} minutes."
                ),
                "threshold": float(settings.camera_stale_minutes),
            })

    created: list[dict[str, Any]] = []
    created_alerts: list[Alert] = []
    existing: list[dict[str, Any]] = []
    cutoff = current - timedelta(minutes=settings.alert_cooldown_minutes)
    for candidate in candidates:
        prior = (
            db.query(Alert)
            .filter(
                Alert.deduplication_key == candidate["rule"],
                Alert.created_at >= cutoff,
            )
            .order_by(Alert.created_at.desc())
            .first()
        )
        if prior:
            existing.append(_serialize(prior))
            continue
        alert = Alert(
            deduplication_key=candidate["rule"],
            source="deterministic",
            status="open",
            created_at=current,
            **candidate,
        )
        db.add(alert)
        db.flush()
        created_alerts.append(alert)
    if created_alerts:
        db.commit()
    created = [_serialize(alert) for alert in created_alerts]
    return {"available": True, "created": created, "existing": existing, "errors": []}


def serialize_alert(alert: Alert) -> dict[str, Any]:
    return _serialize(alert)
