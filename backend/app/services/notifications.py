from __future__ import annotations

from typing import Any

from ..core.config import settings
from ..models.mycofield import Device


def notification_configuration() -> dict[str, Any]:
    configured = bool(
        settings.fcm_project_id
        and settings.fcm_client_email
        and settings.fcm_private_key
    )
    return {
        "configured": configured,
        "provider": "fcm" if configured else None,
        "reason": None if configured else "FCM backend credentials are not configured",
    }


def notify_devices(devices: list[Device], title: str, message: str) -> dict[str, Any]:
    """Report notification availability without attempting to send secrets or tokens."""
    configuration = notification_configuration()
    if not configuration["configured"]:
        return {
            **configuration,
            "sent": 0,
            "eligible_devices": sum(1 for device in devices if device.active),
            "error": configuration["reason"],
        }
    # FCM transport can be added when credentials are provisioned. Keeping this
    # backend-only boundary explicit avoids pretending a notification was sent.
    return {
        **configuration,
        "sent": 0,
        "eligible_devices": sum(1 for device in devices if device.active),
        "error": "FCM transport is not enabled in this deployment",
        "title": title,
        "message": message,
    }
