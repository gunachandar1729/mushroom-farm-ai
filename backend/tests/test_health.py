from threading import Lock
import time
from types import SimpleNamespace

import pytest
import requests
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api import dashboard


def test_health_check() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "mushroom-farm-api"}


def test_live_data_reports_missing_cloud_configuration(monkeypatch) -> None:
    monkeypatch.setattr(dashboard.settings, "supabase_url", None)
    monkeypatch.setattr(dashboard.settings, "supabase_read_key", None)

    response = TestClient(app).get("/api/v1/dashboard/live")

    assert response.status_code == 200
    assert response.json() == {
        "configured": False,
        "observation": None,
        "sensor": None,
        "error": "Supabase read configuration is missing",
    }


def test_live_data_returns_latest_cloud_rows(monkeypatch) -> None:
    monkeypatch.setattr(dashboard.settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(dashboard.settings, "supabase_read_key", "read-key")

    def fake_fetch_relation(relation: str, limit: int = 100) -> list[dict[str, str]]:
        assert limit == 100
        if relation == dashboard.settings.supabase_monitoring_view:
            return [{"image_filename": "latest/photo 1.jpg", "captured_at": "2026-09-06T10:00:00Z"}]
        return [{"temperature": "24.5", "humidity": "87", "recorded_at": "2026-09-06T10:01:00Z"}]

    monkeypatch.setattr(dashboard, "_fetch_relation", fake_fetch_relation)
    monkeypatch.setattr(
        dashboard.requests,
        "head",
        lambda *_args, **_kwargs: SimpleNamespace(status_code=200),
    )

    response = TestClient(app).get("/api/v1/dashboard/live")

    assert response.status_code == 200
    assert response.json() == {
        "configured": True,
        "observation": {
            "image_filename": "latest/photo 1.jpg",
            "captured_at": "2026-09-06T10:00:00Z",
            "timestamp": "2026-09-06T10:00:00Z",
            "image_url": "https://example.supabase.co/storage/v1/object/public/mushroom-images/latest/photo%201.jpg",
            "image_status": "available",
        },
        "sensor": {
            "temperature": "24.5",
            "humidity": "87",
            "recorded_at": "2026-09-06T10:01:00Z",
            "timestamp": "2026-09-06T10:01:00Z",
        },
    }


def _history_rows(count: int) -> list[dict[str, str]]:
    return [
        {
            "id": str(index),
            "image_filename": f"photo-{index}.jpg",
            "captured_at": f"2026-09-{30 - index:02}T10:00:00Z",
        }
        for index in range(count)
    ]


def _mock_history_fetch(monkeypatch, observations: list[dict[str, str]], sensors=None) -> list[tuple[str, int, int]]:
    calls: list[tuple[str, int, int]] = []
    monkeypatch.setattr(dashboard.settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(dashboard.settings, "supabase_read_key", "read-key")

    def fetch_relation(
        relation: str,
        limit: int = 100,
        offset: int = 0,
        order: str | None = None,
    ):
        calls.append((relation, limit, offset))
        if relation == dashboard.settings.supabase_monitoring_view:
            if order:
                assert order == "id.desc"
            return observations
        if order:
            assert order == "id.desc"
        return sensors or []

    monkeypatch.setattr(dashboard, "_fetch_relation", fetch_relation)
    return calls


def test_history_returns_latest_ten_with_available_images(monkeypatch) -> None:
    observations = _history_rows(12)
    _mock_history_fetch(monkeypatch, observations)
    monkeypatch.setattr(
        dashboard.requests,
        "head",
        lambda *_args, **_kwargs: SimpleNamespace(status_code=200),
    )

    response = TestClient(app).get("/api/v1/dashboard/history")

    assert response.status_code == 200
    rows = response.json()["observations"]
    assert len(rows) == 10
    assert [row["id"] for row in rows] == [str(index) for index in range(10)]
    assert {row["image_status"] for row in rows} == {"available"}
    records = response.json()["records"]
    assert len(records) == len(observations)
    assert [row["image_status"] for row in records] == ["available"] * 10 + ["unchecked"] * 2


def test_history_returns_all_image_records_with_sensor_readings(monkeypatch) -> None:
    observations = _history_rows(14)
    for index, observation in enumerate(observations):
        observation["temperature"] = str(20 + index)
        observation["humidity"] = str(70 + index)
        observation["environment_recorded_at"] = f"2026-09-{30 - index:02}T10:30:00Z"
    calls = _mock_history_fetch(monkeypatch, observations)
    monkeypatch.setattr(
        dashboard.requests,
        "head",
        lambda *_args, **_kwargs: SimpleNamespace(status_code=200),
    )

    response = TestClient(app).get("/api/v1/dashboard/history")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["observations"]) == dashboard.HISTORY_OBSERVATION_LIMIT
    assert len(payload["records"]) == len(observations)
    assert [row["id"] for row in payload["records"]] == [
        str(index) for index in range(len(observations))
    ]
    assert payload["records"][0]["temperature"] == "20"
    assert payload["records"][0]["humidity"] == "70"
    assert payload["records"][0]["image_status"] == "available"
    assert [row["image_status"] for row in payload["records"][10:]] == ["unchecked"] * 4
    assert (dashboard.settings.supabase_sensor_table, 1000, 0) in calls


@pytest.mark.parametrize(
    ("result", "expected_status"),
    [
        (400, "unavailable"),
        (404, "unavailable"),
        (503, "temporarily_unavailable"),
        (requests.Timeout("slow"), "timed_out"),
        (requests.ConnectionError("offline"), "temporarily_unavailable"),
    ],
)
def test_history_marks_bad_remote_images_without_losing_observations(
    monkeypatch, result, expected_status
) -> None:
    observations = _history_rows(3)
    _mock_history_fetch(monkeypatch, observations)

    def fake_head(_url, **kwargs):
        assert kwargs["timeout"] == dashboard.HISTORY_IMAGE_CHECK_TIMEOUT
        if isinstance(result, Exception):
            raise result
        return SimpleNamespace(status_code=result)

    monkeypatch.setattr(dashboard.requests, "head", fake_head)

    response = TestClient(app).get("/api/v1/dashboard/history")

    assert response.status_code == 200
    rows = response.json()["observations"]
    assert len(rows) == 3
    assert all(row["image_status"] == expected_status for row in rows)
    assert rows[0]["image_url"].endswith("photo-0.jpg")


def test_history_mixed_images_keeps_valid_rows_and_marks_missing_urls(monkeypatch) -> None:
    observations = _history_rows(4)
    observations[1]["image_filename"] = "bad.jpg"
    observations[2].pop("image_filename")
    observations[2].pop("image_url", None)
    _mock_history_fetch(monkeypatch, observations)

    def fake_head(url, **_kwargs):
        if url.endswith("bad.jpg"):
            return SimpleNamespace(status_code=400)
        return SimpleNamespace(status_code=200)

    monkeypatch.setattr(dashboard.requests, "head", fake_head)

    response = TestClient(app).get("/api/v1/dashboard/history")

    assert response.status_code == 200
    rows = response.json()["observations"]
    assert len(rows) == 4
    assert rows[0]["image_status"] == "available"
    assert rows[1]["image_status"] == "unavailable"
    assert rows[2]["image_status"] == "unavailable"
    assert rows[3]["image_status"] == "available"


def test_history_returns_only_records_with_available_images(monkeypatch) -> None:
    observations = _history_rows(4)
    for observation in observations:
        observation["temperature"] = "24.5"
        observation["humidity"] = "87"
    observations[1]["image_filename"] = "missing.jpg"
    calls = _mock_history_fetch(monkeypatch, observations)

    def fake_head(url, **_kwargs):
        return SimpleNamespace(status_code=404 if url.endswith("missing.jpg") else 200)

    monkeypatch.setattr(dashboard.requests, "head", fake_head)

    response = TestClient(app).get("/api/v1/dashboard/history")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["observations"]) == 4
    assert len(payload["records"]) == 3
    assert [row["image_status"] for row in payload["records"]] == [
        "available",
        "available",
        "available",
    ]
    assert all(row["temperature"] == "24.5" and row["humidity"] == "87" for row in payload["records"])
    assert (dashboard.settings.supabase_monitoring_view, 1000, 0) in calls


def test_history_omits_cloud_rows_without_an_image(monkeypatch) -> None:
    observations = _history_rows(3)
    observations[1].pop("image_filename")
    _mock_history_fetch(monkeypatch, observations)
    monkeypatch.setattr(
        dashboard.requests,
        "head",
        lambda *_args, **_kwargs: SimpleNamespace(status_code=200),
    )

    response = TestClient(app).get("/api/v1/dashboard/history")

    assert response.status_code == 200
    assert [row["id"] for row in response.json()["records"]] == ["0", "2"]


def test_history_includes_saved_annotated_image_for_mushroom_record(
    monkeypatch, tmp_path
) -> None:
    observations = _history_rows(1)
    _mock_history_fetch(monkeypatch, observations)
    monkeypatch.setattr(
        dashboard.requests,
        "head",
        lambda *_args, **_kwargs: SimpleNamespace(status_code=200),
    )
    monkeypatch.setattr(dashboard, "ANNOTATED_OBSERVATIONS_DIR", tmp_path)
    source_url = dashboard._image_url(observations[0])
    annotated_filename = dashboard._annotated_observation_filename(source_url)
    (tmp_path / annotated_filename).write_bytes(b"annotated")

    response = TestClient(app).get("/api/v1/dashboard/history")

    assert response.status_code == 200
    record = response.json()["records"][0]
    assert record["annotated_image_url"] == (
        f"/api/v1/dashboard/annotated-observations/{annotated_filename}"
    )


def test_history_aligns_sensor_readings_to_nearest_capture(monkeypatch) -> None:
    observations = _history_rows(1)
    observations[0]["captured_at"] = "2026-09-30T10:00:00Z"
    sensors = [
        {
            "recorded_at": "2026-09-30T09:58:00Z",
            "temperature": "20.1",
            "humidity": "70.1",
        },
        {
            "recorded_at": "2026-09-30T10:03:00Z",
            "temperature": "24.5",
            "humidity": "87",
        },
    ]
    _mock_history_fetch(monkeypatch, observations, sensors)
    monkeypatch.setattr(
        dashboard.requests,
        "head",
        lambda *_args, **_kwargs: SimpleNamespace(status_code=200),
    )

    response = TestClient(app).get("/api/v1/dashboard/history")

    assert response.status_code == 200
    record = response.json()["records"][0]
    assert record["temperature"] == "20.1"
    assert record["humidity"] == "70.1"
    assert record["environment_recorded_at"] == "2026-09-30T09:58:00Z"


def test_history_does_not_match_sensor_readings_outside_time_tolerance(monkeypatch) -> None:
    observations = _history_rows(1)
    observations[0]["captured_at"] = "2026-09-30T10:00:00Z"
    sensors = [
        {
            "recorded_at": "2026-09-30T10:06:00Z",
            "temperature": "24.5",
            "humidity": "87",
        }
    ]
    _mock_history_fetch(monkeypatch, observations, sensors)
    monkeypatch.setattr(
        dashboard.requests,
        "head",
        lambda *_args, **_kwargs: SimpleNamespace(status_code=200),
    )

    response = TestClient(app).get("/api/v1/dashboard/history")

    assert response.status_code == 200
    record = response.json()["records"][0]
    assert "temperature" not in record
    assert "humidity" not in record


def test_history_checks_all_remote_images_concurrently(monkeypatch) -> None:
    observations = _history_rows(16)
    sensors = [
        {"recorded_at": f"2026-09-{30 - index:02}T11:00:00Z", "temperature": str(index)}
        for index in range(16)
    ]
    calls = _mock_history_fetch(monkeypatch, observations, sensors)
    lock = Lock()
    active = 0
    maximum_active = 0

    def slow_head(_url, **kwargs):
        nonlocal active, maximum_active
        assert kwargs["timeout"] == dashboard.HISTORY_IMAGE_CHECK_TIMEOUT
        with lock:
            active += 1
            maximum_active = max(maximum_active, active)
        time.sleep(0.04)
        with lock:
            active -= 1
        return SimpleNamespace(status_code=200)

    monkeypatch.setattr(dashboard.requests, "head", slow_head)
    started = time.perf_counter()

    response = TestClient(app).get("/api/v1/dashboard/history")

    elapsed = time.perf_counter() - started
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["observations"]) == 10
    assert len(payload["records"]) == 16
    assert len(payload["sensors"]) == 10
    assert maximum_active > 1
    assert maximum_active <= dashboard.HISTORY_IMAGE_CHECK_WORKERS
    assert elapsed < 1.0
    assert calls[0] == (
        dashboard.settings.supabase_monitoring_view,
        dashboard.SUPABASE_PAGE_SIZE,
        0,
    )


def test_fetch_all_relation_paginates_with_a_stable_order(monkeypatch) -> None:
    calls = []
    rows = [{"id": str(index)} for index in range(dashboard.SUPABASE_PAGE_SIZE)]

    def fetch_relation(relation, limit=100, offset=0, order=None):
        calls.append((relation, limit, offset, order))
        return rows if offset == 0 else [{"id": str(offset)}]

    monkeypatch.setattr(dashboard, "_fetch_relation", fetch_relation)

    result = dashboard._fetch_all_relation("mushroom_monitoring_view")

    assert len(result) == dashboard.SUPABASE_PAGE_SIZE + 1
    assert calls == [
        ("mushroom_monitoring_view", dashboard.SUPABASE_PAGE_SIZE, 0, "id.asc"),
        (
            "mushroom_monitoring_view",
            dashboard.SUPABASE_PAGE_SIZE,
            dashboard.SUPABASE_PAGE_SIZE,
            "id.asc",
        ),
    ]
