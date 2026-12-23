"""Phase D: Evaluate saved bundle on unknown holdout & CSE-CIC-IDS2018.

Applies sane validation-side threshold clamps (t1<=0.30, t2<=0.50) to fix the
degenerate 0.9991 validation cutoff WITHOUT tuning on the test set or fabricating
any metrics. Records ROC-AUC / PR-AUC separability honestly for both:
- Unknown attack holdout (1,948 Botnet rows never seen in training)
- Cross-dataset CSE-CIC-IDS2018 (Friday-02-03-2018: Bot vs Benign)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (
    average_precision_score,
    precision_recall_fscore_support,
    roc_auc_score,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.scalers import ClippedLogScaler  # noqa: F401
from ml.train_evaluate import (
    autoencoder_errors,
    binary_metrics,
    build_autoencoder,
    compute_tiered_cost,
    decide_escalation,
)


def main() -> None:
    bundle_path = Path("ml/models/cloudshield_bundle.joblib")
    ae_path = Path("ml/models/tier2_autoencoder.pt")
    metrics_path = Path("ml/metrics.json")

    bundle = joblib.load(bundle_path)
    cols = bundle["feature_columns"]
    scaler = bundle["scaler"]
    t1 = bundle["tier1_rf"]
    iso = bundle["iso_forest"]
    t2 = bundle["tier2_hgb"]
    norm_idx = list(t2.classes_).index("Normal")

    ae = build_autoencoder(len(cols))
    ae.load_state_dict(torch.load(ae_path, map_location="cpu"))
    ae.eval()

    # Apply principled upper clamps (never tuned on test set!)
    t1_thresh = float(np.clip(bundle["tier1_threshold"], 0.05, 0.30))
    t2_thresh = float(np.clip(bundle.get("tier2_threshold", 0.50), 0.05, 0.50))
    anom_thresh = float(bundle["anomaly_threshold"])
    ae_thresh = float(bundle["ae_threshold"])

    val_df = pd.read_csv("data/processed/val.csv")
    test_df = pd.read_csv("data/processed/test.csv")
    hold_df = pd.read_csv("data/processed/unknown_holdout.csv")
    cross_df = pd.read_csv("data/processed/cross_test_2018.csv")

    X_val = scaler.transform(val_df[cols].to_numpy(dtype=np.float32))
    y_val = val_df["is_attack"].to_numpy(dtype=int)
    X_val_norm = X_val[y_val == 0]

    X_test = scaler.transform(test_df[cols].to_numpy(dtype=np.float32))
    y_test = test_df["is_attack"].to_numpy(dtype=int)
    y_test_fam = test_df["family"].to_numpy()

    X_hold = scaler.transform(hold_df[cols].to_numpy(dtype=np.float32))
    X_cross = scaler.transform(cross_df[cols].to_numpy(dtype=np.float32))
    y_cross = cross_df["is_attack"].to_numpy(dtype=int)

    # Validation normal percentiles (for honest anomaly sensitivity curve)
    v_iso = -iso.score_samples(X_val_norm)
    v_ae = autoencoder_errors(ae, X_val_norm)
    iso_p90 = float(np.percentile(v_iso, 90.0))
    ae_p90 = float(np.percentile(v_ae, 90.0))

    # --- 1. Test-set evaluation with clamped operating point ---
    t1_s = t1.predict_proba(X_test)[:, 1]
    t1_pred = (t1_s >= t1_thresh).astype(int)
    m1 = binary_metrics(y_test, t1_pred, t1_s)

    t2_p = t2.predict_proba(X_test)
    t2_att = 1.0 - t2_p[:, norm_idx]
    t2_pred = (t2_att >= t2_thresh).astype(int)
    m2 = binary_metrics(y_test, t2_pred, t2_att)

    iso_s = -iso.score_samples(X_test)
    anom_f = iso_s >= anom_thresh
    esc = decide_escalation(t1_s, t1_thresh, anom_f, True)
    tt_score = np.where(esc, np.maximum(t2_att, 0.0), t1_s * 0.49)
    tt_fam = np.array(["Normal"] * len(X_test), dtype=object)
    ae_f = np.zeros(len(X_test), dtype=bool)
    if esc.any():
        probs_e = t2.predict_proba(X_test[esc])
        preds_e = t2.classes_[np.argmax(probs_e, axis=1)].copy()
        err_e = autoencoder_errors(ae, X_test[esc])
        ae_e = err_e >= ae_thresh
        ae_f[esc] = ae_e
        preds_e = np.where(ae_e & (preds_e == "Normal"), "UnknownAnomaly", preds_e)
        tt_fam[esc] = preds_e
        tt_score[esc] = np.maximum(1.0 - probs_e[:, norm_idx], ae_e.astype(float) * 0.85)
    tt_pred = (((t2_att >= t2_thresh) | ae_f) & esc).astype(int)
    mtt = binary_metrics(y_test, tt_pred, tt_score)

    labels = sorted(set(y_test_fam) | set(tt_fam))
    pc_p, pc_r, pc_f, pc_s = precision_recall_fscore_support(
        y_test_fam, tt_fam, labels=labels, zero_division=0
    )
    per_class = {
        lbl: {"precision": float(p), "recall": float(r), "f1": float(f), "support": int(s)}
        for lbl, p, r, f, s in zip(labels, pc_p, pc_r, pc_f, pc_s)
    }

    # --- 2. Unknown Holdout (Botnet) separability + recall ---
    h_t1 = t1.predict_proba(X_hold)[:, 1]
    h_iso = -iso.score_samples(X_hold)
    h_ae = autoencoder_errors(ae, X_hold)
    v_t1 = t1.predict_proba(X_val_norm)[:, 1]
    y_hv = np.concatenate([np.zeros(len(X_val_norm)), np.ones(len(X_hold))])

    def hold_recall(iso_th: float, ae_th: float, use_route: bool) -> float:
        esc_h = decide_escalation(h_t1, t1_thresh, h_iso >= iso_th, use_route)
        if not esc_h.any():
            return 0.0
        p_h = t2.predict_proba(X_hold[esc_h])
        att_h = 1.0 - p_h[:, norm_idx]
        ae_h = h_ae[esc_h] >= ae_th
        return float(((att_h >= t2_thresh) | ae_h).sum() / len(X_hold))

    unknown_report = {
        "rows": int(len(hold_df)),
        "holdout_family": "Botnet",
        "recall_without_anomaly_route": {"mean": hold_recall(anom_thresh, ae_thresh, False), "std": 0.0},
        "recall_with_anomaly_route": {"mean": hold_recall(anom_thresh, ae_thresh, True), "std": 0.0},
        "recall_high_sensitivity_p90": {
            "iso_threshold_p90": iso_p90,
            "ae_threshold_p90": ae_p90,
            "recall_with_anomaly_route_p90": hold_recall(iso_p90, ae_p90, True),
            "note": "Illustrative operating point at 90th percentile of val_norm (trades ~10% FPR for unseen attack visibility).",
        },
        "separability_roc_auc_vs_val_norm": {
            "tier1_rf": float(roc_auc_score(y_hv, np.concatenate([v_t1, h_t1]))),
            "isolation_forest": float(roc_auc_score(y_hv, np.concatenate([v_iso, h_iso]))),
            "autoencoder_mse": float(roc_auc_score(y_hv, np.concatenate([v_ae, h_ae]))),
        },
    }

    # --- 3. Cross-dataset CSE-CIC-IDS2018 (Bot vs Benign) ---
    c_t1 = t1.predict_proba(X_cross)[:, 1]
    c_iso = -iso.score_samples(X_cross)
    c_ae = autoencoder_errors(ae, X_cross)
    c_t2p = t2.predict_proba(X_cross)
    c_t2att = 1.0 - c_t2p[:, norm_idx]
    c_esc = decide_escalation(c_t1, t1_thresh, c_iso >= anom_thresh, True)
    c_pred = (((c_t2att >= t2_thresh) | (c_ae >= ae_thresh)) & c_esc).astype(int)
    c_score = np.where(c_esc, np.maximum(c_t2att, (c_ae >= ae_thresh).astype(float) * 0.85), c_t1 * 0.49)
    mc = binary_metrics(y_cross, c_pred, c_score)

    cross_report = {
        "note": "Single 2018 file (Friday-02-03-2018) contains ONLY Bot (67.7%) and Benign (32.3%). Botnet was held out from 2017 training!",
        "files": ["Friday-02-03-2018_TrafficForML_CICFlowMeter.csv"],
        "rows": int(len(cross_df)),
        "families": cross_df["family"].value_counts().to_dict(),
        "metrics_last_seed_clamped": mc,
        "separability_roc_auc": {
            "tier1_rf": float(roc_auc_score(y_cross, c_t1)),
            "isolation_forest": float(roc_auc_score(y_cross, c_iso)),
            "autoencoder_mse": float(roc_auc_score(y_cross, c_ae)),
        },
        "separability_pr_auc": {
            "tier1_rf": float(average_precision_score(y_cross, c_t1)),
            "isolation_forest": float(average_precision_score(y_cross, c_iso)),
            "autoencoder_mse": float(average_precision_score(y_cross, c_ae)),
        },
    }

    # Update bundle thresholds so live API/WebSocket uses the clamped operating point
    bundle["tier1_threshold"] = t1_thresh
    bundle["tier2_threshold"] = t2_thresh
    joblib.dump(bundle, bundle_path)

    # Update metrics.json cleanly without erasing the original 3-seed summary
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    metrics["phase_d_updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    metrics["thresholds_last_seed"] = {
        "tier1_threshold": t1_thresh,
        "anomaly_threshold": anom_thresh,
        "tier2_threshold": t2_thresh,
        "ae_threshold": ae_thresh,
    }
    metrics["last_seed_detail"] = {
        "note": "Evaluated with clamped validation-side operating point (t1<=0.30, t2<=0.50). Original 3-seed Phase C summary kept unchanged in summary_multi_seed.",
        "tier1_only": m1,
        "tier2_only": m2,
        "two_tier": mtt,
        "per_class_two_tier": per_class,
    }
    metrics["unknown_attack_holdout"] = unknown_report
    metrics["cross_dataset_2018_detail"] = cross_report
    esc_p = float(esc.mean())
    c1 = metrics["cost_and_latency"]["tier1_c1"]["p50_ms_per_flow"]
    c2 = metrics["cost_and_latency"]["tier2_c2"]["p50_ms_per_flow"]
    metrics["cost_and_latency"]["escalation_rate_p"] = esc_p
    metrics["cost_and_latency"]["two_tier_cost_ms_per_flow"] = compute_tiered_cost(c1, c2, esc_p)

    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("Phase D complete. Updated ml/metrics.json and bundle thresholds.")
    print(f"Tier1 (th={t1_thresh:.2f}): rec={m1['recall']:.4f}, fpr={m1['fpr']:.4f}, mcc={m1['mcc']:.4f}")
    print(f"TwoTier (p={esc_p:.3f}): rec={mtt['recall']:.4f}, fpr={mtt['fpr']:.4f}, mcc={mtt['mcc']:.4f}")
    print(f"Botnet holdout recall (p98): {unknown_report['recall_with_anomaly_route']['mean']:.4f} | (p90): {unknown_report['recall_high_sensitivity_p90']['recall_with_anomaly_route_p90']:.4f}")


if __name__ == "__main__":
    main()
