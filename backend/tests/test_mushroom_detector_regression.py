from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from PIL import Image

from backend.app.api import dashboard
from scripts.evaluate_mushroom_detector import (
    confidence_summary,
    evaluate_predictions,
    match_support_current,
    match_support_one_to_one,
    read_yolo_labels,
    suppress_with_trace,
)


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "mushroom_detector"
FIXTURE_IMAGE = FIXTURE_DIR / "1673734178838.jpg"
FIXTURE_LABELS = FIXTURE_DIR / "1673734178838.txt"
FIXTURE_SHA256 = "97d7a0e1ef04b9d0e8ca5df6680e6c25a832191e055029513d8c287e12f6adfc"


def test_oyster_detector_evaluation_fixture_is_present_and_labeled() -> None:
    with Image.open(FIXTURE_IMAGE) as image:
        assert image.size == (1920, 1080)
        ground_truth = read_yolo_labels(FIXTURE_LABELS, image.width, image.height)

    assert len(ground_truth) == 22
    assert hashlib.sha256(FIXTURE_IMAGE.read_bytes()).hexdigest() == FIXTURE_SHA256


@pytest.mark.skipif(
    not dashboard.MODEL_PATH.is_file() or not dashboard.BACKGROUND_MODEL_PATH.is_file(),
    reason="Local production detector checkpoints are required for the inference regression",
)
def test_oyster_fixture_produces_a_valid_center_cluster_detection() -> None:
    with Image.open(FIXTURE_IMAGE) as source:
        image = source.convert("RGB")
    ground_truth = read_yolo_labels(FIXTURE_LABELS, image.width, image.height)
    center_clusters = [
        item for item in ground_truth
        if 1200 <= (item["box"][0] + item["box"][2]) / 2 <= 1400
        and 330 <= (item["box"][1] + item["box"][3]) / 2 <= 500
    ]

    detections = dashboard._mushroom_detection_analysis(image)["detections"]

    assert center_clusters
    assert detections
    assert max(
        dashboard._box_iou(detection["box"], cluster["box"])
        for detection in detections
        for cluster in center_clusters
    ) >= 0.5


def test_global_nms_removes_exact_and_high_overlap_duplicates_but_keeps_nearby_clusters() -> None:
    detections = [
        {"candidate_id": "exact-high", "confidence": 0.95, "box": [10, 10, 110, 110], "crop_id": 0},
        {"candidate_id": "exact-low", "confidence": 0.80, "box": [10, 10, 110, 110], "crop_id": 1},
        {"candidate_id": "overlap", "confidence": 0.70, "box": [15, 12, 115, 112], "crop_id": 1},
        {"candidate_id": "nearby", "confidence": 0.65, "box": [72, 10, 172, 110], "crop_id": 2},
        {"candidate_id": "separate", "confidence": 0.60, "box": [200, 10, 300, 110], "crop_id": 3},
    ]

    survivors, removed = suppress_with_trace(detections)

    survivor_ids = {item["candidate_id"] for item in survivors}
    removed_ids = {item["candidate_id"] for item in removed}
    assert survivor_ids == {"exact-high", "nearby", "separate"}
    assert removed_ids == {"exact-low", "overlap"}
    assert all(item["removed_by_nms"] for item in removed)
    assert all(item["suppression_iou"] >= 0.35 for item in removed)


def test_support_diagnostics_compare_reuse_with_one_to_one_matching() -> None:
    primary = [
        {
            "detection_id": "p1",
            "confidence": 0.8,
            "box": [0, 0, 100, 100],
            "crop_id": 0,
        },
        {
            "detection_id": "p2",
            "confidence": 0.7,
            "box": [5, 0, 105, 100],
            "crop_id": 1,
        },
    ]
    support = [{
        "detection_id": "s1",
        "confidence": 0.75,
        "box": [2, 0, 102, 100],
        "crop_id": 0,
    }]

    reused, reused_trace = match_support_current(primary, support)
    unique, unique_trace = match_support_one_to_one(primary, support)

    assert len(reused) == 2
    assert [item["support_id"] for item in reused] == ["s1", "s1"]
    assert sum(item["status"] == "matched" for item in reused_trace) == 2
    assert len(unique) == 1
    assert sum(item["status"] == "matched" for item in unique_trace) == 1


def test_detection_metrics_count_unmatched_predictions_and_ground_truth() -> None:
    ground_truth = [
        {"ground_truth_id": "gt-1", "box": [0, 0, 100, 100]},
        {"ground_truth_id": "gt-2", "box": [200, 0, 300, 100]},
    ]
    predictions = [
        {"candidate_id": "det-1", "confidence": 0.9, "box": [0, 0, 100, 100]},
        {"candidate_id": "det-fp", "confidence": 0.8, "box": [400, 0, 500, 100]},
    ]

    result = evaluate_predictions(predictions, ground_truth, iou_threshold=0.5)

    assert result["ground_truth_count"] == 2
    assert result["prediction_count"] == 2
    assert result["true_positives"] == 1
    assert result["false_positives"] == 1
    assert result["false_negatives"] == 1
    assert result["precision"] == 0.5
    assert result["recall"] == 0.5
    assert result["f1"] == 0.5
    assert result["average_iou_matched"] == 1.0


def test_confidence_summary_reports_nearest_rank_p90() -> None:
    detections = [{"confidence": value} for value in (0.1, 0.4, 0.7, 0.9)]

    assert confidence_summary(detections) == {
        "count": 4,
        "min": 0.1,
        "median": 0.55,
        "p90": 0.9,
        "max": 0.9,
    }
    assert confidence_summary([]) == {
        "count": 0,
        "min": None,
        "median": None,
        "p90": None,
        "max": None,
    }
