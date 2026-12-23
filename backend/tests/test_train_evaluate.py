"""Unit tests for Phase 2 detection engine helper logic (no fake dataset metrics)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ml.train_evaluate import (
    compute_tiered_cost,
    decide_escalation,
    format_plain_explanation,
    tune_threshold_for_recall,
)


def test_tiered_cost_formula():
    # C = c1 + p * c2
    assert abs(compute_tiered_cost(0.05, 1.0, 0.15) - 0.20) < 1e-9


def test_escalation_route_catches_unusual_flows_missed_by_tier1():
    tier1_scores = np.array([0.1, 0.9, 0.2, 0.05])
    anomaly_flags = np.array([False, False, True, False])
    wo = decide_escalation(tier1_scores, 0.5, anomaly_flags, use_anomaly_route=False)
    w = decide_escalation(tier1_scores, 0.5, anomaly_flags, use_anomaly_route=True)
    assert list(wo) == [False, True, False, False]
    assert list(w) == [False, True, True, False]


def test_threshold_tuning_hits_target_recall():
    y_true = np.array([0, 0, 0, 1, 1, 1, 1])
    scores = np.array([0.1, 0.2, 0.4, 0.3, 0.7, 0.8, 0.9])
    thresh = tune_threshold_for_recall(y_true, scores, target_recall=0.95)
    recall = ((scores >= thresh) & (y_true == 1)).sum() / y_true.sum()
    assert recall >= 0.95


def test_plain_explanation_formatter():
    text = format_plain_explanation([("Flow Packets/s", 12000.0, 0.45)], "DDoS")
    assert "DDoS" in text
    assert "Flow Packets/s" in text
    assert "pushed toward alert" in text


def test_mitre_mapping_has_verified_attack_mitre_urls():
    mapping_path = Path(__file__).resolve().parents[2] / "ml" / "mitre_mapping.json"
    data = json.loads(mapping_path.read_text(encoding="utf-8"))
    for fam, info in data.items():
        if fam == "Normal":
            assert info["technique_id"] is None
        else:
            assert info["technique_id"].startswith("T")
            assert info["url"].startswith("https://attack.mitre.org/techniques/")
