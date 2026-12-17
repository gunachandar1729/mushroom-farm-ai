"""Evaluate production mushroom detection against one labeled YOLO image.

This is an offline diagnostic tool. It reports current and one-to-one support
matching without changing production inference or detector thresholds.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import median
from typing import Any

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.api import dashboard


def read_yolo_labels(path: Path, image_width: int, image_height: int) -> list[dict[str, Any]]:
    boxes = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 5:
            raise ValueError(f"{path}:{line_number} must contain class_id x_center y_center width height")
        try:
            class_id = int(fields[0])
            x_center, y_center, width, height = map(float, fields[1:])
        except ValueError as error:
            raise ValueError(f"{path}:{line_number} contains invalid numeric values") from error
        if class_id != 0:
            raise ValueError(f"{path}:{line_number} uses class {class_id}; expected one-class mushroom labels")
        if not all(0 <= value <= 1 for value in (x_center, y_center, width, height)):
            raise ValueError(f"{path}:{line_number} coordinates must be in [0, 1]")
        if width <= 0 or height <= 0:
            raise ValueError(f"{path}:{line_number} box dimensions must be positive")
        boxes.append({
            "ground_truth_id": f"gt-{len(boxes) + 1:03}",
            "box": [
                (x_center - width / 2) * image_width,
                (y_center - height / 2) * image_height,
                (x_center + width / 2) * image_width,
                (y_center + height / 2) * image_height,
            ],
        })
    return boxes


def traced_model_detections(
    model: Any,
    views: list[tuple[Any, int, int]],
    confidence_threshold: float,
    model_name: str,
) -> list[dict[str, Any]]:
    detections = []
    for crop_id, (view, offset_x, offset_y) in enumerate(views):
        prediction = model(
            source=view,
            imgsz=640,
            conf=confidence_threshold,
            verbose=False,
        )[0]
        for detection in dashboard._detections(prediction):
            x1, y1, x2, y2 = detection["box"]
            detections.append({
                **detection,
                "detection_id": f"{model_name}-{len(detections) + 1:04}",
                "model": model_name,
                "crop_id": crop_id,
                "crop_offset": [offset_x, offset_y],
                "box": [
                    round(x1 + offset_x, 2),
                    round(y1 + offset_y, 2),
                    round(x2 + offset_x, 2),
                    round(y2 + offset_y, 2),
                ],
            })
    return detections


def _is_eligible(primary: dict[str, Any], support: dict[str, Any]) -> tuple[bool, float]:
    iou = dashboard._box_iou(primary["box"], support["box"])
    return (
        primary["confidence"] >= dashboard.MUSHROOM_AGREEMENT_THRESHOLD
        and support["confidence"] >= dashboard.MUSHROOM_AGREEMENT_THRESHOLD
        and iou >= 0.2,
        iou,
    )


def match_support_current(
    primary_detections: list[dict[str, Any]],
    support_detections: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    agreed = []
    trace = []
    for primary in primary_detections:
        if primary["confidence"] < dashboard.MUSHROOM_AGREEMENT_THRESHOLD:
            trace.append({
                "primary_id": primary["detection_id"],
                "primary_crop_id": primary["crop_id"],
                "status": "rejected",
                "reason": "primary_confidence_below_agreement_threshold",
            })
            continue
        support = max(
            support_detections,
            key=lambda candidate: dashboard._box_iou(primary["box"], candidate["box"]),
            default=None,
        )
        if support is None:
            trace.append({
                "primary_id": primary["detection_id"],
                "primary_crop_id": primary["crop_id"],
                "status": "rejected",
                "reason": "no_support_model_overlap",
            })
            continue
        eligible, iou = _is_eligible(primary, support)
        if support["confidence"] < dashboard.MUSHROOM_AGREEMENT_THRESHOLD:
            reason = "support_confidence_below_agreement_threshold"
        elif iou < 0.2:
            reason = "model_boxes_disagree"
        else:
            reason = None
        if not eligible:
            trace.append({
                "primary_id": primary["detection_id"],
                "primary_crop_id": primary["crop_id"],
                "support_id": support["detection_id"],
                "support_crop_id": support["crop_id"],
                "support_iou": round(iou, 4),
                "status": "rejected",
                "reason": reason,
            })
            continue
        agreed.append({
            "candidate_id": f"current-{len(agreed) + 1:04}",
            "confidence": min(primary["confidence"], support["confidence"]),
            "box": [
                round((first + second) / 2, 2)
                for first, second in zip(primary["box"], support["box"])
            ],
            "primary_id": primary["detection_id"],
            "support_id": support["detection_id"],
            "crop_id": primary["crop_id"],
            "support_crop_id": support["crop_id"],
            "support_iou": round(iou, 4),
        })
        trace.append({
            "primary_id": primary["detection_id"],
            "primary_crop_id": primary["crop_id"],
            "support_id": support["detection_id"],
            "support_crop_id": support["crop_id"],
            "support_iou": round(iou, 4),
            "status": "matched",
            "support_reused_allowed": True,
        })
    return agreed, trace


def match_support_one_to_one(
    primary_detections: list[dict[str, Any]],
    support_detections: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    eligible_pairs = []
    for primary in primary_detections:
        if primary["confidence"] < dashboard.MUSHROOM_AGREEMENT_THRESHOLD:
            continue
        for support in support_detections:
            if support["confidence"] < dashboard.MUSHROOM_AGREEMENT_THRESHOLD:
                continue
            iou = dashboard._box_iou(primary["box"], support["box"])
            if iou >= 0.2:
                eligible_pairs.append((iou, min(primary["confidence"], support["confidence"]), primary, support))
    eligible_pairs.sort(key=lambda pair: (pair[0], pair[1]), reverse=True)
    used_primary: set[str] = set()
    used_support: set[str] = set()
    matches = []
    for iou, confidence, primary, support in eligible_pairs:
        if primary["detection_id"] in used_primary or support["detection_id"] in used_support:
            continue
        used_primary.add(primary["detection_id"])
        used_support.add(support["detection_id"])
        matches.append({
            "candidate_id": f"one-to-one-{len(matches) + 1:04}",
            "confidence": confidence,
            "box": [
                round((first + second) / 2, 2)
                for first, second in zip(primary["box"], support["box"])
            ],
            "primary_id": primary["detection_id"],
            "support_id": support["detection_id"],
            "crop_id": primary["crop_id"],
            "support_crop_id": support["crop_id"],
            "support_iou": round(iou, 4),
        })
    trace = [
        {
            "primary_id": primary["detection_id"],
            "primary_crop_id": primary["crop_id"],
            "status": "matched" if primary["detection_id"] in used_primary else "unmatched",
            "support_id": next(
                (match["support_id"] for match in matches if match["primary_id"] == primary["detection_id"]),
                None,
            ),
            "support_reused_allowed": False,
        }
        for primary in primary_detections
    ]
    return matches, trace


def suppress_with_trace(
    detections: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    selected = []
    removed = []
    for detection in sorted(detections, key=lambda item: item["confidence"], reverse=True):
        suppressor = next(
            (
                (existing, dashboard._box_iou(detection["box"], existing["box"]))
                for existing in selected
                if dashboard._box_iou(detection["box"], existing["box"]) >= 0.35
            ),
            None,
        )
        if suppressor is None:
            selected.append(detection)
        else:
            existing, iou = suppressor
            removed.append({
                **detection,
                "removed_by_nms": True,
                "suppressed_by": existing["candidate_id"],
                "suppression_iou": round(iou, 4),
            })
    return selected, removed


def evaluate_predictions(
    predictions: list[dict[str, Any]],
    ground_truth: list[dict[str, Any]],
    iou_threshold: float,
) -> dict[str, Any]:
    available_truth = {item["ground_truth_id"]: item for item in ground_truth}
    matched = []
    unmatched_predictions = []
    prediction_assignments = []
    for prediction in sorted(predictions, key=lambda item: item["confidence"], reverse=True):
        best_truth = max(
            available_truth.values(),
            key=lambda item: dashboard._box_iou(prediction["box"], item["box"]),
            default=None,
        )
        iou = dashboard._box_iou(prediction["box"], best_truth["box"]) if best_truth else 0.0
        if best_truth is not None and iou >= iou_threshold:
            del available_truth[best_truth["ground_truth_id"]]
            matched.append(iou)
            prediction_assignments.append({
                "prediction_id": prediction["candidate_id"],
                "matched_ground_truth_id": best_truth["ground_truth_id"],
                "iou": round(iou, 4),
                "status": "true_positive",
            })
        else:
            unmatched_predictions.append(prediction)
            prediction_assignments.append({
                "prediction_id": prediction["candidate_id"],
                "matched_ground_truth_id": None,
                "iou": round(iou, 4),
                "status": "false_positive",
            })
    tp = len(matched)
    fp = len(unmatched_predictions)
    fn = len(available_truth)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "iou_threshold": iou_threshold,
        "ground_truth_count": len(ground_truth),
        "prediction_count": len(predictions),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "average_iou_matched": sum(matched) / len(matched) if matched else None,
        "unmatched_prediction_count": fp,
        "unmatched_ground_truth_count": fn,
        "prediction_assignments": prediction_assignments,
    }


def confidence_summary(detections: list[dict[str, Any]]) -> dict[str, Any]:
    confidences = sorted(item["confidence"] for item in detections)
    if not confidences:
        return {"count": 0, "min": None, "median": None, "p90": None, "max": None}
    return {
        "count": len(confidences),
        "min": confidences[0],
        "median": median(confidences),
        "p90": confidences[math.ceil(0.9 * len(confidences)) - 1],
        "max": confidences[-1],
    }


def evaluate_strategy(
    name: str,
    candidates: list[dict[str, Any]],
    ground_truth: list[dict[str, Any]],
    scene_objects: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    nms_selected, nms_removed = suppress_with_trace(candidates)
    scene_survivors, scene_rejected = dashboard._filter_scene_object_overlaps(
        [
            {
                "confidence": item["confidence"],
                "source": "primary+support",
                "box": item["box"],
                "candidate_id": item["candidate_id"],
                "crop_id": item["crop_id"],
            }
            for item in nms_selected
        ],
        scene_objects,
    )
    final_predictions = [
        {
            "candidate_id": item["candidate_id"],
            "confidence": item["confidence"],
            "box": item["box"],
            "crop_id": item["crop_id"],
        }
        for item in scene_survivors
    ]
    return ({
        "strategy": name,
        "candidate_count_before_nms": len(candidates),
        "global_nms_iou_threshold": 0.35,
        "nms_removed_count": len(nms_removed),
        "scene_filtered_count": len(scene_rejected),
        "prediction_count_after_filters": len(final_predictions),
        "metrics": {
            f"iou_{threshold:.2f}": evaluate_predictions(final_predictions, ground_truth, threshold)
            for threshold in (0.3, 0.5)
        },
    }, {
        "candidates_before_nms": candidates,
        "nms_survivors": nms_selected,
        "nms_removed": nms_removed,
        "scene_rejected": scene_rejected,
        "final_predictions": final_predictions,
    })


def build_report(image_path: Path, label_path: Path) -> dict[str, Any]:
    image = Image.open(image_path).convert("RGB")
    ground_truth = read_yolo_labels(label_path, image.width, image.height)
    views = dashboard._mushroom_search_views(image)
    primary = traced_model_detections(
        dashboard._load_detector(),
        views,
        dashboard.MUSHROOM_SUPPORT_THRESHOLD,
        "primary",
    )
    support = traced_model_detections(
        dashboard._load_background_detector(),
        views,
        dashboard.MUSHROOM_SUPPORT_MODEL_THRESHOLD,
        "support",
    )
    current_candidates, current_trace = match_support_current(primary, support)
    one_to_one_candidates, one_to_one_trace = match_support_one_to_one(primary, support)
    scene_objects = dashboard._general_detections(image)
    current_summary, current_details = evaluate_strategy(
        "current_support_reuse_allowed",
        current_candidates,
        ground_truth,
        scene_objects,
    )
    one_to_one_summary, one_to_one_details = evaluate_strategy(
        "diagnostic_one_to_one_support",
        one_to_one_candidates,
        ground_truth,
        scene_objects,
    )
    crop_summary = []
    for crop_id, (view, left, top) in enumerate(views):
        crop_summary.append({
            "crop_id": crop_id,
            "size": list(view.size),
            "offset": [left, top],
            "primary_raw_count": sum(item["crop_id"] == crop_id for item in primary),
            "support_raw_count": sum(item["crop_id"] == crop_id for item in support),
        })
    reuse_counts = Counter(
        item["support_id"]
        for item in current_trace
        if item.get("status") == "matched"
    )
    return {
        "image": str(image_path.resolve()),
        "annotation": str(label_path.resolve()),
        "image_dimensions": {"width": image.width, "height": image.height},
        "ground_truth_count": len(ground_truth),
        "crop_count": len(views),
        "crops": crop_summary,
        "thresholds": {
            "primary": dashboard.MUSHROOM_SUPPORT_THRESHOLD,
            "support": dashboard.MUSHROOM_SUPPORT_MODEL_THRESHOLD,
            "agreement": dashboard.MUSHROOM_AGREEMENT_THRESHOLD,
            "support_iou": 0.2,
            "global_nms_iou": 0.35,
            "scene_object_confidence": dashboard.SCENE_OBJECT_CONFIDENCE_THRESHOLD,
            "person_suppression": dashboard.PERSON_SUPPRESSION_CONFIDENCE_THRESHOLD,
        },
        "model_counts": {
            "primary_raw": len(primary),
            "support_raw": len(support),
            "current_support_agreement_outcomes": dict(Counter(
                item.get("reason", "matched") for item in current_trace
            )),
            "support_detection_reuse": {
                detection_id: count for detection_id, count in reuse_counts.items() if count > 1
            },
            "one_to_one_matched_primary": sum(
                item["status"] == "matched" for item in one_to_one_trace
            ),
        },
        "confidence_distribution": {
            "primary_raw": confidence_summary(primary),
            "support_raw": confidence_summary(support),
            "current_before_nms": confidence_summary(current_candidates),
            "current_after_filters": confidence_summary(current_details["final_predictions"]),
            "one_to_one_after_filters": confidence_summary(one_to_one_details["final_predictions"]),
        },
        "strategies": [current_summary, one_to_one_summary],
        "diagnostics": {
            "ground_truth": ground_truth,
            "primary_raw": primary,
            "support_raw": support,
            "support_matches_current": current_trace,
            "support_matches_one_to_one": one_to_one_trace,
            "current": current_details,
            "one_to_one": one_to_one_details,
            "scene_objects": scene_objects,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True, help="YOLO .txt annotation paired with the image")
    parser.add_argument("--output", type=Path, required=True, help="Write the diagnostic report to this JSON path")
    args = parser.parse_args()
    if not args.image.is_file() or not args.labels.is_file():
        raise SystemExit("Image and annotation files must both exist")
    report = build_report(args.image, args.labels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summaries = []
    for strategy in report["strategies"]:
        summaries.append({
            "strategy": strategy["strategy"],
            "candidate_count_before_nms": strategy["candidate_count_before_nms"],
            "nms_removed_count": strategy["nms_removed_count"],
            "scene_filtered_count": strategy["scene_filtered_count"],
            "prediction_count_after_filters": strategy["prediction_count_after_filters"],
            "metrics": {
                threshold: {
                    key: value
                    for key, value in metrics.items()
                    if key != "prediction_assignments"
                }
                for threshold, metrics in strategy["metrics"].items()
            },
        })
    print(json.dumps({
        "image": Path(report["image"]).name,
        "image_dimensions": report["image_dimensions"],
        "ground_truth_count": report["ground_truth_count"],
        "crop_count": report["crop_count"],
        "model_counts": report["model_counts"],
        "confidence_distribution": report["confidence_distribution"],
        "strategies": summaries,
        "report": str(args.output.resolve()),
    }, indent=2))


if __name__ == "__main__":
    main()
