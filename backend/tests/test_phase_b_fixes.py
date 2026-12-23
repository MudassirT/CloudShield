"""Unit tests pinning Phase B correctness repairs."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ml.prepare_data import chronological_split_with_gap, global_deduplicate_features
from ml.train_evaluate import ClippedLogScaler


def test_global_dedup_removes_cross_file_duplicates():
    df = pd.DataFrame(
        {
            "f1": [1.0, 2.0, 1.0, 3.0],
            "f2": [10.0, 20.0, 10.0, 30.0],
            "family": ["Normal", "DDoS", "Normal", "PortScan"],
            "source_file": ["day1.csv", "day1.csv", "day2.csv", "day2.csv"],
        }
    )
    out, dropped = global_deduplicate_features(df, ["f1", "f2"])
    assert dropped == 1
    assert len(out) == 3


def test_clipped_log_scaler_prevents_extreme_outlier_explosion():
    rng = np.random.default_rng(0)
    X_train = rng.normal(loc=10.0, scale=2.0, size=(200, 3)).astype(np.float32)
    X_test = np.array([[1e12, -1e12, 10.0]], dtype=np.float32)

    scaler = ClippedLogScaler(clip_z=15.0)
    scaler.fit(X_train)
    Xt = scaler.transform(X_test)
    assert np.isfinite(Xt).all()
    assert np.abs(Xt).max() <= 15.0


def test_small_class_split_preserves_train_val_test():
    df = pd.DataFrame({"x": list(range(11)), "family": ["Heartbleed"] * 11})
    tr, va, te = chronological_split_with_gap(df)
    assert len(tr) >= 1 and len(va) >= 1 and len(te) >= 1
    assert len(tr) + len(va) + len(te) == 11
