"""Shared helpers for reproducible, candidate-only model training."""

from __future__ import annotations

import csv
import hashlib
import random
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageOps


SPLIT_NAMES = ("train", "val", "test")


def image_perceptual_hash(path: Path) -> int:
    with Image.open(path) as source:
        image = ImageOps.grayscale(source).resize((8, 8))
        pixels = list(image.tobytes())
    average = sum(pixels) / len(pixels)
    return sum(
        1 << index
        for index, pixel in enumerate(pixels)
        if pixel >= average
    )


def foreground_rotation_hashes(path: Path) -> tuple[int, ...]:
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise ValueError(f"Unable to decode image for perceptual hashing: {path}")
    if image.ndim == 3:
        if image.shape[2] == 1:
            image = image[:, :, 0]
        else:
            conversion = cv2.COLOR_BGRA2GRAY if image.shape[2] == 4 else cv2.COLOR_BGR2GRAY
            image = cv2.cvtColor(image, conversion)
    if image.ndim != 2:
        raise ValueError(f"Expected a grayscale image for perceptual hashing: {path}")
    foreground_y, foreground_x = np.where(image > 12)
    if foreground_x.size:
        left, right = int(foreground_x.min()), int(foreground_x.max()) + 1
        top, bottom = int(foreground_y.min()), int(foreground_y.max()) + 1
        margin_x = max(2, int((right - left) * 0.04))
        margin_y = max(2, int((bottom - top) * 0.04))
        image = image[
            max(0, top - margin_y):min(image.shape[0], bottom + margin_y),
            max(0, left - margin_x):min(image.shape[1], right + margin_x),
        ]

    hashes = []
    for rotation in range(4):
        rotated = np.rot90(image, rotation) if rotation else image
        height, width = rotated.shape
        scale = 32 / max(height, width)
        resized_width = max(1, round(width * scale))
        resized_height = max(1, round(height * scale))
        resized = cv2.resize(
            rotated,
            (resized_width, resized_height),
            interpolation=cv2.INTER_AREA,
        )
        canvas = np.zeros((32, 32), dtype=np.uint8)
        offset_x = (32 - resized_width) // 2
        offset_y = (32 - resized_height) // 2
        canvas[
            offset_y:offset_y + resized_height,
            offset_x:offset_x + resized_width,
        ] = resized
        coefficients = cv2.dct(canvas.astype(np.float32))[:8, :8].flatten()[1:]
        median = float(np.median(coefficients))
        hashes.append(sum(
            1 << index
            for index, coefficient in enumerate(coefficients)
            if coefficient > median
        ))
    return tuple(hashes)


def perceptual_hash_distance(first: int | tuple[int, ...], second: int | tuple[int, ...]) -> int:
    first_hashes = first if isinstance(first, tuple) else (first,)
    second_hashes = second if isinstance(second, tuple) else (second,)
    return min(
        (first_hash ^ second_hash).bit_count()
        for first_hash in first_hashes
        for second_hash in second_hashes
    )


def candidate_run_directory(root: Path, prefix: str) -> Path:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    output = root / f"{prefix}_{run_id}"
    output.mkdir(parents=True, exist_ok=False)
    return output


def reject_production_output(output: Path, allow_production: bool) -> None:
    production_names = {"classifier", "disease_classifier"}
    if not allow_production and any(part.casefold() in production_names for part in output.parts):
        raise ValueError(
            f"{output} is a production model directory; use a candidate directory "
            "or explicitly pass --allow-production-output"
        )
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output directory is not empty: {output}")


def read_group_manifest(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    groups: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or not {"filename", "group_id"}.issubset(reader.fieldnames):
            raise ValueError("Group manifest requires filename and group_id columns")
        for row in reader:
            filename = (row.get("filename") or "").strip()
            group_id = (row.get("group_id") or "").strip()
            if not filename or not group_id:
                raise ValueError("Group manifest contains an empty filename or group_id")
            key = Path(filename).name.casefold()
            if key in groups and groups[key] != group_id:
                raise ValueError(f"Conflicting group IDs for filename {filename}")
            groups[key] = group_id
    return groups


def grouped_splits(
    records: list[dict[str, Any]],
    *,
    val_ratio: float,
    test_ratio: float,
    seed: int,
) -> dict[str, str]:
    """Assign whole source groups while approximately balancing per-class counts."""
    if not 0 <= val_ratio < 1 or not 0 <= test_ratio < 1 or val_ratio + test_ratio >= 1:
        raise ValueError("validation and test ratios must be non-negative and sum to less than 1")
    ratios = {
        "train": 1 - val_ratio - test_ratio,
        "val": val_ratio,
        "test": test_ratio,
    }
    groups: dict[str, Counter[str]] = defaultdict(Counter)
    for record in records:
        group_id = str(record["group_id"])
        groups[group_id][str(record["label"])] += 1
    if not groups:
        raise ValueError("Cannot split an empty dataset")

    totals = Counter()
    for counts in groups.values():
        totals.update(counts)
    targets = {
        split: {label: count * ratio for label, count in totals.items()}
        for split, ratio in ratios.items()
    }
    assigned = {split: Counter() for split in SPLIT_NAMES}
    group_names = list(groups)
    rng = random.Random(seed)
    rng.shuffle(group_names)
    group_names.sort(key=lambda group: sum(groups[group].values()), reverse=True)
    result: dict[str, str] = {}

    for group_id in group_names:
        group_counts = groups[group_id]
        best_split = None
        best_score = None
        for split in SPLIT_NAMES:
            score = 0.0
            for candidate_split in SPLIT_NAMES:
                for label, target in targets[candidate_split].items():
                    count = assigned[candidate_split][label]
                    if candidate_split == split:
                        count += group_counts[label]
                    scale = max(1.0, target)
                    score += ((count - target) / scale) ** 2
            if best_score is None or score < best_score:
                best_score = score
                best_split = split
        assert best_split is not None
        result[group_id] = best_split
        assigned[best_split].update(group_counts)
    return result


def dataset_sha256(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda item: item.as_posix().casefold()):
        digest.update(path.name.encode("utf-8", errors="replace"))
        digest.update(b"\0")
        with path.open("rb") as file:
            for block in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


def classification_metrics(
    actual: list[int],
    predicted: list[int],
    classes: list[str],
) -> dict[str, Any]:
    if len(actual) != len(predicted):
        raise ValueError("Actual and predicted arrays have different lengths")
    matrix = [[0 for _ in classes] for _ in classes]
    for truth, guess in zip(actual, predicted):
        matrix[truth][guess] += 1
    per_class: dict[str, dict[str, float | int]] = {}
    f1_values = []
    weighted_precision = 0.0
    weighted_recall = 0.0
    weighted_f1 = 0.0
    for index, label in enumerate(classes):
        true_positive = matrix[index][index]
        false_positive = sum(matrix[row][index] for row in range(len(classes)) if row != index)
        false_negative = sum(matrix[index][column] for column in range(len(classes)) if column != index)
        support = sum(matrix[index])
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
        recall = true_positive / (true_positive + false_negative) if support else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        f1_values.append(f1)
        weighted_precision += precision * support
        weighted_recall += recall * support
        weighted_f1 += f1 * support
        per_class[label] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": support,
        }
    total = len(actual)
    result: dict[str, Any] = {
        "sample_count": total,
        "accuracy": sum(matrix[index][index] for index in range(len(classes))) / total if total else 0.0,
        "precision": weighted_precision / total if total else 0.0,
        "recall": weighted_recall / total if total else 0.0,
        "f1": weighted_f1 / total if total else 0.0,
        "macro_f1": sum(f1_values) / len(f1_values) if f1_values else 0.0,
        "classes": classes,
        "confusion_matrix": matrix,
        "per_class": per_class,
    }
    if "mushroom" in classes and "no_mushroom" in classes:
        mushroom = classes.index("mushroom")
        no_mushroom = classes.index("no_mushroom")
        result["mushroom_false_positives"] = matrix[no_mushroom][mushroom]
        result["mushroom_false_negatives"] = matrix[mushroom][no_mushroom]
    if "healthy" in classes:
        healthy = classes.index("healthy")
        result["healthy_as_infected_false_positives"] = sum(
            matrix[healthy][column] for column in range(len(classes)) if column != healthy
        )
    return result
