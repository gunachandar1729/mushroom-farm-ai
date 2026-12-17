import base64
from io import BytesIO
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.app.api import dashboard
from backend.app.main import app


def test_cloud_prediction_saves_and_serves_annotated_mushroom_image(
    monkeypatch, tmp_path
) -> None:
    image_buffer = BytesIO()
    Image.new("RGB", (64, 48), "white").save(image_buffer, format="JPEG")
    annotated_image = (
        "data:image/jpeg;base64,"
        + base64.b64encode(image_buffer.getvalue()).decode("ascii")
    )
    monkeypatch.setattr(dashboard, "ANNOTATED_OBSERVATIONS_DIR", tmp_path)
    monkeypatch.setattr(
        dashboard,
        "_download_cloud_image",
        lambda _: Image.new("RGB", (64, 48), "white"),
    )
    monkeypatch.setattr(
        dashboard,
        "_predict_mushroom_image",
        lambda _: {
            "prediction": "mushroom",
            "mushroom_count": 1,
            "strongest_confidence": 0.9,
            "detections": [{"confidence": 0.9, "box": [5, 6, 30, 35]}],
            "annotated_image": annotated_image,
        },
    )

    client = TestClient(app)
    response = client.post(
        "/api/v1/predict-url",
        json={
            "image_url": "https://example.test/farm/photo.jpg",
            "persist_annotated_image": True,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["annotated_image_url"].startswith(
        "/api/v1/dashboard/annotated-observations/"
    )
    assert "annotated_image" not in payload
    saved_image = client.get(payload["annotated_image_url"])
    assert saved_image.status_code == 200
    assert saved_image.headers["content-type"] == "image/jpeg"
    assert saved_image.content == image_buffer.getvalue()


def fake_mushroom_analysis(detections: list[dict], rejected: list[dict] | None = None):
    return {
        "detections": detections,
        "rejected_detections": rejected or [],
    }


def test_live_stream_frame_returns_mushroom_boxes_without_person_overlap(monkeypatch) -> None:
    frame_buffer = BytesIO()
    Image.new("RGB", (640, 480), "white").save(frame_buffer, format="JPEG")
    mushroom = {
        "confidence": 0.82,
        "box": [100.0, 120.0, 220.0, 250.0],
    }

    monkeypatch.setattr(dashboard, "_capture_mjpeg_frame", lambda _: frame_buffer.getvalue())
    monkeypatch.setattr(dashboard, "_mushroom_detections", lambda _: [mushroom])
    monkeypatch.setattr(
        dashboard,
        "_general_detections",
        lambda _: [{"label": "person", "confidence": 0.9, "box": [400, 10, 620, 470]}],
    )

    response = TestClient(app).post(
        "/api/v1/predict-stream-frame",
        json={"stream_url": "http://camera.local/stream", "include_contamination": False},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mushroom"]["prediction"] == "mushroom"
    assert payload["mushroom"]["detections"] == [mushroom]
    assert payload["frame_size"] == {"width": 640, "height": 480}
    assert payload["annotated_image"].startswith("data:image/jpeg;base64,")
    assert "contamination" not in payload


def test_live_stream_frame_suppresses_mushroom_detection_inside_person_box(monkeypatch) -> None:
    frame_buffer = BytesIO()
    Image.new("RGB", (640, 480), "white").save(frame_buffer, format="JPEG")

    monkeypatch.setattr(dashboard, "_capture_mjpeg_frame", lambda _: frame_buffer.getvalue())
    monkeypatch.setattr(
        dashboard,
        "_mushroom_detections",
        lambda _: [{"confidence": 0.9, "box": [180, 100, 280, 220]}],
    )
    monkeypatch.setattr(
        dashboard,
        "_general_detections",
        lambda _: [{"label": "person", "confidence": 0.9, "box": [100, 50, 400, 450]}],
    )

    response = TestClient(app).post(
        "/api/v1/predict-stream-frame",
        json={"stream_url": "http://camera.local/stream", "include_contamination": False},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mushroom"]["detections"] == []
    assert payload["people"][0]["label"] == "person"
    assert [item["label"] for item in payload["objects"]] == ["person"]


def test_camera_stream_proxy_relays_mjpeg_from_private_esp32(monkeypatch) -> None:
    closed = []
    upstream = SimpleNamespace(
        headers={"content-type": "multipart/x-mixed-replace; boundary=frame"},
        raise_for_status=lambda: None,
        iter_content=lambda chunk_size: iter([b"--frame\r\n", b"\xff\xd8jpeg\xff\xd9"]),
        close=lambda: closed.append(True),
    )
    requested = []
    monkeypatch.setattr(
        dashboard.requests,
        "get",
        lambda url, **options: (requested.append((url, options)), upstream)[1],
    )

    response = TestClient(app).get(
        "/api/v1/dashboard/camera-stream",
        params={"stream_url": "http://10.25.36.231:81/stream"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "multipart/x-mixed-replace; boundary=frame"
    assert response.content == b"--frame\r\n\xff\xd8jpeg\xff\xd9"
    assert closed == [True]
    assert requested[0][0] == "http://10.25.36.231:81/stream"
    assert requested[0][1]["stream"] is True
    assert requested[0][1]["allow_redirects"] is False


@pytest.mark.parametrize(
    "stream_url",
    [
        "http://example.com:81/stream",
        "http://127.0.0.1:81/stream",
        "http://10.25.36.231:8000/stream",
        "http://10.25.36.231:81/snapshot",
        "http://10.25.36.231:81/stream?target=localhost",
    ],
)
def test_camera_stream_proxy_rejects_non_esp32_urls(stream_url: str, monkeypatch) -> None:
    monkeypatch.setattr(
        dashboard.requests,
        "get",
        lambda *_args, **_kwargs: pytest.fail("Rejected camera URLs must not be requested"),
    )

    response = TestClient(app).get(
        "/api/v1/dashboard/camera-stream",
        params={"stream_url": stream_url},
    )

    assert response.status_code == 422


def test_image_prediction_suppresses_mushroom_detection_inside_person_box(monkeypatch) -> None:
    monkeypatch.setattr(
        dashboard,
        "_mushroom_detection_analysis",
        lambda _: fake_mushroom_analysis([{"confidence": 0.8, "box": [240, 70, 500, 380]}]),
    )
    monkeypatch.setattr(
        dashboard,
        "_general_detections",
        lambda _: [{"label": "person", "confidence": 0.95, "box": [239, 71, 592, 509]}],
    )
    result = dashboard._predict_mushroom_image(Image.new("RGB", (640, 480), "white"))

    assert result["prediction"] == "no_mushroom"
    assert result["detections"] == []


def test_low_confidence_person_detection_does_not_hide_mushroom(monkeypatch) -> None:
    mushroom = {"confidence": 0.78, "box": [442, 115, 761, 408]}
    monkeypatch.setattr(
        dashboard, "_mushroom_detection_analysis", lambda _: fake_mushroom_analysis([mushroom])
    )
    monkeypatch.setattr(
        dashboard,
        "_general_detections",
        lambda _: [{"label": "person", "confidence": 0.35, "box": [357, 19, 757, 415]}],
    )
    result = dashboard._predict_mushroom_image(Image.new("RGB", (847, 705), "white"))

    assert result["prediction"] == "mushroom"
    assert result["detections"] == [mushroom]


def test_dining_table_overlap_does_not_hide_mushroom_cluster() -> None:
    mushroom = {"confidence": 0.8, "box": [400, 350, 500, 430]}
    dining_table = {
        "label": "dining table",
        "confidence": 0.9,
        "box": [200, 330, 800, 470],
    }

    assert dashboard._exclude_scene_object_overlaps([mushroom], [dining_table]) == [mushroom]


def test_person_filter_uses_configured_confidence_boundary() -> None:
    mushroom = {"confidence": 0.8, "box": [100, 100, 200, 200]}
    person_box = [90, 90, 210, 210]

    assert dashboard._exclude_scene_object_overlaps(
        [mushroom],
        [{"label": "person", "confidence": 0.59, "box": person_box}],
    ) == [mushroom]
    assert dashboard._exclude_scene_object_overlaps(
        [mushroom],
        [{"label": "person", "confidence": 0.6, "box": person_box}],
    ) == []


def test_image_prediction_suppresses_detection_inside_recognized_scene_object(monkeypatch) -> None:
    monkeypatch.setattr(
        dashboard,
        "_mushroom_detection_analysis",
        lambda _: fake_mushroom_analysis([
            {"confidence": 0.85, "box": [0, 0, 578, 546]},
            {"confidence": 0.76, "box": [632, 690, 844, 853]},
        ]),
    )
    monkeypatch.setattr(
        dashboard,
        "_general_detections",
        lambda _: [
            {"label": "person", "confidence": 0.77, "box": [481, 0, 739, 323]},
            {"label": "bed", "confidence": 0.3, "box": [0, 501, 1598, 1195]},
            {"label": "chair", "confidence": 0.14, "box": [525, 0, 1490, 546]},
        ],
    )
    result = dashboard._predict_mushroom_image(Image.new("RGB", (1600, 1200), "white"))

    assert result["prediction"] == "no_mushroom"
    assert result["detections"] == []


def test_manual_image_analysis_suppresses_person_as_mushroom(monkeypatch) -> None:
    monkeypatch.setattr(
        dashboard,
        "_mushroom_detection_analysis",
        lambda _: fake_mushroom_analysis([{"confidence": 0.8, "box": [240, 70, 500, 380]}]),
    )
    monkeypatch.setattr(
        dashboard,
        "_general_detections",
        lambda _: [{"label": "person", "confidence": 0.95, "box": [239, 71, 592, 509]}],
    )
    image_buffer = BytesIO()
    Image.new("RGB", (640, 480), "white").save(image_buffer, format="JPEG")

    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("portrait.jpg", image_buffer.getvalue(), "image/jpeg")},
    )

    assert response.status_code == 200
    assert response.json()["prediction"] == "no_mushroom"
    assert response.json()["detections"] == []
    assert response.json()["mushroom_count"] == 0
    assert response.json()["strongest_confidence"] == 0
    assert "health" not in response.json()
    assert "health_status" not in response.json()


def test_cloud_image_analysis_suppresses_person_as_mushroom(monkeypatch) -> None:
    monkeypatch.setattr(
        dashboard,
        "_mushroom_detection_analysis",
        lambda _: fake_mushroom_analysis([{"confidence": 0.8, "box": [240, 70, 500, 380]}]),
    )
    monkeypatch.setattr(
        dashboard,
        "_general_detections",
        lambda _: [{"label": "person", "confidence": 0.95, "box": [239, 71, 592, 509]}],
    )
    monkeypatch.setattr(
        dashboard,
        "_download_cloud_image",
        lambda _: Image.new("RGB", (640, 480), "white"),
    )

    response = TestClient(app).post(
        "/api/v1/predict-url",
        json={"image_url": "https://example.test/portrait.jpg"},
    )

    assert response.status_code == 200
    assert response.json()["prediction"] == "no_mushroom"
    assert response.json()["detections"] == []


def test_mushroom_detection_rejects_low_confidence_without_model_agreement(monkeypatch) -> None:
    def fake_model(confidence: float):
        boxes = SimpleNamespace(
            xyxy=SimpleNamespace(tolist=lambda: [[100, 100, 200, 200]]),
            conf=SimpleNamespace(tolist=lambda: [confidence]),
        )
        return lambda **_: [SimpleNamespace(boxes=boxes)]

    monkeypatch.setattr(dashboard, "_load_detector", lambda: fake_model(0.2))
    monkeypatch.setattr(dashboard, "_load_background_detector", lambda: fake_model(0.1))

    assert dashboard._mushroom_detections(Image.new("RGB", (640, 480), "white")) == []


def test_primary_only_high_confidence_candidates_are_returned_for_manual_review(monkeypatch) -> None:
    def primary_model(**_):
        boxes = SimpleNamespace(
            xyxy=SimpleNamespace(tolist=lambda: [
                [100, 100, 200, 200],
                [210, 100, 300, 200],
            ]),
            conf=SimpleNamespace(tolist=lambda: [0.91, 0.49]),
        )
        return [SimpleNamespace(boxes=boxes)]

    def empty_support_model(**_):
        boxes = SimpleNamespace(
            xyxy=SimpleNamespace(tolist=lambda: []),
            conf=SimpleNamespace(tolist=lambda: []),
        )
        return [SimpleNamespace(boxes=boxes)]

    monkeypatch.setattr(dashboard, "_load_detector", lambda: primary_model)
    monkeypatch.setattr(dashboard, "_load_background_detector", lambda: empty_support_model)

    result = dashboard._mushroom_detection_analysis(Image.new("RGB", (256, 256), "white"))

    assert result["detections"] == [{
        "confidence": 0.91,
        "source": "primary_only_review",
        "box": [100.0, 100.0, 200.0, 200.0],
    }]
    assert result["review_required_count"] == 1
    assert result["rejected_detections"] == [{
        "box": [210.0, 100.0, 300.0, 200.0],
        "reason": "no_support_model_overlap",
    }]


def test_empty_image_has_no_arbitrary_mushroom_detections(monkeypatch) -> None:
    def empty_model(**_):
        boxes = SimpleNamespace(
            xyxy=SimpleNamespace(tolist=lambda: []),
            conf=SimpleNamespace(tolist=lambda: []),
        )
        return [SimpleNamespace(boxes=boxes)]

    monkeypatch.setattr(dashboard, "_load_detector", lambda: empty_model)
    monkeypatch.setattr(dashboard, "_load_background_detector", lambda: empty_model)

    result = dashboard._mushroom_detections(Image.new("RGB", (640, 480), "white"))

    assert result == []


def test_mushroom_detection_requires_both_models_to_agree(monkeypatch) -> None:
    def fake_model(confidence: float, box: list[float]):
        boxes = SimpleNamespace(
            xyxy=SimpleNamespace(tolist=lambda: [box]),
            conf=SimpleNamespace(tolist=lambda: [confidence]),
        )
        return lambda **_: [SimpleNamespace(boxes=boxes)]

    monkeypatch.setattr(
        dashboard, "_load_detector", lambda: fake_model(0.9, [100, 100, 200, 200])
    )
    monkeypatch.setattr(
        dashboard, "_load_background_detector", lambda: fake_model(0.19, [100, 100, 200, 200])
    )

    assert dashboard._mushroom_detections(Image.new("RGB", (320, 320), "white")) == []


def test_mushroom_detection_confidence_uses_model_agreement(monkeypatch) -> None:
    def fake_model(confidence: float, box: list[float]):
        boxes = SimpleNamespace(
            xyxy=SimpleNamespace(tolist=lambda: [box]),
            conf=SimpleNamespace(tolist=lambda: [confidence]),
        )
        return lambda **_: [SimpleNamespace(boxes=boxes)]

    monkeypatch.setattr(
        dashboard, "_load_detector", lambda: fake_model(0.8, [100, 100, 200, 200])
    )
    monkeypatch.setattr(
        dashboard, "_load_background_detector", lambda: fake_model(0.6, [105, 105, 205, 205])
    )

    detections = dashboard._mushroom_detections(Image.new("RGB", (256, 256), "white"))

    assert detections == [{
        "confidence": 0.6,
        "source": "primary+support",
        "box": [102.5, 102.5, 202.5, 202.5],
    }]


def test_mushroom_detection_analysis_reports_model_disagreement(monkeypatch) -> None:
    def fake_model(confidence: float, box: list[float]):
        boxes = SimpleNamespace(
            xyxy=SimpleNamespace(tolist=lambda: [box]),
            conf=SimpleNamespace(tolist=lambda: [confidence]),
        )
        return lambda **_: [SimpleNamespace(boxes=boxes)]

    monkeypatch.setattr(
        dashboard, "_load_detector", lambda: fake_model(0.9, [10, 10, 80, 80])
    )
    monkeypatch.setattr(
        dashboard, "_load_background_detector", lambda: fake_model(0.8, [150, 150, 230, 230])
    )

    result = dashboard._mushroom_detection_analysis(Image.new("RGB", (256, 256), "white"))

    assert result["detections"] == []
    assert result["rejected_detections"] == [{
        "box": [10.0, 10.0, 80.0, 80.0],
        "reason": "model_boxes_disagree",
    }]


def test_overlapping_crop_duplicates_are_removed_but_close_clusters_remain() -> None:
    detections = [
        {"confidence": 0.8, "box": [10, 10, 110, 110]},
        {"confidence": 0.7, "box": [15, 12, 115, 112]},
        {"confidence": 0.6, "box": [90, 10, 190, 110]},
    ]

    result = dashboard._suppress_duplicate_detections(detections)

    assert len(result) == 2
    assert result[0] == detections[0]
    assert result[1] == detections[2]


def test_prediction_api_includes_backward_compatible_diagnostics(monkeypatch) -> None:
    detection = {
        "confidence": 0.91,
        "source": "primary+support",
        "box": [20, 30, 100, 120],
    }
    monkeypatch.setattr(
        dashboard,
        "_mushroom_detection_analysis",
        lambda _: fake_mushroom_analysis(
            [detection],
            [{"box": [130, 20, 190, 80], "reason": "model_boxes_disagree"}],
        ),
    )
    monkeypatch.setattr(dashboard, "_general_detections", lambda _: [])
    image_buffer = BytesIO()
    Image.new("RGB", (256, 256), "white").save(image_buffer, format="JPEG")

    response = TestClient(app).post(
        "/api/v1/predict",
        files={"image": ("mushrooms.jpg", image_buffer.getvalue(), "image/jpeg")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["prediction"] == "mushroom"
    assert payload["mushroom_count"] == 1
    assert payload["strongest_confidence"] == 0.91
    assert payload["detections"] == [detection]
    assert "health" not in payload
    assert "health_status" not in payload
    assert payload["diagnostics"]["rejected_detections"][0]["reason"] == "model_boxes_disagree"


def test_mushroom_search_tiles_cover_image_edges() -> None:
    image = Image.new("RGB", (1600, 1200), "white")

    views = dashboard._mushroom_search_views(image)

    assert len(views) == 12
    assert max(view.width for view, _, _ in views) == dashboard.MUSHROOM_SEARCH_LARGE_IMAGE_TILE_SIZE
    assert max(view.height for view, _, _ in views) == dashboard.MUSHROOM_SEARCH_LARGE_IMAGE_TILE_SIZE
    assert any(left + view.width == image.width for view, left, _ in views)
    assert any(top + view.height == image.height for view, _, top in views)


def test_mushroom_search_uses_finer_crops_for_standard_images() -> None:
    image = Image.new("RGB", (847, 705), "white")

    views = dashboard._mushroom_search_views(image)

    assert len(views) == 20
    assert all(
        view.width <= dashboard.MUSHROOM_SEARCH_TILE_SIZE
        and view.height <= dashboard.MUSHROOM_SEARCH_TILE_SIZE
        for view, _, _ in views
    )


def test_contamination_analysis_rejects_low_confidence_regions(monkeypatch) -> None:
    calls = []
    boxes = SimpleNamespace(
        xyxy=SimpleNamespace(tolist=lambda: [[100, 100, 300, 300]]),
        conf=SimpleNamespace(tolist=lambda: [0.12]),
    )

    def detector(**kwargs):
        calls.append(kwargs)
        return [SimpleNamespace(boxes=boxes)]

    monkeypatch.setattr(dashboard, "_load_contamination_detector", lambda: detector)

    result = dashboard._predict_contamination_image(Image.new("RGB", (640, 480), "white"))

    assert calls[0]["conf"] == 0.5
    assert result["prediction"] == "clear"
    assert result["status"] == "not_detected"
    assert result["contamination_confidence"] is None
    assert result["detections"] == []


def test_contamination_review_threshold_returns_weak_candidates(monkeypatch) -> None:
    calls = []
    boxes = SimpleNamespace(
        xyxy=SimpleNamespace(tolist=lambda: [[100, 100, 300, 300]]),
        conf=SimpleNamespace(tolist=lambda: [0.12]),
    )

    def detector(**kwargs):
        calls.append(kwargs)
        return [SimpleNamespace(boxes=boxes)]

    monkeypatch.setattr(dashboard, "_load_contamination_detector", lambda: detector)

    result = dashboard._contamination_detections(
        Image.new("RGB", (640, 480), "white"),
        mushroom_detections=[],
        scene_objects=[],
        min_confidence=dashboard.CONTAMINATION_REVIEW_THRESHOLD,
    )

    assert calls[0]["conf"] == dashboard.CONTAMINATION_REVIEW_THRESHOLD
    assert result == [{"confidence": 0.12, "box": [100.0, 100.0, 300.0, 300.0]}]


def test_contamination_analysis_excludes_person_boxes(monkeypatch) -> None:
    boxes = SimpleNamespace(
        xyxy=SimpleNamespace(tolist=lambda: [[180, 120, 300, 260]]),
        conf=SimpleNamespace(tolist=lambda: [0.82]),
    )

    monkeypatch.setattr(
        dashboard,
        "_load_contamination_detector",
        lambda: lambda **_: [SimpleNamespace(boxes=boxes)],
    )
    monkeypatch.setattr(
        dashboard,
        "_general_detections",
        lambda _: [{"label": "person", "confidence": 0.95, "box": [100, 50, 400, 450]}],
    )
    monkeypatch.setattr(dashboard, "_mushroom_detections", lambda _: [])

    result = dashboard._predict_contamination_image(Image.new("RGB", (640, 480), "white"))

    assert result["prediction"] == "clear"
    assert result["detections"] == []
