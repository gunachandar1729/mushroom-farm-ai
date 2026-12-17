from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import cv2
import numpy as np


@dataclass(frozen=True)
class CapMeasurement:
    center_x: float
    center_y: float
    diameter_px: float
    diameter_cm: float | None
    confidence: float
    stack_row: int | None
    stack_col: int | None


@dataclass(frozen=True)
class PipelineResult:
    captured_at: datetime
    width: int
    height: int
    calibration_px_per_cm: float | None
    calibration_required: bool
    measurements: list[CapMeasurement]


def _stack_position(
    center_x: float,
    center_y: float,
    width: int,
    height: int,
    grid_rows: int,
    grid_cols: int,
) -> tuple[int, int]:
    row = min(grid_rows - 1, max(0, int(center_y / height * grid_rows))) + 1
    col = min(grid_cols - 1, max(0, int(center_x / width * grid_cols))) + 1
    return row, col


def process_frame(
    image_bytes: bytes,
    *,
    captured_at: datetime | None = None,
    marker_pixels: float | None = None,
    reference_size_cm: float = 10.0,
    grid_rows: int = 1,
    grid_cols: int = 1,
    min_contour_area: float = 250.0,
) -> PipelineResult:
    if marker_pixels is not None and marker_pixels <= 0:
        raise ValueError("marker_pixels must be greater than zero")
    if reference_size_cm <= 0:
        raise ValueError("reference_size_cm must be greater than zero")
    if grid_rows <= 0 or grid_cols <= 0:
        raise ValueError("grid_rows and grid_cols must be greater than zero")

    image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not decode image")
    height, width = image.shape[:2]

    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([5, 20, 25]), np.array([45, 255, 245]))
    kernel = np.ones((5, 5), dtype=np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    pixels_per_cm = marker_pixels / reference_size_cm if marker_pixels else None
    measurements: list[CapMeasurement] = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_contour_area:
            continue
        (center_x, center_y), radius = cv2.minEnclosingCircle(contour)
        if len(contour) >= 5:
            (_, _), (axis_a, axis_b), _ = cv2.fitEllipse(contour)
            diameter_px = (float(axis_a) + float(axis_b)) / 2
        else:
            diameter_px = float(radius * 2)
        stack_row, stack_col = _stack_position(
            center_x, center_y, width, height, grid_rows, grid_cols
        )
        measurements.append(
            CapMeasurement(
                center_x=round(float(center_x), 2),
                center_y=round(float(center_y), 2),
                diameter_px=round(diameter_px, 2),
                diameter_cm=round(diameter_px / pixels_per_cm, 2) if pixels_per_cm else None,
                confidence=round(min(1.0, area / (width * height * 0.05)), 4),
                stack_row=stack_row,
                stack_col=stack_col,
            )
        )

    measurements.sort(key=lambda measurement: measurement.diameter_px, reverse=True)
    return PipelineResult(
        captured_at=captured_at or datetime.now(timezone.utc),
        width=width,
        height=height,
        calibration_px_per_cm=pixels_per_cm,
        calibration_required=pixels_per_cm is None,
        measurements=measurements,
    )
