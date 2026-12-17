"""Compare detector false positives and false negatives on a labeled YOLO split."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml
from PIL import Image
from ultralytics import YOLO

IMAGE_EXTENSIONS = {".bmp", ".jpeg", ".jpg", ".png", ".webp"}


def box_iou(first: list[float], second: list[float]) -> float:
    x1 = max(first[0], second[0])
    y1 = max(first[1], second[1])
    x2 = min(first[2], second[2])
    y2 = min(first[3], second[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_first = max(0.0, first[2] - first[0]) * max(0.0, first[3] - first[1])
    area_second = max(0.0, second[2] - second[0]) * max(0.0, second[3] - second[1])
    union = area_first + area_second - intersection
    return intersection / union if union > 0 else 0.0


def match_boxes(
    predictions: list[dict[str, Any]],
    ground_truth: list[dict[str, Any]],
    *,
    iou_threshold: float,
) -> dict[str, Any]:
    pairs = []
    for prediction_index, prediction in enumerate(predictions):
        for target_index, target in enumerate(ground_truth):
            overlap = box_iou(prediction["box"], target["box"])
            if overlap >= iou_threshold:
                pairs.append((overlap, prediction_index, target_index))
    pairs.sort(reverse=True)
    used_predictions: set[int] = set()
    used_targets: set[int] = set()
    for _, prediction_index, target_index in pairs:
        if prediction_index not in used_predictions and target_index not in used_targets:
            used_predictions.add(prediction_index)
            used_targets.add(target_index)
    false_positives = [
        prediction for index, prediction in enumerate(predictions)
        if index not in used_predictions
    ]
    false_negatives = [
        target for index, target in enumerate(ground_truth)
        if index not in used_targets
    ]
    return {
        "true_positives": len(used_predictions),
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }


def _read_ground_truth(label_path: Path, width: int, height: int) -> list[dict[str, Any]]:
    boxes = []
    for line_number, line in enumerate(label_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 5:
            raise ValueError(f"{label_path}:{line_number} must contain five YOLO values")
        class_id = int(fields[0])
        if class_id != 0:
            raise ValueError(f"{label_path}:{line_number} has unexpected class {class_id}")
        x_center, y_center, box_width, box_height = map(float, fields[1:])
        boxes.append({
            "class_id": class_id,
            "box": [
                (x_center - box_width / 2) * width,
                (y_center - box_height / 2) * height,
                (x_center + box_width / 2) * width,
                (y_center + box_height / 2) * height,
            ],
        })
    return boxes


def _split_image_dir(data_yaml: Path, split: str) -> Path:
    config = yaml.safe_load(data_yaml.read_text(encoding="utf-8"))
    root_value = Path(str(config.get("path", data_yaml.parent)))
    root = root_value if root_value.is_absolute() else (data_yaml.parent / root_value).resolve()
    split_value = Path(str(config[split]))
    return split_value if split_value.is_absolute() else root / split_value


def evaluate_model(
    checkpoint: Path,
    image_dir: Path,
    *,
    confidence: float,
    iou_threshold: float,
    image_size: int,
    device: str,
) -> dict[str, Any]:
    model = YOLO(str(checkpoint))
    totals = {"images": 0, "ground_truth": 0, "true_positives": 0}
    false_positives = []
    false_negatives = []
    for image_path in sorted(
        path for path in image_dir.rglob("*")
        if path.is_file() and path.suffix.casefold() in IMAGE_EXTENSIONS
    ):
        label_path = image_path.parent.parent.parent / "labels" / image_dir.name / f"{image_path.stem}.txt"
        if not label_path.is_file():
            raise FileNotFoundError(f"Missing label for evaluation image: {label_path}")
        with Image.open(image_path) as image:
            width, height = image.size
        ground_truth = _read_ground_truth(label_path, width, height)
        result = model.predict(
            source=str(image_path),
            imgsz=image_size,
            conf=confidence,
            device=device,
            verbose=False,
            save=False,
        )[0]
        predictions = [
            {
                "class_id": int(class_id),
                "confidence": float(score),
                "box": [float(value) for value in coordinates],
            }
            for coordinates, score, class_id in zip(
                result.boxes.xyxy.cpu().tolist(),
                result.boxes.conf.cpu().tolist(),
                result.boxes.cls.cpu().tolist(),
            )
        ]
        matched = match_boxes(predictions, ground_truth, iou_threshold=iou_threshold)
        totals["images"] += 1
        totals["ground_truth"] += len(ground_truth)
        totals["true_positives"] += matched["true_positives"]
        false_positives.extend(
            {"image": image_path.name, **prediction}
            for prediction in matched["false_positives"]
        )
        false_negatives.extend(
            {"image": image_path.name, **target}
            for target in matched["false_negatives"]
        )
    precision = (
        totals["true_positives"] / (totals["true_positives"] + len(false_positives))
        if totals["true_positives"] + len(false_positives) else 0.0
    )
    recall = (
        totals["true_positives"] / totals["ground_truth"]
        if totals["ground_truth"] else 0.0
    )
    return {
        **totals,
        "false_positive_count": len(false_positives),
        "false_negative_count": len(false_negatives),
        "precision_at_configured_confidence": precision,
        "recall_at_configured_confidence": recall,
        "false_positive_examples": false_positives,
        "false_negative_examples": false_negatives,
        "warning": "Unmatched detections are relative to source annotations, not visually verified errors.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--split", choices=("val", "test"), default="test")
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--iou", type=float, default=0.5)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="0")
    args = parser.parse_args()
    if not 0 < args.confidence < 1 or not 0 < args.iou <= 1 or args.imgsz <= 0:
        raise SystemExit("confidence and IoU must be within (0, 1]; image size must be positive")
    image_dir = _split_image_dir(args.data, args.split)
    report = {
        "dataset": str(args.data.resolve()),
        "split": args.split,
        "matching_iou_threshold": args.iou,
        "prediction_confidence_threshold": args.confidence,
        "image_size": args.imgsz,
        "false_positive_categories": "NOT MEASURED; manual review of unmatched examples is required",
        "baseline": evaluate_model(
            args.baseline, image_dir, confidence=args.confidence, iou_threshold=args.iou,
            image_size=args.imgsz, device=args.device,
        ),
        "candidate": evaluate_model(
            args.candidate, image_dir, confidence=args.confidence, iou_threshold=args.iou,
            image_size=args.imgsz, device=args.device,
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "split": args.split,
        "baseline": {key: value for key, value in report["baseline"].items() if not key.endswith("_examples")},
        "candidate": {key: value for key, value in report["candidate"].items() if not key.endswith("_examples")},
        "report": str(args.output.resolve()),
    }, indent=2))


if __name__ == "__main__":
    main()
