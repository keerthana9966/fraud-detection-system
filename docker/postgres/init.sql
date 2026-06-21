-- ============================================================
-- Fraud Detection System - Database Schema
-- ============================================================

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ─── ENUMS ───────────────────────────────────────────────────
CREATE TYPE risk_level AS ENUM ('safe', 'suspicious', 'fraud');
CREATE TYPE transaction_status AS ENUM ('pending', 'completed', 'blocked', 'flagged');
CREATE TYPE alert_status AS ENUM ('open', 'investigating', 'resolved', 'false_positive');
CREATE TYPE user_role AS ENUM ('analyst', 'admin', 'viewer');

-- ─── USERS (system users / analysts) ────────────────────────
CREATE TABLE system_users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role user_role DEFAULT 'viewer',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── CUSTOMERS (transaction users) ───────────────────────────
CREATE TABLE customers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    external_id VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    country VARCHAR(3),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    is_flagged BOOLEAN DEFAULT false,
    risk_score FLOAT DEFAULT 0.0
);

-- ─── MERCHANTS ───────────────────────────────────────────────
CREATE TABLE merchants (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    external_id VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    country VARCHAR(3),
    risk_score FLOAT DEFAULT 0.0,
    transaction_count INTEGER DEFAULT 0,
    fraud_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── DEVICES ─────────────────────────────────────────────────
CREATE TABLE devices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    fingerprint VARCHAR(255) UNIQUE NOT NULL,
    customer_id UUID REFERENCES customers(id) ON DELETE SET NULL,
    device_type VARCHAR(50),
    os VARCHAR(50),
    browser VARCHAR(50),
    ip_address INET,
    country VARCHAR(3),
    is_trusted BOOLEAN DEFAULT false,
    fraud_count INTEGER DEFAULT 0,
    last_seen TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── TRANSACTIONS ─────────────────────────────────────────────
CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    external_id VARCHAR(255) UNIQUE NOT NULL,
    customer_id UUID REFERENCES customers(id) ON DELETE SET NULL,
    merchant_id UUID REFERENCES merchants(id) ON DELETE SET NULL,
    device_id UUID REFERENCES devices(id) ON DELETE SET NULL,
    amount DECIMAL(15, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    status transaction_status DEFAULT 'pending',
    risk_level risk_level DEFAULT 'safe',
    risk_score FLOAT DEFAULT 0.0,
    ip_address INET,
    latitude FLOAT,
    longitude FLOAT,
    country VARCHAR(3),
    city VARCHAR(100),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);

CREATE INDEX idx_transactions_customer_id ON transactions(customer_id);
CREATE INDEX idx_transactions_created_at ON transactions(created_at DESC);
CREATE INDEX idx_transactions_risk_level ON transactions(risk_level);
CREATE INDEX idx_transactions_status ON transactions(status);

-- ─── USER BEHAVIORAL PROFILES ────────────────────────────────
CREATE TABLE user_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id UUID UNIQUE REFERENCES customers(id) ON DELETE CASCADE,
    avg_transaction_amount FLOAT DEFAULT 0.0,
    max_transaction_amount FLOAT DEFAULT 0.0,
    typical_merchants JSONB DEFAULT '[]',
    typical_countries JSONB DEFAULT '[]',
    typical_hours JSONB DEFAULT '{}',
    transaction_velocity_1h INTEGER DEFAULT 0,
    transaction_velocity_24h INTEGER DEFAULT 0,
    total_transactions INTEGER DEFAULT 0,
    total_fraud_count INTEGER DEFAULT 0,
    last_transaction_at TIMESTAMPTZ,
    last_location JSONB DEFAULT '{}',
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── MODEL PREDICTIONS ───────────────────────────────────────
CREATE TABLE model_predictions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    transaction_id UUID UNIQUE REFERENCES transactions(id) ON DELETE CASCADE,
    isolation_forest_score FLOAT,
    autoencoder_score FLOAT,
    ensemble_score FLOAT,
    risk_level risk_level,
    confidence FLOAT,
    shap_values JSONB DEFAULT '{}',
    risk_factors JSONB DEFAULT '[]',
    feature_vector JSONB DEFAULT '{}',
    model_version VARCHAR(50),
    inference_time_ms FLOAT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── FRAUD ALERTS ────────────────────────────────────────────
CREATE TABLE fraud_alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    transaction_id UUID REFERENCES transactions(id) ON DELETE CASCADE,
    customer_id UUID REFERENCES customers(id) ON DELETE SET NULL,
    alert_type VARCHAR(100) NOT NULL,
    severity risk_level NOT NULL,
    status alert_status DEFAULT 'open',
    title VARCHAR(255) NOT NULL,
    description TEXT,
    reasons JSONB DEFAULT '[]',
    assigned_to UUID REFERENCES system_users(id) ON DELETE SET NULL,
    resolved_by UUID REFERENCES system_users(id) ON DELETE SET NULL,
    resolved_at TIMESTAMPTZ,
    resolution_notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_alerts_status ON fraud_alerts(status);
CREATE INDEX idx_alerts_severity ON fraud_alerts(severity);
CREATE INDEX idx_alerts_created_at ON fraud_alerts(created_at DESC);

-- ─── AUDIT LOGS ──────────────────────────────────────────────
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES system_users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100),
    resource_id UUID,
    details JSONB DEFAULT '{}',
    ip_address INET,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);

-- ─── FEEDBACK ────────────────────────────────────────────────
CREATE TABLE prediction_feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    transaction_id UUID REFERENCES transactions(id) ON DELETE CASCADE,
    prediction_id UUID REFERENCES model_predictions(id) ON DELETE CASCADE,
    analyst_id UUID REFERENCES system_users(id) ON DELETE SET NULL,
    is_fraud BOOLEAN NOT NULL,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ─── SEED: Default Admin User ─────────────────────────────────
INSERT INTO system_users (email, hashed_password, full_name, role)
VALUES (
    'admin@frauddetect.io',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBNh/jTMYkEaS2', -- "admin123"
    'System Administrator',
    'admin'
);

-- ─── SEED: Sample Merchants ───────────────────────────────────
INSERT INTO merchants (external_id, name, category, country) VALUES
('MCH001', 'Amazon', 'e-commerce', 'USA'),
('MCH002', 'Walmart', 'retail', 'USA'),
('MCH003', 'Shell Gas', 'fuel', 'USA'),
('MCH004', 'Suspicious Crypto Exchange', 'crypto', 'RUS'),
('MCH005', 'Netflix', 'streaming', 'USA');

-- ─── VIEWS ───────────────────────────────────────────────────
CREATE OR REPLACE VIEW transaction_summary AS
SELECT
    t.id,
    t.external_id,
    t.amount,
    t.currency,
    t.status,
    t.risk_level,
    t.risk_score,
    t.created_at,
    c.external_id AS customer_external_id,
    m.name AS merchant_name,
    m.category AS merchant_category,
    mp.confidence,
    mp.risk_factors
FROM transactions t
LEFT JOIN customers c ON t.customer_id = c.id
LEFT JOIN merchants m ON t.merchant_id = m.id
LEFT JOIN model_predictions mp ON t.id = mp.transaction_id;
