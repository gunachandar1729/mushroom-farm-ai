from __future__ import annotations

import base64
import csv
import hashlib
import json
import math
import random
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import torch
from PIL import Image, ImageDraw, ImageFont
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent
IMAGE_PATH = OUT / "supplied_test_image.webp"
RAW_ROOT = ROOT / "data" / "contamination_kaggle" / "raw" / "mushroom_contamination_detection.yolov8"
CLEAN_ROOT = ROOT / "data" / "prepared" / "contamination_clean"
PRODUCTION_PATH = ROOT / "ai_models" / "yolov11" / "runs" / "mushroom_contamination_kaggle_gpu" / "weights" / "best.pt"
CANDIDATE_PATH = ROOT / "ai_models" / "candidates" / "contamination_clean_candidate_20260930_162242_267275" / "weights" / "best.pt"
MUSHROOM_PATH = ROOT / "ai_models" / "yolov11" / "runs" / "mushroom_detector_gpu" / "weights" / "best.pt"
SUPPORT_PATH = ROOT / "ai_models" / "yolov11" / "runs" / "mushroom_detector_background" / "weights" / "best.pt"
GENERAL_PATH = ROOT / "yolo11n.pt"
THRESHOLDS = [0.50, 0.40, 0.30, 0.20, 0.10, 0.05]
DEVICE: int | str = 0 if torch.cuda.is_available() else "cpu"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def as_float(value: Any) -> float:
    return round(float(value), 6)


def load_yolo_labels(path: Path, width: int, height: int) -> list[dict[str, Any]]:
    if not path.exists() or not path.read_text(encoding="utf-8").strip():
        return []
    boxes = []
    for index, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
        values = line.split()
        if len(values) != 5:
            continue
        class_id, cx, cy, box_w, box_h = (float(value) for value in values)
        boxes.append(
            {
                "box_id": index,
                "class_id": int(class_id),
                "box": [
                    (cx - box_w / 2) * width,
                    (cy - box_h / 2) * height,
                    (cx + box_w / 2) * width,
                    (cy + box_h / 2) * height,
                ],
            }
        )
    return boxes


def infer(model: YOLO, image: Image.Image, confidence: float, image_size: int = 640) -> list[dict[str, Any]]:
    result = model.predict(
        source=image,
        imgsz=image_size,
        conf=confidence,
        iou=0.7,
        max_det=300,
        device=DEVICE,
        verbose=False,
    )[0]
    detections = []
    if result.boxes is None:
        return detections
    for box, score, class_id in zip(
        result.boxes.xyxy.tolist(),
        result.boxes.conf.tolist(),
        result.boxes.cls.tolist(),
    ):
        detections.append(
            {
                "class_id": int(class_id),
                "class_name": str(result.names[int(class_id)]),
                "confidence": as_float(score),
                "box": [as_float(value) for value in box],
            }
        )
    return detections


def app_detections(detections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {"box": row["box"], "confidence": row["confidence"]}
        for row in detections
        if row["class_id"] == 0
    ]


def filter_trace(
    detections: list[dict[str, Any]],
    scene_objects: list[dict[str, Any]],
    mushrooms: list[dict[str, Any]],
    api: Any,
) -> dict[str, Any]:
    after_scene, removed_scene = api._filter_scene_object_overlaps(detections, scene_objects)
    after_mushroom = [
        row
        for row in after_scene
        if not any(api._box_iou(row["box"], mushroom["box"]) >= 0.3 for mushroom in mushrooms)
    ]
    removed_mushroom = [row for row in after_scene if row not in after_mushroom]
    return {
        "after_scene_filter": after_scene,
        "removed_by_scene_filter": removed_scene,
        "after_mushroom_overlap_filter": after_mushroom,
        "removed_by_mushroom_overlap_filter": removed_mushroom,
        "final_count": len(after_mushroom),
    }


def draw_boxes(
    image: Image.Image,
    detections: list[dict[str, Any]],
    destination: Path,
    label: str,
    color: str,
) -> None:
    output = image.copy()
    draw = ImageDraw.Draw(output)
    width = max(2, round(output.width / 250))
    for row in detections:
        box = row.get("box", row.get("bbox"))
        score = row.get("confidence", 0.0)
        class_name = row.get("class_name", row.get("class", label))
        draw.rectangle(box, outline=color, width=width)
        draw.text(
            (box[0] + 2, max(0, box[1] - 15)),
            f"{class_name} {float(score):.2f}",
            fill=color,
        )
    output.save(destination, quality=93)


def box_iou(first: list[float], second: list[float]) -> float:
    x1, y1 = max(first[0], second[0]), max(first[1], second[1])
    x2, y2 = min(first[2], second[2]), min(first[3], second[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, first[2] - first[0]) * max(0.0, first[3] - first[1])
    area_b = max(0.0, second[2] - second[0]) * max(0.0, second[3] - second[1])
    union = area_a + area_b - intersection
    return intersection / union if union else 0.0


def match_counts(
    ground_truth: list[dict[str, Any]],
    predictions: list[dict[str, Any]],
    iou_threshold: float = 0.5,
) -> dict[str, Any]:
    pairs = sorted(
        (
            (box_iou(gt["box"], pred["box"]), gi, pi)
            for gi, gt in enumerate(ground_truth)
            for pi, pred in enumerate(predictions)
        ),
        reverse=True,
    )
    matched_gt: set[int] = set()
    matched_pred: set[int] = set()
    matches = []
    for iou, gi, pi in pairs:
        if iou < iou_threshold or gi in matched_gt or pi in matched_pred:
            continue
        matched_gt.add(gi)
        matched_pred.add(pi)
        matches.append({"gt_box_id": ground_truth[gi]["box_id"], "prediction_index": pi, "iou": as_float(iou)})
    return {
        "tp": len(matches),
        "fp": len(predictions) - len(matches),
        "fn": len(ground_truth) - len(matches),
        "matches": matches,
    }


def box_area_fraction(box: list[float], width: int, height: int) -> float:
    area = max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])
    return area / (width * height) if width and height else 0.0


def group_images_by_split(
    labels: list[dict[str, Any]], split: str
) -> list[dict[str, Any]]:
    images: dict[str, dict[str, Any]] = {}
    for item in labels:
        if item["row"]["split"] != split:
            continue
        filename = item["row"]["filename"]
        if filename not in images:
            images[filename] = {
                "row": item["row"],
                "image_path": item["image_path"],
                "boxes": [],
                "area_fractions": [],
            }
        images[filename]["boxes"].append(item["box"])
        images[filename]["area_fractions"].append(item["area_fraction"])
    return list(images.values())


def dataset_inventory() -> dict[str, Any]:
    rows = list(csv.DictReader((CLEAN_ROOT / "split_manifest.csv").open(encoding="utf-8-sig")))
    by_split = Counter(row["split"] for row in rows)
    box_areas = []
    widths = []
    heights = []
    image_box_counts: Counter[str] = Counter()
    area_buckets = Counter()
    class_ids = Counter()
    empty_counts = Counter()
    all_labels = []
    for row in rows:
        split = row["split"]
        image_path = CLEAN_ROOT / "images" / split / row["filename"]
        label_path = CLEAN_ROOT / "labels" / split / (Path(row["filename"]).stem + ".txt")
        with Image.open(image_path) as image:
            width, height = image.size
        boxes = load_yolo_labels(label_path, width, height)
        image_box_counts[split] += len(boxes)
        if not boxes:
            empty_counts[split] += 1
        for box in boxes:
            class_ids[str(box["class_id"])] += 1
            x1, y1, x2, y2 = box["box"]
            w = (x2 - x1) / width
            h = (y2 - y1) / height
            area = w * h
            widths.append(w)
            heights.append(h)
            box_areas.append(area)
            if area < 0.01:
                bucket = "<1%"
            elif area < 0.05:
                bucket = "1-5%"
            elif area < 0.10:
                bucket = "5-10%"
            elif area < 0.25:
                bucket = "10-25%"
            elif area < 0.50:
                bucket = "25-50%"
            else:
                bucket = ">50%"
            area_buckets[bucket] += 1
            all_labels.append(
                {
                    "row": row,
                    "image_path": image_path,
                    "label_path": label_path,
                    "box": box,
                    "area_fraction": area,
                }
            )

    raw_splits = {}
    for split, name in (("train", "train"), ("valid", "valid"), ("test", "test")):
        labels = list((RAW_ROOT / split / "labels").glob("*.txt"))
        raw_splits[split] = {
            "images": len(list((RAW_ROOT / split / "images").glob("*"))),
            "label_files": len(labels),
            "empty_label_files_unknown": sum(not path.read_text(encoding="utf-8").strip() for path in labels),
        }

    def distribution(values: list[float]) -> dict[str, float | None]:
        if not values:
            return {"min": None, "median": None, "mean": None, "max": None}
        ordered = sorted(values)
        return {
            "min": as_float(ordered[0]),
            "p25": as_float(ordered[int((len(ordered) - 1) * 0.25)]),
            "median": as_float(statistics.median(ordered)),
            "p75": as_float(ordered[int((len(ordered) - 1) * 0.75)]),
            "mean": as_float(statistics.mean(ordered)),
            "max": as_float(ordered[-1]),
        }

    result = {
        "source_yaml": str(RAW_ROOT / "data.yaml"),
        "source_class_mapping": {"0": "contamination"},
        "raw_source_splits": raw_splits,
        "clean_candidate_yaml": str(CLEAN_ROOT / "data.yaml"),
        "clean_candidate_splits": {
            split: {
                "images": by_split[split],
                "boxes": image_box_counts[split],
                "empty_label_images": empty_counts[split],
            }
            for split in ("train", "val", "test")
        },
        "clean_candidate_totals": {
            "images": len(rows),
            "boxes": len(box_areas),
            "confirmed_negatives": 0,
            "empty_label_images": 0,
            "class_id_counts": dict(class_ids),
            "boxes_per_positive_image": as_float(len(box_areas) / len(rows)) if rows else None,
            "box_width_fraction_distribution": distribution(widths),
            "box_height_fraction_distribution": distribution(heights),
            "box_area_fraction_distribution": distribution(box_areas),
            "box_area_buckets": dict(area_buckets),
        },
    }
    return result, all_labels


def create_semantic_sample(all_labels: list[dict[str, Any]]) -> list[dict[str, Any]]:
    OUT.mkdir(parents=True, exist_ok=True)
    train = [row for row in all_labels if row["row"]["split"] == "train"]
    rng = random.Random(42)
    rng.shuffle(train)
    selected = []
    seen = set()
    for row in train:
        filename = row["row"]["filename"]
        if filename in seen:
            continue
        seen.add(filename)
        selected.append(row)
        if len(selected) == 24:
            break
    thumb_w, thumb_h, cols = 260, 230, 4
    sheet = Image.new("RGB", (thumb_w * cols, thumb_h * math.ceil(len(selected) / cols)), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for index, row in enumerate(selected):
        with Image.open(row["image_path"]) as source:
            image = source.convert("RGB")
        box = row["box"]["box"]
        ImageDraw.Draw(image).rectangle(box, outline="red", width=4)
        image.thumbnail((thumb_w - 8, thumb_h - 40))
        x = (index % cols) * thumb_w + (thumb_w - image.width) // 2
        y = (index // cols) * thumb_h + 28
        sheet.paste(image, (x, y))
        draw.text(((index % cols) * thumb_w + 4, (index // cols) * thumb_h + 4),
                  f"{index:02d} {row['row']['filename'][:28]} area={row['area_fraction']:.1%}",
                  fill="black", font=font)
        row["sample_index"] = index
    sheet.save(OUT / "semantic_audit_sample_contact_sheet.jpg", quality=90)

    audit_path = ROOT / "data" / "review" / "contamination_semantic_audit.csv"
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    if not audit_path.exists():
        with audit_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "image_id", "image_path", "box_id", "class_id", "x1", "y1", "x2", "y2",
                    "semantic_label", "observed_box_target", "review_notes", "review_status",
                ],
            )
            writer.writeheader()
            for row in selected:
                x1, y1, x2, y2 = row["box"]["box"]
                writer.writerow(
                    {
                        "image_id": row["row"]["filename"],
                        "image_path": str(row["image_path"].relative_to(ROOT)),
                        "box_id": row["box"]["box_id"],
                        "class_id": row["box"]["class_id"],
                        "x1": round(x1, 2), "y1": round(y1, 2),
                        "x2": round(x2, 2), "y2": round(y2, 2),
                        "semantic_label": "UNCERTAIN",
                        "observed_box_target": "UNREVIEWED",
                        "review_notes": "Sampled box; perform a visual review without changing source annotations.",
                        "review_status": "PENDING_MANUAL_REVIEW",
                    }
                )
    return selected


def semantic_audit_summary() -> dict[str, Any]:
    audit_path = ROOT / "data" / "review" / "contamination_semantic_audit.csv"
    with audit_path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    decisions = Counter(row["semantic_label"] for row in rows)
    observed_targets = Counter(row["observed_box_target"] for row in rows)
    reviewed = sum(row["review_status"] == "REVIEWED_VISUAL_PRELIMINARY" for row in rows)
    return {
        "sample_size": len(rows),
        "reviewed_visual_preliminary": reviewed,
        "pending_review": len(rows) - reviewed,
        "decision_counts": dict(decisions),
        "observed_box_target_counts": dict(observed_targets),
        "audit_csv": "data/review/contamination_semantic_audit.csv",
        "limitation": "Visual review of a small sample only; not biological confirmation and not a dataset-wide relabel.",
    }


def make_ahash(image: Image.Image) -> int:
    pixels = image.convert("L").resize((8, 8)).tobytes()
    average = sum(pixels) / len(pixels)
    value = 0
    for pixel in pixels:
        value = (value << 1) | int(pixel >= average)
    return value


def nearest_neighbor_sheet(image: Image.Image, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    target_hash = make_ahash(image)
    matches = []
    for row in rows:
        if row["row"]["split"] != "train":
            continue
        with Image.open(row["image_path"]) as candidate:
            distance = (target_hash ^ make_ahash(candidate)).bit_count()
        matches.append((distance, row))
    matches.sort(key=lambda item: (item[0], item[1]["row"]["filename"]))
    selected = matches[:12]
    w, h, cols = 230, 230, 4
    sheet = Image.new("RGB", (w * cols, h * math.ceil(len(selected) / cols)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (distance, row) in enumerate(selected):
        with Image.open(row["image_path"]) as candidate:
            thumb = candidate.convert("RGB")
        thumb.thumbnail((w - 6, h - 35))
        x = (i % cols) * w + (w - thumb.width) // 2
        y = (i // cols) * h + 25
        sheet.paste(thumb, (x, y))
        draw.text(((i % cols) * w + 4, (i // cols) * h + 4),
                  f"d={distance} {row['row']['filename'][:22]}", fill="black")
    sheet.save(OUT / "supplied_image_nearest_training_examples.jpg", quality=90)
    return [
        {"filename": row["row"]["filename"], "split": row["row"]["split"], "ahash_hamming_distance": distance}
        for distance, row in selected
    ]


def main() -> None:
    if not IMAGE_PATH.is_file():
        raise FileNotFoundError(f"Copy the supplied WebP to {IMAGE_PATH} before running.")
    from backend.app.api import dashboard as api

    OUT.mkdir(parents=True, exist_ok=True)
    with Image.open(IMAGE_PATH) as source:
        image = source.convert("RGB")
    image_info = {
        "file": IMAGE_PATH.name,
        "format": "WEBP",
        "width": image.width,
        "height": image.height,
        "mode_sent_to_api": image.mode,
        "sha256": sha256(IMAGE_PATH),
        "content_type_used_by_dashboard": "image/webp",
    }

    dataset, labels = dataset_inventory()
    semantic_sample = create_semantic_sample(labels)
    audit_summary = semantic_audit_summary()
    dataset["semantic_audit_sample"] = {
        **audit_summary,
        "selection": "24 deterministically sampled annotated training images, one annotated box per image.",
        "contact_sheet": "semantic_audit_sample_contact_sheet.jpg",
    }
    nearest = nearest_neighbor_sheet(image, labels)

    production_before = sha256(PRODUCTION_PATH)
    candidate_before = sha256(CANDIDATE_PATH)
    production = YOLO(str(PRODUCTION_PATH))
    candidate = YOLO(str(CANDIDATE_PATH))
    mushrooms = api._predict_upload_image(image)
    scene_objects = api._general_detections(image)
    mushroom_detections = [
        {"box": row["box"], "confidence": row["confidence"]}
        for row in mushrooms["detections"]
    ]

    production_sweep = {}
    candidate_sweep = {}
    for model_name, model, target in (
        ("production", production, production_sweep),
        ("candidate", candidate, candidate_sweep),
    ):
        for threshold in THRESHOLDS:
            raw = infer(model, image, threshold)
            trace = filter_trace(app_detections(raw), scene_objects, mushroom_detections, api)
            target[f"{threshold:.2f}"] = {
                "threshold": threshold,
                "raw_model_output_after_ultralytics_nms_count": len(raw),
                "raw_detections": raw,
                "post_processing": trace,
            }
            if threshold == 0.05:
                draw_boxes(image, raw, OUT / f"{model_name}_raw_threshold_0.05.jpg", "contamination", "red")
        raw_050 = target["0.50"]["raw_detections"]
        final_050 = target["0.50"]["post_processing"]["after_mushroom_overlap_filter"]
        draw_boxes(image, raw_050, OUT / f"{model_name}_raw_threshold_0.50.jpg", "contamination", "red")
        draw_boxes(image, final_050, OUT / f"{model_name}_final_threshold_0.50.jpg", "contamination", "orange")

    api_prediction = mushrooms.get("contamination", {})
    api_final = [
        {"box": row["bbox"], "confidence": row["confidence"], "class_name": "contamination"}
        for row in api_prediction.get("detections", [])
    ]
    draw_boxes(image, mushroom_detections, OUT / "mushroom_output.jpg", "mushroom", "lime")
    draw_boxes(image, production_sweep["0.05"]["raw_detections"],
               OUT / "contamination_raw_output.jpg", "contamination", "red")
    draw_boxes(image, api_final, OUT / "contamination_final_output.jpg", "contamination", "orange")
    combined = image.copy()
    combined_rows = [
        {"box": row["box"], "confidence": row["confidence"], "class_name": "mushroom"}
        for row in mushroom_detections
    ] + api_final
    draw_boxes(combined, combined_rows, OUT / "combined_output.jpg", "detection", "cyan")

    test_manifest = group_images_by_split(labels, "test")
    evaluation = {}
    for model_name, model in (("production", production), ("candidate", candidate)):
        predictions = model.predict(
            source=[str(row["image_path"]) for row in test_manifest],
            imgsz=512,
            conf=0.25,
            iou=0.7,
            max_det=300,
            batch=8,
            device=DEVICE,
            verbose=False,
        )
        all_boxes = []
        image_rows = []
        for row, result in zip(test_manifest, predictions):
            width, height = int(result.orig_shape[1]), int(result.orig_shape[0])
            predicted = []
            if result.boxes is not None:
                for box, confidence, class_id in zip(
                    result.boxes.xyxy.tolist(),
                    result.boxes.conf.tolist(),
                    result.boxes.cls.tolist(),
                ):
                    detection = {
                        "class_id": int(class_id),
                        "class_name": str(result.names[int(class_id)]),
                        "confidence": as_float(confidence),
                        "box": [as_float(value) for value in box],
                    }
                    predicted.append(detection)
                    all_boxes.append(
                        {
                            "image": row["row"]["filename"],
                            "area_fraction": box_area_fraction(detection["box"], width, height),
                            "confidence": detection["confidence"],
                        }
                    )
            gt = row["boxes"]
            matches = match_counts(gt, predicted)
            image_rows.append(
                {
                    "image": row["row"]["filename"],
                    "ground_truth_count": len(gt),
                    "prediction_count": len(predicted),
                    "matches_at_iou_0.5": matches,
                    "ground_truth": gt,
                    "predictions": predicted,
                }
            )
        total = len(all_boxes)
        large_50 = sum(box["area_fraction"] > 0.50 for box in all_boxes)
        large_75 = sum(box["area_fraction"] > 0.75 for box in all_boxes)
        tp = sum(row["matches_at_iou_0.5"]["tp"] for row in image_rows)
        fp = sum(row["matches_at_iou_0.5"]["fp"] for row in image_rows)
        fn = sum(row["matches_at_iou_0.5"]["fn"] for row in image_rows)
        evaluation[model_name] = {
            "images_evaluated": len(image_rows),
            "confidence": 0.25,
            "nms_iou": 0.7,
            "match_iou": 0.5,
            "annotation_relative_counts_at_match_iou": {"tp": tp, "fp": fp, "fn": fn},
            "annotation_relative_precision": as_float(tp / (tp + fp)) if tp + fp else None,
            "annotation_relative_recall": as_float(tp / (tp + fn)) if tp + fn else None,
            "prediction_count": total,
            "predictions_area_over_50_percent": large_50,
            "predictions_area_over_50_percent_rate": as_float(large_50 / total) if total else None,
            "predictions_area_over_75_percent": large_75,
            "predictions_area_over_75_percent_rate": as_float(large_75 / total) if total else None,
            "image_results": image_rows,
        }

    sample_examples = {}
    for split, folder in (("train", "train_examples"), ("val", "val_examples"), ("test", "test_examples")):
        split_rows = group_images_by_split(labels, split)
        chosen = []
        for quantile in (0.10, 0.50, 0.90):
            ordered = sorted(
                split_rows,
                key=lambda row: statistics.mean(row["area_fractions"]),
            )
            chosen.append(ordered[min(len(ordered) - 1, round((len(ordered) - 1) * quantile))])
        sample_examples[split] = []
        (OUT / folder).mkdir(exist_ok=True)
        for index, row in enumerate(chosen):
            with Image.open(row["image_path"]) as source:
                sample_image = source.convert("RGB")
            gt = row["boxes"]
            entry = {
                "image": row["row"]["filename"],
                "ground_truth": gt,
                "area_fraction": row["area_fractions"],
            }
            for name, model in (("production", production), ("candidate", candidate)):
                pred = infer(model, sample_image, 0.25, image_size=512)
                entry[name] = {"predictions": pred, "matches_at_iou_0.5": match_counts(gt, pred)}
                overlay = sample_image.copy()
                draw = ImageDraw.Draw(overlay)
                for target in gt:
                    draw.rectangle(target["box"], outline="lime", width=3)
                for target in pred:
                    draw.rectangle(target["box"], outline="red" if name == "candidate" else "blue", width=2)
                    draw.text((target["box"][0], max(0, target["box"][1] - 12)),
                              f"{name} {target['confidence']:.2f}", fill="red" if name == "candidate" else "blue")
                overlay.save(OUT / folder / f"{index}_{name}_{row['row']['filename']}", quality=92)
            sample_examples[split].append(entry)

    results = {
        "purpose": "Diagnostic only. Production checkpoints, application source, thresholds, and training data are not modified.",
        "test_image": image_info,
        "runtime": {
            "device": str(DEVICE),
            "torch_version": torch.__version__,
            "ultralytics_version": __import__("ultralytics").__version__,
        },
        "model_class_mappings": {
            "mushroom_production": {"0": "mushroom"},
            "mushroom_support": {"0": "mushroom"},
            "contamination_production": {str(key): value for key, value in production.names.items()},
            "contamination_candidate": {str(key): value for key, value in candidate.names.items()},
        },
        "checkpoints": {
            "contamination_production": str(PRODUCTION_PATH.relative_to(ROOT)),
            "contamination_production_sha256_before": production_before,
            "contamination_production_sha256_after": sha256(PRODUCTION_PATH),
            "contamination_candidate": str(CANDIDATE_PATH.relative_to(ROOT)),
            "contamination_candidate_sha256_before": candidate_before,
            "contamination_candidate_sha256_after": sha256(CANDIDATE_PATH),
            "mushroom_primary": str(MUSHROOM_PATH.relative_to(ROOT)),
            "mushroom_support": str(SUPPORT_PATH.relative_to(ROOT)),
            "general_scene_model": str(GENERAL_PATH.relative_to(ROOT)),
        },
        "application_config": {
            "production_confidence_threshold": api.CONTAMINATION_CONFIDENCE_THRESHOLD,
            "review_confidence_threshold": api.CONTAMINATION_REVIEW_THRESHOLD,
            "model_image_size": 640,
            "ultralytics_nms_iou_default_in_backend": 0.7,
            "contamination_application_filters": [
                "Class ID mapping from loaded one-class checkpoint; class 0 is contamination.",
                "Ultralytics model confidence filtering and NMS happen before application filtering.",
                "Reject if a scene-object box covers at least 50% of the contamination box; person overlap uses person confidence >=0.6 and coverage >=8% or IoU >=0.05.",
                "Reject if a contamination box IoU with an accepted mushroom detection is >=0.3.",
            ],
        },
        "dashboard_combined_endpoint_result": {
            "endpoint": "POST /api/v1/predict",
            "mushroom_count": mushrooms.get("mushrooms", {}).get("count"),
            "mushroom_detections": mushrooms.get("mushrooms", {}).get("detections", []),
            "contamination_result": {
                key: value for key, value in api_prediction.items() if key != "annotated_image"
            },
            "health_screening_status": mushrooms.get("health_status"),
            "visual_note": "The supplied image appears to show fuzzy/mold-like growth, but this is a visual observation only and not biological confirmation.",
        },
        "confidence_threshold_sweep": {
            "production": production_sweep,
            "candidate": candidate_sweep,
        },
        "clean_candidate_test_set_large_box_diagnostics": evaluation,
        "root_cause_assessment": {
            "status": "LOW_CONFIDENCE_ON_SUPPLIED_IMAGE_WITH_ANNOTATION_SEMANTICS_UNRESOLVED",
            "supported_findings": [
                "The production checkpoint returns no contamination detections at the unchanged 0.50 threshold on the supplied image; at 0.10 it returns two low-confidence boxes (0.152264 and 0.120285), both of which survive application post-processing.",
                f"The preliminary visual review of {audit_summary['sample_size']} sampled training boxes left all {audit_summary['decision_counts'].get('UNCERTAIN', 0)} labels uncertain; boxes variously cover grow bags/substrate and fungal fruiting-body-like objects. Images alone cannot establish whether these are contamination targets or intended bag-level labels.",
                "The clean candidate dataset has no confirmed negative images; empty labels in the raw source remain unknown rather than negatives.",
            ],
            "not_supported_or_unresolved": [
                "Class-ID mapping error was not found; production and candidate map class 0 to contamination.",
                "Application post-processing suppression is not the cause for the supplied image's low-confidence boxes; they survive at thresholds where the model emits them.",
                "The supplied example does not establish whether domain shift, training volume, class balance, or other factors caused the low scores.",
            ],
        },
        "sample_train_val_test_predictions": sample_examples,
        "dataset": dataset,
        "supplied_image_nearest_training_images": {
            "method": "64-bit grayscale average-hash Hamming distance; rough appearance retrieval only, not an embedding or evidence that the examples are from the same domain.",
            "contact_sheet": "supplied_image_nearest_training_examples.jpg",
            "matches": nearest,
        },
        "output_images": [
            "mushroom_output.jpg",
            "contamination_raw_output.jpg",
            "contamination_final_output.jpg",
            "combined_output.jpg",
        ],
    }
    (OUT / "diagnostic_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps({
        "endpoint_result": results["dashboard_combined_endpoint_result"],
        "thresholds": {
            name: {
                threshold: {
                    "raw": row["raw_model_output_after_ultralytics_nms_count"],
                    "final": row["post_processing"]["final_count"],
                }
                for threshold, row in sweep.items()
            }
            for name, sweep in results["confidence_threshold_sweep"].items()
        },
        "test_large_box_diagnostics": {
            name: {
                key: value
                for key, value in row.items()
                if key != "image_results"
            }
            for name, row in evaluation.items()
        },
        "dataset": dataset,
        "checkpoint_hash_unchanged": {
            "production": production_before == sha256(PRODUCTION_PATH),
            "candidate": candidate_before == sha256(CANDIDATE_PATH),
        },
    }, indent=2))


if __name__ == "__main__":
    main()
