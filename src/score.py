"""score one event or a batch."""
from typing import Dict, List

import numpy as np


def event_to_features(event: Dict, feature_names: List[str]) -> np.ndarray:
    """pull numeric features from an event dict in the right order.

    None and non-castable values fall back to 0.0 instead of crashing the
    consumer mid-stream.
    """
    row = []
    for name in feature_names:
        v = event.get(name)
        try:
            row.append(float(v) if v is not None else 0.0)
        except (TypeError, ValueError):
            row.append(0.0)
    return np.asarray(row, dtype=np.float64).reshape(1, -1)


def batch_to_matrix(events: List[Dict], feature_names: List[str]) -> np.ndarray:
    rows = [event_to_features(e, feature_names)[0] for e in events]
    return np.vstack(rows) if rows else np.zeros((0, len(feature_names)))


def score_event(model, event: Dict, feature_names: List[str]) -> float:
    X = event_to_features(event, feature_names)
    return float(model.score(X)[0])
