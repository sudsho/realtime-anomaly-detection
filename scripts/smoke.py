"""Offline smoke test for the streaming anomaly pipeline.

Proves the core logic end to end with NO Kafka broker, no network, CPU only.

The Kafka producer/consumer pair is replaced by an in-memory bus: a producer
pushes a deterministic stream of synthetic transactions (normal traffic plus a
small fraction of planted anomalies) onto a queue, and a consumer drains it one
event at a time through the real scoring path (src.score.score_event), exactly
as the Kafka consumer would. The ensemble is fit on a normal-only warmup window
first, then the test window is streamed and scored. We report precision, recall,
F1 and the confusion matrix against the planted labels, and exit non-zero if the
detector fails to catch the injected anomalies or floods false positives.

Run it:

    python scripts/smoke.py
    make smoke
"""
import argparse
import collections
import os
import sys

import numpy as np

# make "src" and "data" importable when run as a plain script
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from data.synthetic import stream
from src.dataset import filter_normal
from src.eval import confusion, precision_recall
from src.features import to_matrix
from src.model import AnomalyEnsemble, EnsembleConfig
from src.score import score_event
from src.utils import load_config


class InMemoryBus:
    """A tiny stand-in for a Kafka topic.

    The producer appends serialized-equivalent event dicts, the consumer pops
    them in FIFO order. No broker, no threads, fully deterministic.
    """

    def __init__(self):
        self._q = collections.deque()

    def produce(self, event: dict) -> None:
        self._q.append(event)

    def __iter__(self):
        while self._q:
            yield self._q.popleft()

    def __len__(self) -> int:
        return len(self._q)


def _take(src, n: int) -> list:
    return [next(src) for _ in range(n)]


def run(config_path: str, warmup: int, test: int) -> int:
    cfg = load_config(config_path)
    feature_names = cfg["model"]["features"]
    threshold = float(cfg["alerts"]["min_score"])

    print("realtime-anomaly-detection :: offline smoke (in-memory bus, no broker)")
    print(f"config={config_path}  warmup={warmup}  test={test}  threshold={threshold}")

    # one deterministic source drives both warmup and the streamed test window
    src = stream(
        num_users=cfg["producer"]["num_users"],
        anomaly_rate=cfg["producer"]["anomaly_rate"],
        seed=cfg["producer"]["seed"],
    )

    # 1) warmup: fit the ensemble on a normal-only history window
    warmup_events = _take(src, warmup)
    normal = filter_normal(warmup_events)
    X_train = to_matrix(normal, feature_names)
    print(f"\n[fit] warmup events={len(warmup_events)} normal-only rows={X_train.shape[0]}")

    ec = EnsembleConfig(
        contamination=cfg["model"]["contamination"],
        n_estimators=cfg["model"]["n_estimators"],
        max_samples=cfg["model"]["max_samples"],
        random_state=cfg["model"]["random_state"],
        weights=cfg["scoring"]["ensemble_weights"],
    )
    model = AnomalyEnsemble(ec).fit(X_train, feature_names=feature_names)
    print(f"[fit] ensemble fit on shape={X_train.shape} weights={ec.weights}")

    # 2) produce the test window onto the in-memory bus
    bus = InMemoryBus()
    for e in _take(src, test):
        bus.produce(e)
    print(f"[stream] produced {len(bus)} events onto in-memory bus")

    # 3) consume: score each event one at a time (same call the Kafka consumer makes)
    y_true, y_pred, scores = [], [], []
    flagged = 0
    for event in bus:
        s = score_event(model, event, feature_names)
        is_anom = s >= threshold
        y_true.append(int(event.get("is_anomaly", 0)))
        y_pred.append(int(is_anom))
        scores.append(s)
        if is_anom:
            flagged += 1

    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    scores = np.asarray(scores)

    planted = int(y_true.sum())
    conf = confusion(y_true, y_pred)
    p, r, f1 = precision_recall(y_true, y_pred)

    print(f"[stream] consumed {len(y_true)} events, flagged {flagged}")
    print("\n=== results ===")
    print(f"planted anomalies : {planted}")
    print(f"score mean        : normal={scores[y_true == 0].mean():.3f} "
          f"anomaly={scores[y_true == 1].mean():.3f}" if planted else
          f"score mean        : normal={scores.mean():.3f}")
    print(f"confusion         : {conf}")
    print(f"precision         : {p:.3f}")
    print(f"recall            : {r:.3f}")
    print(f"f1                : {f1:.3f}")

    # pass criteria: catch essentially all planted anomalies with a low
    # false-positive rate on normal traffic.
    fp_rate = conf["fp"] / max(conf["fp"] + conf["tn"], 1)
    ok = planted > 0 and r >= 0.9 and fp_rate <= 0.02
    print(f"false-positive rate: {fp_rate:.4f}")
    print("\nSMOKE PASS" if ok else "\nSMOKE FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="offline anomaly-detection smoke")
    ap.add_argument("--config", default="configs/default.yaml")
    ap.add_argument("--warmup", type=int, default=3000, help="events fit on (normal-only)")
    ap.add_argument("--test", type=int, default=2000, help="events streamed and scored")
    args = ap.parse_args()
    sys.exit(run(args.config, args.warmup, args.test))
