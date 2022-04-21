import numpy as np

from src.score import batch_to_matrix, event_to_features


def test_event_to_features_shape(sample_events, feature_names):
    X = event_to_features(sample_events[0], feature_names)
    assert X.shape == (1, len(feature_names))


def test_event_to_features_values(feature_names):
    e = {"amount": 100.0, "hour": 12, "merchant_risk": 0.1,
         "velocity_5min": 1, "distance_from_home": 5.0, "distance_from_last": 2.0}
    X = event_to_features(e, feature_names)
    np.testing.assert_allclose(X[0], [100.0, 12.0, 0.1, 1.0, 5.0, 2.0])


def test_event_to_features_handles_missing(feature_names):
    X = event_to_features({"amount": 50.0}, feature_names)
    assert X.shape == (1, len(feature_names))
    # missing fields default to 0
    assert X[0][1] == 0.0


def test_batch_to_matrix(sample_events, feature_names):
    X = batch_to_matrix(sample_events, feature_names)
    assert X.shape == (2, len(feature_names))
