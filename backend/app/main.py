"""CloudShield FastAPI backend: REST API, SQLite alerts, CSV check, WS replay."""

from __future__ import annotations

import asyncio
import csv
import io
import json
import logging
import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Deque, Dict, List

from fastapi import FastAPI, File, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from backend.app.db import init_db, insert_alert, list_alerts, list_tenants, save_feedback, update_tenant
from backend.app.detector import CloudShieldDetector
from backend.app.paper_data import PAPER_DATA
from backend.app.schemas import (
    AlertFeedbackIn,
    AlertOut,
    SystemStatus,
    TenantOut,
    TenantThresholdUpdate,
    UploadSummary,
)

# Structured JSON logging
logging.basicConfig(level=logging.INFO, format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":%(message)s}')
logger = logging.getLogger("cloudshield")

METRICS_PATH = Path(os.getenv("CLOUDSHIELD_METRICS_PATH", "ml/metrics.json"))
REPLAY_POOL_PATH = Path(os.getenv("CLOUDSHIELD_REPLAY_PATH", "data/processed/replay_pool.json"))
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(2 * 1024 * 1024)))  # 2 MB
RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "120"))

ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]

app = FastAPI(title="CloudShield API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)

detector = CloudShieldDetector()
_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    detector.load()
    logger.info(json.dumps({"event": "startup", "model_loaded": detector.is_loaded}))


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    bucket = _rate_buckets[client_ip]
    while bucket and now - bucket[0] > 60.0:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_PER_MIN:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again shortly.")
    bucket.append(now)
    return await call_next(request)


def _load_replay_pool() -> List[Dict]:
    if not REPLAY_POOL_PATH.exists():
        return []
    return json.loads(REPLAY_POOL_PATH.read_text(encoding="utf-8"))


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": detector.is_loaded}


@app.get("/api/status", response_model=SystemStatus)
def api_status():
    pool = _load_replay_pool()
    return SystemStatus(
        status="ready" if detector.is_loaded else "awaiting_real_training",
        model_loaded=detector.is_loaded,
        metrics_available=METRICS_PATH.exists(),
        replay_pool_available=len(pool) > 0,
        replay_pool_rows=len(pool),
    )


@app.get("/api/metrics")
def api_metrics():
    if not METRICS_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="ml/metrics.json not generated yet. Download datasets and run ml/prepare_data.py + ml/train_evaluate.py.",
        )
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


@app.get("/api/paper")
def api_paper():
    return PAPER_DATA


@app.get("/api/tenants", response_model=List[TenantOut])
def api_list_tenants():
    return list_tenants()


@app.patch("/api/tenants/{tenant_id}", response_model=TenantOut)
def api_update_tenant(tenant_id: str, body: TenantThresholdUpdate):
    updated = update_tenant(tenant_id, body.threshold, body.shadow_mode)
    if updated is None:
        raise HTTPException(status_code=404, detail="Tenant not found.")
    return updated


@app.get("/api/alerts", response_model=List[AlertOut])
def api_list_alerts(limit: int = 100):
    limit = max(1, min(limit, 500))
    return list_alerts(limit=limit)


@app.post("/api/alerts/{alert_id}/feedback", response_model=AlertOut)
def api_alert_feedback(alert_id: int, body: AlertFeedbackIn):
    updated = save_feedback(alert_id, body.verdict, body.note)
    if updated is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return updated


@app.get("/api/sample-csv", response_class=PlainTextResponse)
def api_sample_csv():
    cols = detector.feature_columns or [
        "Destination Port",
        "Flow Duration",
        "Total Fwd Packets",
        "Total Backward Packets",
        "Flow Packets/s",
        "Packet Length Mean",
    ]
    header = ",".join(cols)
    zeros = ",".join(["0"] * len(cols))
    return f"{header}\n{zeros}\n"


@app.post("/api/upload-csv", response_model=UploadSummary)
async def api_upload_csv(file: UploadFile = File(...)):
    name = (file.filename or "").lower()
    if not name.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted. Never upload model or pickle files.")
    raw = await file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File exceeds max size of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")

    try:
        text = raw.decode("utf-8")
        reader = csv.DictReader(io.StringIO(text))
        rows = list(reader)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid UTF-8 CSV format.")

    if not rows:
        raise HTTPException(status_code=400, detail="CSV contains no data rows.")
    if len(rows) > 500:
        rows = rows[:500]

    if not detector.is_loaded:
        return UploadSummary(
            filename=file.filename or "upload.csv",
            rows_received=len(rows),
            rows_scored=0,
            model_loaded=False,
            message="CSV validated, but no trained model is loaded yet. Run Phase 1 & Phase 2 scripts on real data to score.",
            predictions=[],
        )

    preds = []
    for i, row in enumerate(rows):
        numeric = {}
        for k, v in row.items():
            try:
                numeric[str(k).strip()] = float(v)
            except (TypeError, ValueError):
                continue
        res = detector.score_flow(numeric)
        preds.append({"row": i + 1, **res})

    return UploadSummary(
        filename=file.filename or "upload.csv",
        rows_received=len(rows),
        rows_scored=len(preds),
        model_loaded=True,
        message="Scored using trained two-tier model.",
        predictions=preds,
    )


@app.websocket("/ws/replay")
async def ws_replay(websocket: WebSocket):
    await websocket.accept()
    pool = _load_replay_pool()
    if not pool:
        await websocket.send_json(
            {
                "type": "status",
                "status": "awaiting_dataset",
                "message": "No replay_pool.json found yet. Download CICIDS2017 CSVs and run ml/prepare_data.py.",
            }
        )
        await websocket.close()
        return

    tenants = list_tenants() or [{"id": "tenant-a", "threshold": 0.35, "shadow_mode": True}]
    idx = 0
    delay_map = {"slow": 1.5, "normal": 0.8, "fast": 0.25}
    current_delay = delay_map["normal"]
    try:
        while True:
            # Optional non-blocking control message: {"family": "DDoS", "tenant_id": "tenant-a", "speed": "fast"}
            requested_family = None
            tenant = tenants[idx % len(tenants)]
            try:
                msg = await asyncio.wait_for(websocket.receive_json(), timeout=0.05)
                requested_family = msg.get("family")
                if msg.get("speed") in delay_map:
                    current_delay = delay_map[msg["speed"]]
                if msg.get("tenant_id"):
                    for t in tenants:
                        if t["id"] == msg["tenant_id"]:
                            tenant = t
                            break
            except asyncio.TimeoutError:
                pass

            if requested_family:
                lookup_fam = "Botnet" if requested_family.lower() == "unknown" else requested_family
                candidates = [r for r in pool if r.get("family", "").lower() == lookup_fam.lower()]
                row = candidates[idx % len(candidates)] if candidates else pool[idx % len(pool)]
            else:
                row = pool[idx % len(pool)]
            idx += 1

            meta_keys = {"raw_label", "family", "is_attack", "source_file"}
            features = {k: float(v) for k, v in row.items() if k not in meta_keys and isinstance(v, (int, float))}

            if detector.is_loaded:
                result = detector.score_flow(features, tenant_threshold=tenant["threshold"])
            else:
                result = {
                    "is_alert": False,
                    "predicted_family": "Unscored (no trained model)",
                    "tier_reached": "tier1",
                    "tier1_score": 0.0,
                    "tier2_score": None,
                    "anomaly_flag": False,
                    "mitre_id": None,
                    "mitre_name": None,
                    "explanation": "Real dataset row replayed. Train model in Phase 2 for live scoring.",
                }

            event = {
                "type": "flow",
                "source": "replay_dataset",
                "tenant_id": tenant["id"],
                "shadow_mode": tenant["shadow_mode"],
                "true_label": row.get("family", "Unknown"),
                "source_file": row.get("source_file", ""),
                "features": dict(list(features.items())[:12]),
                **result,
            }

            if result["is_alert"]:
                saved = insert_alert(
                    {
                        "tenant_id": tenant["id"],
                        "true_label": event["true_label"],
                        "predicted_family": result["predicted_family"],
                        "tier_reached": result["tier_reached"],
                        "tier1_score": result["tier1_score"],
                        "tier2_score": result["tier2_score"],
                        "anomaly_flag": result["anomaly_flag"],
                        "shadow_mode": tenant["shadow_mode"],
                        "mitre_id": result.get("mitre_id"),
                        "mitre_name": result.get("mitre_name"),
                        "explanation": result["explanation"],
                        "features": event["features"],
                    }
                )
                event["alert_id"] = saved["id"]

            await websocket.send_json(event)
            await asyncio.sleep(current_delay)
    except WebSocketDisconnect:
        return
