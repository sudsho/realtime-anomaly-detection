import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


@pytest.fixture
def feature_names():
    return [
        "amount",
        "hour",
        "merchant_risk",
        "velocity_5min",
        "distance_from_home",
        "distance_from_last",
    ]


@pytest.fixture
def sample_events():
    return [
        {
            "event_id": "e1",
            "user_id": 1,
            "amount": 120.0,
            "hour": 12,
            "merchant_risk": 0.1,
            "velocity_5min": 0,
            "distance_from_home": 5.0,
            "distance_from_last": 2.0,
            "is_anomaly": 0,
        },
        {
            "event_id": "e2",
            "user_id": 2,
            "amount": 9000.0,
            "hour": 3,
            "merchant_risk": 0.95,
            "velocity_5min": 12,
            "distance_from_home": 1500.0,
            "distance_from_last": 800.0,
            "is_anomaly": 1,
        },
    ]
