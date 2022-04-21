import numpy as np

from src.features import derive, to_matrix


def test_derive_adds_log_amount(sample_events):
    e = derive(sample_events[0])
    assert "log_amount" in e
    assert e["log_amount"] > 0


def test_derive_is_night():
    night = derive({"amount": 100.0, "hour": 2})
    day = derive({"amount": 100.0, "hour": 12})
    assert night["is_night"] == 1
    assert day["is_night"] == 0


def test_to_matrix_shape(sample_events, feature_names):
    X = to_matrix(sample_events, feature_names)
    assert X.shape == (2, len(feature_names))
    assert X.dtype == np.float64


def test_to_matrix_empty(feature_names):
    X = to_matrix([], feature_names)
    assert X.shape == (0, len(feature_names))
