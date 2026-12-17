"""Create a separate candidate YOLO maturity dataset from reviewed oyster labels."""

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
SOURCE_CLASS_MAP = {"0": "mature", "1": "immature"}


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


def _image_fingerprint(path: Path) -> tuple[str, int, int, int]:
    digest = hashlib.sha256()
    with path.open("rb") as image_file:
        for block in iter(lambda: image_file.read(1024 * 1024), b""):
            digest.update(block)
    with Image.open(path) as image:
        image.load()
        width, height = image.size
    return digest.hexdigest(), image_perceptual_hash(path), width, height


def prepare(
    images_dir: Path,
    labels_dir: Path,
    output: Path,
    *,
    manifest_dir: Path | None = None,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
    burst_gap_seconds: int = 60,
    near_duplicate_distance: int = 4,
) -> dict[str, Any]:
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output directory is not empty: {output}")
    if manifest_dir and manifest_dir.exists() and any(manifest_dir.iterdir()):
        raise ValueError(f"Manifest directory is not empty: {manifest_dir}")
    if burst_gap_seconds < 0 or not 0 <= near_duplicate_distance <= 64:
        raise ValueError("burst gap must be non-negative and perceptual hash distance must be 0..64")
    source_classes = labels_dir / "classes.txt"
    if not images_dir.is_dir() or not labels_dir.is_dir() or not source_classes.is_file():
        raise ValueError("Images, labels, and source classes.txt must all exist")
    class_names = [
        line.strip()
        for line in source_classes.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]
    if class_names != ["Mature", "Immature"]:
        raise ValueError(f"Expected reviewed source order ['Mature', 'Immature']; found {class_names}")

    image_candidates: dict[str, list[Path]] = defaultdict(list)
    for path in images_dir.rglob("*"):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            image_candidates[path.stem.casefold()].append(path)

    records: list[dict[str, Any]] = []
    skipped_rows = []
    excluded_images = []
    label_paths = sorted(
        (
            path for path in labels_dir.rglob("*.txt")
            if path.name.casefold() != "classes.txt"
        ),
        key=lambda path: path.name.casefold(),
    )
    for label_path in label_paths:
        candidates = image_candidates.get(label_path.stem.casefold(), [])
        if not candidates:
            raise ValueError(f"No paired source image for label file: {label_path}")
        candidates.sort(key=lambda path: (len(path.relative_to(images_dir).parts), str(path).casefold()))
        image_path = candidates[0]
        if len(candidates) > 1:
            duplicate_hashes = {
                hashlib.sha256(path.read_bytes()).hexdigest()
                for path in candidates
            }
            if len(duplicate_hashes) != 1:
                raise ValueError(
                    f"Duplicate image basenames have different bytes and cannot be paired safely: "
                    f"{[str(path) for path in candidates]}"
                )
        accepted_rows = []
        for line_number, line in enumerate(label_path.read_text(encoding="utf-8-sig").splitlines(), start=1):
            if not line.strip():
                continue
            fields = line.split()
            if len(fields) != 5:
                raise ValueError(f"{label_path}:{line_number} must contain five YOLO values")
            class_id = fields[0]
            if class_id not in SOURCE_CLASS_MAP:
                skipped_rows.append({
                    "annotation": str(label_path.resolve()),
                    "line": line_number,
                    "source_class_id": class_id,
                    "reason": "class ID is absent from source classes.txt (only Mature=0 and Immature=1)",
                })
                continue
            try:
                values = [float(value) for value in fields[1:]]
            except ValueError as error:
                raise ValueError(f"{label_path}:{line_number} contains non-numeric coordinates") from error
            if any(not math.isfinite(value) or not 0 <= value <= 1 for value in values):
                raise ValueError(f"{label_path}:{line_number} coordinates must be in [0, 1]")
            x_center, y_center, width, height = values
            if width <= 0 or height <= 0:
                raise ValueError(f"{label_path}:{line_number} box dimensions must be positive")
            if (
                x_center - width / 2 < 0 or x_center + width / 2 > 1
                or y_center - height / 2 < 0 or y_center + height / 2 > 1
            ):
                skipped_rows.append({
                    "annotation": str(label_path.resolve()),
                    "line": line_number,
                    "source_class_id": class_id,
                    "reason": "box extends outside normalized image bounds; excluded from prepared copy",
                })
                continue
            accepted_rows.append(f"{class_id} " + " ".join(fields[1:]))
        if not accepted_rows:
            excluded_images.append({
                "image": str(image_path.resolve()),
                "annotation": str(label_path.resolve()),
                "reason": "no valid recognized boxes remain after annotation review",
            })
            continue
        sha256, image_hash, width, height = _image_fingerprint(image_path)
        records.append({
            "image": image_path,
            "label": label_path,
            "rows": accepted_rows,
            "sha256": sha256,
            "perceptual_hash": image_hash,
            "width": width,
            "height": height,
        })
    if not records:
        raise ValueError("No paired, readable maturity images were found")
    if len({record["sha256"] for record in records}) != len(records):
        raise ValueError("Exact duplicate images exist in the maturity source; review before preparation")

    union_find = _UnionFind(len(records))
    sorted_indices = sorted(
        range(len(records)),
        key=lambda index: (
            records[index]["perceptual_hash"],
            records[index]["image"].name.casefold(),
        ),
    )
    close_pairs = []
    for sorted_position, first_index in enumerate(sorted_indices):
        first_hash = records[first_index]["perceptual_hash"]
        for second_index in sorted_indices[sorted_position + 1:]:
            distance = (first_hash ^ records[second_index]["perceptual_hash"]).bit_count()
            if distance <= near_duplicate_distance:
                union_find.union(first_index, second_index)
                close_pairs.append({
                    "image_a": records[first_index]["image"].name,
                    "image_b": records[second_index]["image"].name,
                    "hamming_distance": distance,
                })

    timestamp_pattern = re.compile(r"^(\d{13})$")
    timestamped = []
    for index, record in enumerate(records):
        match = timestamp_pattern.fullmatch(record["image"].stem)
        if match:
            timestamped.append((int(match.group(1)), index))
    timestamped.sort()
    burst_gaps = []
    for (first_time, first_index), (second_time, second_index) in zip(timestamped, timestamped[1:]):
        gap_seconds = (second_time - first_time) / 1000
        if gap_seconds <= burst_gap_seconds:
            union_find.union(first_index, second_index)
            burst_gaps.append(gap_seconds)

    grouped_records: dict[int, list[int]] = defaultdict(list)
    for index in range(len(records)):
        grouped_records[union_find.find(index)].append(index)
    group_id_for_root = {
        root: "capture-" + min(records[index]["sha256"] for index in indices)[:16]
        for root, indices in grouped_records.items()
    }
    assignments = grouped_splits(
        [
            {"group_id": group_id_for_root[union_find.find(index)], "label": SOURCE_CLASS_MAP[class_id].casefold()}
            for index, record in enumerate(records)
            for class_id in sorted({row.split()[0] for row in record["rows"]})
        ],
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        seed=seed,
    )

    output.mkdir(parents=True, exist_ok=True)
    manifest_rows = []
    class_counts: dict[str, dict[str, int]] = {
        split: Counter() for split in ("train", "val", "test")
    }
    image_counts = Counter()
    for index, record in enumerate(records):
        group_id = group_id_for_root[union_find.find(index)]
        split = assignments[group_id]
        image_output = output / "images" / split / record["image"].name
        label_output = output / "labels" / split / f"{record['image'].stem}.txt"
        image_output.parent.mkdir(parents=True, exist_ok=True)
        label_output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record["image"], image_output)
        label_output.write_text("\n".join(record["rows"]) + "\n", encoding="utf-8")
        image_counts[split] += 1
        for row in record["rows"]:
            class_id = row.split()[0]
            class_name = SOURCE_CLASS_MAP[class_id].casefold()
            class_counts[split][class_name] += 1
        manifest_rows.append({
            "image_path": str(image_output.resolve()),
            "source_dataset": "Annotated Oyster Mushroom Images — maturity-labelled YOLO",
            "original_label": ", ".join(class_names),
            "mapped_label": "Mature/Immature boxes (unchanged source class IDs)",
            "task": "growth_maturity_detection",
            "split": split,
            "group_id": group_id,
            "annotation_path": str(label_output.resolve()),
            "image_hash": record["sha256"],
            "width": record["width"],
            "height": record["height"],
            "source_annotation_path": str(record["label"].resolve()),
        })
    (output / "data.yaml").write_text(
        "path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: mature\n  1: immature\n",
        encoding="utf-8",
    )

    output_manifest_dir = output / "manifests"
    output_manifest_dir.mkdir(parents=True, exist_ok=True)
    if manifest_dir:
        manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_fields = [
        "image_path", "source_dataset", "original_label", "mapped_label", "task",
        "split", "group_id", "annotation_path", "image_hash", "width", "height",
        "source_annotation_path",
    ]
    for split in ("train", "val", "test"):
        for directory in [output_manifest_dir] + ([manifest_dir] if manifest_dir else []):
            with (directory / f"maturity_{split}.csv").open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=manifest_fields)
                writer.writeheader()
                writer.writerows(row for row in manifest_rows if row["split"] == split)
    with (output / "split_manifest.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["filename", "group_id", "split", "class"])
        writer.writeheader()
        for row in manifest_rows:
            writer.writerow({
                "filename": Path(row["image_path"]).name,
                "group_id": row["group_id"],
                "split": row["split"],
                "class": row["mapped_label"],
            })

    report = {
        "task": "growth_maturity_detection",
        "images": len(records),
        "image_counts_by_split": dict(image_counts),
        "box_counts_by_split": {
            split: dict(counts) for split, counts in class_counts.items()
        },
        "class_mapping": {
            "source_id_0": "Mature -> mature",
            "source_id_1": "Immature -> immature",
            "unknown_source_class_ids": "not mapped; excluded with annotation file and row number",
        },
        "unmapped_annotation_rows_excluded": skipped_rows,
        "images_excluded_without_valid_boxes": excluded_images,
        "near_duplicate_method": "64-bit average hash (shared with dataset validator); connected components; Hamming distance threshold",
        "near_duplicate_distance_threshold": near_duplicate_distance,
        "near_duplicate_pair_count": len(close_pairs),
        "capture_sequence_grouping": {
            "source": "13-digit timestamp in image stem",
            "maximum_gap_seconds": burst_gap_seconds,
            "groups_combined_by_capture_gap": len(burst_gaps),
            "timestamped_images": len(timestamped),
            "limitation": "No bag/cultivation-cycle IDs were found; multi-day related growth images may still cross splits.",
        },
        "group_count": len(grouped_records),
        "split_seed": seed,
        "validation_ratio_target": val_ratio,
        "test_ratio_target": test_ratio,
        "training_performed": False,
        "production_models_modified": False,
        "source_images_modified": False,
    }
    (output / "preparation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True, help="YOLO folder containing classes.txt")
    parser.add_argument("--output", type=Path, required=True, help="Must be empty or absent")
    parser.add_argument("--manifest-dir", type=Path)
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--burst-gap-seconds", type=int, default=60)
    parser.add_argument("--near-duplicate-distance", type=int, default=4)
    args = parser.parse_args()
    try:
        result = prepare(
            args.images,
            args.labels,
            args.output,
            manifest_dir=args.manifest_dir,
            val_ratio=args.val_ratio,
            test_ratio=args.test_ratio,
            seed=args.seed,
            burst_gap_seconds=args.burst_gap_seconds,
            near_duplicate_distance=args.near_duplicate_distance,
        )
    except (OSError, ValueError) as error:
        raise SystemExit(f"Maturity dataset preparation failed: {error}") from error
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
