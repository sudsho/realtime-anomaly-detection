from src.score import event_to_features


def test_handles_none_values(feature_names):
    e = {"amount": None, "hour": 12}
    X = event_to_features(e, feature_names)
    assert X[0][0] == 0.0


def test_handles_string_values(feature_names):
    e = {"amount": "abc", "hour": 12}
    X = event_to_features(e, feature_names)
    assert X[0][0] == 0.0
    assert X[0][1] == 12.0


def test_handles_bool_values(feature_names):
    e = {"amount": True, "hour": 0}
    X = event_to_features(e, feature_names)
    # bool casts to 1.0
    assert X[0][0] == 1.0
