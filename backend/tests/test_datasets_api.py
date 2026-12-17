from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path
import zipfile

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.api import dashboard, datasets
from backend.app.core.database import Base, get_db
from backend.app.main import app


def _jpeg_bytes(color: tuple[int, int, int] = (245, 245, 245)) -> bytes:
    output = BytesIO()
    Image.new("RGB", (32, 24), color).save(output, format="JPEG")
    return output.getvalue()


def _webp_bytes() -> bytes:
    output = BytesIO()
    Image.new("RGB", (32, 24), (245, 245, 245)).save(output, format="WEBP")
    return output.getvalue()


def _yolo_zip() -> bytes:
    output = BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "data.yaml",
            "train: ../train/images\nval: ../valid/images\ntest: ../test/images\nnc: 1\nnames: ['contamination']\n",
        )
        archive.writestr("train/images/positive.jpg", _jpeg_bytes())
        archive.writestr("train/labels/positive.txt", "0 0.5 0.5 0.4 0.3\n")
        archive.writestr("train/images/negative.jpg", _jpeg_bytes((220, 220, 220)))
        archive.writestr("train/labels/negative.txt", "")
    return output.getvalue()


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(datasets, "DATA_ROOT", tmp_path / "dataset_manager")
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_zip_requires_explicit_import_and_preserves_original(client: TestClient) -> None:
    source_zip = _yolo_zip()
    inspection = client.post(
        "/api/v1/datasets/inspect",
        files={"file": ("Mushroom Contamination V3.zip", source_zip, "application/zip")},
    )

    assert inspection.status_code == 200
    report = inspection.json()
    assert report["dataset_type"] == "YOLO Detection"
    assert report["image_count"] == 2
    assert report["positive_image_count"] == 1
    assert report["negative_image_count"] == 1
    assert report["bounding_box_count"] == 1
    assert report["classes"] == [{"class_id": 0, "name": "contamination"}]
    assert client.get("/api/v1/datasets").json()["summary"]["total_datasets"] == 0

    imported = client.post(f"/api/v1/datasets/{report['inspection_id']}/import")
    assert imported.status_code == 200
    dataset = imported.json()
    assert dataset["image_count"] == 2
    assert dataset["annotation_count"] == 1
    assert dataset["images_requiring_annotation"] == 0

    listing = client.get(f"/api/v1/datasets/{dataset['dataset_id']}/images?status=all").json()
    assert listing["total"] == 2
    positive = next(row for row in listing["images"] if row["filename"] == "positive.jpg")
    boxes = client.get(f"/api/v1/datasets/images/{positive['image_id']}/annotations").json()["annotations"]
    assert boxes[0] == {
        "class_id": 0,
        "class_name": "contamination",
        "x_center": 0.5,
        "y_center": 0.5,
        "width": 0.4,
        "height": 0.3,
        "source": "dataset_import",
        "confidence": None,
        "verified": True,
    }
    workspace = datasets.DATA_ROOT / "datasets" / dataset["dataset_id"]
    assert (workspace / "annotations" / "labels" / f"{positive['image_id']}.txt").read_text(encoding="utf-8").startswith("0 0.50000000")
    assert (workspace / "annotations" / "annotated_images" / f"{positive['image_id']}.jpg").is_file()
    original = client.get(f"/api/v1/datasets/{dataset['dataset_id']}/original")
    assert original.status_code == 200
    assert original.content == source_zip
    exported = client.get(f"/api/v1/datasets/{dataset['dataset_id']}/export-yolo")
    assert exported.status_code == 200
    with zipfile.ZipFile(BytesIO(exported.content)) as archive:
        assert "data.yaml" in archive.namelist()
        image_members = [name for name in archive.namelist() if name.startswith("images/")]
        assert len(image_members) == 2
        assert all(archive.getinfo(name).compress_type == zipfile.ZIP_STORED for name in image_members)
        label = next(name for name in archive.namelist() if name.startswith("labels/") and archive.read(name).strip())
        assert archive.getinfo(label).compress_type == zipfile.ZIP_DEFLATED
        assert archive.read(label).decode().startswith("0 0.50000000 0.50000000 0.40000000 0.30000000")


def test_manual_upload_analysis_includes_matching_confirmed_annotation(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image_bytes = _jpeg_bytes()
    uploaded = client.post(
        "/api/v1/datasets/images",
        files=[("files", ("review-me.jpg", image_bytes, "image/jpeg"))],
    )
    assert uploaded.status_code == 200
    dataset_id = uploaded.json()["dataset_id"]
    images = client.get(f"/api/v1/datasets/{dataset_id}/images?status=all").json()["images"]
    image_id = images[0]["image_id"]
    saved = client.put(
        f"/api/v1/datasets/images/{image_id}/annotations",
        json={
            "review_status": "confirmed",
            "annotations": [
                {
                    "class_id": 0,
                    "class_name": "contamination",
                    "x_center": 0.5,
                    "y_center": 0.5,
                    "width": 0.5,
                    "height": 0.5,
                }
            ],
        },
    )
    assert saved.status_code == 200

    monkeypatch.setattr(
        dashboard,
        "_mushroom_image_result",
        lambda _: {"detections": [], "_scene_objects": [], "prediction": "no_mushroom"},
    )
    monkeypatch.setattr(dashboard, "_contamination_detections", lambda *_args, **_kwargs: [])

    response = client.post(
        "/api/v1/predict",
        files={"image": ("review-me.jpg", image_bytes, "image/jpeg")},
    )

    assert response.status_code == 200
    manual_annotation = response.json()["manual_annotation"]
    assert manual_annotation["matched"] is True
    assert manual_annotation["image_id"] == image_id
    assert manual_annotation["review_status"] == "confirmed"
    assert manual_annotation["annotation_count"] == 1
    assert manual_annotation["annotations"] == [
        {
            "class_id": 0,
            "class_name": "contamination",
            "bbox": [8.0, 6.0, 24.0, 18.0],
        }
    ]
    assert response.json()["annotated_image"].startswith("data:image/jpeg;base64,")

    prefixed_filename = client.post(
        "/api/v1/predict",
        files={"image": ("00001_review-me.jpg", image_bytes, "image/jpeg")},
    )
    assert prefixed_filename.status_code == 200
    assert prefixed_filename.json()["manual_annotation"]["image_id"] == image_id

    different_image = _jpeg_bytes((180, 180, 180))
    unmatched = client.post(
        "/api/v1/predict",
        files={"image": ("review-me.jpg", different_image, "image/jpeg")},
    )
    assert unmatched.status_code == 200
    assert unmatched.json()["manual_annotation"]["matched"] is False


def test_classification_upload_is_not_automatically_box_annotated(client: TestClient) -> None:
    output = BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("Healthy/healthy.jpg", _jpeg_bytes())
        archive.writestr("Mixed_Infected/infected.jpg", _jpeg_bytes((200, 200, 200)))
        archive.writestr("Single_Infected/single.jpg", _jpeg_bytes((180, 180, 180)))
    response = client.post(
        "/api/v1/datasets/inspect",
        files={"file": ("Mushroom Disease Dataset.zip", output.getvalue(), "application/zip")},
    )
    report = response.json()

    assert response.status_code == 200
    assert report["dataset_type"] == "Image Classification"
    assert report["bounding_box_count"] == 0
    assert report["classification_folders"] == {"Healthy": 1, "Mixed_Infected": 1, "Single_Infected": 1}
    assert client.get("/api/v1/datasets").json()["summary"]["total_datasets"] == 0
    imported = client.post(f"/api/v1/datasets/{report['inspection_id']}/import")
    dataset = imported.json()
    assert dataset["images_requiring_annotation"] == 2
    assert dataset["negative_candidates_to_review"] == 1
    images = client.get(f"/api/v1/datasets/{dataset['dataset_id']}/images?status=all").json()["images"]
    statuses = {image["classification_label"]: image["review_status"] for image in images}
    assert statuses == {
        "Healthy": "needs_review",
        "Mixed_Infected": "needs_annotation",
        "Single_Infected": "needs_annotation",
    }
    image_listing = client.get(f"/api/v1/datasets/{dataset['dataset_id']}/images?status=all").json()
    assert image_listing["categories"] == [
        {"label": "Healthy", "image_count": 1},
        {"label": "Mixed_Infected", "image_count": 1},
        {"label": "Single_Infected", "image_count": 1},
    ]
    filtered = client.get(
        f"/api/v1/datasets/{dataset['dataset_id']}/images",
        params={"status": "all", "classification_label": "Single_Infected"},
    ).json()
    assert [item["classification_label"] for item in filtered["images"]] == ["Single_Infected"]


def test_unsafe_zip_paths_are_rejected_and_pending_upload_can_be_cancelled(client: TestClient) -> None:
    malicious = BytesIO()
    with zipfile.ZipFile(malicious, "w") as archive:
        archive.writestr("../outside.jpg", _jpeg_bytes())
    response = client.post(
        "/api/v1/datasets/inspect",
        files={"file": ("unsafe.zip", malicious.getvalue(), "application/zip")},
    )
    assert response.status_code == 400
    assert "unsafe path" in response.json()["detail"]

    inspected = client.post(
        "/api/v1/datasets/inspect",
        files={"file": ("safe.zip", _yolo_zip(), "application/zip")},
    ).json()
    cancelled = client.delete(f"/api/v1/datasets/inspections/{inspected['inspection_id']}")
    assert cancelled.status_code == 200
    assert cancelled.json() == {"cancelled": True}
    assert client.post(f"/api/v1/datasets/{inspected['inspection_id']}/import").status_code == 404


def test_image_upload_and_annotation_validation(client: TestClient) -> None:
    uploaded = client.post(
        "/api/v1/datasets/images",
        files=[("files", ("sample.webp", _webp_bytes(), "image/webp"))],
    )
    assert uploaded.status_code == 200
    dataset = uploaded.json()
    assert dataset["image_count"] == 1
    assert dataset["images_requiring_annotation"] == 1
    image = client.get(f"/api/v1/datasets/{dataset['dataset_id']}/images?status=all").json()["images"][0]

    invalid = client.put(
        f"/api/v1/datasets/images/{image['image_id']}/annotations",
        json={"annotations": [{"class_id": 0, "class_name": "contamination", "x_center": 1, "y_center": 1, "width": 1, "height": 1}]},
    )
    assert invalid.status_code == 422
    unknown_class = client.put(
        f"/api/v1/datasets/images/{image['image_id']}/annotations",
        json={"annotations": [{"class_id": 4, "class_name": "unmapped", "x_center": 0.5, "y_center": 0.5, "width": 0.2, "height": 0.2}]},
    )
    assert unknown_class.status_code == 422
    valid = client.put(
        f"/api/v1/datasets/images/{image['image_id']}/annotations",
        json={"annotations": [], "review_status": "reviewed"},
    )
    assert valid.status_code == 200
    assert valid.json()["saved"] is True
    workspace = datasets.DATA_ROOT / "datasets" / dataset["dataset_id"]
    label_path = workspace / "annotations" / "labels" / f"{image['image_id']}.txt"
    preview_path = workspace / "annotations" / "annotated_images" / f"{image['image_id']}.jpg"
    assert label_path.read_text(encoding="utf-8") == ""
    assert preview_path.is_file()
    added_box = client.put(
        f"/api/v1/datasets/images/{image['image_id']}/annotations",
        json={"annotations": [{"class_id": 0, "class_name": "contamination", "x_center": 0.5, "y_center": 0.5, "width": 0.25, "height": 0.25}]},
    )
    assert added_box.status_code == 200
    assert label_path.read_text(encoding="utf-8").startswith("0 0.50000000 0.50000000 0.25000000 0.25000000")
    assert client.put(
        f"/api/v1/datasets/images/{image['image_id']}/split",
        json={"split": "train"},
    ).status_code == 200
    assert client.get(f"/api/v1/datasets/{dataset['dataset_id']}/export-yolo").status_code == 200


def test_explicit_annotation_review_and_confirmed_negative_statuses(client: TestClient) -> None:
    uploaded = client.post(
        "/api/v1/datasets/images",
        files=[
            ("files", ("positive.webp", _webp_bytes(), "image/webp")),
            ("files", ("negative.webp", _webp_bytes(), "image/webp")),
        ],
    )
    assert uploaded.status_code == 200
    dataset_id = uploaded.json()["dataset_id"]
    images = client.get(f"/api/v1/datasets/{dataset_id}/images?status=all").json()["images"]
    positive = next(image for image in images if image["filename"] == "positive.webp")
    negative = next(image for image in images if image["filename"] == "negative.webp")

    missing_box = client.put(
        f"/api/v1/datasets/images/{positive['image_id']}/annotations",
        json={"annotations": [], "review_status": "confirmed"},
    )
    assert missing_box.status_code == 422

    saved = client.put(
        f"/api/v1/datasets/images/{positive['image_id']}/annotations",
        json={
            "annotations": [{
                "class_id": 0, "class_name": "contamination",
                "x_center": 0.5, "y_center": 0.5, "width": 0.25, "height": 0.25,
            }],
            "review_status": "confirmed",
            "annotator": "reviewer",
            "notes": "Manually reviewed positive.",
        },
    )
    assert saved.status_code == 200
    assert saved.json()["review_status"] == "confirmed"

    invalid_negative = client.post(
        f"/api/v1/datasets/images/{positive['image_id']}/review",
        json={"review_status": "confirmed_negative"},
    )
    assert invalid_negative.status_code == 422
    confirmed_negative = client.put(
        f"/api/v1/datasets/images/{negative['image_id']}/annotations",
        json={"annotations": [], "review_status": "confirmed_negative", "notes": "Human confirmed clean."},
    )
    assert confirmed_negative.status_code == 200

    stats = client.get(f"/api/v1/datasets/{dataset_id}/annotation-stats").json()
    assert stats["total_images"] == 2
    assert stats["statuses"]["confirmed"] == 1
    assert stats["confirmed_negatives"] == 1
    assert stats["total_boxes"] == 1
    history = client.get(
        f"/api/v1/datasets/images/{positive['image_id']}/review-history"
    ).json()["events"]
    assert history[0]["review_status"] == "confirmed"
    assert history[0]["notes"] == "Manually reviewed positive."


def test_yolo_export_includes_only_confirmed_images_and_confirmed_negatives(client: TestClient) -> None:
    uploaded = client.post(
        "/api/v1/datasets/images",
        files=[
            ("files", ("positive.jpg", _jpeg_bytes(), "image/jpeg")),
            ("files", ("negative.jpg", _jpeg_bytes((200, 200, 200)), "image/jpeg")),
            ("files", ("draft.jpg", _jpeg_bytes((180, 180, 180)), "image/jpeg")),
        ],
    )
    assert uploaded.status_code == 200
    dataset_id = uploaded.json()["dataset_id"]
    images = client.get(f"/api/v1/datasets/{dataset_id}/images?status=all").json()["images"]
    by_name = {image["filename"]: image for image in images}
    saved_positive = client.put(
        f"/api/v1/datasets/images/{by_name['positive.jpg']['image_id']}/annotations",
        json={
            "annotations": [{
                "class_id": 0,
                "class_name": "contamination",
                "x_center": 0.5,
                "y_center": 0.5,
                "width": 0.25,
                "height": 0.25,
            }],
            "review_status": "confirmed",
        },
    )
    assert saved_positive.status_code == 200
    saved_negative = client.put(
        f"/api/v1/datasets/images/{by_name['negative.jpg']['image_id']}/annotations",
        json={"annotations": [], "review_status": "confirmed_negative"},
    )
    assert saved_negative.status_code == 200

    exported = client.get(f"/api/v1/datasets/{dataset_id}/export-yolo")

    assert exported.status_code == 200
    with zipfile.ZipFile(BytesIO(exported.content)) as archive:
        manifest = json.loads(archive.read("export_manifest.json"))
        assert manifest["image_count"] == 2
        assert manifest["box_count"] == 1
        assert manifest["excluded_status_counts"] == {"needs_annotation": 1}
        image_entries = manifest["images"]
        assert {entry["filename"] for entry in image_entries} == {"positive.jpg", "negative.jpg"}
        positive_entry = next(entry for entry in image_entries if entry["filename"] == "positive.jpg")
        negative_entry = next(entry for entry in image_entries if entry["filename"] == "negative.jpg")
        assert archive.read(positive_entry["label"]).decode().startswith("0 ")
        assert archive.read(negative_entry["label"]) == b""
        assert "dataset_notes.txt" in archive.namelist()


def test_reviewed_dataset_export_excludes_unconfirmed_images_and_is_candidate_only(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(datasets, "PROJECT_ROOT", tmp_path / "project")
    uploaded = client.post(
        "/api/v1/datasets/images",
        files=[
            ("files", ("positive.jpg", _jpeg_bytes((245, 245, 245)), "image/jpeg")),
            ("files", ("negative.jpg", _jpeg_bytes((225, 225, 225)), "image/jpeg")),
            ("files", ("uncertain.jpg", _jpeg_bytes((205, 205, 205)), "image/jpeg")),
        ],
    )
    assert uploaded.status_code == 200
    dataset_id = uploaded.json()["dataset_id"]
    images = client.get(f"/api/v1/datasets/{dataset_id}/images?status=all").json()["images"]
    by_name = {image["filename"]: image for image in images}
    box = {
        "class_id": 0,
        "class_name": "contamination",
        "x_center": 0.5,
        "y_center": 0.5,
        "width": 0.25,
        "height": 0.25,
    }
    for filename, status, annotations in (
        ("positive.jpg", "confirmed", [box]),
        ("negative.jpg", "confirmed_negative", []),
        ("uncertain.jpg", "uncertain", [box]),
    ):
        response = client.put(
            f"/api/v1/datasets/images/{by_name[filename]['image_id']}/annotations",
            json={"annotations": annotations, "review_status": status},
        )
        assert response.status_code == 200

    preview = client.get(f"/api/v1/datasets/{dataset_id}/reviewed-dataset-preview").json()
    assert preview["eligible_images"] == 2
    assert preview["confirmed_negatives"] == 1
    assert preview["excluded_status_counts"] == {"uncertain": 1}
    assert preview["source_classes"] == [{"class_id": 0, "name": "contamination"}]

    unconfirmed = client.post(
        f"/api/v1/datasets/{dataset_id}/create-reviewed-dataset",
        json={"confirm": False},
    )
    assert unconfirmed.status_code == 422
    created = client.post(
        f"/api/v1/datasets/{dataset_id}/create-reviewed-dataset",
        json={"confirm": True, "class_mapping": {"0": "contamination"}},
    )
    assert created.status_code == 201
    result = created.json()
    assert result["training_started"] is False
    dataset_path = Path(result["dataset_path"])
    metadata = __import__("json").loads((dataset_path / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["image_count"] == 2
    assert metadata["confirmed_negative_count"] == 1
    assert metadata["excluded_status_counts"] == {"uncertain": 1}
    assert "uncertain.jpg" not in {row["filename"] for row in metadata["images"]}
    for entry in metadata["images"]:
        label_path = dataset_path / entry["label"]
        if entry["review_status"] == "confirmed_negative":
            assert label_path.read_text(encoding="utf-8") == ""
        else:
            fields = label_path.read_text(encoding="utf-8").split()
            assert len(fields) == 5
            assert fields[0] == "0"
            assert all(0 <= float(value) <= 1 for value in fields[1:])


def test_custom_classes_validation_and_explicit_split_assignment(client: TestClient) -> None:
    uploaded = client.post(
        "/api/v1/datasets/images",
        files=[("files", ("sample.jpg", _jpeg_bytes(), "image/jpeg"))],
    ).json()
    dataset_id = uploaded["dataset_id"]
    classes = client.get(f"/api/v1/datasets/{dataset_id}/classes").json()["classes"]
    assert classes[0]["name"] == "contamination"

    invalid = client.post(f"/api/v1/datasets/{dataset_id}/classes", json={"name": "Green Mold!"})
    assert invalid.status_code == 422
    created = client.post(
        f"/api/v1/datasets/{dataset_id}/classes",
        json={"name": "green_mold", "display_name": "Green mold", "color": "#22aa44"},
    )
    assert created.status_code == 201
    assert created.json()["class"]["id"] == 1
    assert client.put(f"/api/v1/datasets/{dataset_id}/classes/1", json={"display_name": "Green mould"}).status_code == 200
    assert client.delete(f"/api/v1/datasets/{dataset_id}/classes/1").status_code == 200

    image = client.get(f"/api/v1/datasets/{dataset_id}/images?status=all").json()["images"][0]
    not_assigned = client.get(f"/api/v1/datasets/{dataset_id}/validate").json()
    assert not_assigned["ready_for_training"] is False
    assert any(issue["issue"] == "missing_or_invalid_split" for issue in not_assigned["issues"])
    assert client.get(f"/api/v1/datasets/{dataset_id}/export-yolo").status_code == 409
    assert client.put(f"/api/v1/datasets/images/{image['image_id']}/split", json={"split": "test"}).status_code == 200
    still_incomplete = client.get(f"/api/v1/datasets/{dataset_id}/validate").json()
    assert still_incomplete["split_counts"]["test"] == 1
    assert still_incomplete["ready_for_training"] is False


def test_removing_unused_lower_class_compacts_annotations_and_yolo_artifacts(client: TestClient) -> None:
    archive_data = BytesIO()
    with zipfile.ZipFile(archive_data, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("data.yaml", "train: train/images\nnc: 2\nnames: ['dd', 'contamination']\n")
        archive.writestr("train/images/sample.jpg", _jpeg_bytes())
        archive.writestr("train/labels/sample.txt", "1 0.5 0.5 0.4 0.3\n")
    inspection = client.post(
        "/api/v1/datasets/inspect",
        files={"file": ("classes.zip", archive_data.getvalue(), "application/zip")},
    )
    assert inspection.status_code == 200
    imported = client.post(f"/api/v1/datasets/{inspection.json()['inspection_id']}/import")
    assert imported.status_code == 200
    dataset_id = imported.json()["dataset_id"]
    image = client.get(f"/api/v1/datasets/{dataset_id}/images?status=all").json()["images"][0]
    imported_classes = client.get(f"/api/v1/datasets/{dataset_id}/classes").json()["classes"]
    assert [(item["id"], item["name"]) for item in imported_classes] == [(0, "dd"), (1, "contamination")]
    assert image["filename"] == "sample.jpg"

    deleted = client.delete(f"/api/v1/datasets/{dataset_id}/classes/0")

    assert deleted.status_code == 200
    assert deleted.json()["class_id_mapping"] == {"1": 0}
    classes = client.get(f"/api/v1/datasets/{dataset_id}/classes").json()["classes"]
    assert [(item["id"], item["name"]) for item in classes] == [(0, "contamination")]
    boxes = client.get(f"/api/v1/datasets/images/{image['image_id']}/annotations").json()["annotations"]
    assert boxes[0]["class_id"] == 0
    workspace = datasets.DATA_ROOT / "datasets" / dataset_id / "annotations"
    assert (workspace / "labels" / f"{image['image_id']}.txt").read_text(encoding="utf-8").startswith("0 ")
    assert (workspace / "annotated_images" / f"{image['image_id']}.jpg").is_file()


def test_manual_annotation_provenance_and_revision_history(client: TestClient) -> None:
    uploaded = client.post(
        "/api/v1/datasets/images",
        files=[("files", ("sample.jpg", _jpeg_bytes(), "image/jpeg"))],
    ).json()
    dataset_id = uploaded["dataset_id"]
    image = client.get(f"/api/v1/datasets/{dataset_id}/images?status=all").json()["images"][0]
    box = {
        "class_id": 0, "class_name": "contamination",
        "x_center": 0.5, "y_center": 0.5, "width": 0.3, "height": 0.2,
    }
    first_save = client.put(
        f"/api/v1/datasets/images/{image['image_id']}/annotations",
        json={"annotations": [box]},
    )
    assert first_save.status_code == 200
    saved = client.get(f"/api/v1/datasets/images/{image['image_id']}/annotations").json()["annotations"][0]
    assert saved["source"] == "manual"
    assert saved["confidence"] is None
    assert saved["verified"] is True
    edited = {**box, "x_center": 0.52}
    edited_response = client.put(
        f"/api/v1/datasets/images/{image['image_id']}/annotations",
        json={"annotations": [edited]},
    )
    assert edited_response.status_code == 200
    history = client.get(f"/api/v1/datasets/images/{image['image_id']}/annotation-history").json()["revisions"]
    assert history[0]["revision"] == 2
    assert history[0]["annotations"][0]["x_center"] == 0.5
    assert history[1]["annotations"] == []


def test_validation_detects_exact_duplicate_leakage_between_splits(client: TestClient) -> None:
    same_image = _jpeg_bytes()
    uploaded = client.post(
        "/api/v1/datasets/images",
        files=[
            ("files", ("duplicate-a.jpg", same_image, "image/jpeg")),
            ("files", ("duplicate-b.jpg", same_image, "image/jpeg")),
        ],
    ).json()
    image_rows = client.get(f"/api/v1/datasets/{uploaded['dataset_id']}/images?status=all").json()["images"]
    for image, split in zip(image_rows, ("train", "test"), strict=True):
        assert client.put(
            f"/api/v1/datasets/images/{image['image_id']}/annotations",
            json={"annotations": [], "review_status": "reviewed"},
        ).status_code == 200
        assert client.put(
            f"/api/v1/datasets/images/{image['image_id']}/split",
            json={"split": split},
        ).status_code == 200
    validation = client.get(f"/api/v1/datasets/{uploaded['dataset_id']}/validate").json()
    assert validation["ready_for_training"] is False
    assert any(issue["issue"] == "exact_duplicate_across_splits" for issue in validation["issues"])
    assert client.get(f"/api/v1/datasets/{uploaded['dataset_id']}/export-yolo").status_code == 409


def test_corrupted_image_is_reported_before_import(client: TestClient) -> None:
    archive_data = BytesIO()
    with zipfile.ZipFile(archive_data, "w") as archive:
        archive.writestr("images/broken.jpg", b"not an image")
        archive.writestr("data.yaml", "nc: 1\nnames: ['contamination']\n")
    response = client.post(
        "/api/v1/datasets/inspect",
        files={"file": ("broken.zip", archive_data.getvalue(), "application/zip")},
    )

    assert response.status_code == 200
    assert response.json()["corrupt_image_count"] == 1
    assert response.json()["validation"]["images_readable"] is False


def test_inconsistent_yolo_class_configuration_is_reported(client: TestClient) -> None:
    archive_data = BytesIO()
    with zipfile.ZipFile(archive_data, "w") as archive:
        archive.writestr("data.yaml", "nc: 1\nnames: ['contamination', 'mold']\n")
        archive.writestr("train/images/sample.jpg", _jpeg_bytes())
        archive.writestr("train/labels/sample.txt", "1 0.5 0.5 0.2 0.2\n")
    response = client.post(
        "/api/v1/datasets/inspect",
        files={"file": ("inconsistent.zip", archive_data.getvalue(), "application/zip")},
    )

    assert response.status_code == 200
    assert response.json()["configuration_errors"] == [
        "data.yaml nc does not match the number of declared class names"
    ]
    assert response.json()["validation"]["class_ids_valid"] is False


def test_upload_cap_is_three_gib_for_zip_and_multiple_images(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    assert datasets.MAX_ARCHIVE_BYTES == 3 * 1024**3
    assert datasets.MAX_MULTI_IMAGE_UPLOAD_BYTES == 3 * 1024**3
    monkeypatch.setattr(datasets, "MAX_ARCHIVE_BYTES", 16)
    oversized_zip = client.post(
        "/api/v1/datasets/inspect",
        files={"file": ("large.zip", b"x" * 17, "application/zip")},
    )
    assert oversized_zip.status_code == 413

    monkeypatch.setattr(datasets, "MAX_MULTI_IMAGE_UPLOAD_BYTES", 16)
    oversized_images = client.post(
        "/api/v1/datasets/images",
        files=[("files", ("sample.jpg", _jpeg_bytes(), "image/jpeg"))],
    )
    assert oversized_images.status_code == 413
    assert client.get("/api/v1/datasets").json()["summary"]["total_datasets"] == 0
