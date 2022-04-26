from data.synthetic import make_event, stream


def test_event_has_required_fields():
    src = stream(num_users=20, anomaly_rate=0.1, seed=1)
    e = next(src)
    for f in ["event_id", "ts", "user_id", "amount", "hour", "merchant_risk",
              "velocity_5min", "distance_from_home", "distance_from_last", "is_anomaly"]:
        assert f in e


def test_anomaly_rate_roughly_holds():
    src = stream(num_users=50, anomaly_rate=0.2, seed=2)
    n = 1000
    flagged = sum(1 for _ in range(n) if next(src)["is_anomaly"])
    # statistical: target 200, allow generous band so it isn't flaky on CI
    assert 80 <= flagged <= 360


def test_anomalous_event_is_extreme():
    import random
    rng = random.Random(0)
    profile = {
        "user_id": 1, "home_lat": 12.0, "home_lon": 78.0,
        "avg_amount": 500.0, "active_hours": (9, 21),
    }
    e = make_event(profile, rng, anomalous=True)
    assert e["amount"] > profile["avg_amount"] * 4
    assert e["distance_from_home"] >= 500.0
