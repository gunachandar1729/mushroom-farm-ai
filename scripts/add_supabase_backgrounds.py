"""Add cloud images known to contain no mushrooms as empty-label YOLO examples."""

from __future__ import annotations

import argparse
import os
import random
from pathlib import Path

import requests


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--view", default=os.getenv("SUPABASE_MONITORING_VIEW", "mushroom_monitoring_view"))
    parser.add_argument("--bucket", default=os.getenv("SUPABASE_IMAGE_BUCKET", "mushroom-images"))
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    base_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    read_key = os.getenv("SUPABASE_READ_KEY", "")
    if not base_url or not read_key:
        raise SystemExit("Set SUPABASE_URL and SUPABASE_READ_KEY first")

    headers = {"apikey": read_key, "Authorization": f"Bearer {read_key}"}
    headers["Authorization"] = "Bearer " + read_key
    response = requests.get(
        f"{base_url}/rest/v1/{args.view}",
        headers=headers,
        params={"select": "*", "limit": args.limit},
        timeout=30,
    )
    response.raise_for_status()
    rows = response.json()
    random.Random(args.seed).shuffle(rows)
    downloaded = 0
    skipped_existing = 0

    for row in rows:
        filename = row.get("image_filename")
        if not filename:
            continue
        filename = Path(str(filename).lstrip("/")).name
        image_url = f"{base_url}/storage/v1/object/public/{args.bucket}/{filename}"
        image_path = args.dataset / "images" / "train" / filename
        label_path = args.dataset / "labels" / "train" / f"{Path(filename).stem}.txt"
        if image_path.exists() or label_path.exists():
            skipped_existing += 1
            continue

        image_response = requests.get(image_url, timeout=60)
        if not image_response.ok:
            print(f"Skipping {filename}: HTTP {image_response.status_code}")
            continue
        image_path.parent.mkdir(parents=True, exist_ok=True)
        label_path.parent.mkdir(parents=True, exist_ok=True)
        image_path.write_bytes(image_response.content)
        label_path.write_text("", encoding="utf-8")
        downloaded += 1

    print(f"Added {downloaded} empty-label background images to train")
    print(f"Skipped {skipped_existing} images already present in the dataset")


if __name__ == "__main__":
    main()