from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core.database import Base, get_db
from backend.app.main import app
from backend.app.api import dashboard


def _client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    captured_at = datetime.now(timezone.utc).isoformat()
    monkeypatch.setattr(
        dashboard,
        "dashboard_live",
        lambda: {
            "configured": True,
            "sensor": {"temperature": 32, "humidity": 80},
            "observation": {"timestamp": captured_at},
        },
    )
    return TestClient(app)


def test_alerts_evaluate_list_read_and_resolve(monkeypatch) -> None:
    client = _client(monkeypatch)
    try:
        first = client.post("/api/v1/alerts/evaluate")
        assert first.status_code == 200
        created = first.json()["created"]
        assert {item["rule"] for item in created} == {"temperature_high"}

        alert_id = created[0]["id"]
        listed = client.get("/api/v1/alerts", params={"status": "open"})
        assert listed.status_code == 200
        assert [item["id"] for item in listed.json()["alerts"]] == [alert_id]

        read = client.post(f"/api/v1/alerts/{alert_id}/read")
        assert read.status_code == 200
        assert read.json()["status"] == "read"
        assert read.json()["read_at"] is not None

        resolved = client.post(f"/api/v1/alerts/{alert_id}/resolve")
        assert resolved.status_code == 200
        assert resolved.json()["status"] == "resolved"
        assert resolved.json()["resolved_at"] is not None

        duplicate = client.post("/api/v1/alerts/evaluate")
        assert duplicate.status_code == 200
        assert duplicate.json()["created"] == []
        assert duplicate.json()["existing"][0]["id"] == alert_id
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_alerts_not_found_and_list_pagination(monkeypatch) -> None:
    client = _client(monkeypatch)
    try:
        assert client.get("/api/v1/alerts", params={"limit": 0}).status_code == 422
        assert client.post("/api/v1/alerts/999/read").status_code == 404
        assert client.post("/api/v1/alerts/999/resolve").status_code == 404
    finally:
        app.dependency_overrides.pop(get_db, None)
