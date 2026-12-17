from __future__ import annotations

import csv
import json
import random
from collections import defaultdict
from pathlib import Path

from PIL import Image

from scripts.prepare_maturity_dataset import prepare
from scripts.training_utils import image_perceptual_hash


def _write_pattern(path: Path, seed: int) -> None:
    rng = random.Random(seed)
    image = Image.new("L", (128, 128))
    pixels = image.load()
    for y in range(128):
        for x in range(128):
            pixels[x, y] = rng.randrange(256)
    image.save(path)


def test_maturity_preparation_uses_validator_hash_and_preserves_class_mapping(
    tmp_path: Path,
) -> None:
    images = tmp_path / "source_images"
    labels = tmp_path / "source_labels"
    images.mkdir()
    labels.mkdir()
    (labels / "classes.txt").write_text("Mature\nImmature\n", encoding="utf-8")

    for index in range(18):
        _write_pattern(images / f"sample-{index}.png", index)
        annotation = "0 0.5 0.5 0.25 0.25\n"
        if index == 0:
            annotation += "2 0.5 0.5 0.25 0.25\n"
            annotation += "1 0.99 0.99 0.1 0.1\n"
        (labels / f"sample-{index}.txt").write_text(annotation, encoding="utf-8")

    output = tmp_path / "candidate"
    report = prepare(images, labels, output, val_ratio=0.2, test_ratio=0.2, seed=7)

    assert report["near_duplicate_method"].startswith("64-bit average hash")
    assert report["unmapped_annotation_rows_excluded"][0]["source_class_id"] == "2"
    assert report["box_counts_by_split"]["train"]["mature"] > 0
    manifest = list(csv.DictReader((output / "split_manifest.csv").open(encoding="utf-8")))
    group_splits: dict[str, set[str]] = defaultdict(set)
    hashes_by_split: dict[str, list[int]] = defaultdict(list)
    for row in manifest:
        group_splits[row["group_id"]].add(row["split"])
        image_path = output / "images" / row["split"] / row["filename"]
        hashes_by_split[row["split"]].append(image_perceptual_hash(image_path))
    assert all(len(splits) == 1 for splits in group_splits.values())
    split_names = ("train", "val", "test")
    for index, first_split in enumerate(split_names):
        for second_split in split_names[index + 1:]:
            assert all(
                (first_hash ^ second_hash).bit_count() > 4
                for first_hash in hashes_by_split[first_split]
                for second_hash in hashes_by_split[second_split]
            )
    saved_report = json.loads((output / "preparation_report.json").read_text(encoding="utf-8"))
    assert saved_report["production_models_modified"] is False
