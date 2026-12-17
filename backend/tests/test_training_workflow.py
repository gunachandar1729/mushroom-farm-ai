from __future__ import annotations

import json
import csv
import random
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from scripts.download_roboflow_dataset import safe_extract
from scripts.evaluate_classifier_candidate import main as evaluate_classifier_main
from scripts.prepare_classification_dataset import main as prepare_classification_main
from scripts.prepare_yolo_mushroom_dataset import main as prepare_yolo_main
from scripts.train_yolo_detector import metric_summary, resolve_project_directory, validate_dataset
from scripts.training_utils import classification_metrics, grouped_splits, read_group_manifest, reject_production_output
from scripts.validate_training_dataset import main as validate_main


def _save_distinct_image(path: Path, seed: int) -> None:
    generator = random.Random(seed)
    pixels = bytes(generator.randrange(256) for _ in range(32 * 32 * 3))
    Image.frombytes("RGB", (32, 32), pixels).save(path)


def test_grouped_splits_are_deterministic_and_keep_groups_together() -> None:
    records = [
        {"group_id": f"capture-{index // 2}", "label": "mushroom" if index % 2 else "no_mushroom"}
        for index in range(60)
    ]
    first = grouped_splits(records, val_ratio=0.2, test_ratio=0.1, seed=15)
    second = grouped_splits(records, val_ratio=0.2, test_ratio=0.1, seed=15)

    assert first == second
    assert set(first.values()) == {"train", "val", "test"}
    for group_id in set(record["group_id"] for record in records):
        assert first[group_id] in {"train", "val", "test"}


def test_classification_metrics_report_false_alarms_and_confusion_matrix() -> None:
    result = classification_metrics([0, 0, 1, 1], [1, 0, 1, 0], ["healthy", "infected"])

    assert result["sample_count"] == 4
    assert result["confusion_matrix"] == [[1, 1], [1, 1]]
    assert result["healthy_as_infected_false_positives"] == 1
    assert result["macro_f1"] == 0.5


def test_production_output_guard_rejects_nested_production_paths(tmp_path: Path) -> None:
    with __import__("pytest").raises(ValueError, match="production model directory"):
        reject_production_output(tmp_path / "models" / "classifier", False)


def test_candidate_project_directory_resolves_to_absolute_path(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    assert resolve_project_directory(Path("ai_models/candidates")) == (
        tmp_path / "ai_models" / "candidates"
    )


def test_detector_trainer_uses_dataset_near_duplicate_method(
    tmp_path: Path,
    monkeypatch,
) -> None:
    data_yaml = tmp_path / "data.yaml"
    data_yaml.write_text(
        "path: .\ntrain: images/train\nval: images/val\ntest: images/test\n"
        "names:\n  0: contamination\nnear_duplicate_method: foreground-dct\n",
        encoding="utf-8",
    )
    report = tmp_path / "validation.json"
    captured: dict[str, list[str]] = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        report.write_text("{}", encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("scripts.train_yolo_detector.subprocess.run", fake_run)

    config, _ = validate_dataset(data_yaml, report, require_test=True)

    assert config["near_duplicate_method"] == "foreground-dct"
    assert captured["command"][-2:] == ["--near-duplicate-method", "foreground-dct"]


def test_detector_metrics_include_f1_and_named_per_class_results() -> None:
    metrics = SimpleNamespace(
        box=SimpleNamespace(
            mp=0.8,
            mr=0.6,
            map50=0.7,
            map=0.4,
            p=[0.8],
            r=[0.6],
            ap50=[0.7],
            maps=[0.4],
        )
    )

    summary = metric_summary(metrics, ["contamination"])

    assert summary["f1"] == 0.6857142857142857
    assert summary["per_class_metrics"] == [
        {
            "class_id": 0,
            "class_name": "contamination",
            "precision": 0.8,
            "recall": 0.6,
            "map50": 0.7,
            "map50_95": 0.4,
        }
    ]


def test_group_manifest_accepts_split_metadata_columns(tmp_path: Path) -> None:
    manifest = tmp_path / "groups.csv"
    manifest.write_text(
        "filename,group_id,split,task,label\nframe-1.jpg,session-1,train,mushroom,positive\n",
        encoding="utf-8",
    )

    assert read_group_manifest(manifest) == {"frame-1.jpg": "session-1"}


def test_yolo_validator_finds_invalid_coordinates_and_cross_split_duplicate(
    tmp_path: Path, monkeypatch
) -> None:
    dataset = tmp_path / "dataset"
    for split in ("train", "val", "test"):
        image_dir = dataset / "images" / split
        label_dir = dataset / "labels" / split
        image_dir.mkdir(parents=True)
        label_dir.mkdir(parents=True)
        Image.new("RGB", (32, 32), (80, 90, 100)).save(image_dir / "same.png")
        label = "0 1.2 0.5 0.2 0.2\n" if split == "val" else "0 0.5 0.5 0.2 0.2\n"
        (label_dir / "same.txt").write_text(label, encoding="utf-8")
    data_yaml = dataset / "data.yaml"
    data_yaml.write_text(
        "path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: mushroom\n",
        encoding="utf-8",
    )
    report_path = tmp_path / "validation.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_training_dataset.py",
            "--task",
            "yolo",
            "--data",
            str(data_yaml),
            "--report-json",
            str(report_path),
        ],
    )

    assert validate_main() == 1
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert any("coordinates must be in [0, 1]" in item["issue"] for item in report["errors"])
    assert report["exact_duplicates"]


def test_yolo_validator_reports_missing_labels_empty_negatives_and_group_leakage(
    tmp_path: Path, monkeypatch
) -> None:
    dataset = tmp_path / "yolo-groups"
    for split in ("train", "val", "test"):
        image_dir = dataset / "images" / split
        label_dir = dataset / "labels" / split
        image_dir.mkdir(parents=True)
        label_dir.mkdir(parents=True)
        _save_distinct_image(image_dir / f"{split}.png", {"train": 1, "val": 2, "test": 3}[split])
    (dataset / "labels" / "val" / "val.txt").write_text(
        "1 0.5 0.5 0.2 0.2\n",
        encoding="utf-8",
    )
    (dataset / "labels" / "test" / "test.txt").write_text("", encoding="utf-8")
    data_yaml = dataset / "data.yaml"
    data_yaml.write_text(
        "path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: mushroom\n",
        encoding="utf-8",
    )
    manifest = dataset / "split_manifest.csv"
    manifest.write_text(
        "filename,group_id,split\nval.png,shared-session,val\ntest.png,shared-session,test\n",
        encoding="utf-8",
    )
    report_path = tmp_path / "group-report.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_training_dataset.py",
            "--task",
            "yolo",
            "--data",
            str(data_yaml),
            "--metadata",
            str(manifest),
            "--report-json",
            str(report_path),
        ],
    )

    assert validate_main() == 1
    report = json.loads(report_path.read_text(encoding="utf-8"))
    issues = [item["issue"] for item in report["errors"]]
    assert "missing paired YOLO label file" in issues
    assert any("class_id 1 is outside" in issue for issue in issues)
    assert any("source groups span multiple splits" in issue for issue in issues)
    assert report["split_counts"]["test"]["empty_labels"] == 1


def test_classification_validator_reports_split_class_counts(tmp_path: Path, monkeypatch) -> None:
    dataset = tmp_path / "classification"
    for split in ("train", "val", "test"):
        for label in ("healthy", "infected"):
            class_dir = dataset / split / label
            class_dir.mkdir(parents=True)
            _save_distinct_image(class_dir / "sample.png", hash((split, label)) % 10_000)
    report_path = tmp_path / "classification-report.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_training_dataset.py",
            "--task",
            "classification",
            "--data",
            str(dataset),
            "--report-json",
            str(report_path),
        ],
    )

    assert validate_main() == 0
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["class_counts"] == {
        split: {"healthy": 1, "infected": 1}
        for split in ("train", "val", "test")
    }


def test_farm_classifier_evaluation_marks_small_sample_insufficient(
    tmp_path: Path, monkeypatch
) -> None:
    import torch

    model_path = tmp_path / "candidate.pt"
    torch.save({
        "classes": ["healthy", "infected"],
        "class_to_index": {"healthy": 0, "infected": 1},
        "image_size": 224,
    }, model_path)
    data = tmp_path / "farm-val"
    for class_name in ("healthy", "infected"):
        class_dir = data / class_name
        class_dir.mkdir(parents=True)
        _save_distinct_image(class_dir / "one.png", 10 if class_name == "healthy" else 11)
    output = tmp_path / "farm-report.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evaluate_classifier_candidate.py",
            "--model",
            str(model_path),
            "--data",
            str(data),
            "--output",
            str(output),
            "--min-samples-per-class",
            "2",
        ],
    )

    evaluate_classifier_main()

    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["status"] == "Insufficient farm validation data"
    assert report["insufficient_classes"] == {"healthy": 1, "infected": 1}
    assert report["calibration_is_analysis_only"] is True


def test_roboflow_extraction_rejects_parent_traversal(tmp_path: Path) -> None:
    archive_path = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("../outside.txt", "unsafe")
    output = tmp_path / "extract"
    output.mkdir()

    with zipfile.ZipFile(archive_path) as archive, __import__("pytest").raises(ValueError, match="Unsafe path"):
        safe_extract(archive, output)
    assert not (tmp_path / "outside.txt").exists()


def test_classification_preparer_keeps_manifest_groups_in_one_split(
    tmp_path: Path, monkeypatch
) -> None:
    source = tmp_path / "source"
    for class_name in ("mushroom", "no_mushroom"):
        class_dir = source / class_name
        class_dir.mkdir(parents=True)
        for index in range(18):
            _save_distinct_image(class_dir / f"{class_name}_{index}.png", index + (0 if class_name == "mushroom" else 100))
    manifest = tmp_path / "groups.csv"
    with manifest.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["filename", "group_id"])
        writer.writeheader()
        for class_name in ("mushroom", "no_mushroom"):
            for index in range(18):
                writer.writerow({"filename": f"{class_name}_{index}.png", "group_id": f"capture-{index}"})
    output = tmp_path / "prepared"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prepare_classification_dataset.py",
            "--source",
            str(source),
            "--output",
            str(output),
            "--group-manifest",
            str(manifest),
            "--seed",
            "19",
        ],
    )

    prepare_classification_main()

    with (output / "split_manifest.csv").open(encoding="utf-8") as file:
        split_rows = list(csv.DictReader(file))
    assignments = {}
    for row in split_rows:
        assignments.setdefault(row["group_id"], set()).add(row["split"])
    assert all(len(splits) == 1 for splits in assignments.values())
    assert len(list(output.rglob("*.png"))) == 36


def test_yolo_preparer_adds_reviewed_negative_images_with_empty_labels(
    tmp_path: Path, monkeypatch
) -> None:
    images = tmp_path / "raw"
    labels = tmp_path / "labels"
    negatives = tmp_path / "negatives"
    images.mkdir()
    labels.mkdir()
    negatives.mkdir()
    for index in range(18):
        filename = f"mushroom-{index}.png"
        _save_distinct_image(images / filename, index)
        class_id = index % 2
        (labels / f"mushroom-{index}.txt").write_text(
            f"{class_id} 0.5 0.5 0.3 0.3\n",
            encoding="utf-8",
        )
    for index in range(6):
        _save_distinct_image(negatives / f"negative-{index}.png", index + 200)
    output = tmp_path / "prepared-yolo"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prepare_yolo_mushroom_dataset.py",
            "--raw-images",
            str(images),
            "--labels",
            str(labels),
            "--negative-images",
            str(negatives),
            "--output",
            str(output),
        ],
    )

    prepare_yolo_main()

    empty_labels = [
        path for path in (output / "labels").rglob("*.txt")
        if not path.read_text(encoding="utf-8").strip()
    ]
    assert len(empty_labels) == 6
    assert len(list((output / "images").rglob("*.png"))) == 24
