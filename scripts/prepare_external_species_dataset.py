"""Prepare a species-classification candidate dataset from an inspected ZIP."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import zipfile
from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError

sys.path.insert(0, str(Path(__file__).resolve().parent))
from training_utils import grouped_splits

IMAGE_EXTENSIONS = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}


def _fingerprint(archive: zipfile.ZipFile, member: zipfile.ZipInfo) -> tuple[str, int, int, int, int]:
    digest = hashlib.sha256()
    with archive.open(member) as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    with archive.open(member) as source:
        with Image.open(source) as image:
            image.load()
            width, height = image.size
            grayscale = ImageOps.grayscale(image).resize((8, 8))
            pixels = grayscale.tobytes()
            average = sum(pixels) / len(pixels)
            perceptual_hash = sum(
                1 << index for index, pixel in enumerate(pixels) if pixel >= average
            )
    return digest.hexdigest(), perceptual_hash, width, height, member.file_size


def _existing_project_hashes(root: Path) -> dict[str, list[str]]:
    extensions = {".bmp", ".gif", ".heic", ".heif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
    excluded_parts = {"external", "prepared", "reports", "farm_validation", "__pycache__"}
    hashes: dict[str, list[str]] = defaultdict(list)
    count = 0
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        relative = path.relative_to(root)
        if any(part.casefold() in excluded_parts for part in relative.parts):
            continue
        try:
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
        except OSError:
            continue
        hashes[digest.hexdigest()].append(str(path.resolve()))
        count += 1
        if count % 5000 == 0:
            print(f"Hashed {count} existing project images under {root}", file=sys.stderr)
    return hashes


class _UnionFind:
    def __init__(self, count: int) -> None:
        self.parents = list(range(count))
        self.ranks = [0] * count

    def find(self, item: int) -> int:
        if self.parents[item] != item:
            self.parents[item] = self.find(self.parents[item])
        return self.parents[item]

    def union(self, first: int, second: int) -> None:
        first_root = self.find(first)
        second_root = self.find(second)
        if first_root == second_root:
            return
        if self.ranks[first_root] < self.ranks[second_root]:
            first_root, second_root = second_root, first_root
        self.parents[second_root] = first_root
        if self.ranks[first_root] == self.ranks[second_root]:
            self.ranks[first_root] += 1


def _distance(first: int, second: int) -> int:
    return (first ^ second).bit_count()


def prepare(
    archive_path: Path,
    output: Path,
    *,
    manifest_dir: Path | None = None,
    task: str = "species_category_classification",
    exclude_project_root: Path | None = None,
    val_ratio: float,
    test_ratio: float,
    seed: int,
    near_duplicate_distance: int,
) -> dict[str, Any]:
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output directory is not empty: {output}")
    if manifest_dir and manifest_dir.exists() and any(manifest_dir.iterdir()):
        raise ValueError(f"Manifest directory is not empty: {manifest_dir}")
    if not 0 <= near_duplicate_distance <= 64:
        raise ValueError("near-duplicate distance must be between 0 and 64")
    if task not in {"species_category_classification", "disease_health_classification"}:
        raise ValueError(f"Unsupported classification task: {task}")
    project_hashes = _existing_project_hashes(exclude_project_root) if exclude_project_root else {}

    with zipfile.ZipFile(archive_path) as archive:
        members = [
            item for item in archive.infolist()
            if not item.is_dir() and PurePosixPath(item.filename).suffix.lower() in IMAGE_EXTENSIONS
        ]
        if not members:
            raise ValueError("The ZIP contains no supported image files")

        records: list[dict[str, Any]] = []
        corrupt = []
        for member in sorted(members, key=lambda item: item.filename.casefold()):
            member_path = PurePosixPath(member.filename)
            original_label = member_path.parent.name
            mapped_label = " ".join(original_label.split())
            if not mapped_label:
                raise ValueError(f"Image is not under a class directory: {member.filename}")
            try:
                sha256, perceptual_hash, width, height, size = _fingerprint(archive, member)
            except (OSError, ValueError, UnidentifiedImageError, RuntimeError, EOFError) as error:
                corrupt.append({"path": member.filename, "error": f"{type(error).__name__}: {error}"})
                continue
            records.append({
                "member": member,
                "original_label": original_label,
                "mapped_label": mapped_label,
                "sha256": sha256,
                "perceptual_hash": perceptual_hash,
                "width": width,
                "height": height,
                "size_bytes": size,
            })
        if corrupt:
            raise ValueError(f"{len(corrupt)} image(s) are unreadable; see inventory report before preparation")

        label_by_hash: dict[str, str] = {}
        for record in records:
            prior_label = label_by_hash.setdefault(record["sha256"], record["mapped_label"])
            if prior_label != record["mapped_label"]:
                raise ValueError(
                    f"Exact duplicate image has conflicting labels: "
                    f"{prior_label!r} vs {record['mapped_label']!r}"
                )

        first_by_hash: dict[str, int] = {}
        duplicate_records = []
        project_overlap_records = []
        unique_indices = []
        for index, record in enumerate(records):
            matching_project_paths = project_hashes.get(record["sha256"], [])
            if matching_project_paths:
                project_overlap_records.append({
                    "path": record["member"].filename,
                    "sha256": record["sha256"],
                    "project_paths": matching_project_paths,
                    "action": "excluded_from_prepared_dataset_to_avoid_cross-dataset leakage",
                })
                continue
            if record["sha256"] in first_by_hash:
                duplicate_records.append({
                    "path": record["member"].filename,
                    "duplicate_of": records[first_by_hash[record["sha256"]]]["member"].filename,
                    "sha256": record["sha256"],
                    "action": "excluded_from_prepared_dataset; raw archive unchanged",
                })
                continue
            first_by_hash[record["sha256"]] = index
            unique_indices.append(index)

        union_find = _UnionFind(len(records))
        ordered_by_hash = sorted(
            range(len(records)),
            key=lambda index: (records[index]["perceptual_hash"], records[index]["member"].filename.casefold()),
        )
        for sorted_index, first_index in enumerate(ordered_by_hash):
            first_hash = records[first_index]["perceptual_hash"]
            for second_index in ordered_by_hash[sorted_index + 1:]:
                second_hash = records[second_index]["perceptual_hash"]
                if (first_hash ^ second_hash).bit_count() > near_duplicate_distance:
                    continue
                union_find.union(first_index, second_index)

        component_hashes: dict[int, str] = {}
        groups: dict[int, list[int]] = defaultdict(list)
        for index in unique_indices:
            root = union_find.find(index)
            groups[root].append(index)
            component_hashes[root] = min(
                component_hashes.get(root, records[index]["sha256"]),
                records[index]["sha256"],
            )
        group_ids = {
            root: f"visual-{component_hashes[root][:16]}"
            for root in groups
        }
        split_assignments = grouped_splits(
            [
                {"group_id": group_ids[union_find.find(index)], "label": records[index]["mapped_label"]}
                for index in unique_indices
            ],
            val_ratio=val_ratio,
            test_ratio=test_ratio,
            seed=seed,
        )

        output.mkdir(parents=True, exist_ok=True)
        manifest_rows = []
        for index in unique_indices:
            record = records[index]
            split = split_assignments[group_ids[union_find.find(index)]]
            class_dir = output / split / record["mapped_label"]
            class_dir.mkdir(parents=True, exist_ok=True)
            member_path = PurePosixPath(record["member"].filename)
            output_name = f"{member_path.stem}_{record['sha256'][:12]}{member_path.suffix.lower()}"
            destination = class_dir / output_name
            with archive.open(record["member"]) as source, destination.open("wb") as target:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    target.write(block)
            manifest_rows.append({
                "image_path": destination.relative_to(output).as_posix(),
                "source_archive": str(archive_path.resolve()),
                "source_dataset": archive_path.stem,
                "archive_member_path": record["member"].filename,
                "original_label": record["original_label"],
                "mapped_label": record["mapped_label"],
                "task": "species_category_classification",
                "split": split,
                "group_id": group_ids[union_find.find(index)],
                "annotation_path": "",
                "image_hash": record["sha256"],
                "width": record["width"],
                "height": record["height"],
                "source_size_bytes": record["size_bytes"],
            })

        fieldnames = [
            "image_path", "source_archive", "source_dataset", "archive_member_path",
            "original_label", "mapped_label", "task", "split", "group_id",
            "annotation_path", "image_hash", "width", "height", "source_size_bytes",
        ]
        output_manifest_dir = output / "manifests"
        output_manifest_dir.mkdir(parents=True, exist_ok=True)
        if manifest_dir:
            manifest_dir.mkdir(parents=True, exist_ok=True)
        for split in ("train", "val", "test"):
            split_rows = [row for row in manifest_rows if row["split"] == split]
            for directory in [output_manifest_dir] + ([manifest_dir] if manifest_dir else []):
                with (directory / f"classification_{split}.csv").open("w", newline="", encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(split_rows)
        with (output / "split_manifest.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=["filename", "group_id", "split", "class"],
            )
            writer.writeheader()
            for row in manifest_rows:
                writer.writerow({
                    "filename": Path(row["image_path"]).name,
                    "group_id": row["group_id"],
                    "split": row["split"],
                    "class": row["mapped_label"],
                })

        counts: dict[str, dict[str, int]] = {
            split: dict(Counter(row["mapped_label"] for row in manifest_rows if row["split"] == split))
            for split in ("train", "val", "test")
        }
        group_splits: dict[str, set[str]] = defaultdict(set)
        hash_splits: dict[str, set[str]] = defaultdict(set)
        for row in manifest_rows:
            group_splits[row["group_id"]].add(row["split"])
            hash_splits[row["image_hash"]].add(row["split"])
        if any(len(splits) > 1 for splits in group_splits.values()):
            raise AssertionError("Grouped split leakage detected")
        if any(len(splits) > 1 for splits in hash_splits.values()):
            raise AssertionError("Exact image hash leakage detected")

        archive_hash = hashlib.sha256()
        with archive_path.open("rb") as source_archive:
            for block in iter(lambda: source_archive.read(1024 * 1024), b""):
                archive_hash.update(block)
        multi_label_groups: dict[str, list[str]] = {}
        for group_root, member_indices in groups.items():
            group_labels = sorted({records[index]["mapped_label"] for index in member_indices})
            if len(group_labels) > 1:
                multi_label_groups[group_ids[group_root]] = group_labels
        report = {
            "dataset_name": archive_path.stem,
            "task": task,
            "source_archive": str(archive_path.resolve()),
            "source_archive_sha256": archive_hash.hexdigest(),
            "raw_archive_modified": False,
            "total_archive_images": len(members),
            "readable_images": len(records),
            "exact_duplicate_copies_excluded": len(duplicate_records),
            "exact_duplicates_of_existing_project_images_excluded": len(project_overlap_records),
            "prepared_unique_images": len(manifest_rows),
            "near_duplicate_method": "64-bit average grayscale hash; connected components; Hamming threshold; keeps related images in a single split",
            "near_duplicate_distance_threshold": near_duplicate_distance,
            "near_duplicate_group_count": len(groups),
            "near_duplicate_group_size_distribution": dict(sorted(Counter(len(group) for group in groups.values()).items())),
            "near_duplicate_groups_spanning_labels": multi_label_groups,
            "near_duplicate_groups_spanning_labels": multi_label_groups,
            "seed": seed,
            "validation_ratio_target": val_ratio,
            "test_ratio_target": test_ratio,
            "class_counts_by_split": counts,
            "raw_to_prepared_label_normalization": {
                label: " ".join(label.split())
                for label in sorted({record["original_label"] for record in records})
            },
            "duplicate_images_excluded": duplicate_records,
            "project_overlap_images_excluded": project_overlap_records,
            "group_split_leakage": [],
            "exact_hash_split_leakage": [],
            "preparation_report_path": str((output / "preparation_report.json").resolve()),
            "manifests_directory": str((manifest_dir or output_manifest_dir).resolve()),
        }
        (output / "preparation_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True, help="Complete external ZIP; it is never modified")
    parser.add_argument("--output", type=Path, required=True, help="Must be empty or absent")
    parser.add_argument("--manifest-dir", type=Path, help="Optional separate directory for task/split manifests; must be empty or absent")
    parser.add_argument(
        "--task",
        choices=("species_category_classification", "disease_health_classification"),
        default="species_category_classification",
    )
    parser.add_argument(
        "--exclude-project-root",
        type=Path,
        help="Exclude byte-identical images already in this project data root (recommended for external disease data)",
    )
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--near-duplicate-distance", type=int, default=4)
    args = parser.parse_args()
    if not args.archive.is_file():
        raise SystemExit(f"Source archive does not exist: {args.archive}")
    try:
        result = prepare(
            args.archive,
            args.output,
            manifest_dir=args.manifest_dir,
            task=args.task,
            exclude_project_root=args.exclude_project_root,
            val_ratio=args.val_ratio,
            test_ratio=args.test_ratio,
            seed=args.seed,
            near_duplicate_distance=args.near_duplicate_distance,
        )
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        raise SystemExit(f"Species dataset preparation failed: {error}") from error
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
