"""ensemble anomaly model: IsolationForest + LOF + One-Class SVM.

LOF is fit with novelty=True so we can call .score_samples on streaming
events without re-fitting. Each sub-model returns a score in [0, 1] where
larger = more anomalous, then we take a weighted sum.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM


@dataclass
class EnsembleConfig:
    contamination: float = 0.02
    n_estimators: int = 100
    max_samples: int = 256
    random_state: int = 42
    weights: Dict[str, float] = field(
        default_factory=lambda: {"iforest": 0.5, "lof": 0.3, "ocsvm": 0.2}
    )


class AnomalyEnsemble:
    """fit-on-history, score-per-event ensemble."""

    def __init__(self, config: Optional[EnsembleConfig] = None):
        self.config = config or EnsembleConfig()
        self.scaler = StandardScaler()
        self.iforest = IsolationForest(
            n_estimators=self.config.n_estimators,
            max_samples=self.config.max_samples,
            contamination=self.config.contamination,
            random_state=self.config.random_state,
        )
        self.lof = LocalOutlierFactor(
            n_neighbors=20,
            contamination=self.config.contamination,
            novelty=True,
        )
        self.ocsvm = OneClassSVM(
            kernel="rbf",
            gamma="scale",
            nu=self.config.contamination,
        )
        self.feature_names: List[str] = []
        self._fitted = False

    def fit(self, X: np.ndarray, feature_names: Optional[List[str]] = None) -> "AnomalyEnsemble":
        if feature_names is not None:
            self.feature_names = list(feature_names)
        Xs = self.scaler.fit_transform(X)
        self.iforest.fit(Xs)
        self.lof.fit(Xs)
        self.ocsvm.fit(Xs)
        self._fitted = True
        return self

    def _normalize(self, raw: np.ndarray) -> np.ndarray:
        # convert sklearn anomaly scores (lower = more anomalous) into a [0,1]
        # band where 1 = most anomalous. Use a simple sigmoid on -score.
        return 1.0 / (1.0 + np.exp(raw))

    def score(self, X: np.ndarray) -> np.ndarray:
        if not self._fitted:
            raise RuntimeError("ensemble has not been fit yet")
        comps = self.score_components(X)
        w = self.config.weights
        return (
            w["iforest"] * comps["iforest"]
            + w["lof"] * comps["lof"]
            + w["ocsvm"] * comps["ocsvm"]
        )

    def score_components(self, X: np.ndarray) -> Dict[str, np.ndarray]:
        Xs = self.scaler.transform(X)
        return {
            "iforest": self._normalize(self.iforest.score_samples(Xs)),
            "lof": self._normalize(self.lof.score_samples(Xs)),
            "ocsvm": self._normalize(self.ocsvm.score_samples(Xs)),
        }

    def predict(self, X: np.ndarray, threshold: float = 0.6) -> np.ndarray:
        return (self.score(X) >= threshold).astype(int)
