"""Unit tests for leakage-safe preprocessing and splitting logic."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ml.prepare_data import (
    chronological_split_with_gap,
    clean_dataframe,
    map_label_to_family,
    normalize_columns,
)


def test_identifier_columns_are_dropped_and_inf_cleaned():
    df = pd.DataFrame(
        {
            "Flow ID": ["f1", "f2", "f3", "f4"],
            " Source IP ": ["10.0.0.1", "10.0.0.2", "10.0.0.3", "10.0.0.4"],
            " Destination IP ": ["10.0.0.9"] * 4,
            " Timestamp ": [
                "2017-07-07 15:00:00",
                "2017-07-07 15:01:00",
                "2017-07-07 15:02:00",
                "2017-07-07 15:03:00",
            ],
            " Flow Duration ": [100, np.inf, 200, 100],
            " Label ": ["BENIGN", "BENIGN", "DDoS", "BENIGN"],
        }
    )
    cleaned, dropped, stats = clean_dataframe(df)
    assert "Flow ID" in dropped
    assert "Source IP" in dropped
    assert "Destination IP" in dropped
    assert "Timestamp" in dropped
    assert "Flow Duration" in cleaned.columns
    assert stats["dropped_inf_nan"] == 1
    assert stats["dropped_duplicates"] == 1
    assert len(cleaned) == 2


def test_attempted_labels_dropped_by_default():
    df = pd.DataFrame(
        {
            "Flow Duration": [10, 20, 30],
            "Label": ["BENIGN", "Web Attack - Attempted", "DDoS"],
        }
    )
    cleaned, _, stats = clean_dataframe(df, drop_attempted=True)
    assert stats["dropped_attempted"] == 1
    assert set(cleaned["family"]) == {"Normal", "DDoS"}


def test_chronological_split_has_gap_and_no_overlap():
    df = pd.DataFrame(
        {
            "seq": list(range(200)),
            "Flow Duration": list(range(200)),
            "family": ["Normal"] * 200,
        }
    )
    train_df, val_df, test_df = chronological_split_with_gap(df)
    assert train_df["seq"].max() < val_df["seq"].min() - 1
    assert val_df["seq"].max() < test_df["seq"].min() - 1
    assert set(train_df["seq"]).isdisjoint(val_df["seq"])
    assert set(val_df["seq"]).isdisjoint(test_df["seq"])
    assert set(train_df["seq"]).isdisjoint(test_df["seq"])


def test_cross_dataset_column_alignment_and_label_mapping():
    df = pd.DataFrame({"Dst Port": [80], "Tot Fwd Pkts": [5], "Label": ["DDOS attack-HOIC"]})
    norm = normalize_columns(df)
    assert "Destination Port" in norm.columns
    assert "Total Fwd Packets" in norm.columns
    assert map_label_to_family("DDOS attack-HOIC") == "DDoS"
    assert map_label_to_family("Bot") == "Botnet"
    assert map_label_to_family("SSH-Patator") == "BruteForce"
    assert map_label_to_family("BENIGN") == "Normal"
