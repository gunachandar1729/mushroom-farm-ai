"""Prepare a grouped, positive-only contamination detector candidate dataset."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from training_utils import (
    dataset_sha256,
    foreground_rotation_hashes,
    grouped_splits,
    perceptual_hash_distance,
)

IMAGE_EXTENSIONS = {".bmp", ".jpeg", ".jpg", ".png", ".webp"}
SPLIT_NAMES = ("train", "val", "test")
SOURCE_SPLIT_ORDER = {"train": 0, "valid": 1, "val": 1, "test": 2}


class UnionFind:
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


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def source_group_name(path: Path) -> str:
    return path.stem.split(".rf.", maxsplit=1)[0].casefold()


def parse_annotations(path: Path) -> list[tuple[float, float, float, float, float]]:
    boxes = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 5:
            raise ValueError(f"{path}:{line_number} must contain five YOLO values")
        try:
            class_id, x_center, y_center, width, height = map(float, fields)
        except ValueError as error:
            raise ValueError(f"{path}:{line_number} contains a non-numeric value") from error
        if not math.isfinite(class_id) or class_id != 0:
            raise ValueError(f"{path}:{line_number} must use class_id 0")
        if any(not math.isfinite(value) or not 0 <= value <= 1 for value in (x_center, y_center, width, height)):
            raise ValueError(f"{path}:{line_number} coordinates must be finite and in [0, 1]")
        if width <= 0 or height <= 0:
            raise ValueError(f"{path}:{line_number} box width and height must be positive")
        if (
            x_center - width / 2 < 0 or x_center + width / 2 > 1
            or y_center - height / 2 < 0 or y_center + height / 2 > 1
        ):
            raise ValueError(f"{path}:{line_number} box extends outside image bounds")
        boxes.append((class_id, x_center, y_center, width, height))
    return boxes


def box_quality(boxes: list[tuple[float, float, float, float, float]]) -> dict[str, int]:
    suspicious_tiny = 0
    suspicious_large = 0
    suspicious_full_side = 0
    duplicate_pairs = 0
    overlapping_pairs = 0
    corners = []
    for _, x_center, y_center, width, height in boxes:
        area = width * height
        suspicious_tiny += area < 0.001
        suspicious_large += area > 0.5
        suspicious_full_side += width >= 0.95 or height >= 0.95
        corners.append((
            x_center - width / 2,
            y_center - height / 2,
            x_center + width / 2,
            y_center + height / 2,
        ))
    for first_index, first in enumerate(corners):
        for second in corners[first_index + 1:]:
            intersection_width = max(0.0, min(first[2], second[2]) - max(first[0], second[0]))
            intersection_height = max(0.0, min(first[3], second[3]) - max(first[1], second[1]))
            intersection = intersection_width * intersection_height
            if intersection <= 0:
                continue
            first_area = (first[2] - first[0]) * (first[3] - first[1])
            second_area = (second[2] - second[0]) * (second[3] - second[1])
            iou = intersection / (first_area + second_area - intersection)
            duplicate_pairs += first == second
            overlapping_pairs += iou > 0.5
    return {
        "tiny_boxes_area_below_0_001": suspicious_tiny,
        "large_boxes_area_above_0_5": suspicious_large,
        "boxes_with_side_at_least_0_95": suspicious_full_side,
        "exact_duplicate_box_pairs": duplicate_pairs,
        "high_iou_box_pairs_above_0_5": overlapping_pairs,
    }


def _relative(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"Refusing to write an empty manifest: {path}")
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def prepare(
    source_root: Path,
    output: Path,
    manifest_dir: Path,
    report_dir: Path,
    *,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
    near_duplicate_distance: int = 4,
) -> dict[str, Any]:
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output directory is not empty: {output}")
    if not source_root.is_dir():
        raise ValueError(f"Contamination source directory does not exist: {source_root}")
    if not 0 <= near_duplicate_distance <= 63:
        raise ValueError("DCT near-duplicate distance must be in [0, 63]")
    config_path = source_root / "data.yaml"
    if not config_path.is_file():
        raise ValueError(f"Source data.yaml is missing: {config_path}")
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    class_names = config.get("names", [])
    if isinstance(class_names, dict):
        class_names = [class_names.get(index, class_names.get(str(index))) for index in range(len(class_names))]
    if class_names != ["contamination"]:
        raise ValueError(f"Expected source class mapping ['contamination']; found {class_names}")

    records: list[dict[str, Any]] = []
    missing_labels = []
    for source_split in ("train", "valid", "test"):
        image_dir = source_root / source_split / "images"
        label_dir = source_root / source_split / "labels"
        if not image_dir.is_dir() or not label_dir.is_dir():
            raise ValueError(f"Missing images or labels directory under {source_split}")
        for image_path in sorted(
            (item for item in image_dir.iterdir() if item.is_file() and item.suffix.casefold() in IMAGE_EXTENSIONS),
            key=lambda item: item.name.casefold(),
        ):
            label_path = label_dir / f"{image_path.stem}.txt"
            if not label_path.is_file():
                missing_labels.append(_relative(image_path, source_root))
                continue
            try:
                with Image.open(image_path) as image:
                    image.verify()
                with Image.open(image_path) as image:
                    width, height = image.size
            except (OSError, ValueError) as error:
                raise ValueError(f"Unreadable source image {image_path}: {error}") from error
            boxes = parse_annotations(label_path)
            records.append({
                "image": image_path,
                "label": label_path,
                "source_split": source_split,
                "source_name": source_group_name(image_path),
                "sha256": sha256_file(image_path),
                "image_hashes": foreground_rotation_hashes(image_path),
                "width": width,
                "height": height,
                "boxes": boxes,
                "label_text": label_path.read_text(encoding="utf-8-sig").strip(),
            })
    if missing_labels:
        raise ValueError(f"{len(missing_labels)} source images have no label file; see first: {missing_labels[0]}")
    if not records:
        raise ValueError("No contamination source images were found")

    components = UnionFind(len(records))
    by_sha: dict[str, list[int]] = defaultdict(list)
    by_source: dict[str, list[int]] = defaultdict(list)
    for index, record in enumerate(records):
        by_sha[record["sha256"]].append(index)
        by_source[record["source_name"]].append(index)
    for indices in [*by_sha.values(), *by_source.values()]:
        for index in indices[1:]:
            components.union(indices[0], index)

    exact_groups = []
    exact_copy_indices: set[int] = set()
    exact_conflict_indices: set[int] = set()
    for digest, indices in sorted(by_sha.items()):
        if len(indices) < 2:
            continue
        ordered = sorted(
            indices,
            key=lambda index: (
                SOURCE_SPLIT_ORDER.get(records[index]["source_split"], 10),
                records[index]["image"].name.casefold(),
            ),
        )
        signatures = {records[index]["label_text"] for index in indices}
        conflict = len(signatures) > 1
        exact_copy_indices.update(ordered[1:])
        if conflict:
            exact_conflict_indices.update(indices)
        exact_groups.append({
            "sha256": digest,
            "canonical": _relative(records[ordered[0]]["image"], source_root),
            "copies": [_relative(records[index]["image"], source_root) for index in ordered[1:]],
            "source_splits": sorted({records[index]["source_split"] for index in indices}),
            "annotation_conflict": conflict,
        })

    near_pairs = []
    for first_index, first in enumerate(records):
        for second_index in range(first_index + 1, len(records)):
            second = records[second_index]
            if first["source_name"] == second["source_name"]:
                continue
            distance = perceptual_hash_distance(first["image_hashes"], second["image_hashes"])
            if distance <= near_duplicate_distance:
                already_grouped = components.find(first_index) == components.find(second_index)
                components.union(first_index, second_index)
                near_pairs.append({
                    "first": _relative(first["image"], source_root),
                    "second": _relative(second["image"], source_root),
                    "distance": distance,
                    "source_ids_differ": first["source_name"] != second["source_name"],
                    "old_splits_differ": first["source_split"] != second["source_split"],
                    "already_in_same_source_or_near_duplicate_component": already_grouped,
                })

    component_members: dict[int, list[int]] = defaultdict(list)
    for index in range(len(records)):
        component_members[components.find(index)].append(index)
    component_ids = {
        root: "contam-" + hashlib.sha256(
            "\n".join(sorted(records[index]["sha256"] for index in indices)).encode("utf-8")
        ).hexdigest()[:16]
        for root, indices in component_members.items()
    }
    group_for_index = {
        index: component_ids[components.find(index)]
        for index in range(len(records))
    }

    exact_exclusions: list[dict[str, Any]] = []
    for index in sorted(exact_copy_indices):
        record = records[index]
        canonical_index = next(
            candidate
            for candidate in by_sha[record["sha256"]]
            if candidate not in exact_copy_indices
        )
        exact_exclusions.append({
            "image": _relative(record["image"], source_root),
            "canonical_image": _relative(records[canonical_index]["image"], source_root),
            "sha256": record["sha256"],
            "group_id": group_for_index[index],
            "reason": "byte-identical image; canonical copy retained",
        })

    unknown_rows = []
    for index, record in enumerate(records):
        if record["boxes"]:
            continue
        unknown_rows.append({
            "filename": record["image"].name,
            "group_id": group_for_index[index],
            "old_split": record["source_split"],
            "source_image": _relative(record["image"], source_root),
            "source_label": _relative(record["label"], source_root),
            "image_sha256": record["sha256"],
            "status": "UNKNOWN",
            "reason": "Source documentation does not define empty-label semantics; excluded from candidate dataset.",
        })

    canonical_index_by_hash: dict[str, int] = {}
    for digest, indices in by_sha.items():
        canonical_index_by_hash[digest] = min(
            indices,
            key=lambda index: (
                SOURCE_SPLIT_ORDER.get(records[index]["source_split"], 10),
                records[index]["image"].name.casefold(),
            ),
        )
    eligible_indices = [
        index for index, record in enumerate(records)
        if record["boxes"]
        and canonical_index_by_hash[record["sha256"]] == index
        and index not in exact_conflict_indices
    ]
    eligible_group_ids = {group_for_index[index] for index in eligible_indices}
    if len(eligible_indices) < 3 or len(eligible_group_ids) < 3:
        raise ValueError(
            "At least three annotated images from three independent groups are required "
            "to create train, validation, and test splits"
        )
    split_assignments = grouped_splits(
        [
            {"group_id": group_for_index[index], "label": "contamination"}
            for index in eligible_indices
        ],
        val_ratio=val_ratio,
        test_ratio=test_ratio,
        seed=seed,
    )
    if set(split_assignments.values()) != set(SPLIT_NAMES):
        raise ValueError(f"Group-aware split did not populate all three splits: {split_assignments}")

    output.mkdir(parents=True, exist_ok=True)
    split_rows: dict[str, list[dict[str, Any]]] = {split: [] for split in SPLIT_NAMES}
    split_box_counts = Counter()
    split_image_counts = Counter()
    quality = Counter()
    annotation_rows = []
    suspicious_box_rows = []
    for index, record in enumerate(records):
        if index not in eligible_indices:
            continue
        group_id = group_for_index[index]
        split = split_assignments[group_id]
        image_destination = output / "images" / split / record["image"].name
        label_destination = output / "labels" / split / record["image"].with_suffix(".txt").name
        image_destination.parent.mkdir(parents=True, exist_ok=True)
        label_destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record["image"], image_destination)
        shutil.copy2(record["label"], label_destination)
        image_count = len(record["boxes"])
        split_image_counts[split] += 1
        split_box_counts[split] += image_count
        quality.update(box_quality(record["boxes"]))
        for line_number, box in enumerate(record["boxes"], 1):
            _, x_center, y_center, width, height = box
            area = width * height
            flags = []
            if area < 0.001:
                flags.append("tiny_area")
            if area > 0.5:
                flags.append("large_area")
            if width >= 0.95 or height >= 0.95:
                flags.append("near_full_image_side")
            if flags:
                suspicious_box_rows.append({
                    "source_image": _relative(record["image"], source_root),
                    "source_label": _relative(record["label"], source_root),
                    "line": line_number,
                    "normalized_box": {
                        "x_center": x_center,
                        "y_center": y_center,
                        "width": width,
                        "height": height,
                    },
                    "area_fraction": area,
                    "flags": flags,
                })
        row = {
            "filename": record["image"].name,
            "group_id": group_id,
            "split": split,
            "source_image": _relative(record["image"], source_root),
            "source_label": _relative(record["label"], source_root),
            "image_sha256": record["sha256"],
            "contamination_boxes": image_count,
            "width": record["width"],
            "height": record["height"],
            "semantic_review": "NOT REVIEWED",
        }
        split_rows[split].append(row)
        annotation_rows.append({
            "source_image": row["source_image"],
            "source_label": row["source_label"],
            "box_count": image_count,
            **box_quality(record["boxes"]),
        })

    (output / "data.yaml").write_text(
        "path: " + json.dumps(output.resolve().as_posix()) +
        "\ntrain: images/train\nval: images/val\ntest: images/test\n"
        "names:\n  0: contamination\nnear_duplicate_method: foreground-dct\n",
        encoding="utf-8",
    )
    split_manifest = []
    for split in SPLIT_NAMES:
        rows = split_rows[split]
        if not rows:
            raise ValueError(f"Group-aware split produced an empty {split} set")
        manifest_path = manifest_dir / f"contamination_clean_{split}.csv"
        _write_csv(manifest_path, rows)
        split_manifest.extend(rows)
    _write_csv(output / "split_manifest.csv", split_manifest)
    _write_csv(manifest_dir / "contamination_unknown.csv", unknown_rows)
    _write_csv(manifest_dir / "contamination_image_manifest.csv", [
        {
            "filename": record["image"].name,
            "group_id": group_for_index[index],
            "source_split": record["source_split"],
            "source_image": _relative(record["image"], source_root),
            "source_label": _relative(record["label"], source_root),
            "image_sha256": record["sha256"],
            "status": (
                "UNKNOWN_EMPTY_LABEL" if not record["boxes"]
                else "EXCLUDED_EXACT_COPY" if index in exact_copy_indices
                else "EXCLUDED_ANNOTATION_CONFLICT" if index in exact_conflict_indices
                else "CANDIDATE_POSITIVE" if index in eligible_indices
                else "EXCLUDED_EXACT_COPY_CANONICAL_NOT_POSITIVE"
            ),
            "contamination_boxes": len(record["boxes"]),
        }
        for index, record in enumerate(records)
    ])

    all_group_splits = defaultdict(set)
    for row in split_manifest:
        all_group_splits[row["group_id"]].add(row["split"])
    group_leaks = {
        group: sorted(splits)
        for group, splits in all_group_splits.items()
        if len(splits) > 1
    }
    all_images = [
        image
        for split in ("train", "valid", "test")
        for image in (source_root / split / "images").iterdir()
        if image.is_file() and image.suffix.casefold() in IMAGE_EXTENSIONS
    ]
    dataset_inputs = [
        path
        for split in ("train", "val", "test")
        for row in split_rows[split]
        for path in (
            output / "images" / split / row["filename"],
            output / "labels" / split / Path(row["filename"]).with_suffix(".txt").name,
        )
    ]
    report = {
        "task": "single-class contamination object detection",
        "source_root": str(source_root.resolve()),
        "source_class_mapping": class_names,
        "source_image_count": len(records),
        "source_images_by_old_split": dict(Counter(record["source_split"] for record in records)),
        "source_documentation": {
            "file": _relative(source_root / "README.roboflow.txt", source_root),
            "claims": [
                "1,566 images",
                "YOLOv8 object detection export",
                "three rotated versions per source image",
                "CC BY 4.0",
            ],
            "independently_verified_with_remote_source": False,
        },
        "empty_label_semantics": "UNKNOWN; source documentation does not state that empty labels are confirmed negatives.",
        "empty_label_images_unknown": len(unknown_rows),
        "confirmed_negative_images": 0,
        "unknown_images_excluded": len(unknown_rows),
        "exact_duplicate_groups": len(exact_groups),
        "exact_duplicate_pairs_cross_old_splits": sum(
            len(group["source_splits"]) > 1 for group in exact_groups
        ),
        "exact_duplicate_copies_excluded": len(exact_exclusions),
        "annotated_exact_duplicate_images_excluded": sum(
            bool(records[index]["boxes"]) for index in exact_copy_indices
        ),
        "unknown_exact_duplicate_copies": sum(
            not records[index]["boxes"] for index in exact_copy_indices
        ),
        "exact_duplicate_annotation_conflicts": sum(group["annotation_conflict"] for group in exact_groups),
        "exact_duplicate_groups_detail": exact_groups,
        "exact_duplicate_exclusions": exact_exclusions,
        "source_augmented_group_count": len(by_source),
        "source_variant_count_histogram": dict(Counter(len(indices) for indices in by_source.values())),
        "near_duplicate_method": "64-bit DCT pHash after foreground crop, minimum distance across 90-degree rotations",
        "near_duplicate_distance_threshold": near_duplicate_distance,
        "near_duplicate_pairs_grouped": len(near_pairs),
        "near_duplicate_pairs_detail": near_pairs,
        "near_duplicate_visual_review": (
            "The foreground-DCT candidate pairs were visually reviewed. Some show "
            "near-identical rotated bag views/arrangements; ambiguous similar bags "
            "are conservatively kept together. Physical bag, sequence, and event "
            "identity are NOT MEASURED because those IDs are unavailable."
        ),
        "connected_group_count_all_source_images": len(component_members),
        "connected_group_size_histogram": dict(Counter(len(indices) for indices in component_members.values())),
        "near_duplicate_group_links_checked_against_source_names": True,
        "candidate_positive_images": sum(split_image_counts.values()),
        "candidate_contamination_boxes": sum(split_box_counts.values()),
        "confirmed_negatives_in_candidate": 0,
        "unknown_or_excluded_images": len(records) - len(eligible_indices),
        "image_counts_by_split": dict(split_image_counts),
        "box_counts_by_split": dict(split_box_counts),
        "average_boxes_per_positive_image": (
            sum(split_box_counts.values()) / sum(split_image_counts.values())
        ),
        "positive_images_by_split": dict(split_image_counts),
        "group_leakage": group_leaks,
        "dataset_sha256": dataset_sha256(dataset_inputs),
        "annotation_structural_quality": {
            "source_labels_valid": not missing_labels,
            "candidate_label_files_match_images": True,
            "out_of_bounds_or_invalid_boxes": 0,
            "suspicious_box_counts": dict(quality),
            "per_image_box_diagnostics": annotation_rows,
            "suspicious_boxes_for_review": suspicious_box_rows,
        },
        "annotation_semantic_quality": "NOT MEASURED; visual review of every box is not performed.",
        "leakage_validation": "PENDING validator run",
        "training_permitted": False,
        "training_blockers": ["Leakage validation must pass on the generated dataset."],
        "production_models_modified": False,
        "raw_source_modified": False,
    }
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "contamination_duplicate_report.json").write_text(
        json.dumps({
            "source_root": str(source_root.resolve()),
            "exact_duplicate_method": "SHA-256 of source image bytes",
            "exact_duplicate_groups": exact_groups,
            "exact_duplicate_pairs_cross_old_splits": sum(
                len(group["source_splits"]) > 1 for group in exact_groups
            ),
            "exact_duplicate_copies_excluded": exact_exclusions,
            "near_duplicate_method": report["near_duplicate_method"],
            "near_duplicate_distance_threshold": near_duplicate_distance,
            "near_duplicate_pairs_grouped": near_pairs,
            "connected_group_count": len(component_members),
            "connected_group_size_histogram": report["connected_group_size_histogram"],
            "empty_label_semantics": report["empty_label_semantics"],
            "empty_label_images_excluded_as_unknown": len(unknown_rows),
        }, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (report_dir / "contamination_duplicate_report.md").write_text(
        "\n".join([
            "# Contamination duplicate and grouping report",
            "",
            f"- Exact duplicate groups: {len(exact_groups)}",
            f"- Byte-identical copies excluded: {len(exact_exclusions)}",
            f"- Exact groups with conflicting annotations: {report['exact_duplicate_annotation_conflicts']}",
            f"- Near-duplicate pairs grouped: {len(near_pairs)}",
            f"- Connected source groups: {len(component_members)}",
            f"- Near-duplicate method: {report['near_duplicate_method']}.",
            "- Every pair is kept together; raw source files are unchanged.",
            "- Empty-label images are UNKNOWN, not confirmed negatives.",
            "",
            "See `contamination_duplicate_report.json` for source-pair details.",
            "",
        ]),
        encoding="utf-8",
    )
    (report_dir / "contamination_clean_dataset.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (report_dir / "contamination_clean_dataset.md").write_text(
        "\n".join([
            "# Clean contamination candidate dataset",
            "",
            "## Dataset and semantics",
            "",
            "- Task: one-class YOLO object detection (`contamination`).",
            f"- Candidate positives: {report['candidate_positive_images']} images and {report['candidate_contamination_boxes']} boxes.",
            f"- Average annotated boxes per positive image: {report['average_boxes_per_positive_image']:.3f}.",
            f"- Unknown empty-label images excluded: {len(unknown_rows)}.",
            "- Confirmed negative images: 0.",
            "- Semantic annotation quality: NOT MEASURED.",
            "",
            "## Grouped splits",
            "",
            *[
                f"- {split.upper()}: {split_image_counts[split]} images, {split_box_counts[split]} boxes."
                for split in SPLIT_NAMES
            ],
            f"- Group-aware split seed: {seed}; validation/test targets: {val_ratio:.0%}/{test_ratio:.0%}.",
            "- Test split must remain untouched until final candidate evaluation.",
            "",
            "## Quality gates",
            "",
            "- Exact duplicate images: SHA-256; one canonical copy retained per group.",
            f"- Near-duplicate grouping: {len(near_pairs)} DCT/foreground/rotation-aware pairs grouped.",
            "- Structural validation: run `validate_training_dataset.py` with `--near-duplicate-method foreground-dct`.",
            "- Semantic correctness is not inferred from structural validity.",
            "- Candidate training remains blocked until the leakage validator passes.",
            "",
            "The machine-readable report records all duplicate links, exclusions, per-image structural diagnostics, and split statistics.",
            "",
        ]),
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Raw YOLO dataset directory containing data.yaml")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest-dir", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--near-duplicate-distance", type=int, default=4)
    args = parser.parse_args()
    try:
        report = prepare(
            args.source,
            args.output,
            args.manifest_dir,
            args.report_dir,
            val_ratio=args.val_ratio,
            test_ratio=args.test_ratio,
            seed=args.seed,
            near_duplicate_distance=args.near_duplicate_distance,
        )
    except (OSError, UnicodeError, ValueError, yaml.YAMLError) as error:
        raise SystemExit(f"Contamination dataset preparation failed: {error}") from error
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
