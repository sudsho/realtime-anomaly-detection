"""api unit tests using fastapi TestClient.

we don't load a real model file; instead we monkeypatch the global state to
inject a fitted ensemble before each test.
"""
from typing import Generator

import numpy as np
import pytest
from fastapi.testclient import TestClient

from src.api import main as api_main
from src.model import AnomalyEnsemble, EnsembleConfig


@pytest.fixture
def client(feature_names) -> Generator[TestClient, None, None]:
    rng = np.random.default_rng(0)
    X = rng.normal(0, 1, size=(200, len(feature_names)))
    ens = AnomalyEnsemble(EnsembleConfig(n_estimators=30)).fit(X, feature_names)
    # inject state AFTER the TestClient context enters, otherwise the app's
    # startup handler (_load) runs on entry and overwrites the model with None
    # because no pickle exists on disk during unit tests.
    with TestClient(api_main.app) as c:
        api_main._state["model"] = ens
        api_main._state["config"] = {
            "model": {"features": feature_names},
            "alerts": {"min_score": 0.6},
        }
        yield c
    api_main._state["model"] = None
    api_main._state["config"] = None


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True


def test_score_one(client):
    payload = {"event_id": "e1", "amount": 50.0, "hour": 12}
    r = client.post("/score", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["event_id"] == "e1"
    assert 0.0 <= body["score"] <= 1.0
    assert isinstance(body["is_anomaly"], bool)


def test_score_batch(client):
    payload = {"events": [
        {"event_id": "a", "amount": 50.0},
        {"event_id": "b", "amount": 50000.0, "merchant_risk": 0.99, "distance_from_home": 5000.0},
    ]}
    r = client.post("/score/batch", json=payload)
    assert r.status_code == 200
    res = r.json()["results"]
    assert len(res) == 2
    # the second should generally score higher than the first
    assert res[1]["score"] >= res[0]["score"] - 0.05


def test_metrics_endpoint(client):
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "anomaly_events_total" in r.text or "python_info" in r.text
