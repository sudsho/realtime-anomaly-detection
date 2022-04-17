"""offline training: fit the ensemble on a snapshot of historical events."""
import argparse
import os
import pickle
from typing import List

import numpy as np

from data.synthetic import stream
from src.dataset import filter_normal, load_csv
from src.features import to_matrix
from src.model import AnomalyEnsemble, EnsembleConfig
from src.utils import load_config, setup_logging


def collect_history(num_users: int, anomaly_rate: float, n: int, seed: int) -> List[dict]:
    src = stream(num_users=num_users, anomaly_rate=anomaly_rate, seed=seed)
    out = []
    for _ in range(n):
        out.append(next(src))
    return out


def train(
    config_path: str,
    n_samples: int = 5000,
    out_path: str = "models/ensemble.pkl",
    csv_path: str = "",
) -> None:
    log = setup_logging()
    cfg = load_config(config_path)

    if csv_path:
        log.info("loading csv history -> %s", csv_path)
        events = filter_normal(load_csv(csv_path))
    else:
        log.info("collecting %d synthetic events", n_samples)
        events = collect_history(
            num_users=cfg["producer"]["num_users"],
            anomaly_rate=cfg["producer"]["anomaly_rate"],
            n=n_samples,
            seed=cfg["producer"]["seed"],
        )

    feature_names = cfg["model"]["features"]
    X = to_matrix(events, feature_names)

    ec = EnsembleConfig(
        contamination=cfg["model"]["contamination"],
        n_estimators=cfg["model"]["n_estimators"],
        max_samples=cfg["model"]["max_samples"],
        random_state=cfg["model"]["random_state"],
        weights=cfg["scoring"]["ensemble_weights"],
    )
    ens = AnomalyEnsemble(ec)
    log.info("fitting on shape=%s", X.shape)
    ens.fit(X, feature_names=feature_names)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        pickle.dump(ens, f)
    log.info("saved -> %s", out_path)

    # quick sanity: average score on the same data
    s = ens.score(X)
    log.info("score mean=%.3f p99=%.3f", float(np.mean(s)), float(np.percentile(s, 99)))

    # eval against planted labels if present
    y = np.asarray([int(e.get("is_anomaly", 0)) for e in events])
    if y.sum() > 0:
        from src.eval import precision_recall

        thr = float(cfg["alerts"]["min_score"])
        y_hat = (s >= thr).astype(int)
        p, r, f1 = precision_recall(y, y_hat)
        log.info("offline eval @ thr=%.2f -> p=%.3f r=%.3f f1=%.3f", thr, p, r, f1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/default.yaml")
    p.add_argument("--n", type=int, default=5000)
    p.add_argument("--out", default="models/ensemble.pkl")
    p.add_argument("--csv", default="", help="optional historical csv path")
    args = p.parse_args()
    train(args.config, args.n, args.out, args.csv)
