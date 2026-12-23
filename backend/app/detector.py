"""Runtime loader and inference wrapper for the real CloudShield models.

Honesty rule: If trained artifacts do not exist on disk yet, `model_loaded` is
False and scoring refuses to invent fake probabilities.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

try:
    import joblib
    HAS_JOBLIB = True
except ImportError:
    HAS_JOBLIB = False

try:
    import torch
    from ml.train_evaluate import autoencoder_errors, build_autoencoder
    HAS_TORCH = True
except Exception:
    HAS_TORCH = False

try:
    import shap
    HAS_SHAP = True
except Exception:
    HAS_SHAP = False

from ml.scalers import ClippedLogScaler  # noqa: F401 (needed for joblib unpickling)
from ml.train_evaluate import format_plain_explanation


class CloudShieldDetector:
    """Wraps Tier 1 RF, IsolationForest anomaly router, Tier 2 HGB + AE."""

    def __init__(
        self,
        bundle_path: Path = Path("ml/models/cloudshield_bundle.joblib"),
        ae_path: Path = Path("ml/models/tier2_autoencoder.pt"),
        mitre_path: Path = Path("ml/mitre_mapping.json"),
    ) -> None:
        self.bundle_path = bundle_path
        self.ae_path = ae_path
        self.mitre_path = mitre_path
        self.mitre_map: Dict[str, Any] = {}
        self.bundle: Optional[Dict[str, Any]] = None
        self.ae_model = None
        self._shap_explainer = None
        self.load()

    def load(self) -> None:
        if self.mitre_path.exists():
            self.mitre_map = json.loads(self.mitre_path.read_text(encoding="utf-8"))
        if HAS_JOBLIB and self.bundle_path.exists():
            self.bundle = joblib.load(self.bundle_path)
            if (
                HAS_TORCH
                and self.bundle.get("has_autoencoder")
                and self.ae_path.exists()
            ):
                n_feat = len(self.bundle["feature_columns"])
                model = build_autoencoder(n_feat)
                model.load_state_dict(torch.load(self.ae_path, map_location="cpu"))
                model.eval()
                self.ae_model = model

    @property
    def is_loaded(self) -> bool:
        return self.bundle is not None

    @property
    def feature_columns(self) -> List[str]:
        return list(self.bundle["feature_columns"]) if self.bundle else []

    def score_flow(
        self,
        raw_features: Dict[str, float],
        tenant_threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Run a single flow through Tier 1 -> Anomaly Route -> Tier 2."""
        if not self.is_loaded or self.bundle is None:
            raise RuntimeError("No trained model loaded. Run ml/prepare_data.py and ml/train_evaluate.py first.")

        cols = self.bundle["feature_columns"]
        vec = np.array([[float(raw_features.get(c, 0.0)) for c in cols]], dtype=np.float32)
        vec_scaled = self.bundle["scaler"].transform(vec)

        t1 = self.bundle["tier1_rf"]
        t1_thresh = float(tenant_threshold) if tenant_threshold is not None else float(self.bundle["tier1_threshold"])
        t1_score = float(t1.predict_proba(vec_scaled)[0, 1])

        iso = self.bundle["iso_forest"]
        anom_score = float(-iso.score_samples(vec_scaled)[0])
        anom_flag = anom_score >= float(self.bundle["anomaly_threshold"])

        escalated_by_t1 = t1_score >= t1_thresh
        escalated = escalated_by_t1 or anom_flag

        tier_reached = "tier1"
        t2_score = None
        pred_family = "Normal"
        ae_flag = False
        top_features = []

        if escalated:
            tier_reached = "tier2" if escalated_by_t1 else "anomaly_route"
            t2 = self.bundle["tier2_hgb"]
            probs = t2.predict_proba(vec_scaled)[0]
            classes = list(t2.classes_)
            normal_idx = classes.index("Normal") if "Normal" in classes else 0
            t2_score = float(1.0 - probs[normal_idx])
            pred_family = str(classes[int(np.argmax(probs))])

            if self.ae_model is not None:
                err = float(autoencoder_errors(self.ae_model, vec_scaled)[0])
                ae_flag = err >= float(self.bundle["ae_threshold"])
                if ae_flag and pred_family == "Normal":
                    pred_family = "UnknownAnomaly"

            # Real SHAP TreeExplainer on Tier 1 RF (lazy-init once); fallback to scaled deviation
            explanation_method = "scaled_deviation_fallback"
            if HAS_SHAP:
                try:
                    if self._shap_explainer is None:
                        self._shap_explainer = shap.TreeExplainer(t1)
                    sv = self._shap_explainer.shap_values(vec_scaled)
                    # Handle both list-of-arrays (class 0/1) and 3D ndarray (n, feat, classes)
                    if isinstance(sv, list):
                        contrib = np.asarray(sv[1])[0]
                    elif getattr(sv, "ndim", 0) == 3:
                        contrib = sv[0, :, 1]
                    else:
                        contrib = np.asarray(sv)[0]
                    top_idx = np.argsort(-np.abs(contrib))[:3]
                    for idx in top_idx:
                        name = cols[int(idx)]
                        top_features.append((name, float(raw_features.get(name, 0.0)), float(contrib[int(idx)])))
                    explanation_method = "shap_tree_explainer"
                except Exception:
                    top_features = []
            if not top_features:
                abs_vals = np.abs(vec_scaled[0])
                top_idx = np.argsort(-abs_vals)[:3]
                for idx in top_idx:
                    name = cols[int(idx)]
                    top_features.append((name, float(raw_features.get(name, 0.0)), float(vec_scaled[0, idx])))

            t2_thresh = float(self.bundle.get("tier2_threshold", 0.5))
            is_alert = (t2_score >= t2_thresh) or ae_flag or (pred_family != "Normal")

        mitre = self.mitre_map.get(pred_family, {})
        explanation = format_plain_explanation(top_features, pred_family)
        if not escalated:
            is_alert = False
            explanation_method = "tier1_screen_pass"

        return {
            "is_alert": bool(is_alert),
            "predicted_family": pred_family,
            "tier_reached": tier_reached,
            "tier1_score": t1_score,
            "tier2_score": t2_score,
            "anomaly_flag": bool(anom_flag),
            "ae_flag": bool(ae_flag),
            "mitre_id": mitre.get("technique_id"),
            "mitre_name": mitre.get("technique_name"),
            "mitre_url": mitre.get("url"),
            "explanation": explanation,
            "explanation_method": explanation_method,
            "top_features": [
                {"name": n, "value": v, "contribution": c} for n, v, c in top_features
            ],
        }
