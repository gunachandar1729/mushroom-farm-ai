from __future__ import annotations

import csv
import json
import zipfile
from collections import defaultdict
from pathlib import Path

from PIL import Image

from scripts.inspect_external_dataset import (
    discover_expected_archives,
    inspect_project_datasets,
    inspect_archive,
    write_reports,
)
from scripts.prepare_external_species_dataset import prepare


def _write_image(path: Path, color: tuple[int, int, int]) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (16, 12), color)
    image.save(path, format="JPEG")
    return path.read_bytes()


def test_inspect_archive_reports_images_labels_and_project_duplicates(tmp_path: Path) -> None:
    archive_path = tmp_path / "external.zip"
    image_bytes = _write_image(tmp_path / "source.jpg", (240, 20, 20))
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("train/healthy/sample.jpg", image_bytes)
        archive.writestr("train/healthy/copy.jpg", image_bytes)
        archive.writestr("train/healthy/sample.txt", "0 0.5 0.5 0.25 0.25\n")
        archive.writestr("LICENSE.txt", "Example license terms")

    project_data = tmp_path / "project_data"
    project_data.mkdir()
    (project_data / "project-copy.jpg").write_bytes(image_bytes)

    inventory, duplicates = inspect_archive(archive_path, compare_root=project_data)

    assert inventory["total_files"] == 4
    assert inventory["total_images"] == 2
    assert inventory["readable_images"] == 2
    assert inventory["image_dimensions"]["most_common"] == [
        {"dimensions": "16x12", "count": 2}
    ]
    assert inventory["folder_classes_and_image_counts"] == {"healthy": 2}
    assert inventory["annotations_and_metadata"]["annotation_format_counts"][
        "YOLO bounding-box text"
    ] == 1
    assert inventory["within_archive_duplicates"]["exact_duplicate_image_count_beyond_first_copy"] == 1
    assert inventory["project_overlap"]["project_image_files_scanned"] == 1
    assert len(inventory["project_overlap"]["cross_dataset_exact_sha256_duplicates"]) == 1
    assert duplicates["dataset_name"] == "external"


def test_discovery_recognizes_partial_download_without_inspecting_it(tmp_path: Path) -> None:
    partial = tmp_path / "Mushroom Image Dataset (Bangladesh, 2024).zip.crdownload"
    partial.write_bytes(b"incomplete")

    result = discover_expected_archives([tmp_path])

    bangladesh = result["Mushroom Image Dataset (Bangladesh, 2024).zip"]
    assert bangladesh["status"] == "candidate_found"
    assert bangladesh["candidates"][0]["partial_suffix_detected"] is True
    assert result["Mushroom Disease Dataset (Healthy, Single Infected).zip"]["status"] == "not_found"


def test_write_reports_records_waiting_without_claiming_training(tmp_path: Path) -> None:
    report_dir = tmp_path / "reports"
    discovery = discover_expected_archives([tmp_path])

    write_reports(report_dir, [], [], discovery, [tmp_path], [], [])

    report = json.loads((report_dir / "dataset_inventory.json").read_text(encoding="utf-8"))
    markdown = (report_dir / "dataset_inventory.md").read_text(encoding="utf-8")
    mapping = (report_dir / "label_mapping_analysis.md").read_text(encoding="utf-8")
    assert report["status"] == "waiting"
    assert report["training_performed"] is False
    assert report["production_models_modified"] is False
    assert "No complete archive has been inspected yet" in markdown
    assert "Status: WAITING" in mapping


def test_prepare_species_dataset_excludes_exact_duplicates_and_keeps_visual_groups_split_safe(
    tmp_path: Path,
) -> None:
    archive_path = tmp_path / "species.zip"
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for label in ("Oyster", "Button"):
            for index in range(18):
                image_path = tmp_path / f"{label}-{index}.jpg"
                image = Image.new("RGB", (32, 32))
                pixels = image.load()
                for y in range(32):
                    for x in range(32):
                        value = (x * 13 + y * 7 + index * 31 + (0 if label == "Oyster" else 79)) % 256
                        pixels[x, y] = (value, (value * 3) % 256, (value * 7) % 256)
                image.save(image_path, format="JPEG")
                archive.write(image_path, f"root/{label}/{image_path.name}")
        first = tmp_path / "Oyster-0.jpg"
        archive.write(first, "root/Oyster/exact-copy.jpg")
        archive.writestr("root/README.txt", "Not an image")

    output = tmp_path / "prepared"
    result = prepare(
        archive_path,
        output,
        val_ratio=0.2,
        test_ratio=0.2,
        seed=12,
        near_duplicate_distance=4,
    )

    assert result["total_archive_images"] == 37
    assert result["exact_duplicate_copies_excluded"] == 1
    assert result["prepared_unique_images"] == 36
    assert result["raw_archive_modified"] is False
    groups: dict[str, set[str]] = defaultdict(set)
    hashes: dict[str, set[str]] = defaultdict(set)
    for split in ("train", "val", "test"):
        manifest = output / "manifests" / f"classification_{split}.csv"
        with manifest.open(newline="", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                groups[row["group_id"]].add(row["split"])
                hashes[row["image_hash"]].add(row["split"])
    assert all(len(splits) == 1 for splits in groups.values())
    assert all(len(splits) == 1 for splits in hashes.values())
    assert all((output / split / label).is_dir() for split in ("train", "val", "test") for label in ("Oyster", "Button"))


def test_local_project_inventory_recognizes_heic_source_without_calling_it_corrupt(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    (project / "data" / "mushroom_disease_mendeley" / "Healthy").mkdir(parents=True)
    (project / "data" / "mushroom_disease_mendeley" / "Healthy" / "sample.HEIC").write_bytes(b"HEIC")
    inventory = inspect_project_datasets(project)

    dataset = next(
        item for item in inventory
        if item["dataset_name"] == "Existing Mendeley HEIC disease source"
    )
    assert dataset["total_images"] == 1
    assert dataset["decoder_required_or_not_supported_by_pillow"] == {".heic": 1}
