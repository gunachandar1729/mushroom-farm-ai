"""Train and evaluate a candidate mushroom detector in Google Colab."""

from __future__ import annotations

import json
import hashlib
import math
import shutil
import subprocess
import sys
import zipfile
import stat
import csv
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from google.colab import drive
from PIL import Image


drive.mount("/content/drive")
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "ultralytics"])

import torch
import yaml
from ultralytics import YOLO


DRIVE_ROOT = Path("/content/drive/MyDrive/mushroom_training")
DATASET_ZIP = DRIVE_ROOT / "prepared_mushroom_yolo.zip"
FARM_DATA_YAML = DRIVE_ROOT / "farm_validation" / "mushroom_detection" / "data.yaml"
DATASET_WORK = Path("/content/datasets")
RUNS_DIR = DRIVE_ROOT / "runs"
CANDIDATE_DIR = DRIVE_ROOT / "candidates"
EXPECTED_CLASS = "mushroom"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_paths(paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda item: item.as_posix().casefold()):
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")
        with path.open("rb") as file:
            for block in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


def extract_dataset() -> tuple[Path, Path]:
    if not DATASET_ZIP.is_file():
        raise FileNotFoundError(f"Upload the prepared dataset ZIP to {DATASET_ZIP}")

    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    extraction_dir = DATASET_WORK / f"mushroom_{run_id}"
    extraction_dir.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(DATASET_ZIP) as archive:
        root = extraction_dir.resolve()
        total_size = 0
        for member in archive.infolist():
            relative = PurePosixPath(member.filename.replace("\\", "/"))
            if relative.is_absolute() or ".." in relative.parts or (relative.parts and ":" in relative.parts[0]):
                raise ValueError(f"Unsafe dataset ZIP path: {member.filename}")
            member_path = root.joinpath(*relative.parts).resolve()
            if not member_path.is_relative_to(root):
                raise ValueError(f"Unsafe dataset ZIP path: {member.filename}")
            if (member.external_attr >> 16) & 0o170000 == stat.S_IFLNK:
                raise ValueError(f"Symbolic links are not allowed in dataset ZIP: {member.filename}")
            total_size += member.file_size
            if total_size > 2 * 1024 * 1024 * 1024:
                raise ValueError("Dataset ZIP exceeds the 2 GiB uncompressed size limit")
        archive.extractall(extraction_dir)

    yaml_files = list(extraction_dir.rglob("data.yaml"))
    if len(yaml_files) != 1:
        raise ValueError(f"Expected one data.yaml in the ZIP; found {len(yaml_files)}")
    source_yaml = yaml_files[0]
    source_config = yaml.safe_load(source_yaml.read_text(encoding="utf-8"))
    names = source_config.get("names", {})
    class_names = (
        [str(names[index] if index in names else names[str(index)]) for index in range(len(names))]
        if isinstance(names, dict)
        else [str(name) for name in names]
    )
    if class_names != [EXPECTED_CLASS]:
        raise ValueError(f"Expected one class named '{EXPECTED_CLASS}', got {class_names}")

    config = {"path": str(source_yaml.parent), "names": {0: EXPECTED_CLASS}}
    exact_hash_splits = {}
    manifest_splits = {}
    manifest = source_yaml.parent / "split_manifest.csv"
    if manifest.is_file():
        groups_by_split = {}
        with manifest.open(newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                filename = (row.get("filename") or "").casefold()
                group_id = (row.get("group_id") or "").strip()
                split_name = (row.get("split") or "").strip()
                if filename and group_id and split_name:
                    manifest_splits[filename] = split_name
                    groups_by_split.setdefault(group_id, set()).add(split_name)
        leaked = [group for group, splits in groups_by_split.items() if len(splits) > 1]
        if leaked:
            raise ValueError(f"Capture groups cross dataset splits: {leaked[:10]}")
    for split in ("train", "val", "test"):
        split_path = source_config.get(split)
        if not split_path:
            raise ValueError(f"data.yaml is missing the '{split}' split")
        image_dir = (source_yaml.parent / split_path).resolve()
        if not image_dir.is_dir():
            raise FileNotFoundError(f"{split} image folder does not exist: {image_dir}")
        config[split] = str(image_dir)

        path_parts = Path(split_path).parts
        if "images" not in path_parts:
            raise ValueError(f"Cannot find images folder in '{split_path}'")
        label_parts = list(path_parts)
        label_parts[label_parts.index("images")] = "labels"
        label_dir = source_yaml.parent.joinpath(*label_parts)
        image_files = [path for path in image_dir.rglob("*") if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
        image_count = len(image_files)
        image_stems = {path.stem.casefold() for path in image_files}
        if len(image_stems) != image_count:
            raise ValueError(f"{split} contains duplicate image basenames")
        for image_path in image_files:
            with Image.open(image_path) as image:
                image.verify()
            digest = sha256_file(image_path)
            if digest in exact_hash_splits and exact_hash_splits[digest] != split:
                raise ValueError(f"Identical image appears in {exact_hash_splits[digest]} and {split}: {image_path.name}")
            exact_hash_splits[digest] = split
            if manifest_splits and manifest_splits.get(image_path.name.casefold()) != split:
                raise ValueError(f"Split manifest is missing or disagrees with {image_path.name}")
        label_files = list(label_dir.rglob("*.txt")) if label_dir.is_dir() else []
        label_stems = {path.stem.casefold() for path in label_files}
        if len(label_stems) != len(label_files):
            raise ValueError(f"{split} contains duplicate label basenames")
        missing_labels = len(image_stems - label_stems)
        extra_labels = len(label_stems - image_stems)
        empty_labels = sum(path.stat().st_size == 0 for path in label_files)
        if missing_labels or extra_labels:
            raise ValueError(f"{split} has {missing_labels} images without labels and {extra_labels} labels without images")
        for label_path in label_files:
            for line_number, line in enumerate(label_path.read_text(encoding="utf-8").splitlines(), 1):
                fields = line.split()
                if not fields:
                    continue
                if len(fields) != 5:
                    raise ValueError(f"{label_path}:{line_number} must have five YOLO values")
                try:
                    class_id = float(fields[0])
                    coordinates = [float(value) for value in fields[1:]]
                except ValueError as error:
                    raise ValueError(f"{label_path}:{line_number} contains non-numeric values") from error
                if class_id != 0 or any(not math.isfinite(value) or not 0 <= value <= 1 for value in coordinates):
                    raise ValueError(f"{label_path}:{line_number} has an invalid class ID or coordinate")
                x_center, y_center, width, height = coordinates
                if width <= 0 or height <= 0 or x_center - width / 2 < 0 or x_center + width / 2 > 1 or y_center - height / 2 < 0 or y_center + height / 2 > 1:
                    raise ValueError(f"{label_path}:{line_number} box is degenerate or outside image bounds")
        print(f"{split}: {image_count} images, {empty_labels} explicit background images")

    path_parts = Path(source_config["train"]).parts
    train_label_parts = list(path_parts)
    train_label_parts[train_label_parts.index("images")] = "labels"
    train_labels = source_yaml.parent.joinpath(*train_label_parts)
    background_count = sum(path.stat().st_size == 0 for path in train_labels.glob("*.txt"))
    if background_count < 20:
        print("WARNING: fewer than 20 mushroom-free training images; add more verified room/background examples.")

    data_yaml = source_yaml.parent / "colab_data.yaml"
    data_yaml.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    return data_yaml, source_yaml.parent


def main() -> None:
    if not torch.cuda.is_available():
        raise RuntimeError("Select a GPU runtime in Colab: Runtime > Change runtime type > T4 GPU.")

    data_yaml, dataset_dir = extract_dataset()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    run_name = f"mushroom_candidate_{run_id}"

    model = YOLO("yolo11s.pt")
    model.train(
        data=str(data_yaml),
        epochs=100,
        imgsz=640,
        batch=8,
        workers=2,
        device=0,
        patience=20,
        close_mosaic=10,
        seed=42,
        project=str(RUNS_DIR),
        name=run_name,
        exist_ok=False,
    )

    best_model_path = RUNS_DIR / run_name / "weights" / "best.pt"
    if not best_model_path.is_file():
        raise FileNotFoundError(f"Training did not produce a best checkpoint: {best_model_path}")

    candidate = YOLO(str(best_model_path))
    validation = candidate.val(data=str(data_yaml), split="val", imgsz=640, device=0, plots=True)
    metrics = candidate.val(data=str(data_yaml), split="test", imgsz=640, device=0, plots=True)
    farm_metrics = {"status": "Insufficient farm validation data"}
    if FARM_DATA_YAML.is_file():
        farm_config = yaml.safe_load(FARM_DATA_YAML.read_text(encoding="utf-8"))
        names = farm_config.get("names", {})
        farm_classes = list(names.values()) if isinstance(names, dict) else list(names)
        farm_val = farm_config.get("val")
        farm_root = Path(farm_config.get("path", FARM_DATA_YAML.parent))
        if not farm_root.is_absolute():
            farm_root = (FARM_DATA_YAML.parent / farm_root).resolve()
        farm_images = Path(farm_val) if farm_val else None
        if farm_images and not farm_images.is_absolute():
            farm_images = farm_root / farm_images
        image_index = {"jpg", "jpeg", "png", "webp"}
        image_files = [path for path in farm_images.rglob("*") if path.suffix.lower().lstrip(".") in image_index] if farm_images and farm_images.is_dir() else []
        label_files = []
        if farm_images:
            label_dir = Path(str(farm_images).replace("images", "labels"))
            label_files = list(label_dir.rglob("*.txt")) if label_dir.is_dir() else []
        observed_classes = set()
        for label_path in label_files:
            for line in label_path.read_text(encoding="utf-8").splitlines():
                fields = line.split()
                if fields:
                    observed_classes.add(int(fields[0]))
        if farm_val and farm_classes == [EXPECTED_CLASS] and image_files and observed_classes == {0}:
            farm_result = candidate.val(data=str(FARM_DATA_YAML), split="val", imgsz=640, device=0)
            farm_metrics = {
                "status": "evaluated",
                "image_count": len(image_files),
                "annotated_class_ids": sorted(observed_classes),
                "precision": float(farm_result.box.mp),
                "recall": float(farm_result.box.mr),
                "map50": float(farm_result.box.map50),
                "map50_95": float(farm_result.box.map),
                "dataset_sha256": sha256_paths([FARM_DATA_YAML, *image_files, *label_files]),
            }
        else:
            print("Insufficient farm validation data: validation images or annotated mushroom labels are missing.")
    dataset_hash = sha256_file(DATASET_ZIP)
    report = {
        "model": "yolo11s.pt",
        "architecture": "YOLO11s",
        "run_id": run_id,
        "dataset": str(dataset_dir),
        "dataset_sha256": dataset_hash,
        "training_date_utc": datetime.now(timezone.utc).isoformat(),
        "training_mode": "pretrained_fine_tuning",
        "class_mapping": {"0": EXPECTED_CLASS},
        "hyperparameters": {"epochs": 100, "image_size": 640, "batch_size": 8, "seed": 42},
        "validation_precision": float(validation.box.mp),
        "validation_recall": float(validation.box.mr),
        "validation_map50": float(validation.box.map50),
        "validation_map50_95": float(validation.box.map),
        "test_precision": float(metrics.box.mp),
        "test_recall": float(metrics.box.mr),
        "test_map50": float(metrics.box.map50),
        "test_map50_95": float(metrics.box.map),
        "farm_validation": farm_metrics,
        "production_checkpoint_modified": False,
    }

    CANDIDATE_DIR.mkdir(parents=True, exist_ok=True)
    model_output = CANDIDATE_DIR / f"mushroom_best_{run_id}.pt"
    report_output = CANDIDATE_DIR / f"mushroom_metrics_{run_id}.json"
    shutil.copy2(best_model_path, model_output)
    report_output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"Candidate checkpoint (does not replace the current model): {model_output}")
    print(f"Test metrics: {report_output}")


main()
