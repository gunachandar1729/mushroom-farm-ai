from __future__ import annotations

import csv
import random
from collections import defaultdict
from pathlib import Path

from PIL import Image

from scripts.prepare_mushroom_detection_candidate import prepare
from scripts.training_utils import image_perceptual_hash


def _write_pattern(path: Path, seed: int) -> None:
    rng = random.Random(seed)
    image = Image.new("L", (128, 128))
    image.putdata([rng.randrange(256) for _ in range(128 * 128)])
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def test_detection_candidate_keeps_mushroom_ontology_and_groups_near_duplicates(
    tmp_path: Path,
) -> None:
    raw_images = tmp_path / "raw"
    labels = tmp_path / "labels"
    labels.mkdir()
    (labels / "classes.txt").write_text("mushroom\n", encoding="utf-8")
    for index in range(18):
        image_path = raw_images / f"{1670000000000 + index * 120000}.jpg"
        _write_pattern(image_path, index)
        annotation = "0 0.5 0.5 0.25 0.25\n"
        if index == 0:
            annotation += "0 0.99 0.99 0.1 0.1\n"
        (labels / f"{image_path.stem}.txt").write_text(annotation, encoding="utf-8")
    output = tmp_path / "candidate"

    report = prepare(raw_images, labels, output, val_ratio=0.2, test_ratio=0.2, seed=7)

    assert report["source_class_mapping"] == ["mushroom"]
    assert report["images"] == 18
    assert report["empty_background_images"] == 0
    assert report["invalid_out_of_bounds_boxes_excluded"] == 1
    assert report["box_counts_by_split"]["train"] > 0
    assert str(output.resolve()).replace("\\", "/") in (
        output / "data.yaml"
    ).read_text(encoding="utf-8")
    rows = list(csv.DictReader((output / "split_manifest.csv").open(encoding="utf-8")))
    group_splits: dict[str, set[str]] = defaultdict(set)
    split_hashes: dict[str, list[int]] = defaultdict(list)
    for row in rows:
        group_splits[row["group_id"]].add(row["split"])
        image_path = output / "images" / row["split"] / row["filename"]
        split_hashes[row["split"]].append(image_perceptual_hash(image_path))
    assert all(len(splits) == 1 for splits in group_splits.values())
    split_names = ("train", "val", "test")
    for index, first_split in enumerate(split_names):
        for second_split in split_names[index + 1:]:
            assert all(
                (first_hash ^ second_hash).bit_count() > 4
                for first_hash in split_hashes[first_split]
                for second_hash in split_hashes[second_split]
            )
