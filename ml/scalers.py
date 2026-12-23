"""Reusable preprocessing scalers stored in an importable module.

Keeping ClippedLogScaler here (instead of inside a __main__ script) ensures
joblib/pickle always saves it as `ml.scalers.ClippedLogScaler`, so FastAPI,
uvicorn, and pytest can load trained bundles reliably.
"""

from __future__ import annotations

import numpy as np
from sklearn.preprocessing import RobustScaler


class ClippedLogScaler:
    """Train-fitted signed-log1p + quantile clipping + RobustScaler.

    Prevents extreme CICFlowMeter rate outliers (e.g., Flow Bytes/s > 1e9)
    from exploding autoencoder reconstruction MSE, without leaking val/test stats.
    """

    def __init__(self, low_q: float = 0.001, high_q: float = 0.999, clip_z: float = 15.0):
        self.low_q = low_q
        self.high_q = high_q
        self.clip_z = clip_z
        self.low_: np.ndarray | None = None
        self.high_: np.ndarray | None = None
        self.robust_ = RobustScaler()

    @staticmethod
    def _signed_log1p(X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype=np.float32)
        return np.sign(X) * np.log1p(np.abs(X))

    def fit(self, X: np.ndarray) -> "ClippedLogScaler":
        Xl = self._signed_log1p(X)
        self.low_ = np.quantile(Xl, self.low_q, axis=0).astype(np.float32)
        self.high_ = np.quantile(Xl, self.high_q, axis=0).astype(np.float32)
        Xc = np.clip(Xl, self.low_, self.high_)
        self.robust_.fit(Xc)
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        if self.low_ is None or self.high_ is None:
            raise RuntimeError("ClippedLogScaler must be fitted before transform().")
        Xl = self._signed_log1p(X)
        Xc = np.clip(Xl, self.low_, self.high_)
        Xs = self.robust_.transform(Xc).astype(np.float32)
        return np.clip(
            np.nan_to_num(Xs, nan=0.0, posinf=self.clip_z, neginf=-self.clip_z),
            -self.clip_z,
            self.clip_z,
        )

    def fit_transform(self, X: np.ndarray) -> np.ndarray:
        return self.fit(X).transform(X)
