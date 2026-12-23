"""Pydantic validation schemas for CloudShield API."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class TenantOut(BaseModel):
    id: str
    name: str
    simulated: bool = True
    service_model: Literal["IaaS", "PaaS", "SaaS"]
    threshold: float = Field(ge=0.05, le=0.95)
    shadow_mode: bool = True


class TenantThresholdUpdate(BaseModel):
    threshold: float = Field(ge=0.05, le=0.95)
    shadow_mode: Optional[bool] = None


class AlertFeedbackIn(BaseModel):
    verdict: Literal["correct", "false_alarm"]
    note: Optional[str] = Field(default=None, max_length=300)


class AlertOut(BaseModel):
    id: int
    created_at: str
    tenant_id: str
    true_label: str
    predicted_family: str
    tier_reached: Literal["tier1", "tier2", "anomaly_route"]
    tier1_score: float
    tier2_score: Optional[float]
    anomaly_flag: bool
    shadow_mode: bool
    mitre_id: Optional[str]
    mitre_name: Optional[str]
    explanation: str
    features: Dict[str, float]
    feedback: Optional[str] = None
    feedback_note: Optional[str] = None


class SystemStatus(BaseModel):
    status: str
    model_loaded: bool
    metrics_available: bool
    replay_pool_available: bool
    replay_pool_rows: int
    traffic_source: str = "Replay of recorded benchmark dataset flows (not live cloud traffic)"
    tenants_simulated: bool = True


class UploadSummary(BaseModel):
    filename: str
    rows_received: int
    rows_scored: int
    model_loaded: bool
    message: str
    predictions: List[Dict[str, Any]] = []
