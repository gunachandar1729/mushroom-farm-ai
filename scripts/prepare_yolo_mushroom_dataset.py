"""Build a one-class YOLO dataset from raw images and maturity annotations."""

from __future__ import annotations

import argparse
import csv
import math
import shutil
from pathlib import Path

from training_utils import grouped_splits, read_group_manifest

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def find_images(raw_root: Path) -> dict[str, Path]:
    images: dict[str, Path] = {}
    for path in raw_root.rglob("*"):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            key = path.stem.casefold()
            if key in images:
                raise ValueError(
                    f"Ambiguous duplicate image basename '{path.stem}': "
                    f"{images[key]} and {path}"
                )
            images[key] = path
    return images


def convert_label(label_path: Path) -> str:
    converted: list[str] = []
    for line_number, line in enumerate(label_path.read_text(encoding="utf-8").splitlines(), start=1):
        fields = line.split()
        if len(fields) != 5:
            raise ValueError(f"{label_path}:{line_number} is not a YOLO box label")
        try:
            class_id_float = float(fields[0])
            values = [float(value) for value in fields[1:]]
        except ValueError as error:
            raise ValueError(f"{label_path}:{line_number} contains a non-numeric label") from error
        if class_id_float not in (0, 1):
            raise ValueError(f"{label_path}:{line_number} class ID must be 0 or 1")
        if any(not math.isfinite(value) or not 0 <= value <= 1 for value in values):
            raise ValueError(f"{label_path}:{line_number} coordinates must be finite values in [0, 1]")
        x_center, y_center, width, height = values
        if width <= 0 or height <= 0:
            raise ValueError(f"{label_path}:{line_number} box width and height must be positive")
        if (
            x_center - width / 2 < 0 or x_center + width / 2 > 1
            or y_center - height / 2 < 0 or y_center + height / 2 > 1
        ):
            raise ValueError(f"{label_path}:{line_number} box extends outside image bounds")
        converted.append("0 " + " ".join(fields[1:]))
    return "\n".join(converted) + ("\n" if converted else "")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-images", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--val-ratio", type=float, default=0.2)
    parser.add_argument("--test-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--negative-images", type=Path, help="Reviewed deployment-domain negatives; each receives an empty YOLO label")
    parser.add_argument("--group-manifest", type=Path, help="Optional CSV with filename and group_id columns")
    args = parser.parse_args()

    try:
        group_manifest = read_group_manifest(args.group_manifest)
        image_index = find_images(args.raw_images)
        records = []
        missing = []
        for label_path in sorted(args.labels.rglob("*.txt")):
            image_path = image_index.get(label_path.stem.casefold())
            if not image_path:
                missing.append(str(label_path))
                continue
            records.append({
                "id": str(image_path.resolve()),
                "image": image_path,
                "label": label_path,
                "converted_label": convert_label(label_path),
                "is_negative": False,
                "group_id": group_manifest.get(
                    image_path.name.casefold(),
                    f"image::{image_path.resolve()}",
                ),
            })
        if missing:
            raise ValueError(
                f"{len(missing)} annotation files have no matching image; first: {missing[0]}"
            )
        if args.negative_images:
            if not args.negative_images.is_dir():
                raise ValueError(f"Negative-image directory does not exist: {args.negative_images}")
            negative_count = 0
            for image_path in sorted(args.negative_images.rglob("*")):
                if image_path.is_file() and image_path.suffix.lower() in IMAGE_EXTENSIONS:
                    if image_path.stem.casefold() in image_index:
                        raise ValueError(f"Negative image basename duplicates a labeled image: {image_path.name}")
                    if any(record["image"].name.casefold() == image_path.name.casefold() for record in records):
                        raise ValueError(f"Negative image filename collides with labeled data: {image_path.name}")
                    image_index[image_path.stem.casefold()] = image_path
                    records.append({
                        "id": str(image_path.resolve()),
                        "image": image_path,
                        "label": None,
                        "is_negative": True,
                        "group_id": group_manifest.get(
                            image_path.name.casefold(),
                            f"image::{image_path.resolve()}",
                        ),
                    })
                    negative_count += 1
            if not negative_count:
                raise ValueError(f"No supported images found in negative-image directory: {args.negative_images}")
        if not records:
            raise ValueError("No mushroom annotations or reviewed negative images were found")
        if args.output.exists() and any(args.output.iterdir()):
            raise ValueError(f"Output directory is not empty: {args.output}")
        assignments = grouped_splits(
            [
                {"group_id": record["group_id"], "label": "mushroom"}
                for record in records
            ],
            val_ratio=args.val_ratio,
            test_ratio=args.test_ratio,
            seed=args.seed,
        )
        for split_name in ("train", "val", "test"):
            for record in records:
                if assignments[record["group_id"]] != split_name:
                    continue
                image_dir = args.output / "images" / split_name
                label_dir = args.output / "labels" / split_name
                image_dir.mkdir(parents=True, exist_ok=True)
                label_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(record["image"], image_dir / record["image"].name)
                label_text = "" if record["is_negative"] else record["converted_label"]
                (label_dir / f"{record['image'].stem}.txt").write_text(label_text, encoding="utf-8")
        args.output.mkdir(parents=True, exist_ok=True)
        yaml_text = "\n".join([
            "path: .",
            "train: images/train",
            "val: images/val",
            "test: images/test",
            "names:",
            "  0: mushroom",
            "",
        ])
        (args.output / "data.yaml").write_text(yaml_text, encoding="utf-8")
        with (args.output / "split_manifest.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=["filename", "group_id", "split", "negative"])
            writer.writeheader()
            for record in records:
                writer.writerow({
                    "filename": record["image"].name,
                    "group_id": record["group_id"],
                    "split": assignments[record["group_id"]],
                    "negative": str(record["is_negative"]).lower(),
                })
        for split in ("train", "val", "test"):
            split_records = [
                record for record in records
                if assignments[record["group_id"]] == split
            ]
            negatives = sum(record["is_negative"] for record in split_records)
            print(f"{split}: {len(split_records)} images, {negatives} empty-label negatives")
        print(f"Matched labeled images: {sum(not item['is_negative'] for item in records)}")
        print(f"Reviewed negative images: {sum(item['is_negative'] for item in records)}")
        print(f"Dataset YAML: {args.output / 'data.yaml'}")
        print(f"Group-aware split manifest: {args.output / 'split_manifest.csv'}")
    except (OSError, ValueError) as error:
        raise SystemExit(f"Dataset preparation failed without deleting or repairing source data: {error}") from error


if __name__ == "__main__":
    main()