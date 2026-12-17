from __future__ import annotations

from typing import Any


def build_growth_insights(
    *,
    measurements: list[dict[str, Any]],
    temperature: float | None,
    humidity: float | None,
    contamination_detected: bool,
    calibration_required: bool,
    previous_largest_cm: float | None = None,
    previous_captured_at: Any | None = None,
    captured_at: Any | None = None,
) -> dict[str, Any]:
    diameters = [float(item["diameter_cm"]) for item in measurements if item.get("diameter_cm") is not None]
    largest = max(diameters, default=0.0)
    if not measurements:
        stage = "No mushroom detected"
        stage_detail = "Improve lighting or camera position before making a growth decision."
    elif calibration_required:
        stage = "Calibration required"
        stage_detail = "Add a known-size reference marker so growth can be reported in centimetres."
    elif largest < 1:
        stage, stage_detail = "Pinning", "Small pins detected; keep humidity stable and avoid direct airflow."
    elif largest < 3:
        stage, stage_detail = "Early fruiting", "Caps are forming; maintain fresh air without drying the substrate."
    elif largest < 6:
        stage, stage_detail = "Fruiting", "Caps are expanding; keep conditions stable and monitor contamination."
    else:
        stage, stage_detail = "Harvest window", "Caps have reached the target size; prepare harvesting within 24–48 hours."

    insights: list[str] = []
    growth_change_cm = None
    growth_rate_cm_per_day = None
    if previous_largest_cm is not None and diameters:
        growth_change_cm = round(largest - previous_largest_cm, 2)
        if captured_at is not None and previous_captured_at is not None:
            elapsed_days = (captured_at - previous_captured_at).total_seconds() / 86400
            if elapsed_days > 0:
                growth_rate_cm_per_day = round(growth_change_cm / elapsed_days, 2)
    if temperature is not None:
        if temperature < 20:
            insights.append("Temperature is below the configured 20–24°C target; reduce cold airflow to protect growth.")
        elif temperature > 24:
            insights.append("Temperature is above the configured 20–24°C target; increase ventilation and reduce heat.")
        else:
            insights.append("Temperature is in the configured growth range; keep it stable for consistent yield.")
    if humidity is not None:
        if humidity < 80:
            insights.append("Humidity is low; use shorter misting intervals, but keep standing water off the caps.")
        elif humidity > 92:
            insights.append("Humidity is high; increase fresh-air exchange to reduce contamination risk.")
        else:
            insights.append("Humidity is suitable for fruiting; maintain it while keeping the surface clean.")
    if contamination_detected:
        insights.insert(0, "Contamination was detected in the latest frame; isolate the affected bag and inspect nearby bags.")
    if calibration_required:
        insights.append("Place a reference marker of known size in the ESP32-CAM view to unlock accurate cm growth trends.")
    if growth_change_cm is not None:
        insights.append(
            f"The largest mushroom grew {growth_change_cm:.2f} cm since the previous calibrated frame."
            if growth_change_cm > 0
            else "No measurable size change since the previous calibrated frame."
        )
    health_status = "Needs attention" if contamination_detected else "Healthy"
    health_reasons: list[str] = []
    if contamination_detected:
        health_reasons.append("contamination detected")
    if temperature is not None and not 20 <= temperature <= 24:
        health_reasons.append("temperature outside 20–24°C")
    if humidity is not None and not 80 <= humidity <= 92:
        health_reasons.append("humidity outside 80–92%")
    if health_reasons:
        health_status = "Needs attention"
    return {
        "stage": stage,
        "stage_detail": stage_detail,
        "largest_diameter_cm": round(largest, 2) if diameters else None,
        "detected_caps": len(measurements),
        "health_status": health_status,
        "health_reasons": health_reasons or ["environment and contamination checks are in the target range"],
        "growth_change_cm": growth_change_cm,
        "growth_rate_cm_per_day": growth_rate_cm_per_day,
        "insights": insights,
        "yield_actions": [
            "Keep the ESP32-CAM at a fixed distance and capture on the same schedule.",
            "Remove contaminated bags promptly and avoid spreading spores.",
            "Harvest when the stage reaches the harvest window and caps are still firm.",
        ],
    }
