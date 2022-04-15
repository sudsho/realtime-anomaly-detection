"""dataset loaders. csv historical events vs synthetic stream."""
from typing import Dict, List

import pandas as pd


def load_csv(path: str) -> List[Dict]:
    df = pd.read_csv(path)
    return df.to_dict(orient="records")


def filter_normal(events: List[Dict]) -> List[Dict]:
    """drop events labeled as anomalies; useful for fitting one-class models."""
    return [e for e in events if not bool(e.get("is_anomaly", 0))]
