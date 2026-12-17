"""Validate ImageFolder or YOLO datasets without modifying any source files."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml
from PIL import Image

from training_utils import (
    foreground_rotation_hashes,
    image_perceptual_hash,
    perceptual_hash_distance,
    read_group_manifest,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
HEALTH_CLASSES = {
    "healthy",
    "mixed_infected",
    "single_black_mold",
    "single_green_mold",
}


def image_hash(path: Path, method: str) -> int | tuple[int, ...]:
    if method == "foreground-dct":
        return foreground_rotation_hashes(path)
    return image_perceptual_hash(path)


def image_fingerprint(path: Path, method: str) -> tuple[str, int | tuple[int, ...], int, int]:
    sha256 = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(block)
        with Image.open(path) as source:
            width, height = source.size
        return sha256.hexdigest(), image_hash(path, method), width, height


def find_duplicate_images(
    records: list[dict[str, Any]],
    near_duplicate_distance: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    exact_seen: dict[str, dict[str, Any]] = {}
    exact_duplicates = []
    for record in records:
        if not record.get("sha256"):
            continue
        previous = exact_seen.get(record["sha256"])
        if previous:
            exact_duplicates.append({
                "first": previous["path"],
                "second": record["path"],
                "cross_split": previous["split"] != record["split"],
            })
        else:
            exact_seen[record["sha256"]] = record

    near_duplicates = []
    for first_index, first in enumerate(records):
        if first.get("perceptual_hash") is None:
            continue
        for second in records[first_index + 1:]:
            if first["split"] == second["split"] or second.get("perceptual_hash") is None:
                continue
            if first.get("sha256") == second.get("sha256"):
                continue
            distance = perceptual_hash_distance(
                first["perceptual_hash"],
                second["perceptual_hash"],
            )
            if distance <= near_duplicate_distance:
                near_duplicates.append({
                    "first": first["path"],
                    "second": second["path"],
                    "distance": distance,
                })
    return exact_duplicates, near_duplicates


def apply_group_leakage(
    records: list[dict[str, Any]],
    group_manifest: dict[str, str],
) -> list[dict[str, Any]]:
    groups_by_split: dict[str, set[str]] = defaultdict(set)
    for record in records:
        group = group_manifest.get(Path(record["path"]).name.casefold())
        if group:
            groups_by_split[group].add(record["split"])
    return [
        {"group_id": group, "splits": sorted(splits)}
        for group, splits in groups_by_split.items()
        if len(splits) > 1
    ]


def inspect_image(
    path: Path,
    split: str,
    report: dict[str, Any],
    near_duplicate_method: str,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "path": str(path),
        "split": split,
        "sha256": None,
        "perceptual_hash": None,
    }
    try:
        sha256, perceptual_hash, width, height = image_fingerprint(path, near_duplicate_method)
        record.update({
            "sha256": sha256,
            "perceptual_hash": perceptual_hash,
            "width": width,
            "height": height,
        })
        report["image_dimensions"][f"{width}x{height}"] += 1
    except (OSError, ValueError, SyntaxError) as error:
        report["errors"].append({"path": str(path), "issue": f"unreadable image: {error}"})
    return record


def validate_classification(
    data_root: Path,
    report: dict[str, Any],
    min_class_count: int,
    group_manifest: dict[str, str],
    near_duplicate_method: str,
) -> None:
    split_counts: dict[str, dict[str, int]] = {}
    report["class_counts"] = {split: {} for split in ("train", "val", "test")}
    records = []
    reference_classes: set[str] | None = None
    for split in ("train", "val", "test"):
        split_root = data_root / split
        if not split_root.is_dir():
            if split == "test":
                report["warnings"].append({"path": str(split_root), "issue": "test split is missing"})
                continue
            report["errors"].append({"path": str(split_root), "issue": "required split is missing"})
            continue
        classes = {path.name for path in split_root.iterdir() if path.is_dir()}
        if reference_classes is None:
            reference_classes = classes
        elif classes != reference_classes:
            report["errors"].append({
                "path": str(split_root),
                "issue": f"class directories differ; expected {sorted(reference_classes)}, found {sorted(classes)}",
            })
        if classes.issuperset(HEALTH_CLASSES):
            report["warnings"].append({"path": str(split_root), "issue": "health classification dataset detected"})
        split_counts[split] = {}
        for class_name in sorted(classes):
            image_paths = [
                path for path in (split_root / class_name).rglob("*")
                if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
            ]
            split_counts[split][class_name] = len(image_paths)
            report["class_counts"][split][class_name] = len(image_paths)
            if len(image_paths) < min_class_count:
                report["warnings"].append({
                    "path": str(split_root / class_name),
                    "issue": f"only {len(image_paths)} images; configured minimum is {min_class_count}",
                })
            for path in image_paths:
                records.append(inspect_image(path, split, report, near_duplicate_method))
    report["split_counts"] = split_counts
    report["group_leakage"] = apply_group_leakage(records, group_manifest)
    if report["group_leakage"]:
        report["errors"].append({
            "issue": "source groups span multiple splits",
            "groups": report["group_leakage"],
        })
    exact, near = find_duplicate_images(records, report["near_duplicate_distance"])
    report["exact_duplicates"] = exact
    report["near_duplicate_leakage"] = near
    if exact:
        report["warnings"].append({"issue": "identical image files appear more than once"})
    if near:
        report["errors"].append({"issue": "near-duplicate images cross dataset splits", "pairs": near})


def _class_names(value: Any) -> list[str]:
    if isinstance(value, dict):
        try:
            return [str(value[index]) for index in range(len(value))]
        except KeyError as error:
            raise ValueError("YOLO class IDs in data.yaml must be contiguous from zero") from error
    if isinstance(value, list):
        return [str(item) for item in value]
    raise ValueError("YOLO data.yaml must define names as a list or integer-keyed mapping")


def paired_label_directory(image_dir: Path) -> Path:
    parts = list(image_dir.parts)
    for index in range(len(parts) - 1, -1, -1):
        if parts[index].casefold() == "images":
            parts[index] = "labels"
            return Path(*parts)
    raise ValueError(f"YOLO image path must contain an 'images' component: {image_dir}")


def validate_yolo(
    yaml_path: Path,
    report: dict[str, Any],
    group_manifest: dict[str, str],
    validation_only: bool = False,
    near_duplicate_method: str = "average",
) -> None:
    config = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("YOLO data.yaml must contain a mapping")
    classes = _class_names(config.get("names"))
    if not classes:
        raise ValueError("YOLO data.yaml must define at least one class")
    report["classes"] = classes
    dataset_root = Path(config.get("path", yaml_path.parent))
    if not dataset_root.is_absolute():
        dataset_root = (yaml_path.parent / dataset_root).resolve()
    if not dataset_root.is_dir():
        local_split_paths = [
            Path(str(config.get(split_name, "")))
            for split_name in ("train", "val", "valid", "test")
            if config.get(split_name)
        ]
        if local_split_paths and all(
            not split_path.is_absolute()
            and (yaml_path.parent / split_path).is_dir()
            for split_path in local_split_paths
        ):
            report["warnings"].append({
                "path": str(yaml_path),
                "issue": (
                    f"configured dataset root does not exist ({dataset_root}); "
                    "using the data.yaml directory for local relative split paths"
                ),
            })
            dataset_root = yaml_path.parent.resolve()
    split_records = []
    filename_splits: dict[str, set[str]] = defaultdict(set)
    for split in ("train", "val", "test"):
        split_value = config.get(split)
        if split == "val" and not split_value:
            split_value = config.get("valid")
        if not split_value:
            if split == "test" or validation_only and split == "train":
                report["warnings"].append({"path": str(yaml_path), "issue": f"{split} split is not defined"})
                continue
            report["errors"].append({"path": str(yaml_path), "issue": f"required {split} split is not defined"})
            continue
        image_dir = Path(split_value)
        if not image_dir.is_absolute():
            image_dir = (dataset_root / image_dir).resolve()
        if not image_dir.is_dir():
            report["errors"].append({"path": str(image_dir), "issue": f"{split} image directory is missing"})
            continue
        try:
            label_dir = paired_label_directory(image_dir)
        except ValueError as error:
            report["errors"].append({"path": str(image_dir), "issue": str(error)})
            continue
        if not label_dir.is_dir():
            report["errors"].append({"path": str(label_dir), "issue": "paired label directory is missing"})
            continue
        images = [
            path for path in image_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        ]
        labels = list(label_dir.rglob("*.txt"))
        images_by_stem: dict[str, list[Path]] = defaultdict(list)
        labels_by_stem: dict[str, list[Path]] = defaultdict(list)
        for image_path in images:
            images_by_stem[image_path.stem.casefold()].append(image_path)
        for label_path in labels:
            labels_by_stem[label_path.stem.casefold()].append(label_path)
        for stem, paths in images_by_stem.items():
            if len(paths) > 1:
                report["errors"].append({
                    "path": str(image_dir),
                    "issue": f"duplicate image basename {stem} makes image/label pairing ambiguous",
                })
        for stem, paths in labels_by_stem.items():
            if len(paths) > 1:
                report["errors"].append({
                    "path": str(label_dir),
                    "issue": f"duplicate label basename {stem}",
                })
        missing_labels = sorted(set(images_by_stem) - set(labels_by_stem))
        extra_labels = sorted(set(labels_by_stem) - set(images_by_stem))
        for stem in missing_labels:
            report["errors"].append({"path": str(images_by_stem[stem][0]), "issue": "missing paired YOLO label file"})
        for stem in extra_labels:
            report["errors"].append({"path": str(labels_by_stem[stem][0]), "issue": "label file has no matching image"})
        object_counts = Counter()
        empty_count = 0
        for stem in sorted(set(images_by_stem) & set(labels_by_stem)):
            image_path = images_by_stem[stem][0]
            label_path = labels_by_stem[stem][0]
            record = inspect_image(image_path, split, report, near_duplicate_method)
            record["path"] = str(image_path)
            split_records.append(record)
            filename_splits[image_path.name.casefold()].add(split)
            lines = label_path.read_text(encoding="utf-8").splitlines()
            if not [line.strip() for line in lines if line.strip()]:
                empty_count += 1
            for line_number, line in enumerate(lines, start=1):
                fields = line.split()
                if not fields:
                    continue
                if len(fields) != 5:
                    report["errors"].append({
                        "path": str(label_path),
                        "issue": f"line {line_number} must contain class_id x_center y_center width height",
                    })
                    continue
                try:
                    class_id_float = float(fields[0])
                    coordinates = [float(value) for value in fields[1:]]
                except ValueError:
                    report["errors"].append({"path": str(label_path), "issue": f"line {line_number} contains non-numeric values"})
                    continue
                class_id = int(class_id_float)
                if class_id_float != class_id or not 0 <= class_id < len(classes):
                    report["errors"].append({
                        "path": str(label_path),
                        "issue": f"line {line_number} class_id {fields[0]} is outside 0..{len(classes) - 1}",
                    })
                    continue
                x_center, y_center, width, height = coordinates
                if any(value < 0 or value > 1 for value in coordinates):
                    report["errors"].append({"path": str(label_path), "issue": f"line {line_number} coordinates must be in [0, 1]"})
                    continue
                if width <= 0 or height <= 0:
                    report["errors"].append({"path": str(label_path), "issue": f"line {line_number} width and height must be positive"})
                    continue
                if x_center - width / 2 < 0 or x_center + width / 2 > 1 or y_center - height / 2 < 0 or y_center + height / 2 > 1:
                    report["errors"].append({"path": str(label_path), "issue": f"line {line_number} box extends outside image bounds"})
                    continue
                object_counts[classes[class_id]] += 1
        report["class_counts"][split] = dict(object_counts)
        report["split_counts"][split] = {
            "images": len(images),
            "label_files": len(labels),
            "empty_labels": empty_count,
            "objects_by_class": dict(object_counts),
        }
    duplicate_filenames = [
        {"filename": name, "splits": sorted(splits)}
        for name, splits in filename_splits.items()
        if len(splits) > 1
    ]
    report["duplicate_filenames"] = duplicate_filenames
    if duplicate_filenames:
        report["warnings"].append({
            "issue": "image basenames occur in multiple splits; review possible leakage",
            "files": duplicate_filenames,
        })
    report["group_leakage"] = apply_group_leakage(split_records, group_manifest)
    if report["group_leakage"]:
        report["errors"].append({"issue": "source groups span multiple splits", "groups": report["group_leakage"]})
    exact, near = find_duplicate_images(split_records, report["near_duplicate_distance"])
    report["exact_duplicates"] = exact
    report["near_duplicate_leakage"] = near
    if exact:
        report["warnings"].append({"issue": "identical image files appear more than once"})
    if near:
        report["errors"].append({"issue": "near-duplicate images cross dataset splits", "pairs": near})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=("classification", "yolo"), required=True)
    parser.add_argument("--data", type=Path, required=True, help="ImageFolder dataset root or YOLO data.yaml")
    parser.add_argument("--metadata", type=Path, help="Optional CSV with filename, group_id, and optional split columns")
    parser.add_argument("--report-json", type=Path)
    parser.add_argument("--validation-only", action="store_true", help="Allow a YOLO data.yaml with only an independent val split")
    parser.add_argument("--min-class-count", type=int, default=20)
    parser.add_argument("--near-duplicate-distance", type=int, default=4)
    parser.add_argument(
        "--near-duplicate-method",
        choices=("average", "foreground-dct"),
        default="average",
        help="Use foreground/rotation-aware DCT for dark-background datasets",
    )
    args = parser.parse_args()
    if args.min_class_count < 1 or not 0 <= args.near_duplicate_distance <= 64:
        parser.error("minimum class count must be positive and hash distance must be in [0, 64]")
    try:
        group_manifest = read_group_manifest(args.metadata)
        report: dict[str, Any] = {
            "task": args.task,
            "data": str(args.data),
            "classes": [],
            "class_counts": {},
            "split_counts": {},
            "image_dimensions": Counter(),
            "errors": [],
            "warnings": [],
            "group_leakage": [],
            "exact_duplicates": [],
            "near_duplicate_leakage": [],
            "near_duplicate_distance": args.near_duplicate_distance,
            "near_duplicate_method": args.near_duplicate_method,
        }
        if args.task == "classification":
            if args.validation_only:
                parser.error("--validation-only is only available for YOLO datasets")
            validate_classification(
                args.data,
                report,
                args.min_class_count,
                group_manifest,
                args.near_duplicate_method,
            )
        else:
            validate_yolo(
                args.data,
                report,
                group_manifest,
                args.validation_only,
                args.near_duplicate_method,
            )
        report["image_dimensions"] = dict(report["image_dimensions"])
    except (OSError, UnicodeError, ValueError, yaml.YAMLError) as error:
        print(f"DATASET VALIDATION FAILED: {error}")
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.report_json:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(
            json.dumps(report, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
