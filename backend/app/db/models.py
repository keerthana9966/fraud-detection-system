"""SQLAlchemy ORM models for all database tables."""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Boolean, Integer, Text,
    ForeignKey, Enum as SAEnum, DateTime, Numeric, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, INET
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.session import Base


def gen_uuid():
    return str(uuid.uuid4())


# ─── SystemUser ───────────────────────────────────────────────
class SystemUser(Base):
    __tablename__ = "system_users"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(SAEnum("analyst", "admin", "viewer", name="user_role"), default="viewer")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ─── Customer ────────────────────────────────────────────────
class Customer(Base):
    __tablename__ = "customers"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    external_id = Column(String(255), unique=True, nullable=False)
    email = Column(String(255))
    phone = Column(String(50))
    country = Column(String(3))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    is_flagged = Column(Boolean, default=False)
    risk_score = Column(Float, default=0.0)

    transactions = relationship("Transaction", back_populates="customer")
    profile = relationship("UserProfile", back_populates="customer", uselist=False)


# ─── Merchant ────────────────────────────────────────────────
class Merchant(Base):
    __tablename__ = "merchants"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    external_id = Column(String(255), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    category = Column(String(100))
    country = Column(String(3))
    risk_score = Column(Float, default=0.0)
    transaction_count = Column(Integer, default=0)
    fraud_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ─── Device ──────────────────────────────────────────────────
class Device(Base):
    __tablename__ = "devices"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    fingerprint = Column(String(255), unique=True, nullable=False)
    customer_id = Column(UUID(as_uuid=False), ForeignKey("customers.id", ondelete="SET NULL"))
    device_type = Column(String(50))
    os = Column(String(50))
    browser = Column(String(50))
    ip_address = Column(INET)
    country = Column(String(3))
    is_trusted = Column(Boolean, default=False)
    fraud_count = Column(Integer, default=0)
    last_seen = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ─── Transaction ─────────────────────────────────────────────
class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    external_id = Column(String(255), unique=True, nullable=False)
    customer_id = Column(UUID(as_uuid=False), ForeignKey("customers.id", ondelete="SET NULL"))
    merchant_id = Column(UUID(as_uuid=False), ForeignKey("merchants.id", ondelete="SET NULL"))
    device_id = Column(UUID(as_uuid=False), ForeignKey("devices.id", ondelete="SET NULL"))
    amount = Column(Numeric(15, 2), nullable=False)
    currency = Column(String(3), default="USD")
    status = Column(SAEnum("pending", "completed", "blocked", "flagged", name="transaction_status"), default="pending")
    risk_level = Column(SAEnum("safe", "suspicious", "fraud", name="risk_level"), default="safe")
    risk_score = Column(Float, default=0.0)
    ip_address = Column(INET)
    latitude = Column(Float)
    longitude = Column(Float)
    country = Column(String(3))
    city = Column(String(100))
    metadata_ = Column("metadata", JSONB, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))

    customer = relationship("Customer", back_populates="transactions")
    merchant = relationship("Merchant")
    device = relationship("Device")
    prediction = relationship("ModelPrediction", back_populates="transaction", uselist=False)
    alert = relationship("FraudAlert", back_populates="transaction", uselist=False)


# ─── UserProfile ─────────────────────────────────────────────
class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    customer_id = Column(UUID(as_uuid=False), ForeignKey("customers.id", ondelete="CASCADE"), unique=True)
    avg_transaction_amount = Column(Float, default=0.0)
    max_transaction_amount = Column(Float, default=0.0)
    typical_merchants = Column(JSONB, default=[])
    typical_countries = Column(JSONB, default=[])
    typical_hours = Column(JSONB, default={})
    transaction_velocity_1h = Column(Integer, default=0)
    transaction_velocity_24h = Column(Integer, default=0)
    total_transactions = Column(Integer, default=0)
    total_fraud_count = Column(Integer, default=0)
    last_transaction_at = Column(DateTime(timezone=True))
    last_location = Column(JSONB, default={})
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    customer = relationship("Customer", back_populates="profile")


# ─── ModelPrediction ─────────────────────────────────────────
class ModelPrediction(Base):
    __tablename__ = "model_predictions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    transaction_id = Column(UUID(as_uuid=False), ForeignKey("transactions.id", ondelete="CASCADE"), unique=True)
    isolation_forest_score = Column(Float)
    autoencoder_score = Column(Float)
    ensemble_score = Column(Float)
    risk_level = Column(SAEnum("safe", "suspicious", "fraud", name="risk_level"))
    confidence = Column(Float)
    shap_values = Column(JSONB, default={})
    risk_factors = Column(JSONB, default=[])
    feature_vector = Column(JSONB, default={})
    model_version = Column(String(50))
    inference_time_ms = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    transaction = relationship("Transaction", back_populates="prediction")


# ─── FraudAlert ──────────────────────────────────────────────
class FraudAlert(Base):
    __tablename__ = "fraud_alerts"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    transaction_id = Column(UUID(as_uuid=False), ForeignKey("transactions.id", ondelete="CASCADE"))
    customer_id = Column(UUID(as_uuid=False), ForeignKey("customers.id", ondelete="SET NULL"))
    alert_type = Column(String(100), nullable=False)
    severity = Column(SAEnum("safe", "suspicious", "fraud", name="risk_level"), nullable=False)
    status = Column(SAEnum("open", "investigating", "resolved", "false_positive", name="alert_status"), default="open")
    title = Column(String(255), nullable=False)
    description = Column(Text)
    reasons = Column(JSONB, default=[])
    assigned_to = Column(UUID(as_uuid=False), ForeignKey("system_users.id", ondelete="SET NULL"))
    resolved_by = Column(UUID(as_uuid=False), ForeignKey("system_users.id", ondelete="SET NULL"))
    resolved_at = Column(DateTime(timezone=True))
    resolution_notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    transaction = relationship("Transaction", back_populates="alert")


# ─── AuditLog ────────────────────────────────────────────────
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id = Column(UUID(as_uuid=False), ForeignKey("system_users.id", ondelete="SET NULL"))
    action = Column(String(100), nullable=False)
    resource_type = Column(String(100))
    resource_id = Column(UUID(as_uuid=False))
    details = Column(JSONB, default={})
    ip_address = Column(INET)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ─── PredictionFeedback ──────────────────────────────────────
class PredictionFeedback(Base):
    __tablename__ = "prediction_feedback"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    transaction_id = Column(UUID(as_uuid=False), ForeignKey("transactions.id", ondelete="CASCADE"))
    prediction_id = Column(UUID(as_uuid=False), ForeignKey("model_predictions.id", ondelete="CASCADE"))
    analyst_id = Column(UUID(as_uuid=False), ForeignKey("system_users.id", ondelete="SET NULL"))
    is_fraud = Column(Boolean, nullable=False)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
