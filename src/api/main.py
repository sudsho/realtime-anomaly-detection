"""FastAPI service exposing /score, /health, /metrics."""
import os
import pickle
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel
from starlette.responses import Response

from src.utils import load_config

app = FastAPI(title="anomaly-api", version="0.1.0")

CONFIG_PATH = os.environ.get("ANOMALY_CONFIG", "configs/default.yaml")
MODEL_PATH = os.environ.get("ANOMALY_MODEL", "models/ensemble.pkl")

_state = {"model": None, "config": None}


class Event(BaseModel):
    event_id: Optional[str] = None
    user_id: Optional[int] = None
    amount: float = 0.0
    hour: int = 0
    merchant_risk: float = 0.0
    velocity_5min: int = 0
    distance_from_home: float = 0.0
    distance_from_last: float = 0.0


class ScoreResponse(BaseModel):
    event_id: Optional[str]
    score: float
    is_anomaly: bool


@app.on_event("startup")
def _load() -> None:
    cfg = load_config(CONFIG_PATH)
    _state["config"] = cfg
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, "rb") as f:
            _state["model"] = pickle.load(f)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model_loaded": _state["model"] is not None}


@app.get("/metrics")
def metrics_endpoint() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/score", response_model=ScoreResponse)
def score(evt: Event) -> ScoreResponse:
    if _state["model"] is None:
        raise HTTPException(status_code=503, detail="model not loaded")
    cfg = _state["config"]
    feature_names = cfg["model"]["features"]
    threshold = cfg["alerts"]["min_score"]
    from src.score import score_event

    s = score_event(_state["model"], evt.dict(), feature_names)
    return ScoreResponse(
        event_id=evt.event_id,
        score=float(s),
        is_anomaly=bool(s >= threshold),
    )


class BatchRequest(BaseModel):
    events: List[Event]


class BatchResponse(BaseModel):
    results: List[ScoreResponse]


@app.post("/score/batch", response_model=BatchResponse)
def score_batch(req: BatchRequest) -> BatchResponse:
    if _state["model"] is None:
        raise HTTPException(status_code=503, detail="model not loaded")
    cfg = _state["config"]
    feature_names = cfg["model"]["features"]
    threshold = cfg["alerts"]["min_score"]
    from src.score import batch_to_matrix

    payloads = [e.dict() for e in req.events]
    X = batch_to_matrix(payloads, feature_names)
    scores = _state["model"].score(X)
    out = []
    for evt, s in zip(req.events, scores):
        out.append(
            ScoreResponse(
                event_id=evt.event_id,
                score=float(s),
                is_anomaly=bool(s >= threshold),
            )
        )
    return BatchResponse(results=out)
