"""Pydantic v2 schemas for all API request/response models."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
from enum import Enum


# ─── Enums ───────────────────────────────────────────────────
class RiskLevel(str, Enum):
    safe = "safe"
    suspicious = "suspicious"
    fraud = "fraud"


class TransactionStatus(str, Enum):
    pending = "pending"
    completed = "completed"
    blocked = "blocked"
    flagged = "flagged"


class AlertStatus(str, Enum):
    open = "open"
    investigating = "investigating"
    resolved = "resolved"
    false_positive = "false_positive"


# ─── Auth ─────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str

    class Config:
        from_attributes = True


# ─── Transaction ─────────────────────────────────────────────
class TransactionCreate(BaseModel):
    transaction_id: Optional[str] = None
    customer_id: str = Field(..., description="External customer ID")
    merchant_id: str = Field(..., description="External merchant ID")
    amount: float = Field(..., gt=0, description="Transaction amount")
    currency: str = Field(default="USD", max_length=3)
    ip_address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    country: Optional[str] = None
    city: Optional[str] = None
    device_fingerprint: Optional[str] = None
    customer_email: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be positive")
        return round(v, 2)


class TransactionResponse(BaseModel):
    transaction_id: str
    external_id: str
    amount: float
    currency: str
    status: str
    risk_level: str
    risk_score: float
    confidence: float
    risk_factors: List[Dict]
    alert_id: Optional[str]
    processed_at: str
    inference_time_ms: float

    class Config:
        from_attributes = True


class TransactionDetail(BaseModel):
    id: str
    external_id: str
    amount: float
    currency: str
    status: str
    risk_level: str
    risk_score: float
    ip_address: Optional[str]
    country: Optional[str]
    city: Optional[str]
    created_at: datetime
    processed_at: Optional[datetime]
    prediction: Optional[Dict] = None
    customer: Optional[Dict] = None
    merchant: Optional[Dict] = None

    class Config:
        from_attributes = True


# ─── Prediction ──────────────────────────────────────────────
class PredictRequest(TransactionCreate):
    """Predict-only (does not persist transaction)."""
    pass


class PredictResponse(BaseModel):
    risk_level: str
    risk_score: float
    confidence: float
    isolation_forest_score: float
    autoencoder_score: float
    ensemble_score: float
    shap_values: Dict
    risk_factors: List[Dict]
    feature_vector: Dict
    model_version: str
    inference_time_ms: float


# ─── Alerts ──────────────────────────────────────────────────
class AlertResponse(BaseModel):
    id: str
    transaction_id: str
    alert_type: str
    severity: str
    status: str
    title: str
    description: Optional[str]
    reasons: List[Dict]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AlertUpdate(BaseModel):
    status: AlertStatus
    resolution_notes: Optional[str] = None


# ─── Analytics ────────────────────────────────────────────────
class AnalyticsSummary(BaseModel):
    total_transactions: int
    fraud_count: int
    suspicious_count: int
    safe_count: int
    fraud_rate: float
    total_amount: float
    blocked_amount: float
    avg_risk_score: float
    alerts_open: int
    model_accuracy: Optional[float]


class RiskDistribution(BaseModel):
    safe: int
    suspicious: int
    fraud: int


class TimeSeriesPoint(BaseModel):
    timestamp: str
    count: int
    fraud_count: int
    avg_risk_score: float


# ─── User Risk Profile ────────────────────────────────────────
class UserRiskProfile(BaseModel):
    customer_id: str
    risk_score: float
    is_flagged: bool
    total_transactions: int
    fraud_count: int
    avg_amount: float
    max_amount: float
    velocity_1h: int
    velocity_24h: int
    typical_countries: List[str]
    last_transaction_at: Optional[datetime]


# ─── Feedback ────────────────────────────────────────────────
class FeedbackCreate(BaseModel):
    transaction_id: str
    is_fraud: bool
    notes: Optional[str] = None
