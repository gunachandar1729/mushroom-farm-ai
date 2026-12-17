"""Create review materials for bag-level contamination in an image-level disease dataset."""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = Path(
    r"D:\Movies\Mushroom Disease Dataset (Healthy, Single Infected"
    r"\Mushroom Disease Dataset (Healthy, Single infected & Mixed infected )"
)
DEFAULT_OUTPUT = ROOT / "data" / "review" / "disease_dataset_contamination_audit"
IMAGE_EXTENSIONS = {".bmp", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
PAGE_SIZE = (1200, 900)
COLUMNS = 4
ROWS = 4
CELL_WIDTH = PAGE_SIZE[0] // COLUMNS
CELL_HEIGHT = PAGE_SIZE[1] // ROWS
THUMB_SIZE = (CELL_WIDTH - 20, CELL_HEIGHT - 66)
IMAGE_REVIEW_FIELDS = (
    "image_id",
    "source_class",
    "image_path",
    "image_width",
    "image_height",
    "image_status",
    "bag_visible",
    "review_label",
    "review_notes",
)
BOX_REVIEW_FIELDS = (
    "image_id",
    "image_path",
    "box_id",
    "x1",
    "y1",
    "x2",
    "y2",
    "review_label",
    "review_notes",
)


def image_id(source_class: str, path: Path) -> str:
    class_slug = re.sub(r"[^a-z0-9]+", "-", source_class.casefold()).strip("-")
    return f"{class_slug}__{path.stem}"


def make_contact_sheets(source_class: str, records: list[dict[str, str]], output: Path) -> int:
    pages = 0
    for offset in range(0, len(records), COLUMNS * ROWS):
        page_records = records[offset : offset + COLUMNS * ROWS]
        page = Image.new("RGB", PAGE_SIZE, "#f3f4f2")
        draw = ImageDraw.Draw(page)
        for cell_index, record in enumerate(page_records):
            column = cell_index % COLUMNS
            row = cell_index // COLUMNS
            left = column * CELL_WIDTH
            top = row * CELL_HEIGHT
            draw.rectangle(
                (left + 5, top + 5, left + CELL_WIDTH - 5, top + CELL_HEIGHT - 5),
                fill="#ffffff",
                outline="#bac1bc",
                width=1,
            )
            path = Path(record["image_path"])
            try:
                with Image.open(path) as source_image:
                    thumbnail = ImageOps.contain(source_image.convert("RGB"), THUMB_SIZE)
                x = left + (CELL_WIDTH - thumbnail.width) // 2
                y = top + 10 + (THUMB_SIZE[1] - thumbnail.height) // 2
                page.paste(thumbnail, (x, y))
            except (OSError, ValueError):
                draw.text((left + 12, top + 25), "IMAGE COULD NOT BE DECODED", fill="#9b3028")
            label = f"{record['image_id']} | {record['source_class']}"
            filename = path.name
            draw.text((left + 10, top + CELL_HEIGHT - 46), label[:48], fill="#17221b")
            draw.text((left + 10, top + CELL_HEIGHT - 28), filename[:48], fill="#526159")
        pages += 1
        output.mkdir(parents=True, exist_ok=True)
        page.save(output / f"{pages:03d}.jpg", quality=88, optimize=True)
    return pages


def prepare(source: Path, output: Path) -> dict[str, object]:
    if not source.is_dir():
        raise FileNotFoundError(f"Disease dataset directory not found: {source}")
    class_dirs = sorted(path for path in source.iterdir() if path.is_dir())
    if not class_dirs:
        raise ValueError(f"No class folders found in: {source}")
    output.mkdir(parents=True, exist_ok=True)
    all_records: list[dict[str, str]] = []
    class_summary: dict[str, dict[str, int]] = {}
    for class_dir in class_dirs:
        files = sorted(
            path for path in class_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        )
        records: list[dict[str, str]] = []
        unreadable = 0
        for path in files:
            image_width = ""
            image_height = ""
            status = "READABLE"
            try:
                with Image.open(path) as image:
                    image.verify()
                with Image.open(path) as image:
                    image_width, image_height = map(str, image.size)
            except (OSError, ValueError):
                unreadable += 1
                status = "UNREADABLE"
            record = {
                "image_id": image_id(class_dir.name, path),
                "source_class": class_dir.name,
                "image_path": str(path.resolve()),
                "image_width": image_width,
                "image_height": image_height,
                "image_status": status,
                "bag_visible": "NOT_REVIEWED",
                "review_label": "NOT_REVIEWED",
                "review_notes": "",
            }
            records.append(record)
        class_output = output / "contact_sheets" / re.sub(
            r"[^a-z0-9]+", "_", class_dir.name.casefold()
        ).strip("_")
        pages = make_contact_sheets(class_dir.name, records, class_output)
        all_records.extend(records)
        class_summary[class_dir.name] = {
            "images": len(files),
            "unreadable": unreadable,
            "contact_sheet_pages": pages,
        }

    manifest_path = output / "image_review.csv"
    with manifest_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=IMAGE_REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows(all_records)
    box_manifest_path = output / "contamination_boxes.csv"
    with box_manifest_path.open("w", newline="", encoding="utf-8-sig") as file:
        csv.DictWriter(file, fieldnames=BOX_REVIEW_FIELDS).writeheader()
    summary = {
        "source": str(source.resolve()),
        "images_total": len(all_records),
        "reviewed_images": 0,
        "bag_contamination_confirmed": 0,
        "no_bag_contamination_confirmed": 0,
        "uncertain_images": 0,
        "annotations_created": 0,
        "semantic_review": "NOT PERFORMED; all image rows remain NOT_REVIEWED.",
        "source_class_meaning": (
            "Original image-level disease class only; not interpreted as "
            "bag-level contamination."
        ),
        "classes": class_summary,
        "review_labels": ["BAG_CONTAMINATION", "NO_BAG_CONTAMINATION", "UNCERTAIN", "NOT_REVIEWED"],
        "box_review_labels": ["CONTAMINATION", "UNCERTAIN", "NOT_REVIEWED"],
    }
    import json

    (output / "review_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    (output / "README.txt").write_text(
        "Bag-level contamination semantic review\n"
        "========================================\n\n"
        "Review images using the class-specific contact sheets and image_review.csv.\n"
        "The folder class is retained as source metadata only. It does not establish\n"
        "bag-level contamination. Use BAG_CONTAMINATION only when a visible growing\n"
        "bag and a visually identifiable unwanted biological growth are established.\n"
        "Do not treat wrinkles, reflections, substrate texture, or mushrooms alone\n"
        "as contamination. Mark ambiguous cases UNCERTAIN. Add one row per manually\n"
        "reviewed contamination region to contamination_boxes.csv with pixel coords.\n"
        "All original images are read-only inputs. This workflow does not train or\n"
        "modify a model; candidate training requires a later reviewed-data decision.\n",
        encoding="utf-8",
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    summary = prepare(args.source, args.output)
    print(f"Review materials created: {args.output.resolve()}")
    print(f"Images: {summary['images_total']}")
    for class_name, counts in summary["classes"].items():
        print(
            f"{class_name}: {counts['images']} images, "
            f"{counts['unreadable']} unreadable, "
            f"{counts['contact_sheet_pages']} contact-sheet pages"
        )
    print("Semantic labels assigned: 0")


if __name__ == "__main__":
    main()
