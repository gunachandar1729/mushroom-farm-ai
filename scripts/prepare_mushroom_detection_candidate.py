"""Prepare a leakage-aware one-class candidate from mushroom-only YOLO labels."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from training_utils import grouped_splits, image_perceptual_hash

IMAGE_EXTENSIONS = {".bmp", ".jpeg", ".jpg", ".png", ".webp"}


class _UnionFind:
    def __init__(self, size: int) -> None:
        self.parents = list(range(size))
        self.ranks = [0] * size

    def find(self, value: int) -> int:
        if self.parents[value] != value:
            self.parents[value] = self.find(self.parents[value])
        return self.parents[value]

    def union(self, first: int, second: int) -> None:
        first_root = self.find(first)
        second_root = self.find(second)
        if first_root == second_root:
            return
        if self.ranks[first_root] < self.ranks[second_root]:
            first_root, second_root = second_root, first_root
        self.parents[second_root] = first_root
        if self.ranks[first_root] == self.ranks[second_root]:
            self.ranks[first_root] += 1


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _parse_labels(path: Path) -> tuple[list[str], list[dict[str, Any]]]:
    accepted: list[str] = []
    excluded: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 5:
            raise ValueError(f"{path}:{line_number} must contain five YOLO values")
        try:
            class_id = float(fields[0])
            coordinates = [float(value) for value in fields[1:]]
        except ValueError as error:
            raise ValueError(f"{path}:{line_number} contains non-numeric values") from error
        if not math.isfinite(class_id) or class_id != 0:
            raise ValueError(f"{path}:{line_number} is not a mushroom class-0 annotation")
        if any(not math.isfinite(value) or not 0 <= value <= 1 for value in coordinates):
            raise ValueError(f"{path}:{line_number} coordinates must be finite and in [0, 1]")
        x_center, y_center, width, height = coordinates
        if width <= 0 or height <= 0:
            raise ValueError(f"{path}:{line_number} box dimensions must be positive")
        if (
            x_center - width / 2 < 0 or x_center + width / 2 > 1
            or y_center - height / 2 < 0 or y_center + height / 2 > 1
        ):
            excluded.append({
                "source_label": str(path.resolve()),
                "line": line_number,
                "reason": "box extends outside normalized image bounds; excluded from candidate copy",
            })
            continue
        accepted.append("0 " + " ".join(fields[1:]))
    return accepted, excluded


def prepare(
    raw_images: Path,
    source_labels: Path,
    output: Path,
    *,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
    near_duplicate_distance: int = 4,
    burst_gap_seconds: int = 60,
) -> dict[str, Any]:
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output directory is not empty: {output}")
    if not raw_images.is_dir() or not source_labels.is_dir():
        raise ValueError("Raw mushroom images and source YOLO labels must exist")
    if not 0 <= near_duplicate_distance <= 64 or burst_gap_seconds < 0:
        raise ValueError("near-duplicate distance must be 0..64 and burst gap non-negative")
    classes_file = source_labels / "classes.txt"
    classes = [
        line.strip().casefold()
        for line in classes_file.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ] if classes_file.is_file() else []
    if classes != ["mushroom"]:
        raise ValueError(f"Expected source class mapping ['mushroom']; found {classes}")

    image_candidates: dict[str, list[Path]] = defaultdict(list)
    for path in raw_images.rglob("*"):
        if path.is_file() and path.suffix.casefold() in IMAGE_EXTENSIONS:
            image_candidates[path.stem.casefold()].append(path)

    records = []
    excluded_rows = []
    duplicate_source_copies = 0
    labels = sorted(
        (path for path in source_labels.rglob("*.txt") if path.name.casefold() != "classes.txt"),
        key=lambda path: path.name.casefold(),
    )
    for label_path in labels:
        candidates = sorted(
            image_candidates.get(label_path.stem.casefold(), []),
            key=lambda path: (len(path.relative_to(raw_images).parts), str(path).casefold()),
        )
        if not candidates:
            raise ValueError(f"No source image for mushroom annotation: {label_path}")
        candidate_hashes = {_sha256(path) for path in candidates}
        if len(candidate_hashes) != 1:
            raise ValueError(f"Duplicate image basenames have different bytes: {label_path.stem}")
        duplicate_source_copies += len(candidates) - 1
        image_path = candidates[0]
        rows, rejected = _parse_labels(label_path)
        excluded_rows.extend(rejected)
        if not rows:
            raise ValueError(f"No valid mushroom boxes remain in {label_path}")
        try:
            with Image.open(image_path) as image:
                image.load()
                width, height = image.size
        except OSError as error:
            raise ValueError(f"Unreadable source image {image_path}: {error}") from error
        records.append({
            "image": image_path,
            "label": label_path,
            "rows": rows,
            "sha256": _sha256(image_path),
            "perceptual_hash": image_perceptual_hash(image_path),
            "width": width,
            "height": height,
        })
    if not records:
        raise ValueError("No mushroom image/annotation pairs found")
    if len({item["sha256"] for item in records}) != len(records):
        raise ValueError("Exact duplicate source images exist under different labels")

    components = _UnionFind(len(records))
    near_pairs = 0
    for first in range(len(records)):
        first_hash = records[first]["perceptual_hash"]
        for second in range(first + 1, len(records)):
            distance = (first_hash ^ records[second]["perceptual_hash"]).bit_count()
            if distance <= near_duplicate_distance:
                components.union(first, second)
                near_pairs += 1

    timestamped = sorted(
        (int(match.group(1)), index)
        for index, record in enumerate(records)
        if (match := re.fullmatch(r"(\d{13})", record["image"].stem))
    )
    burst_groups = 0
    for (first_time, first_index), (second_time, second_index) in zip(timestamped, timestamped[1:]):
        if (second_time - first_time) / 1000 <= burst_gap_seconds:
            components.union(first_index, second_index)
            burst_groups += 1

    group_indices: dict[int, list[int]] = defaultdict(list)
    for index in range(len(records)):
        group_indices[components.find(index)].append(index)
    group_ids = {
        root: "visual-" + min(records[index]["sha256"] for index in indices)[:16]
        for root, indices in group_indices.items()
    }
    groups = [group_ids[components.find(index)] for index in range(len(records))]
    splits = grouped_splits(
        [{"group_id": groups[index], "label": "mushroom"} for index in range(len(records))],
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        seed=seed,
    )

    output.mkdir(parents=True, exist_ok=True)
    manifest_rows = []
    image_counts = Counter()
    box_counts = Counter()
    for index, record in enumerate(records):
        split = splits[groups[index]]
        image_output = output / "images" / split / record["image"].name
        label_output = output / "labels" / split / f"{record['image'].stem}.txt"
        image_output.parent.mkdir(parents=True, exist_ok=True)
        label_output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record["image"], image_output)
        label_output.write_text("\n".join(record["rows"]) + "\n", encoding="utf-8")
        image_counts[split] += 1
        box_counts[split] += len(record["rows"])
        manifest_rows.append({
            "filename": record["image"].name,
            "group_id": groups[index],
            "split": split,
            "negative": "false",
            "image_sha256": record["sha256"],
            "box_count": len(record["rows"]),
            "source_image": str(record["image"].resolve()),
            "source_label": str(record["label"].resolve()),
        })
    (output / "data.yaml").write_text(
        "path: " + json.dumps(output.resolve().as_posix()) +
        "\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: mushroom\n",
        encoding="utf-8",
    )
    manifest_path = output / "split_manifest.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(manifest_rows[0]))
        writer.writeheader()
        writer.writerows(manifest_rows)

    report = {
        "task": "mushroom_object_detection",
        "source_images": str(raw_images.resolve()),
        "source_labels": str(source_labels.resolve()),
        "source_class_mapping": classes,
        "images": len(records),
        "image_counts_by_split": dict(image_counts),
        "box_counts_by_split": dict(box_counts),
        "empty_background_images": 0,
        "exact_duplicate_source_copies_excluded": duplicate_source_copies,
        "invalid_out_of_bounds_boxes_excluded": len(excluded_rows),
        "excluded_annotation_rows": excluded_rows,
        "near_duplicate_method": "64-bit average hash shared with dataset validator; connected components",
        "near_duplicate_distance_threshold": near_duplicate_distance,
        "near_duplicate_pairs_grouped": near_pairs,
        "timestamp_burst_gap_seconds": burst_gap_seconds,
        "timestamp_burst_links_grouped": burst_groups,
        "group_count": len(group_indices),
        "split_seed": seed,
        "validation_ratio_target": val_ratio,
        "test_ratio_target": test_ratio,
        "hard_negative_coverage": "none supplied; farm/environmental hard negatives are required before deployment claims",
        "annotation_quality_note": "Source split/annotation leakage and boundaries were checked; semantic/visual box quality requires reviewed image audit.",
        "production_models_modified": False,
        "source_data_modified": False,
    }
    (output / "preparation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-images", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--near-duplicate-distance", type=int, default=4)
    parser.add_argument("--burst-gap-seconds", type=int, default=60)
    args = parser.parse_args()
    try:
        report = prepare(
            args.raw_images,
            args.labels,
            args.output,
            val_ratio=args.val_ratio,
            test_ratio=args.test_ratio,
            seed=args.seed,
            near_duplicate_distance=args.near_duplicate_distance,
            burst_gap_seconds=args.burst_gap_seconds,
        )
    except (OSError, ValueError) as error:
        raise SystemExit(f"Mushroom detection preparation failed: {error}") from error
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
