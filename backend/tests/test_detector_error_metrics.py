from scripts.evaluate_detector_errors import match_boxes


def test_match_boxes_reports_unmatched_predictions_and_annotations() -> None:
    result = match_boxes(
        [
            {"box": [0, 0, 10, 10], "confidence": 0.9},
            {"box": [30, 30, 40, 40], "confidence": 0.8},
        ],
        [
            {"box": [1, 1, 9, 9]},
            {"box": [60, 60, 70, 70]},
        ],
        iou_threshold=0.5,
    )

    assert result["true_positives"] == 1
    assert len(result["false_positives"]) == 1
    assert len(result["false_negatives"]) == 1
