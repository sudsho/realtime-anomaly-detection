"""feature engineering helpers shared by train and inference."""
from typing import Dict, List

import numpy as np


DEFAULT_FEATURES = [
    "amount",
    "hour",
    "merchant_risk",
    "velocity_5min",
    "distance_from_home",
    "distance_from_last",
]


def derive(event: Dict) -> Dict:
    """add a few cheap derived columns to a raw event in-place."""
    amt = float(event.get("amount", 0.0))
    hr = int(event.get("hour", 0))
    event["log_amount"] = float(np.log1p(max(amt, 0.0)))
    event["is_night"] = int(hr < 6 or hr >= 23)
    # cyclic hour encoding so 23 and 0 are close in feature space
    angle = 2.0 * np.pi * (hr % 24) / 24.0
    event["hour_sin"] = float(np.sin(angle))
    event["hour_cos"] = float(np.cos(angle))
    return event


def to_matrix(events: List[Dict], feature_names: List[str]) -> np.ndarray:
    rows = []
    for e in events:
        derive(e)
        rows.append([float(e.get(name, 0.0)) for name in feature_names])
    if not rows:
        return np.zeros((0, len(feature_names)))
    return np.asarray(rows, dtype=np.float64)
