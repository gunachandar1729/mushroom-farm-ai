"""Inventory external dataset ZIPs without extracting or modifying them."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from statistics import median
from typing import Any, Iterable
from xml.etree import ElementTree

from PIL import Image, UnidentifiedImageError
import yaml


IMAGE_EXTENSIONS = {".bmp", ".gif", ".heic", ".heif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
PIL_IMAGE_EXTENSIONS = IMAGE_EXTENSIONS - {".heic", ".heif"}
SPLIT_NAMES = {"train", "training", "val", "valid", "validation", "test", "testing"}
IGNORED_CLASS_NAMES = SPLIT_NAMES | {"images", "image", "imgs", "annotations", "labels", "masks"}
EXPECTED_ARCHIVES = {
    "Mushroom Image Dataset (Bangladesh, 2024).zip": "bangladesh_mushroom_2024",
    "Mushroom Disease Dataset (Healthy, Single Infected).zip": "mushroom_disease_healthy_single_infected",
}
CURRENT_HEALTH_CLASSES = (
    "healthy",
    "mixed_infected",
    "single_black_mold",
    "single_green_mold",
)
PARTIAL_SUFFIXES = (".crdownload", ".part", ".partial", ".tmp", ".download")
NEAR_DUPLICATE_MAX_IMAGES = 5000
NEAR_DUPLICATE_HAMMING_DISTANCE = 4
_PROJECT_IMAGE_INDEX_CACHE: dict[
    str,
    tuple[int, dict[str, list[str]], dict[str, list[str]]],
] = {}


def inspect_project_datasets(project_root: Path) -> list[dict[str, Any]]:
    data_root = project_root / "data"
    dataset_roots = [
        ("Annotated Oyster Mushroom source", data_root / "oyster_source", "detection/growth research source"),
        ("Prepared oyster mushroom YOLO", data_root / "oyster_mushroom_yolo", "single-class mushroom detection"),
        ("Prepared maturity detection candidate", data_root / "prepared" / "oyster_maturity_detection_v2", "mature/immature object detection"),
        ("Superseded maturity detection candidate", data_root / "prepared" / "oyster_maturity_detection", "invalid maturity split retained for audit"),
        ("External disease review-only preparation", data_root / "prepared" / "mushroom_disease_healthy_single_infected" / "three_class_review_only", "three-label disease classification review"),
        ("Existing Roboflow contamination", data_root / "contamination_kaggle" / "raw" / "mushroom_contamination_detection.yolov8", "contamination object detection"),
        ("Existing disease source", data_root / "mushroom_disease_source", "health/disease classification source"),
        ("Prepared disease classification", data_root / "mushroom_disease_classification", "health/disease classification splits"),
        ("Existing Mendeley HEIC disease source", data_root / "mushroom_disease_mendeley", "original health/disease classification source"),
        ("Mushroom Roboflow staging", data_root / "mushroom_roboflow", "Roboflow dataset staging"),
        ("Top-level Annotated Oyster Mushroom Images", project_root / "Annotated Oyster Mushroom Images", "legacy location check"),
    ]
    summaries: list[dict[str, Any]] = []
    split_names = {"train", "val", "valid", "validation", "test"}

    for name, root, task in dataset_roots:
        result: dict[str, Any] = {
            "dataset_name": name,
            "path": str(root.resolve()),
            "exists": root.exists(),
            "intended_task": task,
        }
        if not root.exists():
            result.update({"status": "not_found", "total_images": 0})
            summaries.append(result)
            continue

        image_paths = sorted(
            (
                path for path in root.rglob("*")
                if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
            ),
            key=lambda path: str(path).casefold(),
        )
        formats = Counter(path.suffix.lower() for path in image_paths)
        class_counts: Counter[str] = Counter()
        split_class_counts: dict[str, Counter[str]] = {}
        for image_path in image_paths:
            parts = image_path.relative_to(root).parts
            if len(parts) >= 2:
                class_name = parts[-2]
                if class_name.casefold() in split_names and len(parts) >= 3:
                    class_name = parts[-3]
                if class_name.casefold() not in split_names:
                    class_counts[class_name] += 1
            for index, part in enumerate(parts[:-1]):
                if part.casefold() in split_names and index + 1 < len(parts) - 1:
                    split_class_counts.setdefault(part.casefold(), Counter())[parts[index + 1]] += 1
                    break

        dimensions: Counter[str] = Counter()
        modes: Counter[str] = Counter()
        readable = 0
        decoder_required = Counter()
        if len(image_paths) <= 2500:
            for path in image_paths:
                if path.suffix.lower() not in PIL_IMAGE_EXTENSIONS:
                    decoder_required[path.suffix.lower()] += 1
                    continue
                try:
                    with Image.open(path) as image:
                        image.load()
                        dimensions[f"{image.width}x{image.height}"] += 1
                        modes[image.mode] += 1
                    readable += 1
                except (OSError, ValueError, UnidentifiedImageError, SyntaxError):
                    continue

        sidecars = Counter(
            path.suffix.lower()
            for path in root.rglob("*")
            if path.is_file() and path.suffix.lower() in {".xml", ".json", ".txt"}
        )
        result.update({
            "status": "present" if image_paths else "present_empty",
            "total_images": len(image_paths),
            "image_formats": dict(sorted(formats.items())),
            "class_folder_image_counts": dict(sorted(class_counts.items())),
            "split_class_image_counts": {
                split: dict(sorted(counts.items()))
                for split, counts in sorted(split_class_counts.items())
            },
            "image_dimensions": (
                {
                    "readable_images_inspected": readable,
                    "counts": dict(sorted(dimensions.items(), key=lambda item: (-item[1], item[0]))[:20]),
                    "modes": dict(sorted(modes.items())),
                }
                if len(image_paths) <= 2500
                else {
                    "status": "not_fully_inspected_due_to_large_image_count",
                    "image_count": len(image_paths),
                }
            ),
            "decoder_required_or_not_supported_by_pillow": dict(sorted(decoder_required.items())),
            "annotation_sidecar_file_counts": dict(sorted(sidecars.items())),
        })

        if name in {
            "Prepared oyster mushroom YOLO",
            "Prepared maturity detection candidate",
            "Existing Roboflow contamination",
        }:
            yaml_path = root / "data.yaml"
            if yaml_path.is_file():
                config = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
                raw_names = config.get("names", {}) if isinstance(config, dict) else {}
                if isinstance(raw_names, dict):
                    mapping = {str(key): str(value) for key, value in raw_names.items()}
                elif isinstance(raw_names, list):
                    mapping = {str(index): str(value) for index, value in enumerate(raw_names)}
                else:
                    mapping = {}
                label_dirs = [path for path in root.rglob("labels") if path.is_dir()]
                class_counts_from_labels: Counter[str] = Counter()
                empty_label_files = 0
                invalid_label_rows = 0
                annotation_count = 0
                for label_dir in label_dirs:
                    for label_path in label_dir.rglob("*.txt"):
                        try:
                            rows = [
                                line.split()
                                for line in label_path.read_text(encoding="utf-8").splitlines()
                                if line.strip()
                            ]
                        except (OSError, UnicodeError):
                            invalid_label_rows += 1
                            continue
                        if not rows:
                            empty_label_files += 1
                        for row in rows:
                            if len(row) != 5 or not row[0].isdigit():
                                invalid_label_rows += 1
                                continue
                            class_counts_from_labels[mapping.get(row[0], f"class_{row[0]}")] += 1
                            annotation_count += 1
                result["yolo_data_yaml"] = {
                    "path": str(yaml_path.resolve()),
                    "names": mapping,
                    "configured_path": config.get("path") if isinstance(config, dict) else None,
                    "configured_splits": {
                        split: config.get(split)
                        for split in ("train", "val", "valid", "test")
                        if isinstance(config, dict) and config.get(split)
                    },
                    "annotation_box_counts": dict(sorted(class_counts_from_labels.items())),
                    "annotation_count": annotation_count,
                    "empty_label_files": empty_label_files,
                    "invalid_label_files_or_rows": invalid_label_rows,
                }

        if name in {"Existing disease source", "Existing Mendeley HEIC disease source"}:
            metadata_paths = list(root.glob("**/metadata*.txt"))
            metadata = {}
            for path in metadata_paths:
                text = path.read_text(encoding="utf-8", errors="replace")[:8000]
                text = re.sub(
                    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
                    "[redacted email]",
                    text,
                    flags=re.IGNORECASE,
                )
                metadata[str(path.relative_to(root))] = text
            result["metadata_files"] = metadata
        local_metadata = {}
        for metadata_path in sorted(root.glob("**/README*")) + sorted(root.glob("**/metadata*.txt")):
            if not metadata_path.is_file() or metadata_path in (root / "data.yaml",):
                continue
            try:
                text = metadata_path.read_text(encoding="utf-8", errors="replace")[:8000]
            except OSError:
                continue
            text = re.sub(
                r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
                "[redacted email]",
                text,
                flags=re.IGNORECASE,
            )
            local_metadata[str(metadata_path.relative_to(root))] = text
        if local_metadata:
            result["local_metadata_files"] = local_metadata

        validation_filename = {
            "Prepared oyster mushroom YOLO": "existing_oyster_yolo_validation.json",
            "Prepared maturity detection candidate": "maturity_detection_validation_v2.json",
            "Existing Roboflow contamination": "existing_contamination_validation.json",
            "Prepared disease classification": "existing_health_dataset_validation.json",
            "External disease review-only preparation": "disease_external_three_class_validation.json",
        }.get(name)
        validation_path = (
            data_root / "reports" / "dataset_inventory" / validation_filename
            if validation_filename else None
        )
        if validation_path and validation_path.is_file():
            validation = json.loads(validation_path.read_text(encoding="utf-8"))
            issue_counts = Counter(
                item.get("issue", "unknown")
                for item in validation.get("errors", [])
            )
            result["split_validation"] = {
                "report": str(validation_path.resolve()),
                "status": "passed" if not validation.get("errors") else "issues_found",
                "error_count": len(validation.get("errors", [])),
                "warning_count": len(validation.get("warnings", [])),
                "error_types": dict(issue_counts),
                "exact_duplicate_pairs": len(validation.get("exact_duplicates", [])),
                "near_duplicate_cross_split_pairs": len(validation.get("near_duplicate_leakage", [])),
                "source_group_leakage_count": len(validation.get("group_leakage", [])),
            }
        summaries.append(result)
    return summaries


class IncompleteArchiveError(ValueError):
    """Raised when an archive is changing, partial, or fails CRC validation."""


def _sha256_stream(stream: Any) -> str:
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


def _dhash(image: Image.Image) -> int:
    resized = image.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    pixels = resized.tobytes()
    result = 0
    for y in range(8):
        for x in range(8):
            result = (result << 1) | int(pixels[y * 9 + x] > pixels[y * 9 + x + 1])
    return result


def _folder_classes(image_paths: Iterable[str]) -> dict[str, int]:
    classes: Counter[str] = Counter()
    for name in image_paths:
        parts = PurePosixPath(name).parts
        if len(parts) < 2:
            continue
        parent = parts[-2]
        if parent.casefold() in SPLIT_NAMES and len(parts) > 2:
            parent = parts[-3]
        if parent.casefold() not in IGNORED_CLASS_NAMES:
            classes[parent] += 1
    return dict(sorted(classes.items(), key=lambda item: item[0].casefold()))


def _annotation_inventory(
    archive: zipfile.ZipFile,
    files: list[zipfile.ZipInfo],
    image_names: set[str],
) -> dict[str, Any]:
    extension_counts = Counter(
        PurePosixPath(info.filename).suffix.lower() or "<no extension>"
        for info in files
        if PurePosixPath(info.filename).suffix.lower() not in IMAGE_EXTENSIONS
    )
    format_counts: Counter[str] = Counter()
    annotation_records: Counter[str] = Counter()
    annotation_samples: dict[str, list[str]] = defaultdict(list)
    class_names: set[str] = set()
    metadata_files: list[str] = []
    recognized_annotation_files = 0
    image_stems = {PurePosixPath(name).stem.casefold() for name in image_names}
    descriptive_metadata: dict[str, str] = {}

    for info in files:
        path = PurePosixPath(info.filename)
        suffix = path.suffix.lower()
        if suffix not in {".txt", ".xml", ".json", ".csv", ".tsv", ".yaml", ".yml"}:
            continue
        if any(token in path.name.casefold() for token in ("license", "licence", "metadata", "citation")):
            metadata_files.append(info.filename)
        if suffix == ".txt" and path.name.casefold() in {
            "readme.txt", "metadata.txt", "metadata.txt.txt",
        }:
            try:
                text = archive.read(info).decode("utf-8-sig", errors="replace")[:12000]
                text = re.sub(
                    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
                    "[redacted email]",
                    text,
                    flags=re.IGNORECASE,
                )
                descriptive_metadata[info.filename] = text
            except (OSError, RuntimeError, KeyError, zipfile.BadZipFile):
                pass
        if suffix == ".txt":
            try:
                text = archive.read(info).decode("utf-8-sig", errors="replace")[:1_000_000]
            except (OSError, RuntimeError, zipfile.BadZipFile):
                continue
            rows = [line.split() for line in text.splitlines() if line.strip()]
            if rows and all(
                len(row) == 5 and row[0].lstrip("+-").isdigit()
                and all(_is_number(value) for value in row[1:])
                for row in rows[:100]
            ):
                format_counts["YOLO bounding-box text"] += 1
                annotation_records["YOLO box rows"] += len(rows)
                recognized_annotation_files += 1
                annotation_samples["YOLO bounding-box text"].append(info.filename)
            elif rows and all(
                len(row) >= 7 and row[0].lstrip("+-").isdigit()
                and all(_is_number(value) for value in row[1:])
                for row in rows[:100]
            ):
                format_counts["YOLO polygon/segmentation text (candidate)"] += 1
                annotation_records["YOLO polygon rows"] += len(rows)
                recognized_annotation_files += 1
                annotation_samples["YOLO polygon/segmentation text (candidate)"].append(info.filename)
            elif path.stem.casefold() in image_stems:
                format_counts["paired text sidecar (unclassified)"] += 1
                annotation_samples["paired text sidecar (unclassified)"].append(info.filename)
        elif suffix == ".xml":
            try:
                root = ElementTree.fromstring(archive.read(info)[:5_000_000])
            except (ElementTree.ParseError, OSError, RuntimeError, zipfile.BadZipFile):
                continue
            objects = root.findall(".//object")
            boxes = root.findall(".//bndbox")
            polygons = root.findall(".//polygon")
            if objects or boxes or polygons:
                format_name = "Pascal VOC XML" if boxes else "XML object annotations"
                format_counts[format_name] += 1
                annotation_records["XML objects"] += len(objects) or len(boxes) or len(polygons)
                annotation_records["XML bounding boxes"] += len(boxes)
                annotation_records["XML polygons"] += len(polygons)
                recognized_annotation_files += 1
                annotation_samples[format_name].append(info.filename)
                class_names.update(
                    text.strip() for text in root.findall(".//name") if text.text and text.text.strip()
                )
        elif suffix == ".json":
            try:
                data = json.loads(archive.read(info)[:10_000_000])
            except (json.JSONDecodeError, UnicodeDecodeError, OSError, RuntimeError, zipfile.BadZipFile):
                continue
            if isinstance(data, dict) and isinstance(data.get("annotations"), list):
                format_counts["COCO-style JSON (candidate)"] += 1
                annotation_records["JSON annotations"] += len(data["annotations"])
                if isinstance(data.get("categories"), list):
                    class_names.update(
                        str(category.get("name"))
                        for category in data["categories"]
                        if isinstance(category, dict) and category.get("name")
                    )
                recognized_annotation_files += 1
                annotation_samples["COCO-style JSON (candidate)"].append(info.filename)
        elif suffix in {".csv", ".tsv"}:
            metadata_files.append(info.filename)
            try:
                first_line = archive.read(info).decode("utf-8-sig", errors="replace").splitlines()[0][:2000]
            except (IndexError, UnicodeDecodeError, OSError, RuntimeError, zipfile.BadZipFile):
                continue
            delimiter = "\t" if suffix == ".tsv" else ","
            columns = [value.strip().casefold() for value in first_line.split(delimiter)]
            if any(value in columns for value in ("class", "label", "category", "disease", "species")):
                format_counts["CSV/TSV label or metadata table"] += 1
                annotation_samples["CSV/TSV label or metadata table"].append(info.filename)

    paired_txt = sum(
        PurePosixPath(info.filename).suffix.lower() == ".txt"
        and PurePosixPath(info.filename).stem.casefold() in image_stems
        for info in files
    )
    return {
        "non_image_file_counts_by_extension": dict(sorted(extension_counts.items())),
        "annotation_format_counts": dict(sorted(format_counts.items())),
        "annotation_record_counts": dict(sorted(annotation_records.items())),
        "recognized_annotation_file_count": recognized_annotation_files,
        "paired_text_sidecar_count_by_filename_stem": paired_txt,
        "annotation_class_names": sorted(class_names, key=str.casefold),
        "annotation_file_samples": {
            name: paths[:10] for name, paths in sorted(annotation_samples.items())
        },
        "metadata_and_license_file_paths": sorted(set(metadata_files), key=str.casefold),
        "descriptive_metadata_files": descriptive_metadata,
    }


def _is_number(value: str) -> bool:
    try:
        return math.isfinite(float(value))
    except ValueError:
        return False


def _near_duplicate_pairs(image_hashes: list[tuple[str, int]]) -> list[dict[str, Any]] | None:
    if len(image_hashes) > NEAR_DUPLICATE_MAX_IMAGES:
        return None
    pairs = []
    for index, (name, image_hash) in enumerate(image_hashes):
        for other_index in range(index + 1, len(image_hashes)):
            other_name, other_hash = image_hashes[other_index]
            distance = (image_hash ^ other_hash).bit_count()
            if distance <= NEAR_DUPLICATE_HAMMING_DISTANCE:
                pairs.append({
                    "image_a": name,
                    "image_b": other_name,
                    "dhash_hamming_distance": distance,
                })
    return pairs


def _project_image_index(root: Path) -> tuple[int, dict[str, list[str]], dict[str, list[str]]]:
    cache_key = str(root.resolve()).casefold()
    if cache_key in _PROJECT_IMAGE_INDEX_CACHE:
        return _PROJECT_IMAGE_INDEX_CACHE[cache_key]

    image_count = 0
    hashes: dict[str, list[str]] = defaultdict(list)
    filenames: dict[str, list[str]] = defaultdict(list)
    excluded_parts = {"external", "prepared", "reports", "farm_validation", "__pycache__"}
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue
        if any(part.casefold() in excluded_parts for part in relative.parts):
            continue
        image_count += 1
        resolved_path = str(path.resolve())
        filenames[path.name.casefold()].append(resolved_path)
        try:
            with path.open("rb") as stream:
                hashes[_sha256_stream(stream)].append(resolved_path)
        except OSError:
            continue
        if image_count % 5000 == 0:
            print(f"Hashed {image_count} existing project images under {root}", file=sys.stderr)

    result = (image_count, dict(hashes), dict(filenames))
    _PROJECT_IMAGE_INDEX_CACHE[cache_key] = result
    return result


def inspect_archive(
    archive_path: Path,
    *,
    compare_root: Path | None = None,
    perform_crc_check: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    archive_path = archive_path.resolve()
    if archive_path.name.casefold().endswith(PARTIAL_SUFFIXES):
        raise IncompleteArchiveError(f"Archive has a partial-download suffix: {archive_path}")
    before = archive_path.stat()
    try:
        archive = zipfile.ZipFile(archive_path)
    except (OSError, zipfile.BadZipFile) as error:
        raise IncompleteArchiveError(f"ZIP is not readable yet: {error}") from error

    with archive:
        files = [info for info in archive.infolist() if not info.is_dir()]
        if perform_crc_check:
            corrupt_member = archive.testzip()
            if corrupt_member is not None:
                raise IncompleteArchiveError(f"ZIP CRC check failed at member: {corrupt_member}")
        after = archive_path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise IncompleteArchiveError("ZIP changed during validation; it may still be downloading")

        image_infos = [
            info for info in files
            if PurePosixPath(info.filename).suffix.lower() in IMAGE_EXTENSIONS
        ]
        all_hashes: dict[str, list[str]] = defaultdict(list)
        filename_groups: dict[str, list[str]] = defaultdict(list)
        dimensions: Counter[str] = Counter()
        modes: Counter[str] = Counter()
        formats: Counter[str] = Counter()
        channel_counts: Counter[str] = Counter()
        corrupt_images: list[dict[str, str]] = []
        image_records: list[dict[str, Any]] = []
        dhashes: list[tuple[str, int]] = []

        for index, info in enumerate(image_infos, start=1):
            image_name = info.filename
            filename_groups[PurePosixPath(image_name).name.casefold()].append(image_name)
            try:
                with archive.open(info, "r") as stream:
                    sha256 = _sha256_stream(stream)
                with archive.open(info, "r") as stream:
                    with Image.open(stream) as image:
                        image.load()
                        width, height = image.size
                        mode = image.mode
                        image_format = image.format or PurePosixPath(image_name).suffix.lstrip(".").upper()
                        channel_count = len(image.getbands())
                        dhash = _dhash(image)
                all_hashes[sha256].append(image_name)
                dimensions[f"{width}x{height}"] += 1
                modes[mode] += 1
                formats[image_format] += 1
                channel_counts[str(channel_count)] += 1
                image_records.append({
                    "path": image_name,
                    "sha256": sha256,
                    "size_bytes": info.file_size,
                    "dimensions": [width, height],
                    "mode": mode,
                })
                dhashes.append((image_name, dhash))
            except (OSError, ValueError, UnidentifiedImageError, RuntimeError, EOFError) as error:
                corrupt_images.append({"path": image_name, "error": f"{type(error).__name__}: {error}"})
            if index % 500 == 0:
                print(f"Inspected {index}/{len(image_infos)} images in {archive_path.name}", file=sys.stderr)

        duplicate_hashes = {
            digest: names for digest, names in sorted(all_hashes.items()) if len(names) > 1
        }
        duplicate_filenames = {
            name: paths for name, paths in sorted(filename_groups.items()) if len(paths) > 1
        }
        annotation_summary = _annotation_inventory(
            archive,
            files,
            {item["path"] for item in image_records},
        )
        dimensions_sorted = sorted(
            ((key, count) for key, count in dimensions.items()),
            key=lambda item: (-item[1], item[0]),
        )
        license_text: dict[str, str] = {}
        for path in annotation_summary["metadata_and_license_file_paths"]:
            if "license" not in PurePosixPath(path).name.casefold() and "licence" not in PurePosixPath(path).name.casefold():
                continue
            try:
                license_text[path] = archive.read(path).decode("utf-8-sig", errors="replace")[:4000]
            except (OSError, RuntimeError, KeyError, zipfile.BadZipFile):
                continue

    cross_dataset_duplicates: dict[str, list[dict[str, Any]]] = {}
    existing_image_count = 0
    existing_filename_matches: dict[str, list[str]] = defaultdict(list)
    if compare_root and compare_root.is_dir():
        existing_image_count, project_hashes, project_filenames = _project_image_index(compare_root)
        candidate_hashes = set(all_hashes)
        cross_dataset_duplicates = {
            digest: {
                "archive_paths": all_hashes[digest],
                "project_paths": project_hashes[digest],
            }
            for digest in sorted(candidate_hashes.intersection(project_hashes))
        }
        existing_filename_matches = defaultdict(list, project_filenames)

    report = {
        "dataset_name": archive_path.stem,
        "status": "inspected",
        "raw_archive_path": str(archive_path),
        "archive_size_bytes": archive_path.stat().st_size,
        "archive_crc_validation": "passed" if perform_crc_check else "not_run",
        "total_files": len(files),
        "total_images": len(image_infos),
        "readable_images": len(image_records),
        "corrupt_images": len(corrupt_images),
        "corrupt_image_samples": corrupt_images[:100],
        "image_formats": dict(sorted(formats.items())),
        "image_modes": dict(sorted(modes.items())),
        "channel_counts": dict(sorted(channel_counts.items())),
        "image_dimensions": {
            "unique_dimension_count": len(dimensions),
            "most_common": [
                {"dimensions": size, "count": count} for size, count in dimensions_sorted[:20]
            ],
            "median_width": median([record["dimensions"][0] for record in image_records]) if image_records else None,
            "median_height": median([record["dimensions"][1] for record in image_records]) if image_records else None,
        },
        "folder_classes_and_image_counts": _folder_classes(item["path"] for item in image_records),
        "folder_class_labels_with_surrounding_whitespace": {
            label: label.strip()
            for label in _folder_classes(item["path"] for item in image_records)
            if label != label.strip()
        },
        "top_level_entries": sorted({
            PurePosixPath(info.filename).parts[0]
            for info in files if PurePosixPath(info.filename).parts
        }, key=str.casefold),
        "file_extensions": dict(sorted(Counter(
            PurePosixPath(info.filename).suffix.lower() or "<no extension>" for info in files
        ).items())),
        "annotations_and_metadata": annotation_summary,
        "license_file_contents": license_text,
        "within_archive_duplicates": {
            "duplicate_filename_groups": duplicate_filenames,
            "duplicate_sha256_groups": duplicate_hashes,
            "exact_duplicate_image_count_beyond_first_copy": sum(
                len(paths) - 1 for paths in duplicate_hashes.values()
            ),
        },
        "near_duplicate_analysis": {
            "method": "64-bit difference hash (dHash), Hamming distance <= 4",
            "image_count_analyzed": len(dhashes) if len(dhashes) <= NEAR_DUPLICATE_MAX_IMAGES else 0,
            "pairs": _near_duplicate_pairs(dhashes),
            "status": "completed" if len(dhashes) <= NEAR_DUPLICATE_MAX_IMAGES else "skipped_above_image_limit",
        },
        "project_overlap": {
            "comparison_root": str(compare_root.resolve()) if compare_root else None,
            "project_image_files_scanned": existing_image_count,
            "cross_dataset_exact_sha256_duplicates": cross_dataset_duplicates,
            "matching_filenames_not_proven_duplicates": {
                filename: paths
                for filename, paths in sorted(existing_filename_matches.items())
                if paths and any(
                    PurePosixPath(record["path"]).name.casefold() == filename
                    for record in image_records
                )
            },
            "cross_dataset_near_duplicates": "not checked; only within-archive dHash comparison is performed",
        },
        "image_file_records": image_records,
    }
    duplicates = {
        "dataset_name": report["dataset_name"],
        "within_archive": report["within_archive_duplicates"],
        "near_duplicates": report["near_duplicate_analysis"],
        "project_overlap": report["project_overlap"],
    }
    return report, duplicates


def _compact(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def discover_expected_archives(roots: list[Path]) -> dict[str, Any]:
    found: dict[str, list[dict[str, Any]]] = {name: [] for name in EXPECTED_ARCHIVES}
    candidates: list[Path] = []
    for root in roots:
        if not root.exists():
            continue
        if root.is_file():
            candidates.append(root)
            continue
        candidates.extend(path for path in root.rglob("*") if path.is_file())

    expected_names = {
        name: _compact(Path(name).stem) for name in EXPECTED_ARCHIVES
    }
    for path in candidates:
        candidate_name = path.name
        candidate_core = candidate_name
        for suffix in PARTIAL_SUFFIXES:
            if candidate_core.casefold().endswith(suffix):
                candidate_core = candidate_core[:-len(suffix)]
                break
        compact_candidate = _compact(candidate_core)
        for expected_name, expected_core in expected_names.items():
            if compact_candidate == expected_core or compact_candidate == _compact(expected_name):
                found[expected_name].append({
                    "path": str(path.resolve()),
                    "size_bytes": path.stat().st_size,
                    "partial_suffix_detected": candidate_core != candidate_name,
                })
    return {
        name: {
            "dataset_key": EXPECTED_ARCHIVES[name],
            "status": "candidate_found" if matches else "not_found",
            "candidates": sorted(matches, key=lambda item: item["path"].casefold()),
        }
        for name, matches in found.items()
    }


def _dataset_recommendations(inventory: dict[str, Any]) -> dict[str, Any]:
    classes = inventory["folder_classes_and_image_counts"]
    class_text = " ".join(classes).casefold()
    annotation_formats = inventory["annotations_and_metadata"]["annotation_format_counts"]
    has_boxes = any("bounding-box" in name.casefold() or "voc" in name.casefold() for name in annotation_formats)
    has_polygons = any("polygon" in name.casefold() or "segmentation" in name.casefold() for name in annotation_formats)
    has_class_folders = bool(classes)
    disease_terms = ("disease", "infect", "mold", "mould", "healthy", "contamin")
    disease_labeled = any(term in class_text for term in disease_terms)
    return {
        "DETECTION DATA": {
            "assessment": "candidate; inspect labels and boxes visually" if has_boxes else "no box annotations detected",
            "evidence": inventory["annotations_and_metadata"]["annotation_format_counts"],
        },
        "CLASSIFICATION DATA": {
            "assessment": "candidate if folder labels are image-level classes" if has_class_folders else "no class-folder structure detected",
            "evidence": classes,
        },
        "DISEASE/HEALTH DATA": {
            "assessment": "possible image-level disease labels; semantics need review" if disease_labeled else "no disease/health class names detected",
            "evidence": classes,
        },
        "CONTAMINATION DATA": {
            "assessment": "possible only if labels explicitly identify contamination and are visually verified" if disease_labeled else "no contamination-specific class names detected",
            "evidence": classes,
        },
        "HARD NEGATIVE DATA": {
            "assessment": "not established; every candidate negative requires manual review",
            "evidence": "No image is automatically declared a negative.",
        },
        "GENERALIZATION DATA": {
            "assessment": "possible external-domain evaluation after checking source, capture conditions, and duplicate leakage",
            "evidence": "Dataset origin differs from the farm; do not mix with farm validation.",
        },
        "VALIDATION-ONLY DATA": {
            "assessment": "candidate for a separate external holdout; not farm validation",
            "evidence": "Keep capture/source groups together and retain a disjoint test set.",
        },
        "NOT USEFUL / INCOMPATIBLE": {
            "assessment": "cannot be determined from metadata alone",
            "evidence": "Review representative images, labels, licensing, and annotation quality before use.",
        },
        "SEGMENTATION DATA": {
            "assessment": "candidate segmentation labels detected" if has_polygons else "no segmentation annotations detected",
            "evidence": inventory["annotations_and_metadata"]["annotation_format_counts"],
        },
    }


def _class_balance(class_counts: dict[str, int]) -> dict[str, Any]:
    total = sum(class_counts.values())
    largest = max(class_counts.values(), default=0)
    smallest = min(class_counts.values(), default=0)
    return {
        "total_images": total,
        "class_percentages": {
            label: (count / total * 100 if total else 0.0)
            for label, count in class_counts.items()
        },
        "majority_to_minority_ratio": (
            largest / smallest if smallest else None
        ),
        "majority_class": max(class_counts, key=class_counts.get) if class_counts else None,
        "minority_class": min(class_counts, key=class_counts.get) if class_counts else None,
    }


def _label_mapping_analysis(inventories: list[dict[str, Any]]) -> str:
    disease_inventory = next(
        (
            item for item in inventories
            if "disease" in item["dataset_name"].casefold()
            or "single_infected" in item["dataset_name"].casefold()
        ),
        None,
    )
    lines = [
        "# Health-class label compatibility",
        "",
        "Current MycoField checkpoint classes (in checkpoint order): "
        + ", ".join(f"`{name}`" for name in CURRENT_HEALTH_CLASSES) + ".",
        "",
        "No external label mapping is applied automatically. Raw labels must remain unchanged.",
        "",
    ]
    if disease_inventory is None:
        lines += [
            "**Status: WAITING.** The Mushroom Disease Dataset ZIP has not been found and inspected.",
            "",
            "Do not train or map labels until the archive is complete and its classes and images are reviewed.",
        ]
        return "\n".join(lines) + "\n"
    external_labels = set(disease_inventory["folder_classes_and_image_counts"])
    external_labels.update(disease_inventory["annotations_and_metadata"]["annotation_class_names"])
    lines += [
        "| External label | Possible MycoField label | Confidence | Reason | Action |",
        "|---|---|---|---|---|",
    ]
    normalized_classes = {_compact(label): label for label in CURRENT_HEALTH_CLASSES}
    for label in sorted(external_labels, key=str.casefold):
        possible = normalized_classes.get(_compact(label))
        if possible == "healthy":
            lines.append(
                f"| `{label}` | `{possible}` | Medium | Label name matches, but this archive shares exact images with the existing local health dataset; verify provenance and target definitions before using it. | REVIEW |"
            )
        elif possible == "mixed_infected":
            lines.append(
                f"| `{label}` | `{possible}` | Low | Broad mixed-condition label; metadata says healthy+mold or mold+mold, which may not match the existing mixed-infection definition. | REVIEW |"
            )
        else:
            lines.append(
                f"| `{label}` | None | Low | “Single infected” is not disease-specific; metadata mentions suspected Trichoderma, Aspergillus, or Rhizopus and does not map to single black/green mold safely. | REVIEW |"
            )
    if not external_labels:
        lines.append("| *(no class labels detected)* | None | Low | No reliable class names were detected in metadata. | REVIEW |")
    return "\n".join(lines) + "\n"


def _markdown_report(
    inventories: list[dict[str, Any]],
    discovery: dict[str, Any],
    searched_roots: list[Path],
    project_datasets: list[dict[str, Any]],
) -> str:
    lines = [
        "# External dataset inventory",
        "",
        "This report is an inventory only. It does not extract archives, alter source data,",
        "train models, or claim any performance improvement.",
        "",
        "## Archive discovery",
        "",
        f"Searched roots: {', '.join(f'`{path}`' for path in searched_roots) or 'none specified'}.",
        "",
    ]
    for name, result in discovery.items():
        lines.append(f"- **{name}:** `{result['status']}`")
        for candidate in result["candidates"]:
            lines.append(f"  - `{candidate['path']}` ({candidate['size_bytes']} bytes; partial={candidate['partial_suffix_detected']})")
    lines += ["", "## Inspected datasets", ""]
    if not inventories:
        lines += [
            "No complete archive has been inspected yet.",
            "",
            "The Bangladesh dataset archive was subsequently supplied at "
            "`D:\\download\\Mushroom Image Dataset (Bangladesh, 2024).zip` and must be validated "
            "and inventoried by running this script with that exact `--archive` path.",
            "",
            "The disease dataset remains WAITING until its ZIP is found and complete.",
        ]
        return "\n".join(lines) + "\n"
    for item in inventories:
        lines += [
            f"### {item['dataset_name']}",
            "",
            f"- Status: **{item['status']}**",
            f"- Raw archive: `{item['raw_archive_path']}`",
            f"- Size: {item['archive_size_bytes']} bytes",
            f"- Total files / images: {item['total_files']} / {item['total_images']}",
            f"- Readable / corrupted images: {item['readable_images']} / {item['corrupt_images']}",
            f"- Image formats: `{json.dumps(item['image_formats'], ensure_ascii=False)}`",
            f"- Class-folder labels: `{json.dumps(item['folder_classes_and_image_counts'], ensure_ascii=False)}`",
            f"- Class balance: `{json.dumps(_class_balance(item['folder_classes_and_image_counts']), ensure_ascii=False)}`",
            f"- Non-image file extensions: `{json.dumps(item['file_extensions'], ensure_ascii=False)}`",
            f"- Annotation formats: `{json.dumps(item['annotations_and_metadata']['annotation_format_counts'], ensure_ascii=False)}`",
            f"- Annotation record counts: `{json.dumps(item['annotations_and_metadata']['annotation_record_counts'], ensure_ascii=False)}`",
            f"- License evidence: `{json.dumps(item['annotations_and_metadata']['metadata_and_license_file_paths'], ensure_ascii=False)}`",
            "",
        ]
        if item["folder_class_labels_with_surrounding_whitespace"]:
            lines.append(
                "WARNING: folder labels contain leading/trailing whitespace: "
                + f"`{json.dumps(item['folder_class_labels_with_surrounding_whitespace'], ensure_ascii=False)}`. "
                + "Preserve source labels, but normalize deliberately in any prepared copy."
            )
            lines.append("")
        metadata = item["annotations_and_metadata"]["descriptive_metadata_files"]
        for metadata_path, metadata_text in metadata.items():
            lines.append(f"#### Embedded metadata: `{metadata_path}`")
            lines.append("")
            for metadata_line in metadata_text.strip().splitlines():
                lines.append(f"    {metadata_line}")
            lines.append("")
        declared_total = re.search(
            r"(?im)^\s*Total Images:\s*([\d,]+)\s*$",
            "\n".join(metadata.values()),
        )
        if declared_total:
            declared = int(declared_total.group(1).replace(",", ""))
            if declared != item["total_images"]:
                lines += [
                    f"WARNING: Embedded metadata declares {declared} images, but the archive contains "
                    f"{item['total_images']} image files. The archive count is what was inspected.",
                    "",
                ]
        lines += [
            "#### Potential use (metadata-based; requires manual review)",
            "",
        ]
        for label, recommendation in _dataset_recommendations(item).items():
            lines.append(f"- **{label}:** {recommendation['assessment']}.")
        lines += [
            "",
            "Dimensions (top 20):",
            "",
            "| Dimensions | Images |",
            "|---|---:|",
        ]
        for row in item["image_dimensions"]["most_common"]:
            lines.append(f"| {row['dimensions']} | {row['count']} |")
        lines += [
            "",
            (
                "Duplicate summary: "
                f"{item['within_archive_duplicates']['exact_duplicate_image_count_beyond_first_copy']} "
                "extra exact duplicate image copies within this archive; "
                f"{len(item['project_overlap']['cross_dataset_exact_sha256_duplicates'])} "
                "cross-project exact SHA-256 matches; "
                f"{len(item['near_duplicate_analysis']['pairs'] or [])} within-archive "
                "near-duplicate pairs by dHash (when analysis completed)."
            ),
            "Full filename/hash matches and duplicate paths are in `duplicate_report.json`.",
            "No dataset has been copied into `data/farm_validation/`.",
            "",
        ]
    lines += ["## Existing local project datasets", ""]
    for dataset in project_datasets:
        lines += [
            f"### {dataset['dataset_name']}",
            "",
            f"- Status: `{dataset['status']}`",
            f"- Path: `{dataset['path']}`",
            f"- Intended task: {dataset['intended_task']}",
            f"- Image count / formats: {dataset.get('total_images', 0)} / `{json.dumps(dataset.get('image_formats', {}), ensure_ascii=False)}`",
            f"- Class folders: `{json.dumps(dataset.get('class_folder_image_counts', {}), ensure_ascii=False)}`",
            f"- Split class counts: `{json.dumps(dataset.get('split_class_image_counts', {}), ensure_ascii=False)}`",
            f"- Annotation sidecar counts: `{json.dumps(dataset.get('annotation_sidecar_file_counts', {}), ensure_ascii=False)}`",
        ]
        if "yolo_data_yaml" in dataset:
            lines.append(
                f"- YOLO config: names=`{json.dumps(dataset['yolo_data_yaml']['names'], ensure_ascii=False)}`, "
                f"boxes=`{json.dumps(dataset['yolo_data_yaml']['annotation_box_counts'], ensure_ascii=False)}`, "
                f"empty labels={dataset['yolo_data_yaml']['empty_label_files']}, "
                f"invalid rows={dataset['yolo_data_yaml']['invalid_label_files_or_rows']}."
            )
        if dataset.get("split_validation"):
            validation = dataset["split_validation"]
            lines.append(
                f"- Split validation: **{validation['status']}**; "
                f"errors={validation['error_count']}, warnings={validation['warning_count']}, "
                f"exact duplicate pairs={validation['exact_duplicate_pairs']}, "
                f"cross-split near-duplicate pairs={validation['near_duplicate_cross_split_pairs']}, "
                f"source-group leakage={validation['source_group_leakage_count']}."
            )
        if dataset.get("local_metadata_files"):
            lines.append("- Local metadata files:")
            for metadata_path, metadata_text in dataset["local_metadata_files"].items():
                lines.append(f"  - `{metadata_path}`: {metadata_text.strip().replace(chr(10), ' ')[:1000]}")
        if dataset.get("decoder_required_or_not_supported_by_pillow"):
            lines.append(
                f"- Decoder note: `{json.dumps(dataset['decoder_required_or_not_supported_by_pillow'], ensure_ascii=False)}`; "
                "these source files are not counted as corrupt."
            )
        if dataset.get("image_dimensions"):
            lines.append(
                f"- Dimensions/modes: `{json.dumps(dataset['image_dimensions'], ensure_ascii=False)}`"
            )
        if dataset["status"] == "present_empty":
            lines.append("- No images are staged here; do not assume the referenced external dataset is present.")
        lines.append("")
    lines += [
        "## Additional user-identified Roboflow sources",
        "",
        "The entries below are leads supplied by the project owner, not datasets verified or downloaded by this inventory. "
        "Counts, classes, and licenses are owner-provided estimates until checked against the actual exports.",
        "A public-page metadata attempt on 2026-09-30 returned HTTP 403 for the fruiting-bag, contamination-v3, oyster-test, and workspace pages. "
        "The immature/mature and mushroom-classification pages returned only the upload shell. No project metadata was independently confirmed.",
        "",
    ]
    roboflow_sources = [
        ("Oyster Fruiting Bag Contamination Detection", "https://universe.roboflow.com/oyster-mushroom-fruiting-bag/contamination-detection-ozkwx", "contamination detection"),
        ("Mushroom Contamination Detection v3", "https://universe.roboflow.com/capstone-ewu/mushroom-contamination-detection/dataset/3", "contamination detection"),
        ("Oyster Test", "https://universe.roboflow.com/oyster-mushroom-lqzgu/oyster-test", "maturity / quality detection"),
        ("Oyster Immature/Mature", "https://universe.roboflow.com/ros2-plan/oyster-mushroom-bkezg", "growth-stage detection"),
        ("Mushroom Classification", "https://universe.roboflow.com/mushroom-01i2l/mushroom-1gbeb", "species/category classification"),
        ("Oyster Mushroom Workspace", "https://universe.roboflow.com/oyster-mushroom-lqzgu", "multiple candidate projects; inspect before selection"),
    ]
    page_results = {
        "https://universe.roboflow.com/oyster-mushroom-fruiting-bag/contamination-detection-ozkwx":
            "web fetch returned HTTP 403; metadata not independently verified",
        "https://universe.roboflow.com/capstone-ewu/mushroom-contamination-detection/dataset/3":
            "web fetch returned HTTP 403; metadata not independently verified",
        "https://universe.roboflow.com/oyster-mushroom-lqzgu/oyster-test":
            "web fetch returned HTTP 403; metadata not independently verified",
        "https://universe.roboflow.com/ros2-plan/oyster-mushroom-bkezg":
            "web fetch returned only the upload shell; metadata not independently verified",
        "https://universe.roboflow.com/mushroom-01i2l/mushroom-1gbeb":
            "web fetch returned only the upload shell; metadata not independently verified",
        "https://universe.roboflow.com/oyster-mushroom-lqzgu":
            "web fetch returned HTTP 403; metadata not independently verified",
    }
    for title, url, purpose in roboflow_sources:
        lines.append(
            f"- **{title}** — [{url}]({url}); intended use: {purpose}; current local export: not found; "
            f"download status: not downloaded; metadata check: {page_results[url]}."
        )
    lines.append("")
    lines += [
        "## Model and split safety",
        "",
        "Keep detector, general classification, disease/health, contamination, and farm-validation",
        "data separate. Do not create random image-level splits when capture/session/bag/source",
        "metadata indicates related images; use group-aware splits and keep the external test set",
        "untouched until model selection is complete. This inspection does not initiate training.",
        "",
    ]
    return "\n".join(lines)


def _cross_archive_duplicates(inventories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    owners: dict[str, list[dict[str, str]]] = defaultdict(list)
    for inventory in inventories:
        for record in inventory.get("image_file_records", []):
            owners[record["sha256"]].append({
                "dataset_name": inventory["dataset_name"],
                "archive_path": record["path"],
            })
    duplicates = []
    for digest, records in sorted(owners.items()):
        datasets = {record["dataset_name"] for record in records}
        if len(datasets) > 1:
            duplicates.append({
                "sha256": digest,
                "images": records,
            })
    return duplicates


def _duplicate_markdown(
    duplicate_reports: list[dict[str, Any]],
    cross_archive: list[dict[str, Any]],
) -> str:
    lines = [
        "# Dataset duplicate report",
        "",
        "Raw archives and existing project files were not modified or deleted.",
        "",
        "## Exact duplicates within each external archive",
        "",
    ]
    for report in duplicate_reports:
        duplicate_groups = report["within_archive"]["duplicate_sha256_groups"]
        extra_count = report["within_archive"]["exact_duplicate_image_count_beyond_first_copy"]
        project_matches = report["project_overlap"]["cross_dataset_exact_sha256_duplicates"]
        near = report["near_duplicates"]
        lines += [
            f"### {report['dataset_name']}",
            "",
            f"- Extra exact image copies within archive: **{extra_count}** ({len(duplicate_groups)} SHA-256 groups).",
            f"- Exact SHA-256 groups shared with project data: **{len(project_matches)}**.",
            f"- Within-archive dHash near-duplicate pairs at distance <= 4: "
            f"**{len(near['pairs'] or []) if near['status'] == 'completed' else 'not measured'}**.",
            "",
        ]
        for digest, paths in duplicate_groups.items():
            lines.append(f"- `{digest}`")
            lines.extend(f"  - `{path}`" for path in paths)
        for digest, detail in project_matches.items():
            lines.append(f"- Shared with project data `{digest}`")
            lines.extend(f"  - archive: `{path}`" for path in detail["archive_paths"])
            lines.extend(f"  - project: `{path}`" for path in detail["project_paths"])
        lines.append("")
    lines += [
        "## Exact duplicates across newly inspected archives",
        "",
        f"Found **{len(cross_archive)}** cross-archive exact duplicate hash group(s).",
        "",
    ]
    for duplicate in cross_archive:
        lines.append(f"- `{duplicate['sha256']}`")
        lines.extend(
            f"  - `{image['dataset_name']}`: `{image['archive_path']}`"
            for image in duplicate["images"]
        )
    if not cross_archive:
        lines.append("- None found.")
    lines += [
        "",
        "## Leakage and interpretation",
        "",
        "Per-split duplicate and near-duplicate findings for existing project datasets are in "
        "`existing_health_dataset_validation.json`, `existing_oyster_yolo_validation.json`, and "
        "`existing_contamination_validation.json`. The Bangladesh candidate's source groups are "
        "kept together in its split manifests. Cross-project near-duplicate comparison was not "
        "performed; filename matches alone are not treated as proof of duplication.",
        "",
    ]
    return "\n".join(lines)


def write_reports(
    report_dir: Path,
    inventories: list[dict[str, Any]],
    duplicate_reports: list[dict[str, Any]],
    discovery: dict[str, Any],
    searched_roots: list[Path],
    project_datasets: list[dict[str, Any]],
    cross_archive_duplicates: list[dict[str, Any]],
) -> None:
    report_dir.mkdir(parents=True, exist_ok=True)
    combined = {
        "status": "inspected" if inventories else "waiting",
        "discovered_archives": discovery,
        "searched_roots": [str(path) for path in searched_roots],
        "existing_project_data_roots": [
            "data/oyster_mushroom_yolo",
            "data/oyster_source",
            "data/mushroom_disease_classification",
            "data/mushroom_disease_mendeley",
            "data/mushroom_disease_source",
            "data/contamination_kaggle",
            "data/mushroom_roboflow",
            "data/captured_images",
        ],
        "datasets": [
            {
                key: value for key, value in item.items()
                if key not in {"image_file_records", "archive_contents_index"}
            }
            | {"potential_uses": _dataset_recommendations(item)}
            | {"class_balance": _class_balance(item["folder_classes_and_image_counts"])}
            for item in inventories
        ],
        "cross_archive_exact_duplicates": cross_archive_duplicates,
        "existing_project_datasets": project_datasets,
        "additional_user_identified_roboflow_sources_not_located_locally": [
            {
                "dataset": "Oyster Mushroom Fruiting Bag — Contamination Detection",
                "source_url": "https://universe.roboflow.com/oyster-mushroom-fruiting-bag/contamination-detection-ozkwx",
                "user_provided_estimates_not_independently_verified": {
                    "images": 4619,
                    "classes": ["Healthy", "Contaminated"],
                    "task": "object detection",
                    "license": "CC BY 4.0",
                },
                "public_page_fetch_result": "HTTP 403; metadata not independently verified",
                "status": "not_located_in_project; not downloaded",
            },
            {
                "dataset": "Mushroom Contamination Detection v3",
                "source_url": "https://universe.roboflow.com/capstone-ewu/mushroom-contamination-detection/dataset/3",
                "user_provided_estimates_not_independently_verified": {
                    "images": 1742,
                    "classes": ["Contamination"],
                    "task": "object detection",
                },
                "public_page_fetch_result": "HTTP 403; metadata not independently verified",
                "status": "not_located_in_project; not downloaded",
            },
            {
                "dataset": "Oyster Test",
                "source_url": "https://universe.roboflow.com/oyster-mushroom-lqzgu/oyster-test",
                "user_provided_estimates_not_independently_verified": {
                    "images": 841,
                    "classes": [
                        "Oyster Mushroom Class-Mature Quality-Grade A",
                        "Oyster Mushroom Class-Overmature Quality-Grade B",
                    ],
                    "task": "object detection",
                },
                "public_page_fetch_result": "HTTP 403; metadata not independently verified",
                "status": "not_located_in_project; not downloaded",
            },
            {
                "dataset": "Oyster Mushroom Immature/Mature",
                "source_url": "https://universe.roboflow.com/ros2-plan/oyster-mushroom-bkezg",
                "user_provided_estimates_not_independently_verified": {
                    "images": 2000,
                    "classes": ["immature mushroom", "mature mushroom"],
                    "task": "object detection",
                },
                "public_page_fetch_result": "Only the upload shell was returned; metadata not independently verified",
                "status": "not_located_in_project; not downloaded",
            },
            {
                "dataset": "Mushroom Classification",
                "source_url": "https://universe.roboflow.com/mushroom-01i2l/mushroom-1gbeb",
                "user_provided_estimates_not_independently_verified": {
                    "images": 2447,
                    "classes": "12 classes (provided list is incomplete)",
                    "task": "classification",
                },
                "public_page_fetch_result": "Only the upload shell was returned; metadata not independently verified",
                "status": "not_located_in_project; not downloaded",
            },
            {
                "dataset": "Oyster Mushroom Roboflow workspace",
                "source_url": "https://universe.roboflow.com/oyster-mushroom-lqzgu",
                "user_provided_estimates_not_independently_verified": {
                    "projects": [
                        "mushroom_classification_v3", "mushroom_size_v1", "white_oyster_quality",
                        "white_oyster_maturity_v1", "mushroom_shape_v1", "mushroom_damage_v1",
                        "mushroom_detection_YOLO", "pink_oyster_maturity_v1",
                        "pink_oyster_maturity_v2", "white_oyster_fordownload",
                    ],
                },
                "public_page_fetch_result": "HTTP 403; metadata not independently verified",
                "status": "workspace contents not inspected; not downloaded",
            },
        ],
        "training_performed": False,
        "production_models_modified": False,
    }
    (report_dir / "dataset_inventory.json").write_text(
        json.dumps(combined, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (report_dir / "duplicate_report.json").write_text(
        json.dumps({
            "within_and_against_project": duplicate_reports,
            "cross_archive_exact_duplicates": cross_archive_duplicates,
        }, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (report_dir / "duplicate_report.md").write_text(
        _duplicate_markdown(duplicate_reports, cross_archive_duplicates),
        encoding="utf-8",
    )
    (report_dir / "dataset_inventory.md").write_text(
        _markdown_report(inventories, discovery, searched_roots, project_datasets),
        encoding="utf-8",
    )
    (report_dir / "label_mapping_analysis.md").write_text(
        _label_mapping_analysis(inventories),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive",
        type=Path,
        action="append",
        default=[],
        help="Complete input ZIP; repeat for more than one archive. Archives are never extracted.",
    )
    parser.add_argument(
        "--search-root",
        type=Path,
        action="append",
        default=[],
        help="Root to search for the two expected ZIPs and partial-download files.",
    )
    parser.add_argument(
        "--compare-root",
        type=Path,
        action="append",
        default=[],
        help="Existing project dataset root to compare by filename and SHA-256; repeatable.",
    )
    parser.add_argument(
        "--report-dir",
        type=Path,
        default=Path("data/reports/dataset_inventory"),
        help="Report output directory on the project drive.",
    )
    parser.add_argument(
        "--no-crc-check",
        action="store_true",
        help="Skip full ZIP CRC validation (not recommended for final inventory).",
    )
    args = parser.parse_args()

    search_roots = args.search_root
    discovery = discover_expected_archives(search_roots)
    archive_paths = args.archive or [
        Path(candidate["path"])
        for result in discovery.values()
        for candidate in result["candidates"]
        if not candidate["partial_suffix_detected"]
    ]
    compare_roots = args.compare_root or [Path("data")]
    inventories: list[dict[str, Any]] = []
    duplicate_reports: list[dict[str, Any]] = []
    errors: list[str] = []
    for archive_path in archive_paths:
        if not archive_path.is_file():
            errors.append(f"Archive does not exist: {archive_path}")
            continue
        try:
            root_inventory = None
            root_duplicates = None
            for compare_root in compare_roots:
                inventory, duplicates = inspect_archive(
                    archive_path,
                    compare_root=compare_root,
                    perform_crc_check=not args.no_crc_check,
                )
                if root_inventory is None:
                    root_inventory = inventory
                    root_duplicates = duplicates
                else:
                    root_inventory["project_overlap"]["project_image_files_scanned"] += (
                        inventory["project_overlap"]["project_image_files_scanned"]
                    )
                    root_inventory["project_overlap"]["cross_dataset_exact_sha256_duplicates"].update(
                        inventory["project_overlap"]["cross_dataset_exact_sha256_duplicates"]
                    )
            if root_inventory is not None and root_duplicates is not None:
                inventories.append(root_inventory)
                duplicate_reports.append(root_duplicates)
        except (OSError, ValueError, zipfile.BadZipFile, IncompleteArchiveError) as error:
            errors.append(f"{archive_path}: {error}")

    report_dir = args.report_dir
    project_datasets = inspect_project_datasets(Path(__file__).resolve().parents[1])
    cross_archive_duplicates = _cross_archive_duplicates(inventories)
    write_reports(
        report_dir,
        inventories,
        duplicate_reports,
        discovery,
        search_roots,
        project_datasets,
        cross_archive_duplicates,
    )
    print(json.dumps({
        "status": "inspected" if inventories else "waiting",
        "inspected_archives": [item["raw_archive_path"] for item in inventories],
        "discovered_archives": discovery,
        "errors": errors,
        "reports": {
            "inventory_json": str((report_dir / "dataset_inventory.json").resolve()),
            "inventory_markdown": str((report_dir / "dataset_inventory.md").resolve()),
            "duplicates_json": str((report_dir / "duplicate_report.json").resolve()),
            "duplicates_markdown": str((report_dir / "duplicate_report.md").resolve()),
            "label_mapping_markdown": str((report_dir / "label_mapping_analysis.md").resolve()),
        },
        "training_performed": False,
        "production_models_modified": False,
    }, indent=2, ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
