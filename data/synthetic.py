"""generate synthetic transaction events.

Each event represents one card-not-present transaction. A small fraction
(default 2%) is planted as an anomaly: unusually large amount, unusual
hour, or far from the user's home location.
"""
import random
import time
from typing import Dict, List, Optional


def _user_profile(uid: int, rng: random.Random) -> Dict:
    return {
        "user_id": uid,
        "home_lat": rng.uniform(8.0, 35.0),
        "home_lon": rng.uniform(68.0, 92.0),
        "avg_amount": rng.uniform(120.0, 1800.0),
        "active_hours": (rng.randint(7, 11), rng.randint(18, 23)),
    }


def make_event(profile: Dict, rng: random.Random, anomalous: bool = False) -> Dict:
    now = time.time()
    hour = (int(now) // 3600) % 24
    if anomalous:
        amount = profile["avg_amount"] * rng.uniform(8.0, 40.0)
        merchant_risk = rng.uniform(0.7, 1.0)
        distance_from_home = rng.uniform(500.0, 5000.0)
        velocity_5min = rng.randint(8, 40)
    else:
        amount = max(1.0, rng.gauss(profile["avg_amount"], profile["avg_amount"] * 0.4))
        merchant_risk = rng.uniform(0.0, 0.4)
        distance_from_home = rng.uniform(0.0, 80.0)
        velocity_5min = rng.randint(0, 4)
    return {
        "event_id": f"evt-{int(now*1000)}-{rng.randint(0, 9999)}",
        "ts": now,
        "user_id": profile["user_id"],
        "amount": round(amount, 2),
        "currency": "INR",
        "hour": hour,
        "merchant_risk": round(merchant_risk, 3),
        "velocity_5min": velocity_5min,
        "distance_from_home": round(distance_from_home, 2),
        "distance_from_last": round(rng.uniform(0.0, 200.0), 2),
        "is_anomaly": bool(anomalous),
    }


def stream(num_users: int, anomaly_rate: float, seed: Optional[int] = None):
    """yield events forever. caller throttles."""
    rng = random.Random(seed)
    profiles: List[Dict] = [_user_profile(i, rng) for i in range(num_users)]
    while True:
        prof = rng.choice(profiles)
        is_anom = rng.random() < anomaly_rate
        yield make_event(prof, rng, anomalous=is_anom)
