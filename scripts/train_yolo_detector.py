"""Train and evaluate a candidate YOLO detector without replacing production weights."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from ultralytics import YOLO

sys.path.insert(0, str(Path(__file__).resolve().parent))


def metric_summary(metrics: Any, class_names: list[str] | None = None) -> dict[str, Any]:
    box = metrics.box
    precision = float(box.mp)
    recall = float(box.mr)
    class_precision = [float(value) for value in box.p]
    class_recall = [float(value) for value in box.r]
    class_map50 = [float(value) for value in box.ap50]
    class_map50_95 = [float(value) for value in box.maps]
    return {
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "map50": float(box.map50),
        "map50_95": float(box.map),
        "per_class_metrics": [
            {
                "class_id": class_id,
                "class_name": class_names[class_id] if class_names and class_id < len(class_names) else None,
                "precision": class_precision[class_id] if class_id < len(class_precision) else 0.0,
                "recall": class_recall[class_id] if class_id < len(class_recall) else 0.0,
                "map50": class_map50[class_id] if class_id < len(class_map50) else 0.0,
                "map50_95": class_map50_95[class_id] if class_id < len(class_map50_95) else 0.0,
            }
            for class_id in range(max(
                len(class_precision),
                len(class_recall),
                len(class_map50),
                len(class_map50_95),
            ))
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="YOLO data.yaml with train/val/test splits")
    parser.add_argument("--model", default="yolo11n.pt")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--name", default="mushroom_detector")
    parser.add_argument("--project", type=Path, default=Path("ai_models/yolov11/candidates"))
    parser.add_argument("--farm-data", type=Path, help="Separate, manually curated farm validation data.yaml")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def validate_dataset(
    data_yaml: Path,
    report_path: Path,
    *,
    require_test: bool,
    validation_only: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    config = yaml.safe_load(data_yaml.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError(f"YOLO data.yaml must contain a mapping: {data_yaml}")
    command = [
            sys.executable,
            str(Path(__file__).with_name("validate_training_dataset.py")),
            "--task",
            "yolo",
            "--data",
            str(data_yaml),
            "--report-json",
            str(report_path),
        ]
    near_duplicate_method = config.get("near_duplicate_method")
    if near_duplicate_method:
        command.extend(["--near-duplicate-method", str(near_duplicate_method)])
    if validation_only:
        command.append("--validation-only")
    split_manifest = data_yaml.parent / "split_manifest.csv"
    if split_manifest.is_file():
        command.extend(["--metadata", str(split_manifest)])
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise ValueError(
            f"Dataset validation failed for {data_yaml}:\n{result.stdout}{result.stderr}"
        )
    if require_test and not config.get("test"):
        raise ValueError(f"Held-out test split is required in {data_yaml}")
    return config, json.loads(report_path.read_text(encoding="utf-8"))


def dataset_digest(data_yaml: Path, config: dict[str, Any]) -> str:
    digest = hashlib.sha256()
    root = Path(config.get("path", data_yaml.parent))
    if not root.is_absolute():
        root = (data_yaml.parent / root).resolve()
    files = [data_yaml]
    for split in ("train", "val", "test"):
        value = config.get(split)
        if not value:
            continue
        image_dir = Path(value)
        if not image_dir.is_absolute():
            image_dir = (root / image_dir).resolve()
        label_dir_parts = list(image_dir.parts)
        image_index = next(
            (index for index in range(len(label_dir_parts) - 1, -1, -1) if label_dir_parts[index].casefold() == "images"),
            None,
        )
        if image_index is None:
            raise ValueError(f"Split path must contain an images folder: {image_dir}")
        label_dir_parts[image_index] = "labels"
        label_dir = Path(*label_dir_parts)
        files.extend(path for path in image_dir.rglob("*") if path.is_file())
        files.extend(path for path in label_dir.rglob("*.txt") if path.is_file())
    for path in sorted(set(files), key=lambda item: str(item).casefold()):
        digest.update(path.name.encode("utf-8", errors="replace"))
        digest.update(b"\0")
        with path.open("rb") as file:
            for block in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


def resolve_project_directory(project: Path) -> Path:
    return project.expanduser().resolve()


def main() -> None:
    args = parse_args()
    if min(args.epochs, args.imgsz, args.batch) <= 0 or args.workers < 0:
        raise SystemExit("epochs, image size, and batch must be positive; workers cannot be negative")
    args.project = resolve_project_directory(args.project)
    args.data = args.data.resolve()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    run_name = f"{args.name}_{run_id}"
    args.project.mkdir(parents=True, exist_ok=True)
    run_dir = args.project / run_name
    if run_dir.exists():
        raise SystemExit(f"Candidate run path already exists: {run_dir}")
    config, _ = validate_dataset(
        args.data,
        args.project / f"{run_name}_dataset_validation.json",
        require_test=True,
    )
    farm_config = None
    farm_report = None
    if args.farm_data:
        farm_config = yaml.safe_load(args.farm_data.read_text(encoding="utf-8"))
        if not isinstance(farm_config, dict):
            raise ValueError(f"Farm data YAML must contain a mapping: {args.farm_data}")
        if farm_config.get("val"):
            farm_config, farm_report = validate_dataset(
                args.farm_data,
                args.project / f"{run_name}_farm_validation.json",
                require_test=False,
                validation_only=True,
            )
    run_dir.mkdir()
    model = YOLO(args.model)
    model.train(
            data=str(args.data),
            epochs=args.epochs,
            imgsz=args.imgsz,
            batch=args.batch,
            workers=args.workers,
            device=args.device,
            project=str(args.project),
            name=run_name,
            exist_ok=True,
            seed=args.seed,
    )
    best_model_path = run_dir / "weights" / "best.pt"
    if not best_model_path.is_file():
        raise FileNotFoundError(f"Training did not produce a best checkpoint: {best_model_path}")

    candidate = YOLO(str(best_model_path))
    names = config.get("names", {})
    class_names = (
        [str(names[index] if index in names else names[str(index)]) for index in range(len(names))]
        if isinstance(names, dict)
        else [str(name) for name in names]
    )
    validation_metrics = candidate.val(
        data=str(args.data), split="val", imgsz=args.imgsz,
        batch=args.batch, workers=args.workers, device=args.device,
    )
    test_metrics = candidate.val(
        data=str(args.data), split="test", imgsz=args.imgsz,
        batch=args.batch, workers=args.workers, device=args.device,
    )
    farm_metrics = {"status": "Insufficient farm validation data"} if args.farm_data else None
    if args.farm_data:
        farm_val_counts = (farm_report or {}).get("split_counts", {}).get("val", {})
        farm_object_counts = (farm_report or {}).get("class_counts", {}).get("val", {})
        expected_names = list(farm_config.get("names", {}).values()) if farm_config and isinstance(farm_config.get("names"), dict) else list((farm_config or {}).get("names", []))
        if (
            not farm_config
            or not farm_config.get("val")
            or not farm_val_counts.get("images")
            or any(farm_object_counts.get(str(name), 0) < 1 for name in expected_names)
        ):
            print("Insufficient farm validation data: validation images or annotated classes are missing.")
        else:
            farm_results = candidate.val(
                data=str(args.farm_data),
                split="val",
                imgsz=args.imgsz,
                batch=args.batch,
                workers=args.workers,
                device=args.device,
            )
            farm_metrics = metric_summary(farm_results, class_names)
            farm_metrics["split"] = "val"
    class_mapping = (
        {str(index): str(names[index] if index in names else names[str(index)]) for index in range(len(names))}
        if isinstance(names, dict)
        else {str(index): str(name) for index, name in enumerate(names)}
    )
    metadata = {
        "model": str(args.model),
        "architecture": getattr(model.model, "yaml", {}).get("yaml_file", str(args.model)),
        "run_id": run_id,
        "dataset": str(args.data.resolve()),
        "dataset_sha256": dataset_digest(args.data, config),
        "training_date_utc": datetime.now(timezone.utc).isoformat(),
        "class_mapping": class_mapping,
        "training": {
            "epochs": args.epochs,
            "image_size": args.imgsz,
            "batch_size": args.batch,
            "workers": args.workers,
            "device": args.device,
            "seed": args.seed,
        },
        "validation_metrics": metric_summary(validation_metrics, class_names),
        "test_metrics": metric_summary(test_metrics, class_names),
        "farm_validation": farm_metrics,
        "farm_validation_dataset_sha256": (
            dataset_digest(args.farm_data, farm_config)
            if args.farm_data and farm_config and farm_config.get("val") and farm_metrics
            else None
        ),
        "candidate_checkpoint": str(best_model_path.resolve()),
        "production_checkpoint_modified": False,
    }
    (run_dir / "candidate_metadata.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
