"""Split class folders into train, validation, and test folders for ImageFolder."""

from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path

from PIL import Image

from training_utils import grouped_splits, read_group_manifest

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def valid_images(directory: Path) -> list[Path]:
    images: list[Path] = []
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            try:
                with Image.open(path) as image:
                    image.verify()
                images.append(path)
            except (OSError, SyntaxError):
                print(f"Skipping unreadable image: {path}")
    return images


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Folder containing mushroom/ and no_mushroom/")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--val-ratio", type=float, default=0.2)
    parser.add_argument("--test-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--group-manifest", type=Path, help="Optional CSV with filename and group_id columns")
    args = parser.parse_args()
    try:
        group_manifest = read_group_manifest(args.group_manifest)
        classes = sorted(path for path in args.source.iterdir() if path.is_dir())
        if not classes:
            raise ValueError(f"No class directories found under {args.source}")
        if args.output.exists() and any(args.output.iterdir()):
            raise ValueError(f"Output directory is not empty: {args.output}")
        records = []
        for class_directory in classes:
            for image_path in valid_images(class_directory):
                group_id = group_manifest.get(
                    image_path.name.casefold(),
                    f"image::{image_path.resolve()}",
                )
                records.append({
                    "id": str(image_path.resolve()),
                    "path": image_path,
                    "class_directory": class_directory,
                    "label": class_directory.name,
                    "group_id": group_id,
                })
        assignments = grouped_splits(
            records,
            val_ratio=args.val_ratio,
            test_ratio=args.test_ratio,
            seed=args.seed,
        )
        for record in records:
            split_name = assignments[record["group_id"]]
            relative_path = record["path"].relative_to(record["class_directory"])
            destination = args.output / split_name / record["class_directory"].name / relative_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                raise ValueError(f"Output filename collision: {destination}")
            shutil.copy2(record["path"], destination)
        args.output.mkdir(parents=True, exist_ok=True)
        manifest_path = args.output / "split_manifest.csv"
        with manifest_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=["filename", "group_id", "split", "class"])
            writer.writeheader()
            for record in records:
                writer.writerow({
                    "filename": record["path"].name,
                    "group_id": record["group_id"],
                    "split": assignments[record["group_id"]],
                    "class": record["label"],
                })
        for class_directory in classes:
            per_split = {
                split: sum(
                    record["label"] == class_directory.name
                    and assignments[record["group_id"]] == split
                    for record in records
                )
                for split in ("train", "val", "test")
            }
            print(
                f"{class_directory.name}: {sum(per_split.values())} images -> "
                + ", ".join(f"{name}={count}" for name, count in per_split.items())
            )
        print(f"Group-aware split manifest: {manifest_path}")
    except (OSError, ValueError) as error:
        raise SystemExit(f"Dataset preparation failed without deleting or repairing source data: {error}") from error


if __name__ == "__main__":
    main()