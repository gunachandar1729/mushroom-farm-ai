import ipaddress
import binascii
import hashlib
import os
from pathlib import Path
import re
import tempfile
from typing import Any
from urllib.parse import quote, urlparse

import requests
import base64
import json
import logging
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.responses import HTMLResponse
from fastapi.responses import StreamingResponse
from sqlalchemy import func

from ..core.config import settings
from ..core.database import get_db
from ..models.datasets import Dataset, DatasetImage, ImageAnnotation
from ..models.contamination import ContaminationAlert
from ..models.growth import GrowthMeasurement
from . import datasets as datasets_api
from ..services.cv_pipeline import process_frame
from ..services.growth_insights import build_growth_insights
from sqlalchemy.orm import Session

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
TEMPLATE_PATH = BASE_DIR / "dashboard" / "templates" / "index.html"
ANNOTATED_OBSERVATIONS_DIR = BASE_DIR / "data" / "annotated_observations"

router = APIRouter()
logger = logging.getLogger(__name__)
MODEL_PATH = settings.mushroom_detector_model_path or BASE_DIR / "ai_models" / "yolov11" / "runs" / "mushroom_detector_gpu" / "weights" / "best.pt"
BACKGROUND_MODEL_PATH = settings.mushroom_background_detector_model_path or BASE_DIR / "ai_models" / "yolov11" / "runs" / "mushroom_detector_background" / "weights" / "best.pt"
CONTAMINATION_MODEL_PATH = settings.contamination_detector_model_path or BASE_DIR / "ai_models" / "yolov11" / "runs" / "mushroom_contamination_kaggle_gpu" / "weights" / "best.pt"
GENERAL_MODEL_PATH = BASE_DIR / "yolo11n.pt"
MUSHROOM_SUPPORT_THRESHOLD = 0.2
MUSHROOM_SUPPORT_MODEL_THRESHOLD = 0.2
MUSHROOM_AGREEMENT_THRESHOLD = 0.2
MUSHROOM_PRIMARY_REVIEW_THRESHOLD = 0.5
MUSHROOM_SEARCH_TILE_SIZE = 256
MUSHROOM_SEARCH_LARGE_IMAGE_TILE_SIZE = 512
MUSHROOM_SEARCH_OVERLAP = 0.25
SCENE_OBJECT_CONFIDENCE_THRESHOLD = 0.1
PERSON_SUPPRESSION_CONFIDENCE_THRESHOLD = 0.6
NON_MUSHROOM_OBJECT_CLASSES = {
    "backpack",
    "bed",
    "bottle",
    "bowl",
    "chair",
    "couch",
    "cup",
    "handbag",
    "keyboard",
    "laptop",
    "microwave",
    "mouse",
    "oven",
    "person",
    "refrigerator",
    "sink",
    "suitcase",
    "toaster",
    "tv",
    "umbrella",
    "vase",
}
CONTAMINATION_CONFIDENCE_THRESHOLD = 0.5
CONTAMINATION_REVIEW_THRESHOLD = 0.1
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_UPLOAD_PIXELS = 40_000_000
HISTORY_OBSERVATION_LIMIT = 10
SUPABASE_PAGE_SIZE = 1000
HISTORY_IMAGE_CHECK_TIMEOUT = (0.75, 1.0)
HISTORY_IMAGE_CHECK_WORKERS = 40
SENSOR_MATCH_TOLERANCE_SECONDS = 5 * 60
_detector: Any = None
_background_detector: Any = None
_contamination_detector: Any = None
_general_detector: Any = None


@router.get("/", response_class=HTMLResponse)
def dashboard_home() -> HTMLResponse:
    html = TEMPLATE_PATH.read_text(encoding="utf-8")
    return HTMLResponse(content=html)


@router.get("/annotator", response_class=HTMLResponse)
def dataset_annotator_home() -> HTMLResponse:
    html = TEMPLATE_PATH.read_text(encoding="utf-8")
    return HTMLResponse(content=html)


def _download_cloud_image(image_url: str) -> Any:
    parsed = urlparse(image_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("image_url must be an absolute HTTP or HTTPS URL")
    response = requests.get(image_url, timeout=20)
    response.raise_for_status()
    from io import BytesIO
    from PIL import Image

    return Image.open(BytesIO(response.content)).convert("RGB")


def _capture_mjpeg_frame(stream_url: str) -> bytes:
    parsed = urlparse(stream_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("stream_url must be an absolute HTTP or HTTPS URL")
    response = requests.get(stream_url, stream=True, timeout=(5, 15))
    response.raise_for_status()
    buffer = b""
    for chunk in response.iter_content(chunk_size=8192):
        buffer += chunk
        start = buffer.find(b"\xff\xd8")
        end = buffer.find(b"\xff\xd9", start + 2)
        if start >= 0 and end >= 0:
            return buffer[start:end + 2]
        if len(buffer) > 2_000_000:
            raise ValueError("No JPEG frame found in the camera stream")
    raise ValueError("Camera stream ended before a JPEG frame was received")


def _mushroom_image_result(source_image: Any) -> dict[str, Any]:
    mushroom_analysis = _mushroom_detection_analysis(source_image)
    scene_objects = _general_detections(source_image)
    detections, rejected_scene_detections = _filter_scene_object_overlaps(
        mushroom_analysis["detections"], scene_objects
    )
    strongest_confidence = max(
        (item["confidence"] for item in detections),
        default=0.0,
    )
    rejected_detections = (
        mushroom_analysis["rejected_detections"] + rejected_scene_detections
    )
    return {
        "prediction": "mushroom" if detections else "no_mushroom",
        "mushroom_count": len(detections),
        "strongest_confidence": round(strongest_confidence, 4),
        "detections": detections,
        "diagnostics": {
            "rejected_detections": rejected_detections,
            "rejected_count": len(rejected_detections),
            "review_required_count": sum(
                detection.get("source") == "primary_only_review"
                for detection in detections
            ),
        },
        "annotated_image": _annotate_detections(source_image, detections, "Mushroom", "#d9f178"),
        "_scene_objects": scene_objects,
    }


def _predict_mushroom_image(source_image: Any) -> dict[str, Any]:
    result = _mushroom_image_result(source_image)
    result.pop("_scene_objects")
    return result


def _public_detections(
    detections: list[dict[str, Any]],
    class_name: str,
) -> list[dict[str, Any]]:
    return [
        {
            "bbox": detection["box"],
            "confidence": detection["confidence"],
            "class": class_name,
        }
        for detection in detections
    ]


def _image_pixel_digest(image: Any) -> str:
    digest = hashlib.sha256()
    digest.update(f"{image.width}x{image.height}:".encode("ascii"))
    digest.update(image.tobytes())
    return digest.hexdigest()


def _annotated_observation_filename(image_url: str) -> str:
    parsed_url = urlparse(image_url)
    stable_url = parsed_url._replace(query="", fragment="").geturl()
    return f"{hashlib.sha256(stable_url.encode('utf-8')).hexdigest()}.jpg"


def _save_annotated_observation(image_url: str, annotated_image: str) -> str:
    prefix = "data:image/jpeg;base64,"
    if not annotated_image.startswith(prefix):
        raise ValueError("Annotated observation output must be a JPEG data URL")
    image_bytes = base64.b64decode(annotated_image[len(prefix):], validate=True)
    from PIL import Image

    with Image.open(BytesIO(image_bytes)) as image:
        image.verify()

    ANNOTATED_OBSERVATIONS_DIR.mkdir(parents=True, exist_ok=True)
    destination = ANNOTATED_OBSERVATIONS_DIR / _annotated_observation_filename(image_url)
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=ANNOTATED_OBSERVATIONS_DIR,
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = temporary_file.name
            temporary_file.write(image_bytes)
        os.replace(temporary_path, destination)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)
    return f"/api/v1/dashboard/annotated-observations/{destination.name}"


def _find_confirmed_manual_annotation(
    image: Any,
    filename: str | None,
    db: Session,
) -> dict[str, Any]:
    from PIL import Image

    safe_filename = Path(filename or "").name.casefold()
    candidate_filenames = {safe_filename}
    prefix, separator, original_filename = safe_filename.partition("_")
    if separator and len(prefix) == 5 and prefix.isdigit():
        candidate_filenames.add(original_filename)
    unmatched = {
        "matched": False,
        "review_status": None,
        "dataset_name": None,
        "annotation_count": 0,
        "annotations": [],
    }
    if not safe_filename:
        return unmatched

    candidates = (
        db.query(DatasetImage, Dataset.dataset_name)
        .join(Dataset, Dataset.id == DatasetImage.dataset_id)
        .filter(
            func.lower(DatasetImage.filename).in_(candidate_filenames),
            DatasetImage.width == image.width,
            DatasetImage.height == image.height,
            DatasetImage.review_status.in_(("confirmed", "confirmed_negative")),
        )
        .order_by(Dataset.upload_date.desc(), DatasetImage.id.desc())
        .all()
    )
    image_digest = _image_pixel_digest(image)
    for dataset_image, dataset_name in candidates:
        try:
            stored_path = datasets_api._stored_path(dataset_image.image_path)
            with Image.open(stored_path) as stored:
                stored_image = stored.convert("RGB")
                if _image_pixel_digest(stored_image) != image_digest:
                    continue
        except (OSError, ValueError) as error:
            logger.warning(
                "Could not compare confirmed annotation source image %s",
                dataset_image.id,
                exc_info=error,
            )
            continue

        boxes = (
            db.query(ImageAnnotation)
            .filter_by(image_id=dataset_image.id)
            .order_by(ImageAnnotation.id)
            .all()
        )
        return {
            "matched": True,
            "image_id": dataset_image.id,
            "review_status": dataset_image.review_status,
            "dataset_name": dataset_name,
            "annotation_count": len(boxes),
            "annotations": [
                {
                    "class_id": box.class_id,
                    "class_name": box.class_name,
                    "bbox": [
                        round((box.x_center - box.width / 2) * image.width, 2),
                        round((box.y_center - box.height / 2) * image.height, 2),
                        round((box.x_center + box.width / 2) * image.width, 2),
                        round((box.y_center + box.height / 2) * image.height, 2),
                    ],
                }
                for box in boxes
            ],
        }
    return unmatched


def _predict_upload_image(
    source_image: Any,
    manual_annotation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    mushroom_result = _mushroom_image_result(source_image)
    scene_objects = mushroom_result.pop("_scene_objects")

    contamination_candidates = _contamination_detections(
        source_image,
        mushroom_detections=mushroom_result["detections"],
        scene_objects=scene_objects,
        min_confidence=CONTAMINATION_REVIEW_THRESHOLD,
    )
    contamination_detections = [
        detection
        for detection in contamination_candidates
        if detection["confidence"] >= CONTAMINATION_CONFIDENCE_THRESHOLD
    ]
    review_detections = [
        detection
        for detection in contamination_candidates
        if detection["confidence"] < CONTAMINATION_CONFIDENCE_THRESHOLD
    ]
    contamination_detected = bool(contamination_detections)
    needs_manual_review = bool(review_detections)
    mushroom_detections = _public_detections(mushroom_result["detections"], "mushroom")
    public_contamination_detections = _public_detections(
        contamination_detections,
        "contamination",
    )
    review_confidence = max(
        (item["confidence"] for item in review_detections),
        default=0.0,
    )
    contamination_confidence = max(
        (item["confidence"] for item in contamination_detections),
        default=0.0,
    )
    mushroom_result["mushrooms"] = {
        "count": len(mushroom_detections),
        "detections": mushroom_detections,
    }
    mushroom_result["contamination"] = {
        "label": "AI contamination screening",
        "detected": contamination_detected,
        "needs_review": needs_manual_review and not contamination_detected,
        "prediction": (
            "contamination"
            if contamination_detected
            else "needs_review"
            if needs_manual_review
            else "clear"
        ),
        "status": (
            "contamination_detected"
            if contamination_detected
            else "needs_manual_review"
            if needs_manual_review
            else "not_detected"
        ),
        "count": len(public_contamination_detections),
        "threshold": CONTAMINATION_CONFIDENCE_THRESHOLD,
        "review_threshold": CONTAMINATION_REVIEW_THRESHOLD,
        "contamination_confidence": round(contamination_confidence, 4)
        if contamination_detected
        else None,
        "review_count": len(review_detections),
        "review_confidence": round(review_confidence, 4) if needs_manual_review else None,
        "detections": public_contamination_detections,
    }
    manual_annotation = manual_annotation or {
        "matched": False,
        "review_status": None,
        "dataset_name": None,
        "annotation_count": 0,
        "annotations": [],
    }
    mushroom_result["manual_annotation"] = manual_annotation
    mushroom_result["annotated_image"] = _annotate_upload_analysis(
        source_image,
        mushroom_detections,
        public_contamination_detections,
        manual_annotation["annotations"],
    )
    return mushroom_result


def _predict_contamination_image(
    source_image: Any,
    *,
    mushroom_detections: list[dict[str, Any]] | None = None,
    scene_objects: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    detections = _contamination_detections(
        source_image,
        mushroom_detections=mushroom_detections,
        scene_objects=scene_objects,
    )
    max_confidence = max((item["confidence"] for item in detections), default=0)
    classification = (
        "contamination"
        if max_confidence >= CONTAMINATION_CONFIDENCE_THRESHOLD
        else "clear"
    )
    return {
        "prediction": classification,
        "status": "contamination_detected" if classification == "contamination" else "not_detected",
        "contamination_confidence": round(max_confidence, 4) if detections else None,
        "detections": detections,
        "detected": classification == "contamination",
        "count": len(detections),
        "annotated_image": _annotate_detections(source_image, detections, "Contamination", "#f19d68"),
    }


@router.get("/api/v1/dashboard/camera-config")
def dashboard_camera_config() -> dict[str, str | None]:
    return {"stream_url": settings.esp32_stream_url}


@router.get("/api/v1/dashboard/camera-stream")
def dashboard_camera_stream(
    stream_url: str = Query(min_length=1, max_length=512),
) -> StreamingResponse:
    try:
        parsed = urlparse(stream_url)
        address = ipaddress.ip_address(parsed.hostname or "")
        port = parsed.port or 80
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Use the ESP32-CAM private IPv4 /stream URL") from exc
    private_networks = (
        ipaddress.ip_network("10.0.0.0/8"),
        ipaddress.ip_network("172.16.0.0/12"),
        ipaddress.ip_network("192.168.0.0/16"),
    )
    if (
        parsed.scheme != "http"
        or not isinstance(address, ipaddress.IPv4Address)
        or not any(address in network for network in private_networks)
        or port != 81
        or parsed.path.rstrip("/") != "/stream"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise HTTPException(
            status_code=422,
            detail="Camera stream must use an ESP32 private IPv4 address on port 81 at /stream",
        )

    try:
        upstream = requests.get(
            stream_url,
            stream=True,
            timeout=(3, 10),
            allow_redirects=False,
        )
        upstream.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Could not connect to ESP32-CAM stream at %s", stream_url, exc_info=True)
        raise HTTPException(status_code=502, detail="Could not connect to the ESP32-CAM stream") from exc

    content_type = upstream.headers.get("content-type", "")
    if not content_type.lower().startswith("multipart/x-mixed-replace"):
        upstream.close()
        raise HTTPException(status_code=502, detail="ESP32-CAM did not return an MJPEG stream")

    def stream_frames():
        try:
            for chunk in upstream.iter_content(chunk_size=4096):
                if chunk:
                    yield chunk
        except requests.RequestException:
            logger.exception("ESP32-CAM stream disconnected at %s", stream_url)
            raise
        finally:
            upstream.close()

    return StreamingResponse(
        stream_frames(),
        media_type=content_type,
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


def _load_detector() -> Any:
    global _detector
    if _detector is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"Trained model not found at {MODEL_PATH}")
        from ultralytics import YOLO

        _detector = YOLO(str(MODEL_PATH))
    return _detector


def _load_contamination_detector() -> Any:
    global _contamination_detector
    if _contamination_detector is None:
        if not CONTAMINATION_MODEL_PATH.exists():
            raise FileNotFoundError(f"Contamination model not found at {CONTAMINATION_MODEL_PATH}")
        from ultralytics import YOLO

        _contamination_detector = YOLO(str(CONTAMINATION_MODEL_PATH))
    return _contamination_detector


def _load_background_detector() -> Any:
    global _background_detector
    if _background_detector is None:
        if not BACKGROUND_MODEL_PATH.exists():
            raise FileNotFoundError(f"Background-trained model not found at {BACKGROUND_MODEL_PATH}")
        from ultralytics import YOLO

        _background_detector = YOLO(str(BACKGROUND_MODEL_PATH))
    return _background_detector


def _load_general_detector() -> Any:
    global _general_detector
    if _general_detector is None:
        if not GENERAL_MODEL_PATH.exists():
            raise FileNotFoundError(f"General object model not found at {GENERAL_MODEL_PATH}")
        from ultralytics import YOLO

        _general_detector = YOLO(str(GENERAL_MODEL_PATH))
    return _general_detector


def _detections(prediction: Any) -> list[dict[str, Any]]:
    return [
        {
            "confidence": round(float(confidence), 4),
            "box": [round(float(value), 2) for value in box],
        }
        for box, confidence in zip(prediction.boxes.xyxy.tolist(), prediction.boxes.conf.tolist())
    ]


def _general_detections(image: Any) -> list[dict[str, Any]]:
    prediction = _load_general_detector()(
        source=image, imgsz=640, conf=SCENE_OBJECT_CONFIDENCE_THRESHOLD, verbose=False
    )[0]
    names = prediction.names
    detections = []
    for box, confidence, class_id in zip(
        prediction.boxes.xyxy.tolist(),
        prediction.boxes.conf.tolist(),
        prediction.boxes.cls.tolist(),
    ):
        class_name = names[int(class_id)]
        if class_name not in NON_MUSHROOM_OBJECT_CLASSES:
            continue
        detections.append({
            "label": class_name,
            "confidence": round(float(confidence), 4),
            "box": [round(float(value), 2) for value in box],
        })
    return detections


def _box_iou(first: list[float], second: list[float]) -> float:
    first_x1, first_y1, first_x2, first_y2 = first
    second_x1, second_y1, second_x2, second_y2 = second
    intersection_width = max(0.0, min(first_x2, second_x2) - max(first_x1, second_x1))
    intersection_height = max(0.0, min(first_y2, second_y2) - max(first_y1, second_y1))
    intersection = intersection_width * intersection_height
    first_area = max(0.0, first_x2 - first_x1) * max(0.0, first_y2 - first_y1)
    second_area = max(0.0, second_x2 - second_x1) * max(0.0, second_y2 - second_y1)
    union = first_area + second_area - intersection
    return intersection / union if union else 0.0


def _box_coverage(inner: list[float], outer: list[float]) -> float:
    inner_x1, inner_y1, inner_x2, inner_y2 = inner
    outer_x1, outer_y1, outer_x2, outer_y2 = outer
    intersection_width = max(0.0, min(inner_x2, outer_x2) - max(inner_x1, outer_x1))
    intersection_height = max(0.0, min(inner_y2, outer_y2) - max(inner_y1, outer_y1))
    intersection = intersection_width * intersection_height
    inner_area = max(0.0, inner_x2 - inner_x1) * max(0.0, inner_y2 - inner_y1)
    return intersection / inner_area if inner_area else 0.0


def _exclude_person_overlaps(
    detections: list[dict[str, Any]],
    people: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    person_boxes = [person["box"] for person in people]
    return [
        detection
        for detection in detections
        if not any(
            _box_coverage(detection["box"], person_box) >= 0.5
            for person_box in person_boxes
        )
    ]


def _exclude_scene_object_overlaps(
    detections: list[dict[str, Any]],
    scene_objects: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return _filter_scene_object_overlaps(detections, scene_objects)[0]


def _filter_scene_object_overlaps(
    detections: list[dict[str, Any]],
    scene_objects: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    accepted = []
    rejected = []
    for detection in detections:
        blocking_object = next(
            (
                scene_object
                for scene_object in scene_objects
                if scene_object["label"] in NON_MUSHROOM_OBJECT_CLASSES
                and (
                    (
                        scene_object["confidence"] >= PERSON_SUPPRESSION_CONFIDENCE_THRESHOLD
                        and (
                            _box_coverage(detection["box"], scene_object["box"]) >= 0.08
                            or _box_iou(detection["box"], scene_object["box"]) >= 0.05
                        )
                    )
                    if scene_object["label"] == "person"
                    else _box_coverage(detection["box"], scene_object["box"]) >= 0.5
                )
            ),
            None,
        )
        if blocking_object:
            rejected.append({
                "box": detection["box"],
                "reason": "overlaps_non_mushroom_object",
                "object": blocking_object["label"],
            })
        else:
            accepted.append(detection)
    return accepted, rejected


def _tile_starts(length: int, tile_size: int, overlap: float) -> list[int]:
    if length <= tile_size:
        return [0]
    step = max(1, round(tile_size * (1 - overlap)))
    starts = list(range(0, length - tile_size + 1, step))
    final_start = length - tile_size
    if starts[-1] != final_start:
        starts.append(final_start)
    return starts


def _mushroom_search_views(image: Any) -> list[tuple[Any, int, int]]:
    tile_size = (
        MUSHROOM_SEARCH_LARGE_IMAGE_TILE_SIZE
        if max(image.width, image.height) > 1024
        else MUSHROOM_SEARCH_TILE_SIZE
    )
    if image.width <= tile_size and image.height <= tile_size:
        return [(image, 0, 0)]
    views = []
    for top in _tile_starts(image.height, tile_size, MUSHROOM_SEARCH_OVERLAP):
        for left in _tile_starts(image.width, tile_size, MUSHROOM_SEARCH_OVERLAP):
            right = min(left + tile_size, image.width)
            bottom = min(top + tile_size, image.height)
            views.append((image.crop((left, top, right, bottom)), left, top))
    return views


def _mushroom_model_detections(
    model: Any,
    views: list[tuple[Any, int, int]],
    confidence_threshold: float,
) -> list[dict[str, Any]]:
    detections = []
    for view, offset_x, offset_y in views:
        prediction = model(
            source=view,
            imgsz=640,
            conf=confidence_threshold,
            verbose=False,
        )[0]
        for detection in _detections(prediction):
            x1, y1, x2, y2 = detection["box"]
            detection["box"] = [
                x1 + offset_x,
                y1 + offset_y,
                x2 + offset_x,
                y2 + offset_y,
            ]
            detections.append(detection)
    return detections


def _suppress_duplicate_detections(
    detections: list[dict[str, Any]],
    iou_threshold: float = 0.35,
) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    for detection in sorted(detections, key=lambda item: item["confidence"], reverse=True):
        if all(_box_iou(detection["box"], existing["box"]) < iou_threshold for existing in selected):
            selected.append(detection)
    return selected


def _contamination_detections(
    image: Any,
    *,
    mushroom_detections: list[dict[str, Any]] | None = None,
    scene_objects: list[dict[str, Any]] | None = None,
    min_confidence: float = CONTAMINATION_CONFIDENCE_THRESHOLD,
) -> list[dict[str, Any]]:
    prediction = _load_contamination_detector()(
        source=image,
        imgsz=640,
        conf=min_confidence,
        verbose=False,
    )[0]
    detections = [
        detection
        for detection in _detections(prediction)
        if detection["confidence"] >= min_confidence
    ]
    if not detections:
        return []

    if scene_objects is None:
        scene_objects = _general_detections(image)
    if mushroom_detections is None:
        mushrooms = _exclude_scene_object_overlaps(
            _mushroom_detections(image), scene_objects
        )
    else:
        mushrooms = mushroom_detections
    return [
        detection
        for detection in detections
        if not any(
            _box_coverage(detection["box"], scene_object["box"]) >= 0.5
            for scene_object in scene_objects
        )
        and not any(
            _box_iou(detection["box"], mushroom["box"]) >= 0.3
            for mushroom in mushrooms
        )
    ]


def _mushroom_detection_analysis(image: Any) -> dict[str, Any]:
    views = _mushroom_search_views(image)
    primary_detections = _mushroom_model_detections(
        _load_detector(), views, MUSHROOM_SUPPORT_THRESHOLD
    )
    support_detections = _mushroom_model_detections(
        _load_background_detector(), views, MUSHROOM_SUPPORT_MODEL_THRESHOLD
    )
    agreed = []
    rejected = []
    support_unavailable_for_image = not support_detections
    for detection in primary_detections:
        if detection["confidence"] < MUSHROOM_AGREEMENT_THRESHOLD:
            rejected.append({
                "box": detection["box"],
                "reason": "primary_confidence_below_agreement_threshold",
            })
            continue
        if (
            support_unavailable_for_image
            and detection["confidence"] >= MUSHROOM_PRIMARY_REVIEW_THRESHOLD
        ):
            agreed.append({
                "confidence": detection["confidence"],
                "source": "primary_only_review",
                "box": detection["box"],
            })
            continue
        supporting_detection = max(
            support_detections,
            key=lambda candidate: _box_iou(detection["box"], candidate["box"]),
            default=None,
        )
        if supporting_detection is None:
            rejected.append({
                "box": detection["box"],
                "reason": "no_support_model_overlap",
            })
            continue
        if supporting_detection["confidence"] < MUSHROOM_AGREEMENT_THRESHOLD:
            rejected.append({
                "box": detection["box"],
                "reason": "support_confidence_below_agreement_threshold",
            })
            continue
        if _box_iou(detection["box"], supporting_detection["box"]) < 0.2:
            rejected.append({
                "box": detection["box"],
                "reason": "model_boxes_disagree",
            })
            continue
        agreed.append({
            "confidence": min(detection["confidence"], supporting_detection["confidence"]),
            "source": "primary+support",
            "box": [
                round((first + second) / 2, 2)
                for first, second in zip(detection["box"], supporting_detection["box"])
            ],
        })
    unique = _suppress_duplicate_detections(agreed)
    unique_ids = {id(detection) for detection in unique}
    for detection in agreed:
        if id(detection) not in unique_ids:
            rejected.append({
                "box": detection["box"],
                "reason": "duplicate_across_overlapping_crops",
            })
    return {
        "detections": unique,
        "rejected_detections": rejected,
        "review_required_count": sum(
            detection.get("source") == "primary_only_review"
            for detection in unique
        ),
    }


def _mushroom_detections(image: Any) -> list[dict[str, Any]]:
    return _mushroom_detection_analysis(image)["detections"]


def _annotate_detections(image: Any, detections: list[dict[str, Any]], label: str, color: str) -> str:
    from io import BytesIO
    from PIL import ImageDraw

    annotated = image.copy()
    draw = ImageDraw.Draw(annotated)
    for detection in detections:
        x1, y1, x2, y2 = detection["box"]
        draw.rectangle((x1, y1, x2, y2), outline=color, width=max(3, round(annotated.width / 250)))
        detection_label = detection.get("label", label)
        draw.text((x1 + 5, max(0, y1 - 18)), f"{detection_label} {detection['confidence']:.0%}", fill=color)
    output = BytesIO()
    annotated.save(output, format="JPEG", quality=90)
    return f"data:image/jpeg;base64,{base64.b64encode(output.getvalue()).decode('ascii')}"


def _annotate_upload_analysis(
    image: Any,
    mushroom_detections: list[dict[str, Any]],
    contamination_detections: list[dict[str, Any]],
    manual_annotations: list[dict[str, Any]] | None = None,
) -> str:
    from PIL import ImageDraw

    annotated = image.copy()
    draw = ImageDraw.Draw(annotated)
    line_width = max(3, round(annotated.width / 250))
    for detections, label, color in (
        (mushroom_detections, "mushroom", "#d9f178"),
        (contamination_detections, "contamination", "#f19d68"),
    ):
        for detection in detections:
            x1, y1, x2, y2 = detection["bbox"]
            draw.rectangle((x1, y1, x2, y2), outline=color, width=line_width)
            draw.text(
                (x1 + 5, max(0, y1 - 18)),
                f"{label} {detection['confidence']:.0%}",
                fill=color,
            )
    for annotation in manual_annotations or []:
        x1, y1, x2, y2 = annotation["bbox"]
        label = annotation["class_name"]
        draw.rectangle(
            (x1, y1, x2, y2),
            outline="#6dd5ed",
            width=line_width,
        )
        draw.text(
            (x1 + 5, max(0, y1 - 18)),
            f"manual: {label}",
            fill="#6dd5ed",
        )
    output = BytesIO()
    annotated.save(output, format="JPEG", quality=90)
    return f"data:image/jpeg;base64,{base64.b64encode(output.getvalue()).decode('ascii')}"


def _latest_sensor_value(sensor: dict[str, Any] | None, keys: tuple[str, ...]) -> float | None:
    if not sensor:
        return None
    for key in keys:
        value = sensor.get(key)
        if value is not None:
            return float(value)
    return None


class UnsupportedImageUpload(Exception):
    pass


class InvalidImageUpload(Exception):
    pass


class OversizedImageUpload(Exception):
    pass


async def _read_uploaded_image(upload: UploadFile) -> Any:
    from PIL import Image, UnidentifiedImageError

    supported_mime_types = {
        "image/jpeg": "JPEG",
        "image/jpg": "JPEG",
        "image/png": "PNG",
        "image/webp": "WEBP",
    }
    content_type = (upload.content_type or "").split(";", maxsplit=1)[0].strip().lower()
    expected_format = supported_mime_types.get(content_type)
    if expected_format is None:
        raise UnsupportedImageUpload("Use a JPEG, PNG, or WEBP image.")

    image_data = await upload.read(MAX_UPLOAD_BYTES + 1)
    if not image_data:
        raise InvalidImageUpload("The uploaded file is empty or is not a valid image.")
    if len(image_data) > MAX_UPLOAD_BYTES:
        raise OversizedImageUpload("Image is too large. Upload an image no larger than 10 MB.")

    try:
        with Image.open(BytesIO(image_data)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"} or image.format != expected_format:
                raise UnsupportedImageUpload("The file contents do not match a supported JPEG, PNG, or WEBP image.")
            if image.width * image.height > MAX_UPLOAD_PIXELS:
                raise OversizedImageUpload("Image dimensions are too large. Use an image with at most 40 megapixels.")
            image.verify()
        with Image.open(BytesIO(image_data)) as image:
            image.load()
            return image.convert("RGB")
    except (UnsupportedImageUpload, OversizedImageUpload):
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        SyntaxError,
        UnidentifiedImageError,
        ValueError,
    ) as error:
        raise InvalidImageUpload("The image is corrupted or could not be decoded. Try another image.") from error


def _upload_error_response(error: Exception) -> JSONResponse:
    if isinstance(error, UnsupportedImageUpload):
        return JSONResponse(status_code=415, content={"error": str(error)})
    if isinstance(error, OversizedImageUpload):
        return JSONResponse(status_code=413, content={"error": str(error)})
    return JSONResponse(status_code=400, content={"error": str(error)})


@router.post("/api/v1/predict")
async def predict_image(
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> JSONResponse:
    try:
        source_image = await _read_uploaded_image(image)
    except (UnsupportedImageUpload, InvalidImageUpload, OversizedImageUpload) as error:
        return _upload_error_response(error)
    try:
        manual_annotation = _find_confirmed_manual_annotation(
            source_image,
            image.filename,
            db,
        )
        return JSONResponse(
            content=_predict_upload_image(source_image, manual_annotation),
        )
    except FileNotFoundError:
        logger.exception("An upload analysis model is unavailable")
        return JSONResponse(status_code=503, content={"error": "An AI model is unavailable. Please contact support."})
    except Exception as error:
        logger.exception("Uploaded image analysis failed")
        return JSONResponse(status_code=500, content={"error": "Image analysis failed. Please try again or use another image."})


@router.post("/api/v1/predict-contamination")
async def predict_contamination(image: UploadFile = File(...)) -> JSONResponse:
    try:
        source_image = await _read_uploaded_image(image)
    except (UnsupportedImageUpload, InvalidImageUpload, OversizedImageUpload) as error:
        return _upload_error_response(error)
    try:
        return JSONResponse(content=_predict_contamination_image(source_image))
    except FileNotFoundError:
        logger.exception("The contamination model is unavailable for upload analysis")
        return JSONResponse(status_code=503, content={"error": "The contamination screening model is unavailable. Please contact support."})
    except Exception as error:
        logger.exception("Uploaded contamination analysis failed")
        return JSONResponse(status_code=500, content={"error": "Contamination screening failed. Please try again or use another image."})


@router.post("/api/v1/predict-url")
def predict_image_url(payload: dict[str, Any]) -> JSONResponse:
    image_url = str(payload.get("image_url", "")).strip()
    if not image_url:
        return JSONResponse(status_code=422, content={"error": "image_url is required"})
    try:
        result = _predict_mushroom_image(_download_cloud_image(image_url))
        if payload.get("persist_annotated_image") and result["prediction"] == "mushroom":
            try:
                result["annotated_image_url"] = _save_annotated_observation(
                    image_url,
                    result["annotated_image"],
                )
            except (OSError, ValueError, binascii.Error) as error:
                logger.exception("Could not save annotated cloud observation")
                return JSONResponse(
                    status_code=500,
                    content={"error": f"Could not save the annotated observation image: {error}"},
                )
        if payload.get("persist_annotated_image"):
            result.pop("annotated_image")
        return JSONResponse(content=result)
    except requests.RequestException as error:
        return JSONResponse(status_code=502, content={"error": f"Could not download cloud image: {error}"})
    except FileNotFoundError as error:
        return JSONResponse(status_code=503, content={"error": str(error)})
    except (ValueError, OSError) as error:
        return JSONResponse(status_code=400, content={"error": f"Could not process cloud image: {error}"})


@router.get("/api/v1/dashboard/annotated-observations/{filename}")
def get_annotated_observation(filename: str) -> FileResponse:
    if not re.fullmatch(r"[a-f0-9]{64}\.jpg", filename):
        raise HTTPException(status_code=404, detail="Annotated observation not found")
    path = ANNOTATED_OBSERVATIONS_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Annotated observation not found")
    return FileResponse(path, media_type="image/jpeg")


@router.post("/api/v1/predict-stream-frame")
def predict_stream_frame(payload: dict[str, Any]) -> JSONResponse:
    stream_url = str(payload.get("stream_url", "")).strip()
    if not stream_url:
        return JSONResponse(status_code=422, content={"error": "stream_url is required"})
    try:
        from io import BytesIO
        from PIL import Image

        frame = Image.open(BytesIO(_capture_mjpeg_frame(stream_url))).convert("RGB")
        people = [
            detection
            for detection in _general_detections(frame)
            if detection["label"] == "person"
        ]
        mushroom_detections = _exclude_person_overlaps(
            _mushroom_detections(frame), people
        )
        mushroom = {
            "prediction": "mushroom" if mushroom_detections else "no_mushroom",
            "detections": mushroom_detections,
            "annotated_image": _annotate_detections(
                frame, mushroom_detections, "Mushroom", "#d9f178"
            ),
        }
        all_detections = [
            {**detection, "label": "mushroom"}
            for detection in mushroom_detections
        ] + people
        response = {
            "mushroom": mushroom,
            "people": people,
            "objects": all_detections,
            "frame_size": {"width": frame.width, "height": frame.height},
            "annotated_image": _annotate_detections(frame, all_detections, "Object", "#62b2f1"),
        }
        if payload.get("include_contamination", True):
            response["contamination"] = _predict_contamination_image(frame)
        return JSONResponse(content=response)
    except requests.RequestException as error:
        return JSONResponse(status_code=502, content={"error": f"Could not read camera stream: {error}"})
    except FileNotFoundError as error:
        return JSONResponse(status_code=503, content={"error": str(error)})
    except (ValueError, OSError) as error:
        return JSONResponse(status_code=400, content={"error": f"Could not process camera frame: {error}"})


@router.post("/api/v1/predict-contamination-url")
def predict_contamination_url(payload: dict[str, Any]) -> JSONResponse:
    image_url = str(payload.get("image_url", "")).strip()
    if not image_url:
        return JSONResponse(status_code=422, content={"error": "image_url is required"})
    try:
        return JSONResponse(content=_predict_contamination_image(_download_cloud_image(image_url)))
    except requests.RequestException as error:
        return JSONResponse(status_code=502, content={"error": f"Could not download cloud image: {error}"})
    except FileNotFoundError as error:
        return JSONResponse(status_code=503, content={"error": str(error)})
    except (ValueError, OSError) as error:
        return JSONResponse(status_code=400, content={"error": f"Could not process cloud image: {error}"})


@router.post("/api/v1/contamination-alerts")
def create_contamination_alert(
    payload: dict[str, Any],
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    image_url = str(payload.get("image_url", "")).strip()
    if not image_url:
        return JSONResponse(status_code=422, content={"error": "image_url is required"})
    confidence = float(payload.get("confidence", 0))
    region_count = int(payload.get("region_count", 0))
    existing = db.query(ContaminationAlert).filter_by(image_url=image_url).first()
    if existing:
        return {"created": False, "id": existing.id}
    alert = ContaminationAlert(
        image_url=image_url,
        confidence=confidence,
        region_count=region_count,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return {"created": True, "id": alert.id}


@router.get("/api/v1/contamination-alerts")
def list_contamination_alerts(db: Session = Depends(get_db)) -> dict[str, Any]:
    alerts = db.query(ContaminationAlert).order_by(ContaminationAlert.created_at.desc()).limit(20).all()
    return {
        "alerts": [
            {
                "id": alert.id,
                "image_url": alert.image_url,
                "confidence": alert.confidence,
                "region_count": alert.region_count,
                "created_at": alert.created_at.isoformat() if alert.created_at else None,
            }
            for alert in alerts
        ]
    }


@router.post("/api/v1/process-frame")
async def process_camera_frame(
            image: UploadFile = File(...),
            image_url: str | None = Form(default=None),
            camera_angle: str = Form(default="unknown"),
            marker_pixels: float | None = Form(default=None),
            reference_size_cm: float = Form(default=10.0),
            grid_rows: int = Form(default=1),
            grid_cols: int = Form(default=1),
            captured_at: datetime | None = Form(default=None),
            db: Session = Depends(get_db),
) -> dict[str, Any]:
            if not image.content_type or not image.content_type.startswith("image/"):
                return JSONResponse(status_code=415, content={"error": "Upload an image file"})
            try:
                result = process_frame(
                    await image.read(),
                    captured_at=captured_at,
                    marker_pixels=marker_pixels,
                    reference_size_cm=reference_size_cm,
                    grid_rows=grid_rows,
                    grid_cols=grid_cols,
                )
                rows = []
                for measurement in result.measurements:
                    row = GrowthMeasurement(
                        image_url=image_url,
                        camera_angle=camera_angle,
                        stack_row=measurement.stack_row,
                        stack_col=measurement.stack_col,
                        center_x=measurement.center_x,
                        center_y=measurement.center_y,
                        diameter_px=measurement.diameter_px,
                        diameter_cm=measurement.diameter_cm,
                        confidence=measurement.confidence,
                        captured_at=result.captured_at,
                    )
                    db.add(row)
                    rows.append(
                        {
                            "center_x": measurement.center_x,
                            "center_y": measurement.center_y,
                            "diameter_px": measurement.diameter_px,
                            "diameter_cm": measurement.diameter_cm,
                            "confidence": measurement.confidence,
                            "stack_row": measurement.stack_row,
                            "stack_col": measurement.stack_col,
                        }
                    )
                db.commit()
                return {
                    "captured_at": result.captured_at.isoformat(),
                    "image_size": {"width": result.width, "height": result.height},
                    "calibration_px_per_cm": result.calibration_px_per_cm,
                    "calibration_required": result.calibration_required,
                    "measurements": rows,
                }
            except ValueError as error:
                return JSONResponse(status_code=422, content={"error": str(error)})


@router.get("/api/v1/dashboard/growth-analysis")
def dashboard_growth_analysis(db: Session = Depends(get_db)) -> dict[str, Any]:
            """Analyze the newest ESP32-CAM cloud frame and produce growth/yield guidance."""
            if not settings.supabase_url or not settings.supabase_read_key:
                return {"configured": False, "analysis": None, "error": "Supabase read configuration is missing"}
            try:
                observations = _fetch_relation(settings.supabase_monitoring_view)
                sensors = _fetch_relation(settings.supabase_sensor_table)
                observation = sorted(observations, key=_timestamp, reverse=True)[0] if observations else None
                sensor = sorted(sensors, key=_timestamp, reverse=True)[0] if sensors else None
                if not observation:
                    return {"configured": True, "analysis": None, "error": "No ESP32-CAM image is available"}
                image_url = _image_url(observation)
                if not image_url:
                    return {"configured": True, "analysis": None, "error": "Latest observation has no image URL"}
                image_response = requests.get(image_url, timeout=20)
                image_response.raise_for_status()
                frame = process_frame(
                    image_response.content,
                    marker_pixels=settings.camera_marker_pixels,
                    reference_size_cm=settings.camera_reference_size_cm,
                )
                measurements = [
                    {
                        "center_x": item.center_x,
                        "center_y": item.center_y,
                        "diameter_px": item.diameter_px,
                        "diameter_cm": item.diameter_cm,
                        "confidence": item.confidence,
                    }
                    for item in frame.measurements
                ]
                from io import BytesIO
                from PIL import Image

                image = Image.open(BytesIO(image_response.content)).convert("RGB")
                contamination_detections = _contamination_detections(image)
                contamination_confidence = max(
                    (item["confidence"] for item in contamination_detections),
                    default=0,
                )
                contamination_detected = bool(contamination_detections)
                previous_measurement = (
                    db.query(GrowthMeasurement)
                    .filter(
                        GrowthMeasurement.image_url.is_not(None),
                        GrowthMeasurement.image_url != image_url,
                        GrowthMeasurement.diameter_cm.is_not(None),
                    )
                    .order_by(GrowthMeasurement.captured_at.desc())
                    .first()
                )
                for measurement in frame.measurements:
                    db.add(
                        GrowthMeasurement(
                            image_url=image_url,
                            camera_angle="cloud",
                            stack_row=measurement.stack_row,
                            stack_col=measurement.stack_col,
                            center_x=measurement.center_x,
                            center_y=measurement.center_y,
                            diameter_px=measurement.diameter_px,
                            diameter_cm=measurement.diameter_cm,
                            confidence=measurement.confidence,
                            captured_at=frame.captured_at,
                        )
                    )
                db.commit()
                if contamination_detected:
                    existing_alert = db.query(ContaminationAlert).filter_by(image_url=image_url).first()
                    if not existing_alert:
                        alert = ContaminationAlert(
                            image_url=image_url,
                            confidence=contamination_confidence,
                            region_count=len(contamination_detections),
                        )
                        db.add(alert)
                        db.commit()
                temperature = _latest_sensor_value(sensor, ("temperature", "temp"))
                humidity = _latest_sensor_value(sensor, ("humidity", "relative_humidity"))
                analysis = build_growth_insights(
                    measurements=measurements,
                    temperature=temperature,
                    humidity=humidity,
                    contamination_detected=contamination_detected,
                    calibration_required=frame.calibration_required,
                    previous_largest_cm=previous_measurement.diameter_cm if previous_measurement else None,
                    previous_captured_at=previous_measurement.captured_at if previous_measurement else None,
                    captured_at=frame.captured_at,
                )
                return {
                    "configured": True,
                    "image_url": image_url,
                    "captured_at": _timestamp(observation),
                    "environment": {"temperature": temperature, "humidity": humidity},
                    "contamination": {
                        "detected": contamination_detected,
                        "confidence": contamination_confidence,
                        "region_count": len(contamination_detections),
                    },
                    "analysis": analysis,
                }
            except requests.RequestException as error:
                return {"configured": True, "analysis": None, "error": f"Cloud image request failed: {error}"}
            except FileNotFoundError as error:
                return {"configured": True, "analysis": None, "error": str(error)}


def _supabase_headers() -> dict[str, str]:
    if not settings.supabase_read_key:
        return {}
    return {
        "apikey": settings.supabase_read_key,
        "Authorization": f"Bearer {settings.supabase_read_key}",
    }


def _fetch_relation(
    relation: str,
    limit: int = 100,
    offset: int = 0,
    order: str | None = None,
) -> list[dict[str, Any]]:
    if not settings.supabase_url or not settings.supabase_read_key:
        return []
    response = requests.get(
        f"{settings.supabase_url.rstrip('/')}/rest/v1/{quote(relation, safe='')}",
        headers=_supabase_headers(),
        params={
            "select": "*",
            "limit": limit,
            "offset": offset,
            **({"order": order} if order else {}),
        },
        timeout=15,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list):
        raise RuntimeError(f"Supabase returned an unexpected response for {relation}")
    return rows


def _fetch_all_relation(relation: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    offset = 0
    while True:
        page = _fetch_relation(
            relation,
            limit=SUPABASE_PAGE_SIZE,
            offset=offset,
            order="id.asc",
        )
        rows.extend(page)
        if len(page) < SUPABASE_PAGE_SIZE:
            return rows
        offset += len(page)


def _timestamp(row: dict[str, Any]) -> str:
    for key in ("captured_at", "recorded_at", "created_at", "timestamp"):
        if row.get(key):
            return str(row[key])
    return ""


def _timestamp_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _sensor_value(row: dict[str, Any], keys: tuple[str, ...]) -> Any:
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return value
    return None


def _align_sensor_readings(
    observations: list[dict[str, Any]],
    sensors: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    samples = [
        (timestamp, sensor)
        for sensor in sensors
        if (timestamp := _timestamp_datetime(_timestamp(sensor))) is not None
        and (
            _sensor_value(sensor, ("temperature", "temp")) is not None
            or _sensor_value(sensor, ("humidity", "relative_humidity")) is not None
        )
    ]
    samples.sort(key=lambda sample: sample[0])
    sample_times = [sample[0] for sample in samples]
    aligned: list[dict[str, Any]] = []

    for observation in observations:
        row = {**observation, "timestamp": _timestamp(observation)}
        captured_at = _timestamp_datetime(row["timestamp"])
        missing_temperature = _sensor_value(row, ("temperature", "temp")) is None
        missing_humidity = _sensor_value(row, ("humidity", "relative_humidity")) is None
        if captured_at is not None and (missing_temperature or missing_humidity):
            position = bisect_left(sample_times, captured_at)
            candidates = samples[max(0, position - 1):position + 1]
            nearest = min(
                candidates,
                key=lambda sample: abs((sample[0] - captured_at).total_seconds()),
                default=None,
            )
            if nearest and abs((nearest[0] - captured_at).total_seconds()) <= SENSOR_MATCH_TOLERANCE_SECONDS:
                sensor_time, sensor = nearest
                if missing_temperature:
                    temperature = _sensor_value(sensor, ("temperature", "temp"))
                    if temperature is not None:
                        row["temperature"] = temperature
                if missing_humidity:
                    humidity = _sensor_value(sensor, ("humidity", "relative_humidity"))
                    if humidity is not None:
                        row["humidity"] = humidity
                row["environment_recorded_at"] = _timestamp(sensor)
        aligned.append(row)
    return aligned


def _image_url(row: dict[str, Any]) -> str | None:
    if row.get("image_url"):
        return str(row["image_url"])
    filename = row.get("image_filename") or row.get("storage_path")
    if not filename or not settings.supabase_url:
        return None
    return f"{settings.supabase_url.rstrip('/')}/storage/v1/object/public/{quote(settings.supabase_image_bucket, safe='')}/{quote(str(filename).lstrip('/'), safe='/')}"


def _check_observation_image(observation: dict[str, Any]) -> dict[str, Any]:
    image_url = _image_url(observation)
    if not image_url:
        return {**observation, "image_url": None, "image_status": "unavailable"}
    try:
        response = requests.head(
            image_url,
            timeout=HISTORY_IMAGE_CHECK_TIMEOUT,
            allow_redirects=True,
        )
    except requests.Timeout:
        status = "timed_out"
    except requests.ConnectionError:
        status = "temporarily_unavailable"
    except requests.RequestException:
        status = "temporarily_unavailable"
    else:
        if 200 <= response.status_code < 400:
            status = "available"
        elif response.status_code >= 500:
            status = "temporarily_unavailable"
        else:
            status = "unavailable"
    return {
        **observation,
        "image_url": image_url,
        "image_status": status,
    }


def _available_observations(
    observations: list[dict[str, Any]],
    limit: int | None = HISTORY_OBSERVATION_LIMIT,
) -> list[dict[str, Any]]:
    recent = sorted(observations, key=_timestamp, reverse=True)
    if limit is not None:
        recent = recent[:limit]
    if not recent:
        return []
    with ThreadPoolExecutor(
        max_workers=min(HISTORY_IMAGE_CHECK_WORKERS, len(recent))
    ) as executor:
        return list(executor.map(_check_observation_image, recent))


def _available_observation(observations: list[dict[str, Any]]) -> dict[str, Any] | None:
    checked = _available_observations(
        observations,
        limit=HISTORY_OBSERVATION_LIMIT,
    )
    return next(
        (observation for observation in checked if observation["image_status"] == "available"),
        checked[0] if checked else None,
    )


@router.get("/api/v1/dashboard/history")
def dashboard_history() -> dict[str, Any]:
    if not settings.supabase_url or not settings.supabase_read_key:
        return {
            "configured": False,
            "observations": [],
            "records": [],
            "sensors": [],
            "error": "Supabase read configuration is missing",
        }
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            cloud_fetch = executor.submit(
                _fetch_relation,
                settings.supabase_monitoring_view,
                limit=SUPABASE_PAGE_SIZE,
                offset=0,
                order="id.desc",
            )
            sensor_fetch = executor.submit(
                _fetch_relation,
                settings.supabase_sensor_table,
                limit=SUPABASE_PAGE_SIZE,
                offset=0,
                order="id.desc",
            )
            cloud_rows = cloud_fetch.result()
            sensor_rows = sensor_fetch.result()
        recent_rows = sorted(cloud_rows, key=_timestamp, reverse=True)
        checked_rows = _available_observations(recent_rows, limit=None)
        observations = checked_rows[:HISTORY_OBSERVATION_LIMIT]
        image_status_by_url = {
            row["image_url"]: row["image_status"]
            for row in checked_rows
            if row.get("image_url")
        }
        aligned_rows = _align_sensor_readings(recent_rows, sensor_rows)
        records: list[dict[str, Any]] = []
        for index, row in enumerate(aligned_rows):
            image_url = _image_url(row)
            if not image_url:
                continue
            image_status = (
                image_status_by_url.get(image_url, "unchecked")
                if index < HISTORY_OBSERVATION_LIMIT
                else "unchecked"
            )
            if image_status not in {"available", "unchecked"}:
                continue
            record = {
                **row,
                "image_url": image_url,
                "image_status": image_status,
            }
            annotated_image_path = (
                ANNOTATED_OBSERVATIONS_DIR
                / _annotated_observation_filename(image_url)
            )
            if annotated_image_path.is_file():
                record["annotated_image_url"] = (
                    f"/api/v1/dashboard/annotated-observations/{annotated_image_path.name}"
                )
            records.append(record)
        sensors = sorted(
            sensor_rows,
            key=_timestamp,
            reverse=True,
        )[:HISTORY_OBSERVATION_LIMIT]
        return {
            "configured": True,
            "observations": [
                {**row, "timestamp": _timestamp(row)}
                for row in observations
            ],
            "records": records,
            "sensors": [
                {**row, "timestamp": _timestamp(row)}
                for row in sensors
            ],
        }
    except requests.RequestException as error:
        return {
            "configured": True,
            "observations": [],
            "records": [],
            "sensors": [],
            "error": f"Supabase request failed: {error.response.status_code if error.response else 'connection error'}",
        }
    except (RuntimeError, ValueError) as error:
        return {
            "configured": True,
            "observations": [],
            "records": [],
            "sensors": [],
            "error": str(error),
        }


@router.get("/api/v1/dashboard/live")
def dashboard_live() -> dict[str, Any]:
    """Return the newest cloud observation and sensor reading for polling clients."""
    if not settings.supabase_url or not settings.supabase_read_key:
        return {
            "configured": False,
            "observation": None,
            "sensor": None,
            "error": "Supabase read configuration is missing",
        }
    try:
        observations = _fetch_relation(settings.supabase_monitoring_view)
        sensors = _fetch_relation(settings.supabase_sensor_table)
        observation = _available_observation(observations)
        sensor = sorted(sensors, key=_timestamp, reverse=True)[0] if sensors else None
        if observation:
            observation = {**observation, "timestamp": _timestamp(observation), "image_url": _image_url(observation)}
        if sensor:
            sensor = {**sensor, "timestamp": _timestamp(sensor)}
        return {"configured": True, "observation": observation, "sensor": sensor}
    except requests.RequestException as error:
        return {
            "configured": True,
            "observation": None,
            "sensor": None,
            "error": f"Supabase request failed: {error.response.status_code if error.response else 'connection error'}",
        }
    except (RuntimeError, ValueError) as error:
        return {"configured": True, "observation": None, "sensor": None, "error": str(error)}
