from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import requests

from ..api.dashboard import dashboard_history, dashboard_live
from ..core.config import settings
from ..core.database import SessionLocal
from ..models.mycofield import Alert


def _number(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _timestamp(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _image_analysis(observation: dict[str, Any] | None) -> dict[str, Any]:
    if not observation:
        return {"status": "unavailable"}
    keys = (
        "prediction", "mushroom_prediction", "mushroom_confidence",
        "contamination", "contamination_prediction", "contamination_confidence",
        "health", "health_status", "health_confidence", "growth",
        "growth_rate", "diameter_px", "diameter_cm",
    )
    return {key: observation[key] for key in keys if observation.get(key) is not None} or {
        "status": "available_image_analysis_not_attached"
    }


def _comparison(sensors: list[dict[str, Any]], observations: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    if len(sensors) >= 2:
        current, previous = sensors[0], sensors[1]
        for field in ("temperature", "humidity", "pressure"):
            current_value = _number(current.get(field))
            previous_value = _number(previous.get(field))
            if current_value is not None and previous_value is not None:
                result[field] = {
                    "current": current_value,
                    "previous": previous_value,
                    "change": round(current_value - previous_value, 3),
                }
    if len(observations) >= 2:
        result["observation_interval"] = {
            "current": observations[0].get("timestamp"),
            "previous": observations[1].get("timestamp"),
        }
    return result


def _local_grounded_response(message: str, context: dict[str, Any]) -> str:
    """Compose a question-specific response from the current farm snapshot."""
    farm = context.get("farm_state") or {
        "camera": {"status": "unavailable", "latest_capture": None},
        "image_analysis": {"status": "unavailable"},
        "growth_analysis": {"status": "unavailable"},
        "current_vs_previous": {},
        "active_alerts": [],
    }
    sensor = (context.get("live") or {}).get("sensor") or {}
    camera = farm["camera"]
    analysis = farm["image_analysis"]
    alerts = farm["active_alerts"]
    question = message.lower()
    temperature = sensor.get("temperature")
    humidity = sensor.get("humidity")
    lines = []

    def environment_facts() -> list[str]:
        return [
            f"Temperature: {temperature}°C." if temperature is not None else "Temperature: Insufficient data to determine this.",
            f"Humidity: {humidity}%." if humidity is not None else "Humidity: Insufficient data to determine this.",
        ]

    if "camera" in question:
        lines.append("CURRENT STATUS:")
        if camera["status"] == "connected":
            lines.append(f"FACT: The ESP32-CAM has a latest cloud capture at {camera['latest_capture']}.")
        else:
            lines.append("FACT: The ESP32-CAM is currently unavailable.")
            lines.append("RECOMMENDATION: Check camera power, Wi-Fi, and the configured stream URL.")
    elif "temperature" in question or "humidity" in question or "environment" in question:
        lines.append("CURRENT ENVIRONMENT:")
        lines.extend(f"FACT: {fact}" for fact in environment_facts())
        lines.append("INFERENCE: Compare these readings with the configured farm thresholds before changing conditions.")
    elif "alert" in question or "inspect" in question or "attention" in question:
        if alerts:
            lines.append("ATTENTION REQUIRED:")
            lines.append("FACT: Active alerts:")
            lines.extend(f"- {alert['title']}: {alert['message']}" for alert in alerts[:5])
            lines.append("RECOMMENDATION: Inspect the latest capture and address the active alert conditions.")
        else:
            lines.append("FACT: No active alerts are recorded.")
            lines.append("RECOMMENDATION: Continue normal monitoring.")
    elif "contamination" in question:
        contamination = analysis.get("contamination") or analysis.get("contamination_prediction")
        confidence = analysis.get("contamination_confidence")
        lines.append("CONTAMINATION REVIEW:")
        if contamination is None and confidence is None:
            lines.append("FACT: Contamination analysis is unavailable in the latest observation.")
            lines.append("RECOMMENDATION: Inspect the latest capture manually if there are visible concerns.")
        else:
            lines.append(f"MODEL PREDICTION: Result {contamination or 'unavailable'}; confidence {confidence if confidence is not None else 'unavailable'}.")
            lines.append("INFERENCE: This is a computer-vision signal, not a laboratory confirmation.")
            lines.append("RECOMMENDATION: Visually inspect the affected growing bag.")
    elif "growth" in question or "growing" in question or "changed" in question:
        growth = farm["growth_analysis"]
        comparison = farm["current_vs_previous"]
        lines.append("GROWTH REVIEW:")
        if growth.get("status") == "unavailable" and not comparison:
            lines.append("FACT: Growth analysis is unavailable.")
        else:
            lines.append(f"FACT: Latest growth data: {growth}.")
            lines.append(f"INFERENCE: Current versus previous data: {comparison or 'Insufficient data to determine this.'}")
            lines.append("RECOMMENDATION: Continue regular captures so the trend can be compared reliably.")
    else:
        lines.append("FARM SUMMARY:")
        lines.extend(f"FACT: {fact}" for fact in environment_facts())
        lines.append(f"FACT: Camera status is {camera['status']}.")
        lines.append(f"MODEL PREDICTION: Latest image analysis is {analysis}.")
        lines.append(f"FACT: {len(alerts)} active alert(s) are recorded.")
        lines.append("RECOMMENDATION: Ask about growth, contamination, alerts, environment, or camera status for a focused answer.")
    return "\n".join(lines)


def build_grounded_context() -> dict[str, Any]:
    live = dashboard_live()
    history = dashboard_history()
    observations = history.get("observations", [])
    sensors = history.get("sensors", [])
    observation = live.get("observation") or (observations[0] if observations else None)
    captured_at = _timestamp((observation or {}).get("timestamp"))
    camera_age_minutes = None
    if captured_at:
        camera_age_minutes = round(
            max(0.0, (datetime.now(timezone.utc) - captured_at).total_seconds() / 60),
            1,
        )
    db = SessionLocal()
    try:
        alerts = db.query(Alert).filter(Alert.status != "resolved").order_by(Alert.created_at.desc()).limit(20).all()
        alert_rows = [
            {
                "id": alert.id,
                "rule": alert.rule,
                "severity": alert.severity,
                "title": alert.title,
                "message": alert.message,
                "status": alert.status,
                "created_at": alert.created_at.isoformat() if alert.created_at else None,
            }
            for alert in alerts
        ]
    finally:
        db.close()
    return {
        "live": live,
        "history": {
            "observations": observations[:50],
            "sensors": sensors[:50],
            "error": history.get("error"),
            "configured": history.get("configured"),
        },
        "farm_state": {
            "camera": {
                "configured": bool(settings.esp32_stream_url),
                "latest_capture": (observation or {}).get("timestamp"),
                "age_minutes": camera_age_minutes,
                "status": "connected" if observation else "unavailable",
            },
            "temperature": (live.get("sensor") or {}).get("temperature"),
            "humidity": (live.get("sensor") or {}).get("humidity"),
            "image_analysis": _image_analysis(observation),
            "growth_analysis": {
                key: (observation or {}).get(key)
                for key in ("growth", "growth_rate", "diameter_px", "diameter_cm")
                if (observation or {}).get(key) is not None
            } or {"status": "unavailable"},
            "current_vs_previous": _comparison(sensors, observations),
            "active_alerts": alert_rows,
        },
    }


def chat_with_agent(message: str) -> dict[str, Any]:
    prompt = message.strip()
    if not prompt:
        raise ValueError("message is required")
    context = build_grounded_context()
    provider = (settings.ai_provider or "").strip().lower()
    api_key = settings.ai_api_key
    if not provider and settings.gemini_api_key:
        provider = "gemini"
        api_key = settings.gemini_api_key
    if provider == "gemini" and not api_key:
        api_key = settings.gemini_api_key
    if not provider or not api_key:
        return {
            "available": True,
            "provider": "local-grounded",
            "response": _local_grounded_response(prompt, context),
            "facts": context,
            "predictions": [],
            "inferences": [],
            "recommendations": ["The local assistant uses current MycoField data and needs no external provider."],
            "error": None,
            "mode": "deterministic_fallback",
        }

    system = (
        "You are MycoField AI Farm Agent, not a generic chatbot. Use only the supplied "
        "MycoField farm context to explain current and historical mushroom-farm state. "
        "Address the farmer's question using the latest farm status, temperature, humidity, "
        "camera state, image analysis, mushroom detection, contamination, health, growth, "
        "historical comparison, and active alerts when present. Never invent measurements, "
        "timestamps, diagnoses, calibration, or trends. Clearly label statements as FACT, "
        "MODEL PREDICTION, INFERENCE, or RECOMMENDATION. If required data is missing, say "
        "'Insufficient data to determine this.' Recommend inspection rather than claiming "
        "contamination certainty when confidence is absent."
    )
    user_content = f"Dashboard context (JSON): {context}\n\nQuestion: {prompt}"
    if provider == "gemini":
        try:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent",
                params={"key": api_key},
                headers={"Content-Type": "application/json"},
                json={
                    "systemInstruction": {"parts": [{"text": system}]},
                    "contents": [{"role": "user", "parts": [{"text": user_content}]}],
                    "generationConfig": {"temperature": 0},
                },
                timeout=min(max(float(settings.ai_timeout_seconds), 1.0), 60.0),
            )
            response.raise_for_status()
            body = response.json()
            content = body["candidates"][0]["content"]["parts"][0]["text"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Gemini returned no assistant content")
            return {
                "available": True,
                "provider": "gemini",
                "response": content.strip(),
                "facts": context,
                "predictions": [],
                "inferences": [],
                "recommendations": [],
                "error": None,
            }
        except requests.RequestException as error:
            return {
                "available": False,
                "provider": "gemini",
                "response": None,
                "facts": context,
                "predictions": [],
                "inferences": [],
                "recommendations": [],
                "error": f"Gemini request failed: {error}",
            }
        except (KeyError, IndexError, TypeError, ValueError) as error:
            return {
                "available": False,
                "provider": "gemini",
                "response": None,
                "facts": context,
                "predictions": [],
                "inferences": [],
                "recommendations": [],
                "error": f"Gemini returned an invalid response: {error}",
            }
    payload = {
        "model": settings.ai_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0,
    }
    endpoint = f"{settings.ai_base_url.rstrip('/')}/chat/completions"
    try:
        response = requests.post(
            endpoint,
            headers={"Authorization": f"Bearer {settings.ai_api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=min(max(float(settings.ai_timeout_seconds), 1.0), 60.0),
        )
        response.raise_for_status()
        body = response.json()
        content = body["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError("AI provider returned no assistant content")
    except requests.RequestException as error:
        return {
            "available": False,
            "provider": settings.ai_provider,
            "response": None,
            "facts": context,
            "predictions": [],
            "inferences": [],
            "recommendations": [],
            "error": f"AI provider request failed: {error}",
        }
    except (KeyError, IndexError, TypeError, ValueError) as error:
        return {
            "available": False,
            "provider": settings.ai_provider,
            "response": None,
            "facts": context,
            "predictions": [],
            "inferences": [],
            "recommendations": [],
            "error": f"AI provider returned an invalid response: {error}",
        }
    return {
        "available": True,
        "provider": settings.ai_provider,
        "response": content.strip(),
        "facts": context,
        "predictions": [],
        "inferences": [],
        "recommendations": [],
        "error": None,
    }
