"""Export Supabase sensor rows and camera images for local model training.

Table and column names are configurable because they depend on the deployed
project schema. Credentials are read only from the process environment.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/supabase"))
    parser.add_argument("--sensor-table", default=os.getenv("SUPABASE_SENSOR_TABLE", "environment_readings"))
    parser.add_argument("--photo-table", default=os.getenv("SUPABASE_PHOTO_TABLE", "mushroom_observations"))
    parser.add_argument("--bucket", default=os.getenv("SUPABASE_IMAGE_BUCKET", "mushroom-images"))
    parser.add_argument("--path-column", default=os.getenv("SUPABASE_IMAGE_PATH_COLUMN", "image_filename"))
    parser.add_argument("--page-size", type=int, default=1000)
    return parser.parse_args()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value.rstrip("/")


def fetch_rows(base_url: str, api_key: str, table: str, page_size: int) -> list[dict[str, Any]]:
    if page_size < 1:
        raise ValueError("page size must be positive")
    rows: list[dict[str, Any]] = []
    offset = 0
    headers = {"apikey": api_key, "Authorization": f"Bearer {api_key}"}

    while True:
        response = requests.get(
            f"{base_url}/rest/v1/{quote(table, safe='')}",
            headers=headers,
            params={"select": "*", "limit": page_size, "offset": offset},
            timeout=60,
        )
        response.raise_for_status()
        page = response.json()
        if not isinstance(page, list):
            raise RuntimeError(f"Expected a list from table {table}, got {type(page).__name__}")
        rows.extend(page)
        if len(page) < page_size:
            return rows
        offset += page_size


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, default=str), encoding="utf-8")


def write_sensor_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    keys = sorted({key for row in rows for key in row})
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=keys, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def download_images(
    base_url: str,
    api_key: str,
    bucket: str,
    rows: list[dict[str, Any]],
    path_column: str,
    output: Path,
) -> int:
    headers = {"apikey": api_key, "Authorization": f"Bearer {api_key}"}
    image_dir = output / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    exported_paths: set[str] = set()
    manifest_rows = []
    downloaded = 0

    for row in rows:
        storage_path = row.get(path_column)
        if not storage_path:
            continue
        storage_path = str(storage_path).lstrip("/")
        digest = hashlib.sha256(storage_path.encode("utf-8")).hexdigest()[:20]
        suffix = Path(storage_path).suffix.lower()
        if suffix not in IMAGE_EXTENSIONS:
            suffix = ".jpg"
        filename = f"{digest}{suffix}"
        manifest_rows.append({
            "record_id": row.get("id", ""),
            "storage_path": storage_path,
            "image_filename": filename,
        })
        if storage_path in exported_paths:
            continue
        response = requests.get(
            f"{base_url}/storage/v1/object/{quote(bucket, safe='')}/{quote(storage_path, safe='/')}",
            headers=headers,
            timeout=120,
        )
        response.raise_for_status()
        destination = image_dir / filename
        if destination.exists():
            raise FileExistsError(f"Refusing to overwrite existing exported image: {destination}")
        destination.write_bytes(response.content)
        exported_paths.add(storage_path)
        downloaded += 1

    with (output / "images_manifest.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["record_id", "storage_path", "image_filename"])
        writer.writeheader()
        writer.writerows(manifest_rows)
    return downloaded


def main() -> None:
    args = parse_args()
    if args.page_size < 1:
        raise SystemExit("--page-size must be positive")
    base_url = require_env("SUPABASE_URL")
    api_key = require_env("SUPABASE_READ_KEY")
    args.output.mkdir(parents=True, exist_ok=True)

    sensor_rows = fetch_rows(base_url, api_key, args.sensor_table, args.page_size)
    photo_rows = fetch_rows(base_url, api_key, args.photo_table, args.page_size)
    write_sensor_csv(args.output / "sensor_readings.csv", sensor_rows)
    write_json(args.output / "camera_metadata.json", photo_rows)
    downloaded = download_images(base_url, api_key, args.bucket, photo_rows, args.path_column, args.output)
    print(f"Exported {len(sensor_rows)} sensor rows, {len(photo_rows)} photo rows, and {downloaded} images to {args.output}")


if __name__ == "__main__":
    main()
