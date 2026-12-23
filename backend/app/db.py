"""SQLite persistence for simulated tenants, alerts, and analyst feedback."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_DB_PATH = Path(os.getenv("CLOUDSHIELD_DB_PATH", "backend/cloudshield.db"))

SEED_TENANTS = [
    ("tenant-a", "Tenant A — FinTech Corp (Simulated)", "IaaS", 0.35, 1),
    ("tenant-b", "Tenant B — E-Health Clinic (Simulated)", "PaaS", 0.45, 1),
    ("tenant-c", "Tenant C — SaaS Retail (Simulated)", "SaaS", 0.55, 1),
]


def _connect(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create tables and seed the 3 simulated tenants if empty."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tenants (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                service_model TEXT NOT NULL,
                threshold REAL NOT NULL,
                shadow_mode INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                true_label TEXT NOT NULL,
                predicted_family TEXT NOT NULL,
                tier_reached TEXT NOT NULL,
                tier1_score REAL NOT NULL,
                tier2_score REAL,
                anomaly_flag INTEGER NOT NULL,
                shadow_mode INTEGER NOT NULL,
                mitre_id TEXT,
                mitre_name TEXT,
                explanation TEXT NOT NULL,
                features_json TEXT NOT NULL,
                feedback TEXT,
                feedback_note TEXT,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id)
            )
            """
        )
        existing = conn.execute("SELECT COUNT(*) FROM tenants").fetchone()[0]
        if existing == 0:
            conn.executemany(
                "INSERT INTO tenants (id, name, service_model, threshold, shadow_mode) VALUES (?, ?, ?, ?, ?)",
                SEED_TENANTS,
            )
        conn.commit()


def list_tenants(db_path: Path = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM tenants ORDER BY id").fetchall()
    return [
        {
            "id": r["id"],
            "name": r["name"],
            "simulated": True,
            "service_model": r["service_model"],
            "threshold": float(r["threshold"]),
            "shadow_mode": bool(r["shadow_mode"]),
        }
        for r in rows
    ]


def update_tenant(
    tenant_id: str,
    threshold: float,
    shadow_mode: Optional[bool] = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> Optional[Dict[str, Any]]:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,)).fetchone()
        if row is None:
            return None
        new_shadow = int(shadow_mode) if shadow_mode is not None else row["shadow_mode"]
        conn.execute(
            "UPDATE tenants SET threshold = ?, shadow_mode = ? WHERE id = ?",
            (float(threshold), new_shadow, tenant_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,)).fetchone()
    return {
        "id": updated["id"],
        "name": updated["name"],
        "simulated": True,
        "service_model": updated["service_model"],
        "threshold": float(updated["threshold"]),
        "shadow_mode": bool(updated["shadow_mode"]),
    }


def insert_alert(payload: Dict[str, Any], db_path: Path = DEFAULT_DB_PATH) -> Dict[str, Any]:
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO alerts (
                created_at, tenant_id, true_label, predicted_family, tier_reached,
                tier1_score, tier2_score, anomaly_flag, shadow_mode,
                mitre_id, mitre_name, explanation, features_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                created_at,
                payload["tenant_id"],
                payload["true_label"],
                payload["predicted_family"],
                payload["tier_reached"],
                float(payload["tier1_score"]),
                float(payload["tier2_score"]) if payload.get("tier2_score") is not None else None,
                int(bool(payload.get("anomaly_flag", False))),
                int(bool(payload.get("shadow_mode", True))),
                payload.get("mitre_id"),
                payload.get("mitre_name"),
                payload["explanation"],
                json.dumps(payload.get("features", {})),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM alerts WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _row_to_alert(row)


def list_alerts(limit: int = 100, db_path: Path = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (int(limit),)
        ).fetchall()
    return [_row_to_alert(r) for r in rows]


def save_feedback(
    alert_id: int,
    verdict: str,
    note: Optional[str] = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> Optional[Dict[str, Any]]:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT id FROM alerts WHERE id = ?", (alert_id,)).fetchone()
        if row is None:
            return None
        conn.execute(
            "UPDATE alerts SET feedback = ?, feedback_note = ? WHERE id = ?",
            (verdict, note, alert_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,)).fetchone()
    return _row_to_alert(updated)


def _row_to_alert(r: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": r["id"],
        "created_at": r["created_at"],
        "tenant_id": r["tenant_id"],
        "true_label": r["true_label"],
        "predicted_family": r["predicted_family"],
        "tier_reached": r["tier_reached"],
        "tier1_score": float(r["tier1_score"]),
        "tier2_score": float(r["tier2_score"]) if r["tier2_score"] is not None else None,
        "anomaly_flag": bool(r["anomaly_flag"]),
        "shadow_mode": bool(r["shadow_mode"]),
        "mitre_id": r["mitre_id"],
        "mitre_name": r["mitre_name"],
        "explanation": r["explanation"],
        "features": json.loads(r["features_json"]),
        "feedback": r["feedback"],
        "feedback_note": r["feedback_note"],
    }
