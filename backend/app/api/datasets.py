from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import re
import shutil
import stat
import uuid
import zipfile
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Any

import yaml
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from sqlalchemy import func
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from ..core.database import get_db
from ..models.datasets import (
    AnnotationProvenance,
    AnnotationRevision,
    AnnotationReviewEvent,
    Dataset,
    DatasetClass,
    DatasetImage,
    DatasetInspection,
    ImageAnnotation,
)

router = APIRouter(prefix="/api/v1/datasets", tags=["datasets"])
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_ROOT = PROJECT_ROOT / "data" / "dataset_manager"
MAX_ARCHIVE_BYTES = 3 * 1024 * 1024 * 1024
MAX_ARCHIVE_EXPANDED_BYTES = 6 * 1024 * 1024 * 1024
MULTI_GIB = 1024**3
MAX_ARCHIVE_MEMBERS = 50_000
MAX_IMAGES_PER_DATASET = 20_000
MAX_IMAGE_BYTES = 30 * 1024 * 1024
MAX_MULTI_IMAGE_UPLOAD_BYTES = 3 * 1024 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
SPLITS = {"train", "val", "valid", "test"}
YOLO_CLASS_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
ANNOTATION_REVIEW_STATUSES = {
    "draft",
    "reviewed",
    "confirmed",
    "confirmed_negative",
    "uncertain",
    "rejected",
    "skipped",
    "unknown",
    "needs_annotation",
    "needs_review",
}


def _format_gib(size: int) -> str:
    return f"{size / MULTI_GIB:g} GiB"


def _safe_upload_name(filename: str | None) -> str:
    name = (filename or "upload").replace("\\", "/").split("/")[-1]
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip(" .")
    if not name or name in {".", ".."}:
        raise HTTPException(status_code=400, detail="A valid filename is required")
    return name[:200]


def _safe_archive_path(name: str) -> PurePosixPath:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if (
        not normalized
        or normalized.startswith("/")
        or re.match(r"^[A-Za-z]:", normalized)
        or any(part in {"", ".", ".."} for part in path.parts)
        or "\x00" in normalized
    ):
        raise ValueError("Archive contains an unsafe path")
    return path


def _zip_member_digest(zf: zipfile.ZipFile, info: zipfile.ZipInfo) -> str:
    digest = hashlib.sha256()
    with zf.open(info) as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _read_yaml(zf: zipfile.ZipFile, yaml_path: str) -> dict[str, Any]:
    if zf.getinfo(yaml_path).file_size > 2 * 1024 * 1024:
        raise ValueError("data.yaml exceeds the 2 MB limit")
    try:
        result = yaml.safe_load(zf.read(yaml_path).decode("utf-8-sig"))
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ValueError(f"Could not parse {yaml_path}: {exc}") from exc
    if not isinstance(result, dict):
        raise ValueError(f"{yaml_path} must contain a YAML mapping")
    return result


def _class_map(config: dict[str, Any]) -> dict[int, str]:
    names = config.get("names", {})
    if isinstance(names, list):
        return {index: str(name) for index, name in enumerate(names)}
    if isinstance(names, dict):
        try:
            return {int(key): str(value) for key, value in names.items()}
        except (TypeError, ValueError) as exc:
            raise ValueError("data.yaml has a non-numeric class ID") from exc
    return {}


def _label_path_for_image(image_path: PurePosixPath) -> PurePosixPath | None:
    parts = list(image_path.parts)
    for index, part in enumerate(parts):
        if part.casefold() == "images":
            parts[index] = "labels"
            parts[-1] = f"{PurePosixPath(parts[-1]).stem}.txt"
            return PurePosixPath(*parts)
    return None


def _decode_image(data: bytes, filename: str | None = None) -> tuple[int, int]:
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds the 30 MB per-image limit")
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Image format must be JPG, JPEG, PNG, or WEBP")
            width, height = image.size
            if width * height > MAX_IMAGE_PIXELS:
                raise ValueError("Image dimensions exceed the 40-megapixel safety limit")
            expected_format = {
                ".jpg": "JPEG",
                ".jpeg": "JPEG",
                ".png": "PNG",
                ".webp": "WEBP",
            }.get(Path(filename).suffix.lower()) if filename else None
            if expected_format and image.format != expected_format:
                raise ValueError(f"File extension does not match its {image.format} image content")
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image.load()
            return width, height
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValueError("Image dimensions exceed the safe limit") from exc
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"Image cannot be decoded: {exc}") from exc


def _parse_yolo_label(
    text: str,
    class_names: dict[int, str],
    image_path: str,
    label_path: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    boxes: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    for line_number, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        if not line:
            continue
        fields = line.split()
        if len(fields) != 5:
            invalid.append({"image_path": image_path, "label_path": label_path, "line": line_number, "reason": "Expected five YOLO fields"})
            continue
        try:
            class_id = int(fields[0])
            x_center, y_center, width, height = map(float, fields[1:])
        except ValueError:
            invalid.append({"image_path": image_path, "label_path": label_path, "line": line_number, "reason": "Invalid numeric class ID or coordinate"})
            continue
        values = (x_center, y_center, width, height)
        reasons = []
        if class_id not in class_names:
            reasons.append(f"Undeclared class ID {class_id}")
        if not all(math.isfinite(value) for value in values):
            reasons.append("Coordinates must be finite")
        elif not (0 <= x_center <= 1 and 0 <= y_center <= 1 and 0 < width <= 1 and 0 < height <= 1):
            reasons.append("Coordinates are outside YOLO normalized ranges")
        elif x_center - width / 2 < -1e-9 or y_center - height / 2 < -1e-9 or x_center + width / 2 > 1 + 1e-9 or y_center + height / 2 > 1 + 1e-9:
            reasons.append("Bounding box extends outside image boundaries")
        if reasons:
            invalid.append({"image_path": image_path, "label_path": label_path, "line": line_number, "reason": "; ".join(reasons)})
            continue
        boxes.append({
            "class_id": class_id,
            "class_name": class_names[class_id],
            "x_center": x_center,
            "y_center": y_center,
            "width": width,
            "height": height,
        })
    return boxes, invalid


def inspect_archive(archive_path: Path, source_filename: str) -> dict[str, Any]:
    try:
        zf = zipfile.ZipFile(archive_path)
    except zipfile.BadZipFile as exc:
        raise ValueError("The uploaded file is not a valid ZIP archive") from exc
    with zf:
        infos = [item for item in zf.infolist() if not item.is_dir()]
        if len(infos) > MAX_ARCHIVE_MEMBERS:
            raise ValueError(f"ZIP contains more than {MAX_ARCHIVE_MEMBERS:,} files")
        total_size = 0
        safe_infos: dict[str, zipfile.ZipInfo] = {}
        duplicate_archive_members: list[str] = []
        suspicious_files: list[str] = []
        for info in infos:
            archive_name = info.filename
            path = _safe_archive_path(archive_name)
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise ValueError(f"ZIP contains a symbolic link: {archive_name}")
            total_size += info.file_size
            if info.file_size < 0 or total_size > MAX_ARCHIVE_EXPANDED_BYTES:
                raise ValueError("ZIP expanded size exceeds the 2 GB safety limit")
            existing = safe_infos.get(archive_name.casefold())
            if existing:
                if (
                    existing.filename != archive_name
                    or existing.file_size != info.file_size
                    or existing.CRC != info.CRC
                    or _zip_member_digest(zf, existing) != _zip_member_digest(zf, info)
                ):
                    raise ValueError(f"ZIP contains conflicting duplicate paths: {archive_name}")
                duplicate_archive_members.append(archive_name)
            else:
                safe_infos[archive_name.casefold()] = info
            suffix = path.suffix.lower()
            if suffix not in IMAGE_EXTENSIONS | {".txt", ".yaml", ".yml"} and path.name.casefold() not in {"readme.txt", "readme.dataset.txt", "readme.roboflow.txt"}:
                suspicious_files.append(archive_name)
            if suffix == ".txt" and "labels" in {part.casefold() for part in path.parts} and info.file_size > 10 * 1024 * 1024:
                raise ValueError(f"Label file exceeds the 10 MB limit: {archive_name}")

        yaml_paths = [info.filename for info in infos if PurePosixPath(info.filename).name.casefold() == "data.yaml"]
        yaml_paths.sort(key=lambda value: (len(PurePosixPath(value).parts), value.casefold()))
        config = _read_yaml(zf, yaml_paths[0]) if yaml_paths else {}
        classes = _class_map(config)
        declared_class_count = config.get("nc")
        configuration_errors: list[str] = []
        if declared_class_count is not None:
            try:
                declared_class_count = int(declared_class_count)
                if declared_class_count <= 0:
                    configuration_errors.append("data.yaml nc must be a positive integer")
                elif declared_class_count != len(classes):
                    configuration_errors.append("data.yaml nc does not match the number of declared class names")
            except (TypeError, ValueError):
                configuration_errors.append("data.yaml nc must be a non-negative integer")
        if classes and sorted(classes) != list(range(len(classes))):
            configuration_errors.append("Class IDs in data.yaml must start at 0 and be contiguous")

        image_infos = [
            info for info in infos
            if PurePosixPath(info.filename).suffix.lower() in IMAGE_EXTENSIONS
        ]
        if len(image_infos) > MAX_IMAGES_PER_DATASET:
            raise ValueError(f"ZIP contains more than {MAX_IMAGES_PER_DATASET:,} images")
        image_infos.sort(key=lambda item: item.filename.casefold())
        split_counts: Counter[str] = Counter()
        resolutions: Counter[str] = Counter()
        class_counts: Counter[str] = Counter()
        images: list[dict[str, Any]] = []
        corrupt_images: list[dict[str, str]] = []
        missing_labels: list[str] = []
        orphan_labels: list[str] = []
        invalid_annotations: list[dict[str, Any]] = []
        duplicate_names: Counter[str] = Counter()
        label_infos = {
            PurePosixPath(info.filename).as_posix().casefold(): info
            for info in infos
            if PurePosixPath(info.filename).suffix.lower() == ".txt"
            and "labels" in {part.casefold() for part in PurePosixPath(info.filename).parts}
        }
        matched_labels: set[str] = set()
        total_boxes = 0
        positive_images = 0
        negative_images = 0
        has_yolo_layout = bool(classes) or bool(label_infos) or any(
            "images" in {part.casefold() for part in PurePosixPath(info.filename).parts}
            for info in image_infos
        )
        class_folder_images = 0
        for info in image_infos:
            image_path = PurePosixPath(info.filename)
            basename = image_path.name.casefold()
            duplicate_names[basename] += 1
            split = next((part.casefold() for part in image_path.parts[:-1] if part.casefold() in SPLITS), None)
            if split:
                split_counts["val" if split == "valid" else split] += 1
            folder_label = image_path.parent.name
            if folder_label.casefold() not in {"images", "image", "train", "valid", "val", "test"} and folder_label not in {"."}:
                class_counts[folder_label] += 1
                class_folder_images += 1
            try:
                if info.file_size > MAX_IMAGE_BYTES:
                    raise ValueError("Image exceeds the 30 MB per-image limit")
                data = zf.read(info)
                width, height = _decode_image(data, info.filename)
            except (ValueError, OSError, RuntimeError) as exc:
                corrupt_images.append({"path": info.filename, "reason": str(exc)})
                continue
            resolutions[f"{width}x{height}"] += 1
            label_path = _label_path_for_image(image_path) if has_yolo_layout else None
            label_text = ""
            boxes: list[dict[str, Any]] = []
            image_invalid_count = 0
            if label_path is not None:
                label_info = label_infos.get(label_path.as_posix().casefold())
                if label_info is None:
                    missing_labels.append(info.filename)
                else:
                    matched_labels.add(label_info.filename.casefold())
                    if label_info.file_size > 10 * 1024 * 1024:
                        raise ValueError(f"Label file exceeds the 10 MB limit: {label_info.filename}")
                    try:
                        label_text = zf.read(label_info).decode("utf-8-sig")
                    except UnicodeDecodeError:
                        invalid_annotations.append({"image_path": info.filename, "label_path": label_info.filename, "line": 0, "reason": "Label file is not UTF-8 text"})
                        image_invalid_count += 1
                    else:
                        boxes, invalid = _parse_yolo_label(label_text, classes, info.filename, label_info.filename)
                        invalid_annotations.extend(invalid)
                        image_invalid_count = len(invalid)
                        total_boxes += len(boxes)
                        if boxes:
                            positive_images += 1
                        elif not label_text.strip():
                            negative_images += 1
            images.append({
                "archive_path": info.filename,
                "filename": image_path.name,
                "width": width,
                "height": height,
                "split": split,
                "classification_label": folder_label if folder_label in class_counts else None,
                "label_path": label_path.as_posix() if label_path is not None else None,
                "label_text": label_text,
                "boxes": boxes,
                "has_label_file": label_path is not None and label_path.as_posix().casefold() in matched_labels,
                "label_is_valid": image_invalid_count == 0,
            })
        for label_path in label_infos:
            if label_path not in matched_labels:
                orphan_labels.append(label_infos[label_path].filename)
        detected_type = "YOLO Detection" if has_yolo_layout and (classes or label_infos) else (
            "Image Classification" if class_folder_images else
            "Unstructured Image Folder" if images else "Unknown"
        )
        normalized_classes = [{"class_id": class_id, "name": name} for class_id, name in sorted(classes.items())]
        if detected_type == "Image Classification":
            positive_images = 0
            negative_images = 0
        return {
            "dataset_name": Path(source_filename).stem,
            "source_filename": source_filename,
            "duplicate_archive_member_count": len(duplicate_archive_members),
            "duplicate_archive_members": duplicate_archive_members,
            "dataset_type": detected_type,
            "format": "YOLO" if detected_type == "YOLO Detection" else "Image classification" if detected_type == "Image Classification" else "Image folder",
            "image_count": len(image_infos),
            "readable_image_count": len(images),
            "image_formats": dict(Counter(PurePosixPath(item.filename).suffix.lower().lstrip(".") for item in image_infos)),
            "image_dimensions": dict(resolutions),
            "directory_structure": sorted({str(PurePosixPath(info.filename).parent) for info in infos}),
            "split_counts": dict(split_counts),
            "yaml_paths": yaml_paths,
            "annotation_format": "YOLO normalized bounding boxes" if detected_type == "YOLO Detection" else "None detected",
            "classes": normalized_classes,
            "configuration_errors": configuration_errors,
            "class_count": len(classes) if classes else len(class_counts),
            "classification_folders": dict(class_counts),
            "bounding_box_count": total_boxes,
            "positive_image_count": positive_images,
            "negative_image_count": negative_images,
            "missing_label_count": len(missing_labels),
            "missing_labels": missing_labels,
            "orphan_label_count": len(orphan_labels),
            "orphan_labels": orphan_labels,
            "invalid_annotation_count": len(invalid_annotations),
            "invalid_annotations": invalid_annotations,
            "duplicate_filename_count": sum(count - 1 for count in duplicate_names.values() if count > 1),
            "duplicate_filenames": [name for name, count in duplicate_names.items() if count > 1],
            "corrupt_image_count": len(corrupt_images),
            "corrupt_images": corrupt_images,
            "suspicious_files": suspicious_files,
            "images": images,
            "validation": {
                "images_readable": len(corrupt_images) == 0 and len(images) == len(image_infos),
                "labels_valid": len(invalid_annotations) == 0,
                "class_ids_valid": not configuration_errors and all(not item["reason"].startswith("Undeclared class ID") for item in invalid_annotations),
                "no_invalid_boxes": len(invalid_annotations) == 0,
                "missing_labels": len(missing_labels),
                "orphan_labels": len(orphan_labels),
            },
        }


def _stored_path(relative_path: str) -> Path:
    path = (DATA_ROOT / relative_path).resolve()
    root = DATA_ROOT.resolve()
    if path != root and root not in path.parents:
        raise HTTPException(status_code=400, detail="Stored path is outside the dataset workspace")
    return path


def _write_local_annotation_artifacts(
    dataset_root: Path,
    image_path: Path,
    image_id: str,
    annotations: list[dict[str, Any]],
) -> None:
    label_dir = dataset_root / "annotations" / "labels"
    preview_dir = dataset_root / "annotations" / "annotated_images"
    label_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)
    label_path = label_dir / f"{image_id}.txt"
    preview_path = preview_dir / f"{image_id}.jpg"
    label_temp = label_path.with_suffix(".txt.tmp")
    preview_temp = preview_path.with_suffix(".jpg.tmp")
    label_content = "\n".join(
        f"{item['class_id']} {item['x_center']:.8f} {item['y_center']:.8f} "
        f"{item['width']:.8f} {item['height']:.8f}"
        for item in annotations
    )
    try:
        label_temp.write_text(label_content + ("\n" if label_content else ""), encoding="utf-8")
        os.replace(label_temp, label_path)
        with Image.open(image_path) as image:
            canvas = image.convert("RGB")
            from PIL import ImageDraw

            draw = ImageDraw.Draw(canvas)
            for item in annotations:
                x_center = item["x_center"] * canvas.width
                y_center = item["y_center"] * canvas.height
                width = item["width"] * canvas.width
                height = item["height"] * canvas.height
                left = round(x_center - width / 2)
                top = round(y_center - height / 2)
                right = round(x_center + width / 2)
                bottom = round(y_center + height / 2)
                draw.rectangle((left, top, right, bottom), outline=(217, 241, 120), width=max(2, canvas.width // 400))
                draw.text((left, max(0, top - 14)), item["class_name"], fill=(217, 241, 120))
            canvas.save(preview_temp, format="JPEG", quality=92)
        os.replace(preview_temp, preview_path)
    except Exception:
        label_temp.unlink(missing_ok=True)
        preview_temp.unlink(missing_ok=True)
        raise


def _serialize_class(dataset_class: DatasetClass) -> dict[str, Any]:
    return {
        "id": dataset_class.class_id,
        "name": dataset_class.name,
        "display_name": dataset_class.display_name,
        "description": dataset_class.description,
        "color": dataset_class.color,
        "sort_order": dataset_class.sort_order,
    }


def _ensure_dataset_classes(db: Session, dataset: Dataset) -> list[DatasetClass]:
    classes = db.query(DatasetClass).filter_by(dataset_id=dataset.id).order_by(DatasetClass.sort_order, DatasetClass.class_id).all()
    if classes:
        metadata = json.loads(dataset.metadata_json or "{}")
        legacy_classification_count = len(metadata.get("classification_folders", {}))
        if (
            dataset.dataset_type == "Image Classification"
            and len(classes) == 1
            and classes[0].class_id == 0
            and classes[0].name == "object"
            and legacy_classification_count > 1
            and dataset.class_count == 1
        ):
            db.delete(classes[0])
            metadata.pop("classes", None)
            dataset.metadata_json = json.dumps(metadata, ensure_ascii=False)
            dataset.class_count = legacy_classification_count
            db.flush()
            return []
        return classes
    metadata = json.loads(dataset.metadata_json or "{}")
    class_entries = metadata.get("classes")
    if not class_entries and dataset.dataset_type == "Image Classification":
        return []
    class_entries = class_entries or [{"class_id": 0, "name": "object"}]
    for order, entry in enumerate(class_entries):
        class_id = int(entry.get("class_id", order))
        source_name = str(entry.get("name") or f"class_{class_id}")
        display_name = str(entry.get("display_name") or source_name)[:120]
        db.add(DatasetClass(
            dataset_id=dataset.id,
            class_id=class_id,
            name=source_name,
            display_name=display_name,
            description=str(entry.get("description") or "")[:1000],
            color=str(entry.get("color") or "#d9f178"),
            sort_order=order,
        ))
    db.flush()
    classes = db.query(DatasetClass).filter_by(dataset_id=dataset.id).order_by(DatasetClass.sort_order, DatasetClass.class_id).all()
    return classes


def _sync_class_metadata(db: Session, dataset: Dataset) -> list[dict[str, Any]]:
    classes = _ensure_dataset_classes(db, dataset)
    serialized = [_serialize_class(item) for item in classes]
    metadata = json.loads(dataset.metadata_json or "{}")
    metadata["classes"] = [
        {"class_id": item["id"], "name": item["name"], "display_name": item["display_name"], "color": item["color"], "description": item["description"]}
        for item in serialized
    ]
    dataset.metadata_json = json.dumps(metadata, ensure_ascii=False)
    if serialized or dataset.dataset_type != "Image Classification":
        dataset.class_count = len(serialized)
    return serialized


def _serialize_dataset(db: Session, dataset: Dataset) -> dict[str, Any]:
    images = db.query(DatasetImage).filter_by(dataset_id=dataset.id).all()
    pending = sum(image.review_status != "reviewed" for image in images)
    if dataset.dataset_type == "Image Classification":
        requiring_annotation = sum(image.review_status == "needs_annotation" for image in images)
        negative_candidates = sum(image.review_status == "needs_review" for image in images)
    else:
        requiring_annotation = sum(image.review_status == "needs_annotation" for image in images)
        negative_candidates = 0
    metadata = json.loads(dataset.metadata_json or "{}")
    class_rows = db.query(DatasetClass).filter_by(dataset_id=dataset.id).order_by(DatasetClass.sort_order, DatasetClass.class_id).all()
    if class_rows:
        metadata["classes"] = [
            {"class_id": item.class_id, "name": item.name, "display_name": item.display_name, "color": item.color, "description": item.description}
            for item in class_rows
        ]
    return {
        "dataset_id": dataset.id,
        "dataset_name": dataset.dataset_name,
        "dataset_version": dataset.dataset_version,
        "upload_date": dataset.upload_date.isoformat() if dataset.upload_date else None,
        "source_filename": dataset.source_filename,
        "dataset_type": dataset.dataset_type,
        "image_count": dataset.image_count,
        "annotation_count": dataset.annotation_count,
        "class_count": dataset.class_count,
        "status": dataset.status,
        "images_requiring_annotation": requiring_annotation,
        "negative_candidates_to_review": negative_candidates,
        "images_requiring_review": pending,
        "metadata": metadata,
    }


async def _save_upload(upload: UploadFile, destination: Path, limit: int) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    try:
        with destination.open("wb") as output:
            while chunk := await upload.read(1024 * 1024):
                size += len(chunk)
                if size > limit:
                    raise HTTPException(status_code=413, detail=f"Upload exceeds the {_format_gib(limit)} limit")
                output.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()
    return size


@router.post("/inspect")
async def inspect_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)) -> dict[str, Any]:
    filename = _safe_upload_name(file.filename)
    if Path(filename).suffix.lower() != ".zip":
        raise HTTPException(status_code=415, detail="Upload a ZIP dataset to inspect")
    inspection_id = str(uuid.uuid4())
    relative_archive = f"originals/{inspection_id}_{filename}"
    archive_path = _stored_path(relative_archive)
    await _save_upload(file, archive_path, MAX_ARCHIVE_BYTES)
    try:
        report = await run_in_threadpool(inspect_archive, archive_path, filename)
    except (ValueError, zipfile.BadZipFile, OSError) as exc:
        archive_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    inspection = DatasetInspection(
        id=inspection_id,
        source_filename=filename,
        original_archive_path=relative_archive,
        inspection_json=json.dumps(report, ensure_ascii=False),
    )
    db.add(inspection)
    db.commit()
    public_report = {key: value for key, value in report.items() if key != "images"}
    public_report["inspection_id"] = inspection_id
    return public_report


@router.post("/{inspection_id}/import")
async def import_inspected_dataset(inspection_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    inspection = db.get(DatasetInspection, inspection_id)
    if inspection is None:
        raise HTTPException(status_code=404, detail="Dataset inspection not found")
    if inspection.imported_dataset_id:
        dataset = db.get(Dataset, inspection.imported_dataset_id)
        if dataset is None:
            raise HTTPException(status_code=500, detail="Imported dataset record is missing")
        return _serialize_dataset(db, dataset)

    report = json.loads(inspection.inspection_json)
    dataset_id = str(uuid.uuid4())
    dataset_root = _stored_path(f"datasets/{dataset_id}")
    original_path = _stored_path(inspection.original_archive_path)
    classes = {int(item["class_id"]): item["name"] for item in report.get("classes", [])}
    image_rows: list[DatasetImage] = []
    annotation_rows: list[ImageAnnotation] = []
    try:
        with zipfile.ZipFile(original_path) as zf:
            for item in report["images"]:
                archive_path = _safe_archive_path(item["archive_path"])
                relative = PurePosixPath(*archive_path.parts)
                target = (dataset_root / Path(*relative.parts)).resolve()
                if target != dataset_root and dataset_root not in target.parents:
                    raise ValueError("Archive path resolves outside the dataset workspace")
                if zf.getinfo(item["archive_path"]).file_size > MAX_IMAGE_BYTES:
                    raise ValueError(f"Image exceeds the 30 MB per-image limit: {item['archive_path']}")
                data = zf.read(item["archive_path"])
                width, height = _decode_image(data, item["archive_path"])
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                image_id = str(uuid.uuid4())
                _write_local_annotation_artifacts(
                    dataset_root,
                    target,
                    image_id,
                    item.get("boxes", []),
                )
                stored_relative = target.relative_to(DATA_ROOT.resolve()).as_posix()
                label_path = item.get("label_path")
                image_rows.append(DatasetImage(
                    id=image_id,
                    dataset_id=dataset_id,
                    filename=item["filename"],
                    relative_path=item["archive_path"],
                    image_path=stored_relative,
                    width=width,
                    height=height,
                    split=item.get("split"),
                    classification_label=item.get("classification_label"),
                    source_label_path=label_path,
                    original_label_text=item.get("label_text", ""),
                    review_status=(
                        "reviewed"
                        if item.get("has_label_file") and item.get("label_is_valid")
                        else "needs_review"
                        if report["dataset_type"] == "Image Classification"
                        and (item.get("classification_label") or "").casefold() == "healthy"
                        else "needs_annotation"
                    ),
                ))
                for box in item.get("boxes", []):
                    annotation_rows.append(ImageAnnotation(
                        image_id=image_id,
                        class_id=box["class_id"],
                        class_name=box["class_name"],
                        x_center=box["x_center"],
                        y_center=box["y_center"],
                        width=box["width"],
                        height=box["height"],
                    ))
    except (OSError, ValueError, zipfile.BadZipFile, KeyError) as exc:
        shutil.rmtree(dataset_root, ignore_errors=True)
        logger.exception("Dataset import failed for inspection %s", inspection_id)
        raise HTTPException(status_code=400, detail=f"Dataset import failed: {exc}") from exc

    metadata = {key: value for key, value in report.items() if key != "images"}
    dataset = Dataset(
        id=dataset_id,
        dataset_name=report["dataset_name"],
        dataset_version=1,
        source_filename=inspection.source_filename,
        source_archive_path=inspection.original_archive_path,
        dataset_type=report["dataset_type"],
        image_count=len(image_rows),
        annotation_count=len(annotation_rows),
        class_count=report["class_count"],
        status="Imported",
        metadata_json=json.dumps(metadata, ensure_ascii=False),
    )
    db.add(dataset)
    db.add_all(image_rows)
    db.add_all(annotation_rows)
    inspection.imported_dataset_id = dataset_id
    try:
        db.commit()
    except Exception:
        db.rollback()
        shutil.rmtree(dataset_root, ignore_errors=True)
        logger.exception("Could not save imported dataset metadata for %s", inspection_id)
        raise HTTPException(status_code=500, detail="Could not save imported dataset metadata")
    db.refresh(dataset)
    return _serialize_dataset(db, dataset)


@router.delete("/inspections/{inspection_id}")
def cancel_dataset_inspection(inspection_id: str, db: Session = Depends(get_db)) -> dict[str, bool]:
    inspection = db.get(DatasetInspection, inspection_id)
    if inspection is None:
        raise HTTPException(status_code=404, detail="Dataset inspection not found")
    if inspection.imported_dataset_id:
        raise HTTPException(status_code=409, detail="An imported dataset inspection cannot be cancelled")
    _stored_path(inspection.original_archive_path).unlink(missing_ok=True)
    db.delete(inspection)
    db.commit()
    return {"cancelled": True}


@router.post("/images")
async def upload_images(files: list[UploadFile] = File(...), db: Session = Depends(get_db)) -> dict[str, Any]:
    if not files:
        raise HTTPException(status_code=400, detail="Select at least one image")
    if len(files) > MAX_IMAGES_PER_DATASET:
        raise HTTPException(status_code=413, detail=f"Upload no more than {MAX_IMAGES_PER_DATASET:,} images at once")
    dataset_id = str(uuid.uuid4())
    dataset_root = _stored_path(f"datasets/{dataset_id}")
    dataset_name = f"Image Upload {dataset_id[:8]}"
    image_rows: list[DatasetImage] = []
    total_bytes = 0
    try:
        for index, upload in enumerate(files, start=1):
            filename = _safe_upload_name(upload.filename)
            if Path(filename).suffix.lower() not in IMAGE_EXTENSIONS:
                raise HTTPException(status_code=415, detail=f"Unsupported image format: {filename}")
            relative = f"datasets/{dataset_id}/images/{index:05d}_{filename}"
            target = _stored_path(relative)
            total_bytes += await _save_upload(upload, target, MAX_IMAGE_BYTES)
            if total_bytes > MAX_MULTI_IMAGE_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Combined image upload exceeds the 3 GiB limit")
            try:
                width, height = await run_in_threadpool(_decode_image, target.read_bytes(), filename)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=f"{filename}: {exc}") from exc
            image_id = str(uuid.uuid4())
            await run_in_threadpool(
                _write_local_annotation_artifacts,
                dataset_root,
                target,
                image_id,
                [],
            )
            image_rows.append(DatasetImage(
                id=image_id,
                dataset_id=dataset_id,
                filename=filename,
                relative_path=filename,
                image_path=relative,
                width=width,
                height=height,
                review_status="needs_annotation",
            ))
    except Exception:
        shutil.rmtree(dataset_root, ignore_errors=True)
        raise
    dataset = Dataset(
        id=dataset_id,
        dataset_name=dataset_name,
        dataset_version=1,
        source_filename=f"{len(image_rows)} uploaded image(s)",
        source_archive_path=None,
        dataset_type="Unstructured Image Folder",
        image_count=len(image_rows),
        annotation_count=0,
        class_count=1,
        status="Imported",
        metadata_json=json.dumps({"upload_bytes": total_bytes, "classes": [{"class_id": 0, "name": "contamination"}]}),
    )
    db.add(dataset)
    db.add_all(image_rows)
    try:
        db.commit()
    except Exception:
        db.rollback()
        shutil.rmtree(dataset_root, ignore_errors=True)
        logger.exception("Could not save uploaded image dataset")
        raise HTTPException(status_code=500, detail="Could not save uploaded image dataset")
    return _serialize_dataset(db, dataset)


@router.get("")
def list_datasets(db: Session = Depends(get_db)) -> dict[str, Any]:
    datasets = db.query(Dataset).order_by(Dataset.upload_date.desc(), Dataset.id.desc()).all()
    serialized = [_serialize_dataset(db, dataset) for dataset in datasets]
    return {
        "datasets": serialized,
        "summary": {
            "total_datasets": len(serialized),
            "total_images": sum(item["image_count"] for item in serialized),
            "images_requiring_annotation": sum(item["images_requiring_annotation"] for item in serialized),
            "negative_candidates_to_review": sum(item["negative_candidates_to_review"] for item in serialized),
            "images_requiring_review": sum(item["images_requiring_review"] for item in serialized),
            "total_annotations": sum(item["annotation_count"] for item in serialized),
            "completed_datasets": sum(item["images_requiring_review"] == 0 for item in serialized),
        },
    }


@router.get("/{dataset_id}/classes")
def get_dataset_classes(dataset_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    classes = _sync_class_metadata(db, dataset)
    db.commit()
    return {"classes": classes}


@router.post("/{dataset_id}/classes", status_code=201)
def create_dataset_class(dataset_id: str, payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    classes = _ensure_dataset_classes(db, dataset)
    name = str(payload.get("name", "")).strip().casefold()
    display_name = str(payload.get("display_name") or name).strip()
    description = str(payload.get("description") or "").strip()
    color = str(payload.get("color") or "#d9f178")
    if not YOLO_CLASS_NAME.fullmatch(name):
        raise HTTPException(status_code=422, detail="Class name must start with a-z and use only lowercase letters, digits, or underscores (max 64 characters)")
    if not display_name or len(display_name) > 120 or len(description) > 1000 or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise HTTPException(status_code=422, detail="Provide a display name up to 120 characters, description up to 1,000 characters, and #RRGGBB color")
    if any(item.name.casefold() == name for item in classes):
        raise HTTPException(status_code=409, detail="A class with this YOLO name already exists")
    next_id = max((item.class_id for item in classes), default=-1) + 1
    item = DatasetClass(
        dataset_id=dataset_id, class_id=next_id, name=name, display_name=display_name,
        description=description, color=color.lower(), sort_order=len(classes),
    )
    db.add(item)
    _sync_class_metadata(db, dataset)
    db.commit()
    return {"class": _serialize_class(item)}


@router.put("/{dataset_id}/classes/{class_id}")
def update_dataset_class(dataset_id: str, class_id: int, payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    dataset_class = db.query(DatasetClass).filter_by(dataset_id=dataset_id, class_id=class_id).first()
    if dataset_class is None:
        raise HTTPException(status_code=404, detail="Dataset class not found")
    name = str(payload.get("name", dataset_class.name)).strip().casefold()
    display_name = str(payload.get("display_name", dataset_class.display_name)).strip()
    description = str(payload.get("description", dataset_class.description)).strip()
    color = str(payload.get("color", dataset_class.color))
    if name != dataset_class.name and not YOLO_CLASS_NAME.fullmatch(name):
        raise HTTPException(status_code=422, detail="Class name must start with a-z and use only lowercase letters, digits, or underscores (max 64 characters)")
    if not display_name or len(display_name) > 120 or len(description) > 1000 or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise HTTPException(status_code=422, detail="Provide a display name up to 120 characters, description up to 1,000 characters, and #RRGGBB color")
    duplicate = db.query(DatasetClass).filter(
        DatasetClass.dataset_id == dataset_id,
        DatasetClass.class_id != class_id,
        DatasetClass.name == name,
    ).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="A class with this YOLO name already exists")
    dataset_class.name = name
    dataset_class.display_name = display_name
    dataset_class.description = description
    dataset_class.color = color.lower()
    for annotation in db.query(ImageAnnotation).join(DatasetImage).filter(
        DatasetImage.dataset_id == dataset_id, ImageAnnotation.class_id == class_id
    ):
        annotation.class_name = name
    dataset = db.get(Dataset, dataset_id)
    if dataset is not None:
        _sync_class_metadata(db, dataset)
    db.commit()
    return {"class": _serialize_class(dataset_class)}


@router.delete("/{dataset_id}/classes/{class_id}")
def delete_dataset_class(dataset_id: str, class_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    dataset = db.get(Dataset, dataset_id)
    dataset_class = db.query(DatasetClass).filter_by(dataset_id=dataset_id, class_id=class_id).first()
    if dataset is None or dataset_class is None:
        raise HTTPException(status_code=404, detail="Dataset or class not found")
    used = db.query(ImageAnnotation).join(DatasetImage).filter(
        DatasetImage.dataset_id == dataset_id, ImageAnnotation.class_id == class_id
    ).first()
    if used:
        raise HTTPException(status_code=409, detail="This class is used by annotations; reassign or remove those boxes first")
    classes = db.query(DatasetClass).filter_by(dataset_id=dataset_id).order_by(DatasetClass.class_id).all()
    if len(classes) <= 1:
        raise HTTPException(status_code=409, detail="A dataset must retain at least one class")
    remaining = [item for item in classes if item.class_id != class_id]
    class_id_mapping = {
        item.class_id: index
        for index, item in enumerate(remaining)
    }
    dataset_images = db.query(DatasetImage).filter_by(dataset_id=dataset_id).order_by(DatasetImage.id).all()
    boxes_by_image: dict[str, list[ImageAnnotation]] = {
        image.id: db.query(ImageAnnotation).filter_by(image_id=image.id).order_by(ImageAnnotation.id).all()
        for image in dataset_images
    }
    if any(
        box.class_id not in class_id_mapping
        for boxes in boxes_by_image.values()
        for box in boxes
    ):
        raise HTTPException(status_code=409, detail="An annotation references a class that cannot be safely removed")

    for item in remaining:
        item.class_id = -item.id
    db.flush()
    db.delete(dataset_class)
    db.flush()
    for item, next_id in zip(remaining, class_id_mapping.values(), strict=True):
        item.class_id = next_id
    for boxes in boxes_by_image.values():
        for box in boxes:
            box.class_id = class_id_mapping[box.class_id]
    db.flush()
    try:
        dataset_root = _stored_path(f"datasets/{dataset_id}")
        for image in dataset_images:
            boxes = boxes_by_image[image.id]
            if not boxes:
                continue
            image_path = _stored_path(image.image_path)
            if not image_path.is_file():
                raise FileNotFoundError(f"Dataset image is missing: {image.relative_path}")
            _write_local_annotation_artifacts(
                dataset_root,
                image_path,
                image.id,
                [
                    {
                        "class_id": box.class_id,
                        "class_name": box.class_name,
                        "x_center": box.x_center,
                        "y_center": box.y_center,
                        "width": box.width,
                        "height": box.height,
                    }
                    for box in boxes
                ],
            )
        _sync_class_metadata(db, dataset)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.exception("Could not remove and compact class %s from dataset %s", class_id, dataset_id)
        raise HTTPException(status_code=500, detail="Could not safely remove the unused class") from exc
    return {"deleted": True, "class_id_mapping": class_id_mapping}


@router.get("/{dataset_id}/validate")
def validate_dataset(dataset_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    classes = _sync_class_metadata(db, dataset)
    class_names = {item["id"]: item["name"] for item in classes}
    images = db.query(DatasetImage).filter_by(dataset_id=dataset_id).order_by(DatasetImage.id).all()
    issues: list[dict[str, Any]] = []
    if not classes:
        issues.append({"issue": "no_declared_classes"})
    if sorted(class_names) != list(range(len(class_names))):
        issues.append({"issue": "non_contiguous_class_ids", "class_ids": sorted(class_names)})
    split_counts: Counter[str] = Counter()
    hash_to_splits: dict[str, set[str]] = {}
    empty_labels = 0
    total_boxes = 0
    boxes_by_image: dict[str, list[ImageAnnotation]] = defaultdict(list)
    for box in db.query(ImageAnnotation).join(DatasetImage).filter(
        DatasetImage.dataset_id == dataset_id
    ).order_by(DatasetImage.id, ImageAnnotation.id):
        boxes_by_image[box.image_id].append(box)
    for image in images:
        if image.review_status != "reviewed":
            issues.append({"image_id": image.id, "issue": "image_not_reviewed"})
        split = (image.split or "").casefold()
        split = {"valid": "val", "validation": "val"}.get(split, split)
        if split not in {"train", "val", "test"}:
            issues.append({"image_id": image.id, "issue": "missing_or_invalid_split", "split": image.split})
        else:
            split_counts[split] += 1
        path = _stored_path(image.image_path)
        if not path.is_file():
            issues.append({"image_id": image.id, "issue": "missing_image_file"})
            continue
        try:
            image_bytes = path.read_bytes()
            _decode_image(image_bytes, path.name)
        except (OSError, ValueError) as exc:
            issues.append({"image_id": image.id, "issue": "corrupt_image", "detail": str(exc)})
            continue
        digest = hashlib.sha256(image_bytes).hexdigest()
        hash_to_splits.setdefault(digest, set()).add(split)
        boxes = boxes_by_image[image.id]
        total_boxes += len(boxes)
        if not boxes:
            empty_labels += 1
        label_path = _stored_path(f"datasets/{dataset_id}/annotations/labels/{image.id}.txt")
        if not label_path.is_file():
            issues.append({"image_id": image.id, "issue": "missing_yolo_label_file"})
        else:
            try:
                label_text = label_path.read_text(encoding="utf-8")
            except OSError as exc:
                issues.append({"image_id": image.id, "issue": "unreadable_yolo_label_file", "detail": str(exc)})
            else:
                parsed_boxes, invalid_lines = _parse_yolo_label(
                    label_text, class_names, image.image_path, label_path.as_posix()
                )
                issues.extend({"image_id": image.id, "issue": "invalid_yolo_label", **entry} for entry in invalid_lines)
                if len(parsed_boxes) != len(boxes):
                    issues.append({"image_id": image.id, "issue": "database_label_file_mismatch"})
                elif any(
                    parsed_boxes[index]["class_id"] != box.class_id
                    or any(abs(parsed_boxes[index][key] - getattr(box, key)) > 1e-7
                           for key in ("x_center", "y_center", "width", "height"))
                    for index, box in enumerate(boxes)
                ):
                    issues.append({"image_id": image.id, "issue": "database_label_file_mismatch"})
        for box in boxes:
            if box.class_id not in class_names or box.class_name != class_names.get(box.class_id):
                issues.append({"image_id": image.id, "issue": "undeclared_or_mismatched_class", "class_id": box.class_id})
            if not (all(math.isfinite(v) for v in (box.x_center, box.y_center, box.width, box.height))
                    and 0 <= box.x_center <= 1 and 0 <= box.y_center <= 1
                    and 0 < box.width <= 1 and 0 < box.height <= 1
                    and box.x_center - box.width / 2 >= -1e-9 and box.y_center - box.height / 2 >= -1e-9
                    and box.x_center + box.width / 2 <= 1 + 1e-9 and box.y_center + box.height / 2 <= 1 + 1e-9):
                issues.append({"image_id": image.id, "issue": "invalid_yolo_box", "annotation_id": box.id})
    cross_split_duplicates = [
        {"sha256": digest, "splits": sorted(splits)}
        for digest, splits in hash_to_splits.items() if len(splits) > 1
    ]
    issues.extend({"issue": "exact_duplicate_across_splits", **entry} for entry in cross_split_duplicates)
    db.commit()
    ready = bool(images) and not issues and all(split_counts[name] > 0 for name in ("train", "val", "test"))
    return {
        "dataset_id": dataset_id,
        "ready_for_yolo_export": ready,
        "ready_for_training": ready,
        "image_count": len(images),
        "box_count": total_boxes,
        "empty_label_images": empty_labels,
        "split_counts": {split: split_counts[split] for split in ("train", "val", "test")},
        "classes": classes,
        "issues": issues,
        "training_command": "python scripts/train_yolo_detector.py --data <exported-data.yaml> (only after validation; training is not started by this endpoint)",
    }


@router.get("/{dataset_id}/images")
def list_dataset_images(
    dataset_id: str,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=24, ge=1, le=100),
    status: str | None = Query(default=None),
    classification_label: str | None = Query(default=None, max_length=255),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    query = db.query(DatasetImage).filter_by(dataset_id=dataset_id)
    if status and status != "all":
        if status not in ANNOTATION_REVIEW_STATUSES:
            raise HTTPException(status_code=422, detail="Unsupported annotation status filter")
        query = query.filter(DatasetImage.review_status == status)
    if classification_label:
        query = query.filter(DatasetImage.classification_label == classification_label)
    total = query.count()
    images = query.order_by(DatasetImage.relative_path, DatasetImage.id).offset(offset).limit(limit).all()
    category_rows = db.query(
        DatasetImage.classification_label,
        func.count(DatasetImage.id),
    ).filter(
        DatasetImage.dataset_id == dataset_id,
        DatasetImage.classification_label.is_not(None),
        DatasetImage.classification_label != "",
    ).group_by(DatasetImage.classification_label).order_by(DatasetImage.classification_label).all()
    categories = [{"label": label, "image_count": count} for label, count in category_rows]
    return {
        "images": [
            {
                "image_id": image.id,
                "filename": image.filename,
                "relative_path": image.relative_path,
                "width": image.width,
                "height": image.height,
                "split": image.split,
                "classification_label": image.classification_label,
                "review_status": image.review_status,
                "annotation_count": db.query(ImageAnnotation).filter_by(image_id=image.id).count(),
                "image_url": f"/api/v1/datasets/images/{image.id}/file",
            }
            for image in images
        ],
        "categories": categories,
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.put("/images/{image_id}/split")
def assign_image_split(image_id: str, payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    image = db.get(DatasetImage, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Dataset image not found")
    split = str(payload.get("split", "")).casefold()
    if split not in {"train", "val", "test"}:
        raise HTTPException(status_code=422, detail="split must be train, val, or test")
    image.split = split
    db.commit()
    return {"image_id": image_id, "split": split, "saved": True}


@router.get("/images/{image_id}/file")
def get_dataset_image(image_id: str, db: Session = Depends(get_db)) -> FileResponse:
    image = db.get(DatasetImage, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Dataset image not found")
    path = _stored_path(image.image_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Dataset image file is missing")
    return FileResponse(path, media_type="image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else None)


@router.get("/images/{image_id}/annotations")
def get_image_annotations(image_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    image = db.get(DatasetImage, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Dataset image not found")
    boxes = db.query(ImageAnnotation).filter_by(image_id=image_id).order_by(ImageAnnotation.id).all()
    provenance_rows = {
        item.annotation_id: item
        for item in db.query(AnnotationProvenance).filter(
            AnnotationProvenance.annotation_id.in_([box.id for box in boxes])
        ).all()
    } if boxes else {}
    return {
        "image_id": image_id,
        "review_status": image.review_status,
        "annotations": [
            {
                "class_id": box.class_id,
                "class_name": box.class_name,
                "x_center": box.x_center,
                "y_center": box.y_center,
                "width": box.width,
                "height": box.height,
                "source": provenance_rows[box.id].source if box.id in provenance_rows else "dataset_import",
                "confidence": provenance_rows[box.id].confidence if box.id in provenance_rows else None,
                "verified": provenance_rows[box.id].verified if box.id in provenance_rows else True,
            }
            for box in boxes
        ],
    }


@router.put("/images/{image_id}/annotations")
def save_image_annotations(image_id: str, payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    image = db.get(DatasetImage, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Dataset image not found")
    dataset = db.get(Dataset, image.dataset_id)
    if dataset is None:
        raise HTTPException(status_code=500, detail="Parent dataset record is missing")
    classes = _sync_class_metadata(db, dataset)
    allowed_classes = {item["id"]: item["name"] for item in classes}
    submitted = payload.get("annotations")
    if not isinstance(submitted, list) or len(submitted) > 1000:
        raise HTTPException(status_code=422, detail="annotations must be a list with no more than 1,000 boxes")
    parsed: list[dict[str, Any]] = []
    for index, item in enumerate(submitted):
        if not isinstance(item, dict):
            raise HTTPException(status_code=422, detail=f"Annotation {index + 1} must be an object")
        try:
            class_id = int(item.get("class_id", 0))
            class_name = str(item.get("class_name", "contamination")).strip()[:100]
            values = {key: float(item[key]) for key in ("x_center", "y_center", "width", "height")}
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=f"Annotation {index + 1} has invalid coordinates") from exc
        if class_id < 0 or not class_name or not all(math.isfinite(value) for value in values.values()):
            raise HTTPException(status_code=422, detail=f"Annotation {index + 1} has invalid class or coordinates")
        if allowed_classes.get(class_id) != class_name:
            raise HTTPException(status_code=422, detail=f"Annotation {index + 1} uses an undeclared dataset class")
        x_center, y_center, width, height = (values[key] for key in ("x_center", "y_center", "width", "height"))
        if not (0 <= x_center <= 1 and 0 <= y_center <= 1 and 0 < width <= 1 and 0 < height <= 1):
            raise HTTPException(status_code=422, detail=f"Annotation {index + 1} is outside normalized coordinate bounds")
        if x_center - width / 2 < -1e-9 or y_center - height / 2 < -1e-9 or x_center + width / 2 > 1 + 1e-9 or y_center + height / 2 > 1 + 1e-9:
            raise HTTPException(status_code=422, detail=f"Annotation {index + 1} extends outside the image")
        parsed.append({"class_id": class_id, "class_name": class_name, **values})
    status = payload.get("review_status", "reviewed")
    if status not in ANNOTATION_REVIEW_STATUSES:
        raise HTTPException(status_code=422, detail="Unsupported annotation review status")
    if status == "confirmed" and not parsed:
        raise HTTPException(status_code=422, detail="Confirmed positive annotations require at least one box")
    if status == "confirmed_negative" and parsed:
        raise HTTPException(status_code=422, detail="Confirmed-negative images cannot contain boxes")
    dataset_root = _stored_path(f"datasets/{dataset.id}")
    image_path = _stored_path(image.image_path)
    if not image_path.is_file():
        raise HTTPException(status_code=404, detail="Source image file is missing")
    old_boxes = db.query(ImageAnnotation).filter_by(image_id=image_id).order_by(ImageAnnotation.id).all()
    old_provenance = {
        row.annotation_id: row
        for row in db.query(AnnotationProvenance).filter(
            AnnotationProvenance.annotation_id.in_([box.id for box in old_boxes])
        ).all()
    } if old_boxes else {}
    prior_snapshot = [
        {
            "class_id": box.class_id, "class_name": box.class_name,
            "x_center": box.x_center, "y_center": box.y_center,
            "width": box.width, "height": box.height,
            "source": old_provenance[box.id].source if box.id in old_provenance else "dataset_import",
        }
        for box in old_boxes
    ]
    latest_revision = db.query(AnnotationRevision).filter_by(image_id=image_id).order_by(AnnotationRevision.revision_number.desc()).first()
    revision_number = (latest_revision.revision_number if latest_revision else 0) + 1
    try:
        _write_local_annotation_artifacts(dataset_root, image_path, image.id, parsed)
    except OSError as exc:
        logger.exception("Could not write local annotation files for image %s", image_id)
        raise HTTPException(status_code=500, detail="Could not save local annotation files") from exc
    db.add(AnnotationRevision(
        image_id=image_id,
        revision_number=revision_number,
        annotation_json=json.dumps(prior_snapshot, ensure_ascii=False),
    ))
    for provenance in old_provenance.values():
        db.delete(provenance)
    if old_provenance:
        db.flush()
    db.query(ImageAnnotation).filter_by(image_id=image_id).delete()
    db.flush()
    new_rows = []
    for annotation in parsed:
        row = ImageAnnotation(
            image_id=image_id,
            class_id=annotation["class_id"],
            class_name=annotation["class_name"],
            x_center=annotation["x_center"],
            y_center=annotation["y_center"],
            width=annotation["width"],
            height=annotation["height"],
            coordinate_scale="normalized",
        )
        db.add(row)
        new_rows.append((row, annotation))
    db.flush()
    for row, _annotation in new_rows:
        db.add(AnnotationProvenance(
            annotation_id=row.id,
            source="manual",
            verified=status in {"reviewed", "confirmed", "confirmed_negative"},
        ))
    previous_status = image.review_status
    image.review_status = status
    for provenance in db.query(AnnotationProvenance).join(
        ImageAnnotation,
        AnnotationProvenance.annotation_id == ImageAnnotation.id,
    ).filter(ImageAnnotation.image_id == image_id).all():
        provenance.verified = status in {"reviewed", "confirmed"}
    db.add(AnnotationReviewEvent(
        image_id=image.id,
        previous_status=previous_status,
        review_status=status,
        annotator=str(payload.get("annotator", ""))[:120],
        notes=str(payload.get("notes", ""))[:2000],
    ))
    try:
        db.flush()
        dataset.annotation_count = db.query(ImageAnnotation).join(DatasetImage).filter(DatasetImage.dataset_id == dataset.id).count()
        reviewed_count = db.query(DatasetImage).filter(
            DatasetImage.dataset_id == dataset.id,
            DatasetImage.review_status != "reviewed",
        ).count()
        dataset.status = "Annotation in progress" if reviewed_count else "Completed"
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Could not save annotations for image %s", image_id)
        raise HTTPException(status_code=500, detail="Could not save image annotations")
    return {"image_id": image_id, "review_status": status, "annotation_count": len(parsed), "saved": True}


@router.get("/images/{image_id}/annotation-history")
def get_annotation_history(image_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    if db.get(DatasetImage, image_id) is None:
        raise HTTPException(status_code=404, detail="Dataset image not found")
    revisions = db.query(AnnotationRevision).filter_by(image_id=image_id).order_by(AnnotationRevision.revision_number.desc()).limit(50).all()
    return {
        "revisions": [
            {"revision": row.revision_number, "created_at": row.created_at.isoformat() if row.created_at else None, "annotations": json.loads(row.annotation_json)}
            for row in revisions
        ]
    }


@router.post("/images/{image_id}/review")
def set_annotation_review(image_id: str, payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    image = db.get(DatasetImage, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Dataset image not found")
    status = str(payload.get("review_status", "")).strip().lower()
    if status not in ANNOTATION_REVIEW_STATUSES:
        raise HTTPException(status_code=422, detail="Unsupported annotation review status")
    box_count = db.query(ImageAnnotation).filter_by(image_id=image_id).count()
    if status == "confirmed" and box_count == 0:
        raise HTTPException(status_code=422, detail="Confirming an annotated image requires at least one box")
    if status == "confirmed_negative" and box_count:
        raise HTTPException(status_code=422, detail="A confirmed-negative image must not have boxes")
    previous_status = image.review_status
    image.review_status = status
    db.add(AnnotationReviewEvent(
        image_id=image_id,
        previous_status=previous_status,
        review_status=status,
        annotator=str(payload.get("annotator", ""))[:120],
        notes=str(payload.get("notes", ""))[:2000],
    ))
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.exception("Could not update review status for image %s", image_id)
        raise HTTPException(status_code=500, detail="Could not update annotation review status") from exc
    return {"image_id": image_id, "previous_status": previous_status, "review_status": status, "saved": True}


@router.get("/images/{image_id}/review-history")
def get_annotation_review_history(image_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    if db.get(DatasetImage, image_id) is None:
        raise HTTPException(status_code=404, detail="Dataset image not found")
    events = db.query(AnnotationReviewEvent).filter_by(image_id=image_id).order_by(
        AnnotationReviewEvent.id.desc()
    ).limit(100).all()
    return {
        "image_id": image_id,
        "events": [
            {
                "previous_status": event.previous_status,
                "review_status": event.review_status,
                "annotator": event.annotator,
                "notes": event.notes,
                "created_at": event.created_at.isoformat() if event.created_at else None,
            }
            for event in events
        ],
    }


@router.get("/{dataset_id}/annotation-stats")
def get_annotation_stats(dataset_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    images = db.query(DatasetImage).filter_by(dataset_id=dataset_id).all()
    status_counts = Counter(image.review_status for image in images)
    class_counts: Counter[str] = Counter()
    total_boxes = 0
    large_boxes = 0
    boundary_boxes = 0
    for image in images:
        boxes = db.query(ImageAnnotation).filter_by(image_id=image.id).all()
        total_boxes += len(boxes)
        for box in boxes:
            class_counts[box.class_name] += 1
            if box.width * box.height > 0.5:
                large_boxes += 1
            if (
                box.x_center - box.width / 2 <= 1e-6
                or box.y_center - box.height / 2 <= 1e-6
                or box.x_center + box.width / 2 >= 1 - 1e-6
                or box.y_center + box.height / 2 >= 1 - 1e-6
            ):
                boundary_boxes += 1
    return {
        "dataset_id": dataset_id,
        "total_images": len(images),
        "statuses": dict(status_counts),
        "total_boxes": total_boxes,
        "classes": dict(class_counts),
        "large_boxes_over_50_percent": large_boxes,
        "boundary_touching_boxes": boundary_boxes,
        "confirmed_negatives": status_counts["confirmed_negative"],
        "zip_categories": dict(Counter(
            image.classification_label for image in images if image.classification_label
        )),
    }


def _reviewed_dataset_plan(
    dataset_id: str,
    db: Session,
) -> tuple[Dataset, list[tuple[DatasetImage, list[ImageAnnotation]]], dict[str, str], dict[str, int], list[dict[str, Any]]]:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    images = db.query(DatasetImage).filter_by(dataset_id=dataset_id).order_by(
        DatasetImage.relative_path,
        DatasetImage.id,
    ).all()
    eligible = []
    excluded_statuses: Counter[str] = Counter()
    validation_issues = []
    for image in images:
        if image.review_status not in {"confirmed", "confirmed_negative"}:
            excluded_statuses[image.review_status] += 1
            continue
        boxes = db.query(ImageAnnotation).filter_by(image_id=image.id).order_by(ImageAnnotation.id).all()
        if image.review_status == "confirmed" and not boxes:
            validation_issues.append({"image_id": image.id, "issue": "confirmed_positive_has_no_boxes"})
            continue
        if image.review_status == "confirmed_negative" and boxes:
            validation_issues.append({"image_id": image.id, "issue": "confirmed_negative_has_boxes"})
            continue
        path = _stored_path(image.image_path)
        if not path.is_file():
            validation_issues.append({"image_id": image.id, "issue": "missing_image_file"})
            continue
        try:
            _decode_image(path.read_bytes(), path.name)
        except (OSError, ValueError) as exc:
            validation_issues.append({"image_id": image.id, "issue": "invalid_image", "detail": str(exc)})
            continue
        for box in boxes:
            if not (
                box.class_id >= 0
                and box.class_name
                and all(math.isfinite(value) for value in (box.x_center, box.y_center, box.width, box.height))
                and 0 <= box.x_center <= 1
                and 0 <= box.y_center <= 1
                and 0 < box.width <= 1
                and 0 < box.height <= 1
                and box.x_center - box.width / 2 >= -1e-9
                and box.y_center - box.height / 2 >= -1e-9
                and box.x_center + box.width / 2 <= 1 + 1e-9
                and box.y_center + box.height / 2 <= 1 + 1e-9
            ):
                validation_issues.append({"image_id": image.id, "issue": "invalid_box", "annotation_id": box.id})
        eligible.append((image, boxes))
    groups: dict[str, list[str]] = {}
    for image, _boxes in eligible:
        digest = hashlib.sha256(_stored_path(image.image_path).read_bytes()).hexdigest()
        groups.setdefault(digest, []).append(image.id)
    split_targets = {
        "train": len(eligible) * 0.70,
        "val": len(eligible) * 0.15,
        "test": len(eligible) * 0.15,
    }
    split_counts = Counter()
    image_splits: dict[str, str] = {}
    for digest, image_ids in sorted(groups.items(), key=lambda item: (-len(item[1]), item[0])):
        split = max(
            ("train", "val", "test"),
            key=lambda name: (split_targets[name] - split_counts[name], -("train", "val", "test").index(name)),
        )
        for image_id in image_ids:
            image_splits[image_id] = split
        split_counts[split] += len(image_ids)
    return dataset, eligible, image_splits, dict(excluded_statuses), validation_issues


@router.get("/{dataset_id}/reviewed-dataset-preview")
def preview_reviewed_dataset(dataset_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    dataset, eligible, image_splits, excluded_statuses, issues = _reviewed_dataset_plan(dataset_id, db)
    boxes = [box for _image, image_boxes in eligible for box in image_boxes]
    class_names = sorted({box.class_name for box in boxes})
    source_classes = {
        row.class_id: row.name
        for row in db.query(DatasetClass).filter_by(dataset_id=dataset_id).order_by(DatasetClass.class_id).all()
    } or {box.class_id: box.class_name for box in boxes}
    if not source_classes:
        issues.append({"issue": "no_training_classes"})
    split_counts = Counter(image_splits.values())
    confirmed_negatives = sum(image.review_status == "confirmed_negative" for image, _boxes in eligible)
    return {
        "dataset_id": dataset_id,
        "dataset_name": f"{dataset.dataset_name} reviewed",
        "eligible_images": len(eligible),
        "positive_images": len(eligible) - confirmed_negatives,
        "confirmed_negatives": confirmed_negatives,
        "box_count": len(boxes),
        "class_names": class_names,
        "source_classes": [
            {"class_id": class_id, "name": name}
            for class_id, name in sorted(source_classes.items())
        ],
        "split_counts": {name: split_counts[name] for name in ("train", "val", "test")},
        "excluded_status_counts": excluded_statuses,
        "validation_issues": issues,
        "can_create": bool(eligible) and bool(source_classes) and not issues,
        "warnings": [
            *(
                ["One or more train/validation/test splits will be empty for this small reviewed set."]
                if any(split_counts[name] == 0 for name in ("train", "val", "test"))
                else []
            ),
            *(["Add a training class before creating a negative-only reviewed dataset."] if not source_classes else []),
        ],
        "duplicate_grouping": "Exact SHA-256 duplicates are assigned to one split; near-duplicate groups are not detected by this export.",
        "training_starts_automatically": False,
    }


@router.post("/{dataset_id}/create-reviewed-dataset", status_code=201)
def create_reviewed_dataset(dataset_id: str, payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    if payload.get("confirm") is not True:
        raise HTTPException(status_code=422, detail="Set confirm=true after reviewing the dataset preview")
    dataset, eligible, image_splits, excluded_statuses, issues = _reviewed_dataset_plan(dataset_id, db)
    if not eligible:
        raise HTTPException(status_code=409, detail="No confirmed images or confirmed negatives are eligible")
    if issues:
        raise HTTPException(status_code=409, detail={"message": "Resolve invalid reviewed annotations first", "issues": issues})

    source_classes = {
        row.class_id: row.name
        for row in db.query(DatasetClass).filter_by(dataset_id=dataset_id).order_by(DatasetClass.class_id).all()
    } or {
        box.class_id: box.class_name
        for _image, boxes in eligible
        for box in boxes
    }
    if not source_classes:
        raise HTTPException(status_code=409, detail="Add a training class before creating a reviewed dataset")
    requested_mapping = payload.get("class_mapping")
    if requested_mapping is not None and not isinstance(requested_mapping, dict):
        raise HTTPException(status_code=422, detail="class_mapping must map source class IDs to training class names")
    class_mapping: dict[int, str] = {}
    for class_id, class_name in source_classes.items():
        target_name = str(requested_mapping.get(str(class_id), "")).strip().casefold() if requested_mapping else class_name
        if not target_name or not YOLO_CLASS_NAME.fullmatch(target_name):
            raise HTTPException(status_code=422, detail=f"Provide a valid training class mapping for source class {class_id}")
        class_mapping[class_id] = target_name
    if requested_mapping and set(requested_mapping) != {str(class_id) for class_id in source_classes}:
        raise HTTPException(status_code=422, detail="class_mapping must contain exactly the source class IDs used by confirmed boxes")
    training_names = sorted(set(class_mapping.values()))
    training_ids = {name: index for index, name in enumerate(training_names)}

    data_root = PROJECT_ROOT / "data"
    data_root.mkdir(parents=True, exist_ok=True)
    version = 1
    while (data_root / f"contamination_reviewed_v{version}").exists():
        version += 1
    target_root = data_root / f"contamination_reviewed_v{version}"
    staging_root = data_root / f".contamination_reviewed_v{version}_{uuid.uuid4().hex}.tmp"
    try:
        staging_root.mkdir(parents=True, exist_ok=False)
        for split in ("train", "val", "test"):
            (staging_root / "images" / split).mkdir(parents=True, exist_ok=True)
            (staging_root / "labels" / split).mkdir(parents=True, exist_ok=True)
        manifest_images = []
        class_counts: Counter[str] = Counter()
        for index, (image, boxes) in enumerate(eligible, start=1):
            split = image_splits[image.id]
            image_dir = staging_root / "images" / split
            label_dir = staging_root / "labels" / split
            image_dir.mkdir(parents=True, exist_ok=True)
            label_dir.mkdir(parents=True, exist_ok=True)
            source = _stored_path(image.image_path)
            suffix = source.suffix.lower() if source.suffix.lower() in IMAGE_EXTENSIONS else ".jpg"
            stem = f"{index:06d}_{Path(image.filename).stem}"
            exported_image = image_dir / f"{stem}{suffix}"
            shutil.copyfile(source, exported_image)
            label_lines = []
            for box in boxes:
                target_name = class_mapping[box.class_id]
                class_counts[target_name] += 1
                label_lines.append(
                    f"{training_ids[target_name]} {box.x_center:.8f} {box.y_center:.8f} {box.width:.8f} {box.height:.8f}"
                )
            (label_dir / f"{stem}.txt").write_text(
                "\n".join(label_lines) + ("\n" if label_lines else ""),
                encoding="utf-8",
            )
            manifest_images.append({
                "source_image_id": image.id,
                "filename": image.filename,
                "zip_label": image.classification_label,
                "review_status": image.review_status,
                "split": split,
                "image": f"images/{split}/{exported_image.name}",
                "label": f"labels/{split}/{stem}.txt",
                "box_count": len(boxes),
            })

        split_counts = Counter(image_splits.values())
        config = {
            "path": str(target_root.resolve()),
            "train": "images/train",
            "val": "images/val",
            "test": "images/test",
            "nc": len(training_names),
            "names": {index: name for index, name in enumerate(training_names)},
        }
        (staging_root / "data.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        metadata = {
            "version": version,
            "source_dataset_id": dataset.id,
            "source_dataset_name": dataset.dataset_name,
            "image_count": len(eligible),
            "box_count": sum(len(boxes) for _image, boxes in eligible),
            "confirmed_negative_count": sum(image.review_status == "confirmed_negative" for image, _boxes in eligible),
            "split_counts": {name: split_counts[name] for name in ("train", "val", "test")},
            "class_mapping": {
                str(class_id): {"original_label": source_classes[class_id], "training_label": class_mapping[class_id]}
                for class_id in sorted(class_mapping)
            },
            "training_class_counts": dict(class_counts),
            "excluded_status_counts": excluded_statuses,
            "exact_duplicate_groups_split_together": True,
            "near_duplicate_groups_checked": False,
            "training_started": False,
            "images": manifest_images,
        }
        (staging_root / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        (staging_root / "README.md").write_text(
            f"# Contamination Reviewed v{version}\n\n"
            "Created from explicitly confirmed human annotations. Confirmed negatives have empty YOLO label files. "
            "Uncertain, rejected, skipped, draft, unknown, and otherwise unconfirmed images are excluded. "
            "Exact duplicate images are grouped within one split; near-duplicate leakage has not been assessed. "
            "Dataset creation does not start training.\n",
            encoding="utf-8",
        )
        staging_root.rename(target_root)
    except Exception:
        if staging_root.exists():
            shutil.rmtree(staging_root)
        logger.exception("Could not create reviewed dataset from %s", dataset_id)
        raise HTTPException(status_code=500, detail="Could not create reviewed dataset; source annotations were not changed")
    return {
        "dataset_version": version,
        "dataset_path": str(target_root),
        "data_yaml": str(target_root / "data.yaml"),
        "image_count": len(eligible),
        "box_count": sum(len(boxes) for _image, boxes in eligible),
        "split_counts": {name: split_counts[name] for name in ("train", "val", "test")},
        "training_started": False,
        "training_command": f"python scripts/train_yolo_detector.py --data \"{target_root / 'data.yaml'}\"",
    }


@router.get("/{dataset_id}/original")
def download_original_dataset(dataset_id: str, db: Session = Depends(get_db)) -> FileResponse:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if not dataset.source_archive_path:
        raise HTTPException(status_code=404, detail="This dataset was uploaded as individual images; no original ZIP is available")
    path = _stored_path(dataset.source_archive_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Original uploaded ZIP is missing")
    return FileResponse(path, filename=dataset.source_filename, media_type="application/zip")


def _export_confirmed_yolo_dataset(
    dataset: Dataset,
    db: Session,
) -> FileResponse:
    _source_dataset, eligible, image_splits, excluded_statuses, issues = _reviewed_dataset_plan(dataset.id, db)
    if not eligible:
        raise HTTPException(
            status_code=409,
            detail="No confirmed images are ready to export. Confirm at least one image with a valid box or confirm a negative.",
        )
    if issues:
        raise HTTPException(
            status_code=409,
            detail={"message": "Resolve invalid confirmed annotations before export", "issues": issues},
        )

    metadata = json.loads(dataset.metadata_json or "{}")
    classes = metadata.get("classes") or [
        {"class_id": item.class_id, "name": item.name}
        for item in db.query(DatasetClass).filter_by(dataset_id=dataset.id).order_by(DatasetClass.class_id)
    ]
    class_names = {int(item["class_id"]): str(item["name"]) for item in classes}
    if not class_names or sorted(class_names) != list(range(len(class_names))):
        raise HTTPException(status_code=409, detail="YOLO export requires declared classes with contiguous IDs starting from 0")

    export_root = _stored_path(f"exports/{dataset.id}")
    export_root.mkdir(parents=True, exist_ok=True)
    export_path = export_root / f"{dataset.id}_confirmed_yolo.zip"
    split_counts = Counter(image_splits.values())
    image_entries = []
    data_lines = [
        f"{split}: ./images/{split}"
        for split in ("train", "val", "test")
        if split_counts[split]
    ]
    data_lines.extend(["", f"nc: {len(class_names)}", "names:"])
    data_lines.extend(f"  {class_id}: {json.dumps(name)}" for class_id, name in sorted(class_names.items()))
    try:
        with zipfile.ZipFile(export_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("data.yaml", "\n".join(data_lines) + "\n")
            for index, (image, boxes) in enumerate(eligible, start=1):
                source = _stored_path(image.image_path)
                suffix = source.suffix.lower() if source.suffix.lower() in IMAGE_EXTENSIONS else ".jpg"
                stem = f"{index:06d}_{Path(image.filename).stem}"
                split = image_splits[image.id]
                image_arcname = f"images/{split}/{stem}{suffix}"
                label_arcname = f"labels/{split}/{stem}.txt"
                archive.write(source, image_arcname, compress_type=zipfile.ZIP_STORED)
                label_lines = []
                for box in boxes:
                    if box.class_id not in class_names or class_names[box.class_id] != box.class_name:
                        raise ValueError(f"Annotation class {box.class_id} is not in dataset metadata")
                    label_lines.append(
                        f"{box.class_id} {box.x_center:.8f} {box.y_center:.8f} {box.width:.8f} {box.height:.8f}"
                    )
                archive.writestr(label_arcname, "\n".join(label_lines) + ("\n" if label_lines else ""))
                image_entries.append({
                    "source_image_id": image.id,
                    "filename": image.filename,
                    "zip_label": image.classification_label,
                    "review_status": image.review_status,
                    "split": split,
                    "image": image_arcname,
                    "label": label_arcname,
                    "box_count": len(boxes),
                })
            archive.writestr("export_manifest.json", json.dumps({
                "dataset_id": dataset.id,
                "dataset_name": dataset.dataset_name,
                "dataset_version": dataset.dataset_version,
                "image_count": len(eligible),
                "box_count": sum(len(boxes) for _image, boxes in eligible),
                "split_counts": {name: split_counts[name] for name in ("train", "val", "test")},
                "excluded_status_counts": excluded_statuses,
                "training_started": False,
                "images": image_entries,
            }, indent=2))
            if any(split_counts[name] == 0 for name in ("train", "val", "test")):
                archive.writestr(
                    "dataset_notes.txt",
                    "This confirmed-only export has an empty train, validation, or test split. "
                    "Review the manifest and create leakage-aware splits before model evaluation.\n",
                )
    except (OSError, ValueError) as exc:
        export_path.unlink(missing_ok=True)
        logger.exception("Confirmed-only YOLO export failed for dataset %s", dataset.id)
        raise HTTPException(status_code=500, detail=f"YOLO export failed: {exc}") from exc
    return FileResponse(
        export_path,
        filename=f"{dataset.dataset_name}_confirmed_yolo.zip",
        media_type="application/zip",
    )


@router.get("/{dataset_id}/export-yolo")
def export_yolo_dataset(dataset_id: str, db: Session = Depends(get_db)) -> FileResponse:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    images = db.query(DatasetImage).filter_by(dataset_id=dataset_id).order_by(DatasetImage.relative_path).all()
    unreviewed = [image for image in images if image.review_status != "reviewed"]
    if unreviewed:
        return _export_confirmed_yolo_dataset(dataset, db)
    metadata = json.loads(dataset.metadata_json or "{}")
    if metadata.get("configuration_errors"):
        raise HTTPException(status_code=409, detail="Fix the dataset class configuration before YOLO export")
    classes = metadata.get("classes") or [{"class_id": 0, "name": "contamination"}]
    classes = sorted(classes, key=lambda item: int(item.get("class_id", 0)))
    class_names = {int(item["class_id"]): str(item["name"]) for item in classes}
    if sorted(class_names) != list(range(len(class_names))):
        raise HTTPException(status_code=409, detail="YOLO export requires contiguous class IDs starting from 0")
    if any((image.split or "").casefold() not in {"train", "val", "valid", "validation", "test"} for image in images):
        raise HTTPException(status_code=409, detail="Assign every image explicitly to train, validation, or test before YOLO export")
    validation = validate_dataset(dataset_id, db)
    if validation["issues"]:
        issue_types = sorted({item["issue"] for item in validation["issues"]})
        raise HTTPException(
            status_code=409,
            detail=f"Resolve dataset validation issues before export: {', '.join(issue_types)}",
        )
    export_root = _stored_path(f"exports/{dataset_id}")
    export_root.mkdir(parents=True, exist_ok=True)
    export_path = export_root / f"{dataset_id}_yolo.zip"
    image_entries = []
    normalized_splits = {
        image.id: {"valid": "val", "validation": "val"}.get(
            image.split.casefold(),
            image.split.casefold(),
        )
        for image in images
    }
    normalized_splits = {
        image_id: split if split in {"train", "val", "test"} else "train"
        for image_id, split in normalized_splits.items()
    }
    split_counts = Counter(normalized_splits.values())
    boxes_by_image: dict[str, list[ImageAnnotation]] = defaultdict(list)
    for box in db.query(ImageAnnotation).join(DatasetImage).filter(
        DatasetImage.dataset_id == dataset_id
    ).order_by(DatasetImage.id, ImageAnnotation.id):
        boxes_by_image[box.image_id].append(box)
    data_lines = [
        f"{split}: ./images/{split}"
        for split in ("train", "val", "test")
        if split_counts[split]
    ]
    data_lines.extend(["", f"nc: {len(class_names)}", "names:"])
    data_lines.extend(f"  {class_id}: {json.dumps(class_name)}" for class_id, class_name in class_names.items())
    try:
        with zipfile.ZipFile(export_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("data.yaml", "\n".join(data_lines) + "\n")
            for index, image in enumerate(images, start=1):
                source = _stored_path(image.image_path)
                if not source.is_file():
                    raise FileNotFoundError(f"Dataset image is missing: {image.relative_path}")
                suffix = source.suffix.lower() if source.suffix.lower() in IMAGE_EXTENSIONS else ".jpg"
                export_stem = f"{index:06d}_{Path(image.filename).stem}"
                split = normalized_splits[image.id]
                image_arcname = f"images/{split}/{export_stem}{suffix}"
                label_arcname = f"labels/{split}/{export_stem}.txt"
                archive.write(source, image_arcname, compress_type=zipfile.ZIP_STORED)
                boxes = boxes_by_image[image.id]
                lines = []
                for box in boxes:
                    if box.class_id not in class_names:
                        raise ValueError(f"Annotation class {box.class_id} is not in dataset metadata")
                    lines.append(
                        f"{box.class_id} {box.x_center:.8f} {box.y_center:.8f} {box.width:.8f} {box.height:.8f}"
                    )
                archive.writestr(label_arcname, "\n".join(lines) + ("\n" if lines else ""))
                image_entries.append({"image": image_arcname, "label": label_arcname, "split": split})
            archive.writestr("export_manifest.json", json.dumps({
                "dataset_id": dataset.id,
                "dataset_name": dataset.dataset_name,
                "dataset_version": dataset.dataset_version,
                "images": image_entries,
                "split_counts": dict(split_counts),
                "training_ready_split_set": all(split_counts[split] > 0 for split in ("train", "val", "test")),
            }, indent=2))
            if not all(split_counts[split] > 0 for split in ("train", "val", "test")):
                archive.writestr(
                    "dataset_notes.txt",
                    "This reviewed annotation export does not contain non-empty train, validation, and test splits. "
                    "Create leakage-aware splits before training or evaluating a model.\n",
                )
    except (OSError, ValueError) as exc:
        export_path.unlink(missing_ok=True)
        logger.exception("YOLO export failed for dataset %s", dataset_id)
        raise HTTPException(status_code=500, detail=f"YOLO export failed: {exc}") from exc
    return FileResponse(export_path, filename=f"{dataset.dataset_name}_yolo.zip", media_type="application/zip")
