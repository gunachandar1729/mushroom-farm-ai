from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

import yaml
from PIL import Image

from scripts.prepare_contamination_candidate import prepare
from scripts.training_utils import foreground_rotation_hashes, perceptual_hash_distance
from scripts.validate_training_dataset import main as validate_main


def _write_texture(path: Path, seed: int, *, rotate: int = 0) -> None:
    rng = random.Random(seed)
    pixels = [rng.randrange(40, 256) for _ in range(64 * 64)]
    image = Image.new("L", (96, 96), color=0)
    texture = Image.new("L", (64, 64))
    texture.putdata(pixels)
    image.paste(texture, (16, 16))
    if rotate:
        image = image.rotate(rotate, expand=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def _write_label(path: Path, *, empty: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("" if empty else "0 0.5 0.5 0.5 0.5\n", encoding="utf-8")


def test_foreground_rotation_hash_matches_rotated_content(tmp_path: Path) -> None:
    first = tmp_path / "first.png"
    rotated = tmp_path / "rotated.png"
    _write_texture(first, 91)
    with Image.open(first) as image:
        image.rotate(90, expand=False).save(rotated)

    assert perceptual_hash_distance(
        foreground_rotation_hashes(first),
        foreground_rotation_hashes(rotated),
    ) <= 4


def test_contamination_preparation_excludes_unknown_and_splits_groups_safely(
    tmp_path: Path,
    monkeypatch,
) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "data.yaml").write_text(
        "path: .\ntrain: train/images\nval: valid/images\ntest: test/images\n"
        "names:\n  0: contamination\n",
        encoding="utf-8",
    )
    (source / "README.roboflow.txt").write_text(
        "Three rotated versions are generated per source image.\n",
        encoding="utf-8",
    )

    for index in range(24):
        split = ("train", "valid", "test")[index % 3]
        image = source / split / "images" / f"img_{index}_jpg.rf.original.jpg"
        label = source / split / "labels" / f"{image.stem}.txt"
        _write_texture(image, index + 200)
        _write_label(label)

    grouped_image = source / "valid" / "images" / "img_3_jpg.rf.rotated.jpg"
    grouped_label = source / "valid" / "labels" / f"{grouped_image.stem}.txt"
    base_image = source / "train" / "images" / "img_3_jpg.rf.original.jpg"
    with Image.open(base_image) as image:
        image.rotate(90, expand=False).save(grouped_image)
    _write_label(grouped_label)

    near_image = source / "train" / "images" / "img_90_jpg.rf.near.jpg"
    near_label = source / "train" / "labels" / f"{near_image.stem}.txt"
    with Image.open(source / "test" / "images" / "img_2_jpg.rf.original.jpg") as image:
        image.rotate(90, expand=False).save(near_image)
    _write_label(near_label)

    exact_image = source / "valid" / "images" / "img_0_jpg.rf.exact-copy.jpg"
    exact_label = source / "valid" / "labels" / f"{exact_image.stem}.txt"
    exact_image.write_bytes((source / "train" / "images" / "img_0_jpg.rf.original.jpg").read_bytes())
    _write_label(exact_label)

    unknown_image = source / "test" / "images" / "img_999_jpg.rf.empty.jpg"
    unknown_label = source / "test" / "labels" / f"{unknown_image.stem}.txt"
    _write_texture(unknown_image, 999)
    _write_label(unknown_label, empty=True)

    output = tmp_path / "clean"
    manifests = tmp_path / "manifests"
    reports = tmp_path / "reports"
    report = prepare(source, output, manifests, reports, seed=31)

    assert report["exact_duplicate_copies_excluded"] == 1
    assert report["near_duplicate_pairs_grouped"] > 0
    assert report["unknown_images_excluded"] == 1
    assert report["confirmed_negative_images"] == 0
    assert report["candidate_positive_images"] == 26
    assert set(report["image_counts_by_split"]) == {"train", "val", "test"}
    assert all(report["image_counts_by_split"][split] > 0 for split in ("train", "val", "test"))
    assert report["group_leakage"] == {}
    assert len(list(csv.DictReader((manifests / "contamination_unknown.csv").open(encoding="utf-8")))) == 1

    split_rows = {
        row["filename"]: row
        for split in ("train", "val", "test")
        for row in csv.DictReader(
            (manifests / f"contamination_clean_{split}.csv").open(encoding="utf-8")
        )
    }
    base_row = split_rows["img_3_jpg.rf.original.jpg"]
    grouped_row = split_rows["img_3_jpg.rf.rotated.jpg"]
    assert base_row["group_id"] == grouped_row["group_id"]
    assert base_row["split"] == grouped_row["split"]

    data_config = yaml.safe_load((output / "data.yaml").read_text(encoding="utf-8"))
    assert data_config["names"] == {0: "contamination"}
    validation_report = tmp_path / "validation.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "validate_training_dataset.py",
            "--task",
            "yolo",
            "--data",
            str(output / "data.yaml"),
            "--metadata",
            str(output / "split_manifest.csv"),
            "--near-duplicate-method",
            "foreground-dct",
            "--report-json",
            str(validation_report),
        ],
    )
    assert validate_main() == 0
    validation = json.loads(validation_report.read_text(encoding="utf-8"))
    assert validation["errors"] == []
    assert validation["near_duplicate_leakage"] == []
