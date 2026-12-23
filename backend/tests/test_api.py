"""API and SQLite tests for CloudShield Phase 3."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.app import db
from backend.app.main import app


def _setup_temp_db(tmp_path: Path):
    test_db = tmp_path / "test_cloudshield.db"
    db.DEFAULT_DB_PATH = test_db
    db.init_db(test_db)
    return test_db


def test_health_and_status(tmp_path):
    _setup_temp_db(tmp_path)
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    s = client.get("/api/status")
    assert s.status_code == 200
    assert s.json()["tenants_simulated"] is True
    assert "not live cloud traffic" in s.json()["traffic_source"]


def test_metrics_honestly_404_when_untrained(tmp_path):
    _setup_temp_db(tmp_path)
    client = TestClient(app)
    if not Path("ml/metrics.json").exists():
        r = client.get("/api/metrics")
        assert r.status_code == 404
        assert "not generated yet" in r.json()["detail"]


def test_paper_data_preserves_unverified_marks():
    client = TestClient(app)
    r = client.get("/api/paper")
    assert r.status_code == 200
    data = r.json()
    assert data["corpus_summary"]["unique_studies"] == 96
    assert sum(y["count"] for y in data["studies_by_year"]) == 96
    rows = data["table_3_reported_results"]["rows"]
    assert any("†" in row["ref"] for row in rows)
    assert any(row["result"] == "Not confirmed" for row in rows)
    assert data["worked_example"]["tp"] == 40
    assert data["worked_example"]["mcc"] == 0.715


def test_tenants_update_and_alert_feedback(tmp_path):
    test_db = _setup_temp_db(tmp_path)
    # Re-bind db module functions to temp path for this test
    orig_list = db.list_tenants
    client = TestClient(app)

    tenants = db.list_tenants(test_db)
    assert len(tenants) == 3
    updated = db.update_tenant("tenant-a", 0.25, True, db_path=test_db)
    assert updated["threshold"] == 0.25

    alert = db.insert_alert(
        {
            "tenant_id": "tenant-a",
            "true_label": "DDoS",
            "predicted_family": "DDoS",
            "tier_reached": "tier2",
            "tier1_score": 0.91,
            "tier2_score": 0.97,
            "anomaly_flag": False,
            "shadow_mode": True,
            "mitre_id": "T1498",
            "mitre_name": "Network Denial of Service",
            "explanation": "High packet rate pushed toward alert.",
            "features": {"Flow Packets/s": 12000.0},
        },
        db_path=test_db,
    )
    fb = db.save_feedback(alert["id"], "correct", "Verified DDoS spike", db_path=test_db)
    assert fb["feedback"] == "correct"
    assert fb["feedback_note"] == "Verified DDoS spike"
    assert orig_list is not None


def test_upload_rejects_pickle_and_non_csv(tmp_path):
    _setup_temp_db(tmp_path)
    client = TestClient(app)
    r = client.post(
        "/api/upload-csv",
        files={"file": ("evil_model.pkl", b"not a csv", "application/octet-stream")},
    )
    assert r.status_code == 400
    assert "pickle" in r.json()["detail"].lower()


def test_upload_valid_csv_honest_when_untrained(tmp_path):
    _setup_temp_db(tmp_path)
    client = TestClient(app)
    csv_bytes = b"Destination Port,Flow Duration\n80,1200\n443,800\n"
    r = client.post(
        "/api/upload-csv",
        files={"file": ("sample.csv", csv_bytes, "text/csv")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["rows_received"] == 2
    assert body["rows_scored"] == 0 or body["model_loaded"] is True


def test_websocket_replay_honest_when_no_pool(tmp_path):
    _setup_temp_db(tmp_path)
    with TestClient(app) as client:
        with client.websocket_connect("/ws/replay") as ws:
            msg = ws.receive_json()
            assert msg["type"] in {"status", "flow"}
            if msg["type"] == "status":
                assert msg["status"] == "awaiting_dataset"
