"""Train and evaluate the two-tier CloudShield IDS on real prepared data.

Architecture (conceptual prototype of the paper's Fig. 1):
- Tier 1 (fast screen): RandomForest (binary Attack vs Normal), threshold tuned
  on validation data for high recall (default target: >= 0.95).
- Anomaly escalation route: IsolationForest trained on NORMAL training traffic
  only. Escalates unusual flows to Tier 2 even if supervised Tier 1 calls them
  Normal — directly fixing the blind spot on unseen/zero-day attack families.
- Tier 2 (deep check):
    (a) HistGradientBoostingClassifier (or LightGBM if installed) for known
        attack family classification.
    (b) PyTorch Autoencoder trained on NORMAL training traffic only; flags
        high reconstruction error as suspicious/unknown attack.
- Explainability: SHAP values for top contributing features translated into a
  plain English sentence.
- Outputs:
    ml/models/* (trained artifacts for backend API)
    ml/metrics.json (single source of truth for all frontend charts/numbers)
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import time
import tracemalloc
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest, RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_recall_fscore_support,
    roc_curve,
)
from sklearn.preprocessing import RobustScaler


class ClippedLogScaler:
    """Train-fitted signed-log1p + quantile clipping + RobustScaler.

    Fixes the autoencoder MSE explosion caused by extreme CICFlowMeter rate
    outliers (e.g., Flow Bytes/s > 1e9) without leaking validation/test stats.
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
        return np.clip(np.nan_to_num(Xs, nan=0.0, posinf=self.clip_z, neginf=-self.clip_z), -self.clip_z, self.clip_z)

    def fit_transform(self, X: np.ndarray) -> np.ndarray:
        return self.fit(X).transform(X)

# Optional heavy libraries — gracefully detected with clear messages.
try:
    import torch
    import torch.nn as nn
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False


META_COLS = {"raw_label", "family", "is_attack", "source_file"}


def build_autoencoder(input_dim: int):
    """Simple symmetric PyTorch autoencoder trained on normal flows only."""
    if not HAS_TORCH:
        raise ImportError("PyTorch is required for the Tier 2 autoencoder. Install with: pip install torch")

    class FlowAutoencoder(nn.Module):
        def __init__(self, n_features: int):
            super().__init__()
            hidden1 = max(16, min(64, n_features // 2))
            bottleneck = max(8, min(16, n_features // 4))
            self.encoder = nn.Sequential(
                nn.Linear(n_features, hidden1),
                nn.ReLU(),
                nn.Linear(hidden1, bottleneck),
                nn.ReLU(),
            )
            self.decoder = nn.Sequential(
                nn.Linear(bottleneck, hidden1),
                nn.ReLU(),
                nn.Linear(hidden1, n_features),
            )

        def forward(self, x):
            return self.decoder(self.encoder(x))

    return FlowAutoencoder(input_dim)


def train_autoencoder(
    X_normal_scaled: np.ndarray,
    seed: int,
    epochs: int = 12,
    batch_size: int = 256,
):
    """Train autoencoder on scaled NORMAL training flows and return model."""
    torch.manual_seed(seed)
    model = build_autoencoder(X_normal_scaled.shape[1])
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.MSELoss()

    X_tensor = torch.tensor(X_normal_scaled, dtype=torch.float32)
    n = len(X_tensor)
    model.train()
    for _ in range(epochs):
        perm = torch.randperm(n)
        for i in range(0, n, batch_size):
            batch = X_tensor[perm[i : i + batch_size]]
            optimizer.zero_grad()
            recon = model(batch)
            loss = loss_fn(recon, batch)
            loss.backward()
            optimizer.step()
    model.eval()
    return model


def autoencoder_errors(model, X_scaled: np.ndarray) -> np.ndarray:
    """Compute per-flow mean squared reconstruction error."""
    with torch.no_grad():
        X_tensor = torch.tensor(X_scaled, dtype=torch.float32)
        recon = model(X_tensor)
        err = ((X_tensor - recon) ** 2).mean(dim=1).numpy()
    return err


def tune_threshold_for_recall(
    y_true: np.ndarray,
    scores: np.ndarray,
    target_recall: float = 0.95,
) -> float:
    """Find highest threshold on validation data that still achieves target_recall."""
    order = np.argsort(-scores)
    y_sorted = y_true[order]
    s_sorted = scores[order]
    total_pos = y_true.sum()
    if total_pos == 0:
        return 0.5
    cum_tp = np.cumsum(y_sorted)
    recalls = cum_tp / total_pos
    idx = np.searchsorted(recalls, target_recall, side="left")
    idx = min(idx, len(s_sorted) - 1)
    return float(s_sorted[idx])


def fpr_at_recall(
    y_true: np.ndarray,
    scores: np.ndarray,
    target_recall: float = 0.95,
) -> float:
    """Compute false-positive rate at the threshold achieving target_recall."""
    if len(np.unique(y_true)) < 2:
        return 0.0
    fpr, tpr, _ = roc_curve(y_true, scores)
    idx = np.searchsorted(tpr, target_recall, side="left")
    idx = min(idx, len(fpr) - 1)
    return float(fpr[idx])


def compute_tiered_cost(c1_ms: float, c2_ms: float, escalation_rate_p: float) -> float:
    """Paper cost formula: C = c1 + p * c2."""
    return float(c1_ms + escalation_rate_p * c2_ms)


def decide_escalation(
    tier1_scores: np.ndarray,
    tier1_threshold: float,
    anomaly_flags: np.ndarray,
    use_anomaly_route: bool = True,
) -> np.ndarray:
    """Return boolean mask of flows escalated to Tier 2."""
    sup_flag = tier1_scores >= tier1_threshold
    if use_anomaly_route:
        return sup_flag | anomaly_flags.astype(bool)
    return sup_flag


def format_plain_explanation(
    top_features: List[Tuple[str, float, float]],
    verdict: str,
) -> str:
    """Turn top SHAP (feature, value, contribution) pairs into plain English."""
    if not top_features:
        return f"Flagged as {verdict} based on combined network flow patterns."
    phrases = []
    for name, val, contrib in top_features[:3]:
        direction = "pushed toward alert" if contrib > 0 else "looked normal"
        phrases.append(f"{name} ({val:.2f}) {direction}")
    return f"Verdict: {verdict}. Main clues: " + "; ".join(phrases) + "."


def binary_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    scores: np.ndarray,
) -> Dict:
    """Compute imbalance-safe binary metrics (never accuracy alone)."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    prec, rec, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", zero_division=0
    )
    pr_auc = float(average_precision_score(y_true, scores)) if len(np.unique(y_true)) > 1 else 0.0
    return {
        "precision": float(prec),
        "recall": float(rec),
        "f1": float(f1),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "pr_auc": pr_auc,
        "mcc": float(matthews_corrcoef(y_true, y_pred)) if len(np.unique(y_true)) > 1 else 0.0,
        "fpr": float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0,
        "fnr": float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0,
        "fpr_at_95_recall": fpr_at_recall(y_true, scores, 0.95),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def benchmark_latency(fn, X_sample: np.ndarray, repeats: int = 5) -> Dict[str, float]:
    """Measure p50, p95 per-flow latency (ms) and throughput (flows/sec)."""
    per_flow_ms = []
    batch_rates = []
    # Warm-up
    fn(X_sample[: min(100, len(X_sample))])
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn(X_sample)
        elapsed = time.perf_counter() - t0
        if elapsed > 0:
            batch_rates.append(len(X_sample) / elapsed)
            per_flow_ms.append((elapsed * 1000.0) / max(1, len(X_sample)))
    return {
        "p50_ms_per_flow": float(np.percentile(per_flow_ms, 50)),
        "p95_ms_per_flow": float(np.percentile(per_flow_ms, 95)),
        "throughput_flows_per_sec": float(np.mean(batch_rates)),
    }


def aggregate_seeds(seed_results: List[Dict[str, float]]) -> Dict[str, Dict[str, float]]:
    """Compute mean and std across seeds for every numeric key."""
    keys = list(seed_results[0].keys())
    summary = {}
    for k in keys:
        vals = [r[k] for r in seed_results]
        summary[k] = {"mean": float(np.mean(vals)), "std": float(np.std(vals))}
    return summary


def run_training(
    processed_dir: Path,
    models_dir: Path,
    metrics_out: Path,
    seeds: List[int],
    tier1_target_recall: float,
    ae_epochs: int,
) -> Dict:
    """Train Tier 1, anomaly router, Tier 2, AE across multiple seeds and evaluate."""
    train_df = pd.read_csv(processed_dir / "train.csv")
    val_df = pd.read_csv(processed_dir / "val.csv")
    test_df = pd.read_csv(processed_dir / "test.csv")
    holdout_path = processed_dir / "unknown_holdout.csv"
    holdout_df = pd.read_csv(holdout_path) if holdout_path.exists() else train_df.iloc[0:0].copy()
    cross_path = processed_dir / "cross_test_2018.csv"
    cross_df = pd.read_csv(cross_path) if cross_path.exists() else None

    feature_cols = [c for c in train_df.columns if c not in META_COLS]
    X_train_raw = train_df[feature_cols].to_numpy(dtype=np.float32)
    y_train_bin = train_df["is_attack"].to_numpy(dtype=int)
    y_train_fam = train_df["family"].to_numpy()

    X_val_raw = val_df[feature_cols].to_numpy(dtype=np.float32)
    y_val_bin = val_df["is_attack"].to_numpy(dtype=int)

    X_test_raw = test_df[feature_cols].to_numpy(dtype=np.float32)
    y_test_bin = test_df["is_attack"].to_numpy(dtype=int)
    y_test_fam = test_df["family"].to_numpy()

    # Fit clipped log scaler on TRAIN data only (zero leakage, prevents AE explosion!)
    scaler = ClippedLogScaler()
    X_train = scaler.fit_transform(X_train_raw)
    X_val = scaler.transform(X_val_raw)
    X_test = scaler.transform(X_test_raw)

    normal_mask_train = y_train_bin == 0
    X_train_normal = X_train[normal_mask_train]
    normal_mask_val = y_val_bin == 0
    X_val_normal = X_val[normal_mask_val]

    tracemalloc.start()
    tier1_seed_metrics, tier2_seed_metrics, two_tier_seed_metrics = [], [], []
    holdout_without_route, holdout_with_route = [], []
    cross_seed_metrics = []
    final_bundle = None

    for seed in seeds:
        # Tier 1: Fast supervised screen (Random Forest)
        t1 = RandomForestClassifier(
            n_estimators=100,
            max_depth=16,
            class_weight="balanced_subsample",
            random_state=seed,
            n_jobs=-1,
        )
        t1.fit(X_train, y_train_bin)
        t1_val_scores = t1.predict_proba(X_val)[:, 1]
        t1_thresh = tune_threshold_for_recall(y_val_bin, t1_val_scores, tier1_target_recall)

        # Cheap anomaly escalation router (IsolationForest on NORMAL train only)
        iso = IsolationForest(
            n_estimators=60,
            contamination=0.02,
            random_state=seed,
            n_jobs=-1,
        )
        iso.fit(X_train_normal)
        val_anom_scores = -iso.score_samples(X_val_normal)
        anom_thresh = float(np.percentile(val_anom_scores, 98.0))

        # Tier 2: Stronger multi-class classifier + Autoencoder on NORMAL train only
        t2 = HistGradientBoostingClassifier(
            max_iter=150,
            max_depth=10,
            random_state=seed,
        )
        t2.fit(X_train, y_train_fam)
        t2_classes = list(t2.classes_)
        normal_idx = t2_classes.index("Normal") if "Normal" in t2_classes else 0

        ae_model = None
        ae_thresh = float("inf")
        if HAS_TORCH:
            ae_model = train_autoencoder(X_train_normal, seed=seed, epochs=ae_epochs)
            val_ae_err = autoencoder_errors(ae_model, X_val_normal)
            ae_thresh = float(np.percentile(val_ae_err, 98.5))

        def score_two_tier(X_arr: np.ndarray, use_anom_route: bool = True):
            s1 = t1.predict_proba(X_arr)[:, 1]
            anom_flag = (-iso.score_samples(X_arr)) >= anom_thresh
            esc_mask = decide_escalation(s1, t1_thresh, anom_flag, use_anom_route)

            s2_attack = np.zeros(len(X_arr), dtype=float)
            pred_fam = np.array(["Normal"] * len(X_arr), dtype=object)
            ae_flag = np.zeros(len(X_arr), dtype=bool)
            if esc_mask.any():
                X_esc = X_arr[esc_mask]
                probs = t2.predict_proba(X_esc)
                s2_attack[esc_mask] = 1.0 - probs[:, normal_idx]
                esc_preds = t2.classes_[np.argmax(probs, axis=1)].copy()
                if ae_model is not None:
                    err = autoencoder_errors(ae_model, X_esc)
                    esc_ae = err >= ae_thresh
                    ae_flag[esc_mask] = esc_ae
                    # Phase B fix: keep predicted family consistent with binary AE alert
                    esc_preds = np.where(esc_ae & (esc_preds == "Normal"), "UnknownAnomaly", esc_preds)
                pred_fam[esc_mask] = esc_preds
            final_pred = ((s2_attack >= 0.5) | ae_flag).astype(int)
            # Phase B fix: retain continuous Tier 1 ranking on un-escalated flows so PR-AUC / FPR@95% are meaningful
            final_score = np.where(
                esc_mask,
                np.maximum(s2_attack, ae_flag.astype(float) * 0.85),
                s1 * 0.49,
            )
            return final_pred, final_score, pred_fam, esc_mask, s1

        # Evaluate Tier 1 only
        t1_test_scores = t1.predict_proba(X_test)[:, 1]
        t1_test_pred = (t1_test_scores >= t1_thresh).astype(int)
        m1 = binary_metrics(y_test_bin, t1_test_pred, t1_test_scores)
        tier1_seed_metrics.append({k: m1[k] for k in ["precision", "recall", "f1", "macro_f1", "pr_auc", "mcc", "fpr", "fpr_at_95_recall"]})

        # Evaluate Tier 2 only (every flow goes through Tier 2)
        t2_probs = t2.predict_proba(X_test)
        t2_test_scores = 1.0 - t2_probs[:, normal_idx]
        t2_test_pred = (t2_test_scores >= 0.5).astype(int)
        m2 = binary_metrics(y_test_bin, t2_test_pred, t2_test_scores)
        tier2_seed_metrics.append({k: m2[k] for k in ["precision", "recall", "f1", "macro_f1", "pr_auc", "mcc", "fpr", "fpr_at_95_recall"]})

        # Evaluate Two-Tier pipeline
        tt_pred, tt_score, tt_fam, esc_mask, _ = score_two_tier(X_test, use_anom_route=True)
        mtt = binary_metrics(y_test_bin, tt_pred, tt_score)
        escalation_p = float(esc_mask.mean())
        two_tier_seed_metrics.append(
            {
                **{k: mtt[k] for k in ["precision", "recall", "f1", "macro_f1", "pr_auc", "mcc", "fpr", "fpr_at_95_recall"]},
                "escalation_rate_p": escalation_p,
            }
        )

        # Held-out ("Unknown") attack family recall: WITHOUT vs WITH anomaly route
        if len(holdout_df) > 0:
            X_hold = scaler.transform(holdout_df[feature_cols].to_numpy(dtype=np.float32))
            p_wo, _, _, _, _ = score_two_tier(X_hold, use_anom_route=False)
            p_w, _, _, _, _ = score_two_tier(X_hold, use_anom_route=True)
            holdout_without_route.append(float(p_wo.mean()))
            holdout_with_route.append(float(p_w.mean()))

        # Cross-dataset CSE-CIC-IDS2018 test
        if cross_df is not None and len(cross_df) > 0:
            X_cross = scaler.transform(cross_df[feature_cols].to_numpy(dtype=np.float32))
            y_cross_bin = cross_df["is_attack"].to_numpy(dtype=int)
            c_pred, c_score, _, _, _ = score_two_tier(X_cross, use_anom_route=True)
            mc = binary_metrics(y_cross_bin, c_pred, c_score)
            cross_seed_metrics.append({k: mc[k] for k in ["precision", "recall", "f1", "macro_f1", "pr_auc", "mcc", "fpr"]})

        # Keep last seed bundle for deployment + latency measurement
        final_bundle = (t1, t1_thresh, iso, anom_thresh, t2, ae_model, ae_thresh, m1, m2, mtt, tt_fam, esc_mask)

    _, peak_mem_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    t1, t1_thresh, iso, anom_thresh, t2, ae_model, ae_thresh, m1, m2, mtt, tt_fam, esc_mask = final_bundle

    # Latency benchmarks on test slice
    bench_X = X_test[: min(5000, len(X_test))]
    lat_t1 = benchmark_latency(lambda x: t1.predict_proba(x), bench_X)
    lat_t2 = benchmark_latency(lambda x: t2.predict_proba(x), bench_X)
    esc_p = float(esc_mask.mean())
    cost_c = compute_tiered_cost(lat_t1["p50_ms_per_flow"], lat_t2["p50_ms_per_flow"], esc_p)

    # Per-class precision & recall on test set (two-tier)
    labels = sorted(set(y_test_fam) | set(tt_fam))
    pc_p, pc_r, pc_f, pc_s = precision_recall_fscore_support(
        y_test_fam, tt_fam, labels=labels, zero_division=0
    )
    per_class = {
        lbl: {"precision": float(p), "recall": float(r), "f1": float(f), "support": int(s)}
        for lbl, p, r, f, s in zip(labels, pc_p, pc_r, pc_f, pc_s)
    }

    # Save trained models
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "scaler": scaler,
            "feature_columns": feature_cols,
            "tier1_rf": t1,
            "tier1_threshold": t1_thresh,
            "iso_forest": iso,
            "anomaly_threshold": anom_thresh,
            "tier2_hgb": t2,
            "ae_threshold": ae_thresh,
            "has_autoencoder": ae_model is not None,
        },
        models_dir / "cloudshield_bundle.joblib",
    )
    if ae_model is not None and HAS_TORCH:
        torch.save(ae_model.state_dict(), models_dir / "tier2_autoencoder.pt")

    metrics = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "seeds": seeds,
        "tier1_target_recall": tier1_target_recall,
        "hardware": {
            "platform": platform.platform(),
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
            "peak_python_memory_mb": round(peak_mem_bytes / (1024 * 1024), 2),
        },
        "models_used": {
            "tier1": "RandomForestClassifier (100 trees, max_depth=16)",
            "anomaly_router": "IsolationForest (60 trees, normal train only)",
            "tier2_supervised": "HistGradientBoostingClassifier (150 iter, max_depth=10)",
            "tier2_autoencoder": f"PyTorch FlowAutoencoder ({ae_epochs} epochs, normal train only)" if ae_model else "disabled (torch not installed)",
            "shap_available": HAS_SHAP,
        },
        "summary_multi_seed": {
            "tier1_only": aggregate_seeds(tier1_seed_metrics),
            "tier2_only": aggregate_seeds(tier2_seed_metrics),
            "two_tier": aggregate_seeds(two_tier_seed_metrics),
        },
        "last_seed_detail": {
            "tier1_only": m1,
            "tier2_only": m2,
            "two_tier": mtt,
            "per_class_two_tier": per_class,
        },
        "unknown_attack_holdout": {
            "rows": int(len(holdout_df)),
            "recall_without_anomaly_route": aggregate_seeds([{"recall": v} for v in holdout_without_route])["recall"] if holdout_without_route else None,
            "recall_with_anomaly_route": aggregate_seeds([{"recall": v} for v in holdout_with_route])["recall"] if holdout_with_route else None,
        },
        "cross_dataset_2018": aggregate_seeds(cross_seed_metrics) if cross_seed_metrics else None,
        "cost_and_latency": {
            "tier1_c1": lat_t1,
            "tier2_c2": lat_t2,
            "escalation_rate_p": esc_p,
            "cost_formula": "C = c1 + p * c2",
            "two_tier_cost_ms_per_flow": cost_c,
        },
    }
    metrics_out.parent.mkdir(parents=True, exist_ok=True)
    with open(metrics_out, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and evaluate two-tier CloudShield IDS.")
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--models-dir", type=Path, default=Path("ml/models"))
    parser.add_argument("--metrics-out", type=Path, default=Path("ml/metrics.json"))
    parser.add_argument("--seeds", type=int, nargs="+", default=[42, 100, 2026])
    parser.add_argument("--tier1-target-recall", type=float, default=0.95)
    parser.add_argument("--ae-epochs", type=int, default=12)
    args = parser.parse_args()

    if not (args.processed_dir / "train.csv").exists():
        raise FileNotFoundError(
            f"Prepared data not found in {args.processed_dir}. "
            "Download real datasets (ml/download_instructions.md) and run ml/prepare_data.py first."
        )
    metrics = run_training(
        processed_dir=args.processed_dir,
        models_dir=args.models_dir,
        metrics_out=args.metrics_out,
        seeds=args.seeds,
        tier1_target_recall=args.tier1_target_recall,
        ae_epochs=args.ae_epochs,
    )
    print(f"Saved real metrics to {args.metrics_out}")
    print(json.dumps(metrics["cost_and_latency"], indent=2))


if __name__ == "__main__":
    main()
