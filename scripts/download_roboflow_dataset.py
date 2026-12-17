"""Download a Roboflow Universe dataset export for YOLO training."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

import requests
import yaml


PROJECT_URL_PATTERN = re.compile(
    r"^/(?P<workspace>[^/]+)/(?P<project>[^/?#]+?)/?$",
)
MAX_ARCHIVE_BYTES = 2 * 1024 * 1024 * 1024


def safe_extract(archive: zipfile.ZipFile, output: Path) -> None:
    root = output.resolve()
    total_uncompressed = 0
    for member in archive.infolist():
        normalized_name = member.filename.replace("\\", "/")
        member_path = PurePosixPath(normalized_name)
        if (
            member_path.is_absolute()
            or ".." in member_path.parts
            or (member_path.parts and ":" in member_path.parts[0])
        ):
            raise ValueError(f"Unsafe path in Roboflow ZIP: {member.filename}")
        destination = (root / Path(*member_path.parts)).resolve()
        if not destination.is_relative_to(root):
            raise ValueError(f"ZIP member escapes the output directory: {member.filename}")
        if member.is_dir():
            destination.mkdir(parents=True, exist_ok=True)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(member) as source, destination.open("xb") as target:
            while chunk := source.read(1024 * 1024):
                total_uncompressed += len(chunk)
                if total_uncompressed > MAX_ARCHIVE_BYTES:
                    raise ValueError("Roboflow ZIP exceeds the 2 GiB uncompressed size limit")
                target.write(chunk)


def validate_data_yaml(data_yaml: Path) -> None:
    config = yaml.safe_load(data_yaml.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or not config.get("names"):
        raise ValueError(f"Invalid YOLO data.yaml class mapping: {data_yaml}")
    if not config.get("train") or not config.get("val"):
        raise ValueError(f"YOLO data.yaml must define train and val splits: {data_yaml}")


def parse_project_url(project_url: str) -> tuple[str, str]:
    parsed = urlparse(project_url)
    if parsed.scheme not in {"http", "https"} or parsed.netloc != "universe.roboflow.com":
        raise ValueError("project URL must be a Roboflow Universe URL")
    match = PROJECT_URL_PATTERN.match(parsed.path)
    if not match:
        raise ValueError("project URL must look like https://universe.roboflow.com/workspace/project")
    return match.group("workspace"), match.group("project")


def download_dataset(
    project_url: str,
    version: int,
    dataset_format: str,
    output: Path,
    api_key: str,
) -> Path:
    workspace, project = parse_project_url(project_url)
    download_url = (
        f"https://universe.roboflow.com/{workspace}/{project}/dataset/"
        f"{version}/download/{dataset_format}"
    )
    output.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="roboflow-") as temp_dir:
        archive_path = Path(temp_dir) / "dataset.zip"
        with requests.get(
            download_url,
            params={"api_key": api_key},
            timeout=120,
            stream=True,
        ) as response:
            response.raise_for_status()
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > MAX_ARCHIVE_BYTES:
                raise ValueError("Roboflow ZIP exceeds the 2 GiB download limit")
            downloaded = 0
            with archive_path.open("wb") as archive_file:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if not chunk:
                        continue
                    downloaded += len(chunk)
                    if downloaded > MAX_ARCHIVE_BYTES:
                        raise ValueError("Roboflow ZIP exceeds the 2 GiB download limit")
                    archive_file.write(chunk)
        with zipfile.ZipFile(archive_path) as archive:
            safe_extract(archive, output)

    yaml_files = list(output.rglob("data.yaml"))
    if len(yaml_files) != 1:
        raise RuntimeError(f"Expected exactly one data.yaml under {output}, found {len(yaml_files)}")
    data_yaml = yaml_files[0]
    validate_data_yaml(data_yaml)
    return data_yaml


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-url",
        default="https://universe.roboflow.com/istiaques-workspace/mushroom_contamination",
    )
    parser.add_argument("--version", type=int, required=True)
    parser.add_argument("--format", default="yolov11", dest="dataset_format")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/contamination_roboflow"),
    )
    args = parser.parse_args()

    api_key = os.environ.get("ROBOFLOW_API_KEY")
    if not api_key:
        raise SystemExit(
            "Missing Roboflow API key. Set ROBOFLOW_API_KEY in the environment."
        )
    if args.version < 1:
        raise SystemExit("--version must be a positive integer")
    if args.output.exists() and any(args.output.iterdir()):
        raise SystemExit(f"Output directory is not empty: {args.output}")

    try:
        data_yaml = download_dataset(
            project_url=args.project_url,
            version=args.version,
            dataset_format=args.dataset_format,
            output=args.output,
            api_key=api_key,
        )
    except requests.RequestException as exc:
        if args.output.exists() and not any(args.output.iterdir()):
            args.output.rmdir()
        status = f" (HTTP {exc.response.status_code})" if exc.response is not None else ""
        raise SystemExit(
            f"Roboflow dataset download failed: {type(exc).__name__}{status}; "
            "check the project, version, format, and ROBOFLOW_API_KEY."
        ) from exc
    except (zipfile.BadZipFile, ValueError, RuntimeError, OSError, yaml.YAMLError) as exc:
        if args.output.exists() and not any(args.output.iterdir()):
            args.output.rmdir()
        raise SystemExit(f"Roboflow dataset download failed: {exc}") from exc

    print(f"Dataset extracted to: {args.output.resolve()}")
    print(f"Dataset YAML: {data_yaml.resolve()}")
    print()
    print("Train it with:")
    print(
        "py scripts/train_yolo_detector.py "
        f"--data {data_yaml} --name mushroom_contamination_roboflow"
    )


if __name__ == "__main__":
    main()
