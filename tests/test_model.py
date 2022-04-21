import numpy as np
import pytest

from src.model import AnomalyEnsemble, EnsembleConfig


def _toy_data(rng):
    # 200 normal points clustered, 5 outliers far away
    X = rng.normal(0, 1, size=(200, 4))
    out = rng.uniform(8, 12, size=(5, 4))
    return np.vstack([X, out]), np.array([0]*200 + [1]*5)


def test_ensemble_fit_and_score():
    rng = np.random.default_rng(0)
    X, _ = _toy_data(rng)
    ens = AnomalyEnsemble(EnsembleConfig(contamination=0.05, n_estimators=50))
    ens.fit(X)
    s = ens.score(X)
    assert s.shape == (X.shape[0],)
    assert (s >= 0).all() and (s <= 1).all()


def test_ensemble_separates_outliers():
    rng = np.random.default_rng(1)
    X, y = _toy_data(rng)
    ens = AnomalyEnsemble(EnsembleConfig(contamination=0.05, n_estimators=80))
    ens.fit(X)
    s = ens.score(X)
    # outliers should score higher on average
    assert s[y == 1].mean() > s[y == 0].mean()


def test_score_components_keys():
    rng = np.random.default_rng(2)
    X, _ = _toy_data(rng)
    ens = AnomalyEnsemble(EnsembleConfig(n_estimators=30)).fit(X)
    comps = ens.score_components(X[:3])
    assert set(comps.keys()) == {"iforest", "lof", "ocsvm"}
    for v in comps.values():
        assert v.shape == (3,)


def test_score_before_fit_raises():
    ens = AnomalyEnsemble()
    with pytest.raises(RuntimeError):
        ens.score(np.zeros((3, 4)))
