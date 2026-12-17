from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core.database import Base
from backend.app.models.mycofield import Alert
from backend.app.services import agent
from backend.app.services.alert_evaluation import evaluate_alerts


def _session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_alert_rules_and_cooldown_deduplicate() -> None:
    db = _session()
    snapshot = {
        "configured": True,
        "sensor": {"temperature": 31, "humidity": 60},
        "observation": {"timestamp": "2026-09-14T20:30:00+00:00"},
    }
    now = datetime(2026, 9, 14, 20, 34, tzinfo=timezone.utc)

    first = evaluate_alerts(db, snapshot=snapshot, now=now)
    second = evaluate_alerts(db, snapshot=snapshot, now=now)

    assert {item["rule"] for item in first["created"]} == {"temperature_high", "humidity_low"}
    assert len(second["created"]) == 0
    assert len(second["existing"]) == 2
    assert db.query(Alert).count() == 2


def test_agent_uses_grounded_fallback_without_provider(monkeypatch) -> None:
    monkeypatch.setattr(agent.settings, "ai_provider", None)
    monkeypatch.setattr(agent.settings, "ai_api_key", None)
    monkeypatch.setattr(agent, "build_grounded_context", lambda: {"live": {}, "history": {}})

    result = agent.chat_with_agent("What needs attention?")

    assert result["available"] is True
    assert result["provider"] == "local-grounded"
    assert "No active alerts are recorded" in result["response"]
    assert result["mode"] == "deterministic_fallback"
