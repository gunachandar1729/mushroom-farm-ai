from __future__ import annotations

from io import BytesIO
from typing import Any

from fastapi.testclient import TestClient
from PIL import Image

from backend.app.api import dashboard
from backend.app.main import app


def _image_bytes(*, image_format: str = "JPEG", size: tuple[int, int] = (256, 256)) -> bytes:
    output = BytesIO()
    Image.new("RGB", size, "white").save(output, format=image_format)
    return output.getvalue()


def _mock_mushroom_analysis(monkeypatch, detections: list[dict[str, Any]]) -> None:
    monkeypatch.setattr(
        dashboard,
        "_mushroom_detection_analysis",
        lambda _: {"detections": detections, "rejected_detections": []},
    )
    monkeypatch.setattr(dashboard, "_general_detections", lambda _: [])


def test_upload_analysis_returns_both_detector_results_and_annotated_image(monkeypatch) -> None:
    mushrooms = [
        {"box": [10, 20, 80, 90], "confidence": 0.874, "source": "primary+support"},
        {"box": [100, 120, 180, 200], "confidence": 0.821, "source": "primary+support"},
    ]
    contamination = [{"box": [182, 20, 245, 90], "confidence": 0.76}]
    _mock_mushroom_analysis(monkeypatch, mushrooms)
    contamination_inputs = []

    def fake_contamination(
        image,
        *,
        mushroom_detections=None,
        scene_objects=None,
        min_confidence=None,
    ):
        contamination_inputs.append((mushroom_detections, scene_objects, min_confidence))
        return contamination

    monkeypatch.setattr(dashboard, "_contamination_detections", fake_contamination)

    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("sample.jpg", _image_bytes(), "image/jpeg")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mushroom_count"] == 2
    assert payload["detections"] == mushrooms
    assert payload["mushrooms"] == {
        "count": 2,
        "detections": [
            {"bbox": mushrooms[0]["box"], "confidence": 0.874, "class": "mushroom"},
            {"bbox": mushrooms[1]["box"], "confidence": 0.821, "class": "mushroom"},
        ],
    }
    assert payload["contamination"] == {
        "label": "AI contamination screening",
        "detected": True,
        "prediction": "contamination",
        "status": "contamination_detected",
        "count": 1,
        "threshold": dashboard.CONTAMINATION_CONFIDENCE_THRESHOLD,
        "review_threshold": dashboard.CONTAMINATION_REVIEW_THRESHOLD,
        "contamination_confidence": 0.76,
        "needs_review": False,
        "review_count": 0,
        "review_confidence": None,
        "detections": [
            {"bbox": contamination[0]["box"], "confidence": 0.76, "class": "contamination"},
        ],
    }
    assert payload["annotated_image"].startswith("data:image/jpeg;base64,")
    assert contamination_inputs == [
        (mushrooms, [], dashboard.CONTAMINATION_REVIEW_THRESHOLD),
    ]


def test_upload_analysis_returns_clear_contamination_when_no_region_passes(monkeypatch) -> None:
    _mock_mushroom_analysis(monkeypatch, [])
    monkeypatch.setattr(dashboard, "_contamination_detections", lambda *_args, **_kwargs: [])

    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("sample.jpg", _image_bytes(), "image/jpeg")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["prediction"] == "no_mushroom"
    assert payload["mushrooms"] == {"count": 0, "detections": []}
    assert payload["contamination"]["detected"] is False
    assert payload["contamination"]["prediction"] == "clear"
    assert payload["contamination"]["count"] == 0
    assert payload["contamination"]["detections"] == []
    assert payload["contamination"]["needs_review"] is False
    assert payload["contamination"]["review_count"] == 0
    assert payload["contamination"]["review_confidence"] is None


def test_upload_analysis_marks_low_confidence_contamination_for_manual_review(monkeypatch) -> None:
    _mock_mushroom_analysis(monkeypatch, [])
    low_confidence_candidate = [{"box": [0, 0, 256, 200], "confidence": 0.12}]
    calls = []

    def fake_contamination(image, **kwargs):
        calls.append(kwargs)
        return low_confidence_candidate

    monkeypatch.setattr(dashboard, "_contamination_detections", fake_contamination)

    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("sample.jpg", _image_bytes(), "image/jpeg")},
    )

    assert response.status_code == 200
    contamination = response.json()["contamination"]
    assert contamination["detected"] is False
    assert contamination["needs_review"] is True
    assert contamination["prediction"] == "needs_review"
    assert contamination["status"] == "needs_manual_review"
    assert contamination["count"] == 0
    assert contamination["review_count"] == 1
    assert contamination["review_confidence"] == 0.12
    assert contamination["detections"] == []
    assert calls[0]["min_confidence"] == dashboard.CONTAMINATION_REVIEW_THRESHOLD


def test_upload_analysis_can_report_contamination_without_mushrooms(monkeypatch) -> None:
    _mock_mushroom_analysis(monkeypatch, [])
    contamination = [{"box": [20, 30, 100, 110], "confidence": 0.9}]
    monkeypatch.setattr(
        dashboard,
        "_contamination_detections",
        lambda *_args, **_kwargs: contamination,
    )

    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("sample.jpg", _image_bytes(), "image/jpeg")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mushrooms"]["count"] == 0
    assert payload["contamination"]["detected"] is True
    assert payload["contamination"]["count"] == 1
    assert payload["contamination"]["detections"][0]["class"] == "contamination"
    assert payload["contamination"]["needs_review"] is False


def test_upload_analysis_rejects_unsupported_media_type() -> None:
    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("sample.gif", b"GIF89a", "image/gif")},
    )

    assert response.status_code == 415
    assert "JPEG, PNG, or WEBP" in response.json()["error"]


def test_upload_analysis_rejects_corrupt_image() -> None:
    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("broken.jpg", b"not an image", "image/jpeg")},
    )

    assert response.status_code == 400
    assert "corrupted" in response.json()["error"]


def test_upload_analysis_rejects_oversized_image() -> None:
    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("large.jpg", b"x" * (dashboard.MAX_UPLOAD_BYTES + 1), "image/jpeg")},
    )

    assert response.status_code == 413
    assert "10 MB" in response.json()["error"]


def test_upload_model_failure_returns_user_safe_error_and_logs(monkeypatch, caplog) -> None:
    def fail_model(_):
        raise RuntimeError("model internals")

    monkeypatch.setattr(dashboard, "_mushroom_detection_analysis", fail_model)

    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("sample.jpg", _image_bytes(), "image/jpeg")},
    )

    assert response.status_code == 500
    assert response.json() == {
        "error": "Image analysis failed. Please try again or use another image."
    }
    assert "Uploaded image analysis failed" in caplog.text
