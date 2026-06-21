# 🛡️ FraudShield — Real-Time AI-Powered Fraud Detection System

A production-ready, full-stack fintech application that detects fraudulent financial transactions in real time using machine learning, behavioral analytics, and event-driven architecture.

![Architecture](https://img.shields.io/badge/architecture-microservices-blue) ![Python](https://img.shields.io/badge/python-3.11-blue) ![React](https://img.shields.io/badge/react-18-61dafb) ![License](https://img.shields.io/badge/license-MIT-green)

---

## ✨ Features

- **Real-time transaction processing** via REST API + Kafka event streaming
- **Ensemble ML fraud detection**: Isolation Forest + Autoencoder, with a 0–100 fraud probability score and Safe/Suspicious/Fraud classification
- **Explainable AI** via SHAP — every flagged transaction shows *why*
- **Behavioral analytics**: spending profiles, transaction velocity, geolocation anomalies, impossible-travel detection, device fingerprinting, merchant risk scoring
- **Live dashboard**: real-time transaction feed (WebSocket), fraud alerts panel, risk analytics, transaction investigation screen, user risk profiles
- **AI Fraud Investigation Assistant**: chat interface that explains flagged transactions, summarizes suspicious activity, and generates investigation reports
- **RBAC authentication** (JWT) with analyst/admin/viewer roles
- **Dockerized** end-to-end with health checks, structured logging, and a Kafka UI

---

## 🏗️ Architecture

```
                                   ┌──────────────┐
                                   │   Frontend    │
                                   │ React + TS    │
                                   │ (port 3000)   │
                                   └───────┬───────┘
                                           │ REST + WebSocket
                                           ▼
┌──────────────┐   publish    ┌──────────────────┐   consume    ┌──────────────┐
│   FastAPI     │─────────────▶│   Apache Kafka    │─────────────▶│ Kafka Worker │
│  (port 8000)  │              │  3 topics, 3 part. │              │  (consumer)  │
└──────┬────────┘              └──────────────────┘              └──────┬───────┘
       │                                                                  │
       │            ┌─────────────────┐         ┌──────────────┐        │
       ├───────────▶│  Fraud ML Engine │◀────────│ SHAP Explain  │◀──────┤
       │            │ IsoForest + AE   │         └──────────────┘        │
       │            └─────────────────┘                                  │
       │                                                                  │
       ▼                                                                  ▼
┌──────────────┐                                                  ┌──────────────┐
│ PostgreSQL    │◀─────────────────────────────────────────────────│    Redis      │
│ (persistence) │                                                  │ (cache + vel.)│
└──────────────┘                                                  └──────────────┘
```

**Why this design?**
- The API processes transactions **synchronously** (for immediate response to the caller) **and** publishes to Kafka (for async consumers — fraud ops dashboards, downstream systems, audit pipelines) — giving you both low-latency responses and durable event streaming.
- Redis caches behavioral profiles (5 min TTL) and tracks transaction velocity using atomic counters with sliding TTL windows — critical for sub-50ms fraud scoring under load.
- PostgreSQL is the system of record for transactions, predictions, alerts, and audit logs.

---

## 📂 Project Structure

```
fraud-detection/
├── backend/                   # FastAPI application
│   ├── app/
│   │   ├── main.py            # App entrypoint, middleware, router registration
│   │   ├── core/               # config, auth (JWT/RBAC), logging
│   │   ├── db/                  # SQLAlchemy models, async session, Redis client
│   │   ├── ml/                  # Fraud detection engine (IsoForest + AE + SHAP)
│   │   ├── services/           # Business logic: transaction & behavioral services
│   │   ├── kafka/               # Producer + consumer worker
│   │   ├── schemas/             # Pydantic request/response models
│   │   └── api/routes/         # transactions, predict, alerts, analytics, users, auth, ws
│   ├── requirements.txt
│   └── Dockerfile
├── ml-pipeline/                # Standalone ML training pipeline
│   ├── train.py                 # Trains IsoForest + Autoencoder, saves to /models
│   └── Dockerfile
├── frontend/                   # React + TypeScript dashboard
│   └── src/
│       ├── pages/               # Dashboard, Alerts, Investigation, Analytics, UserProfiles, Assistant, Login
│       ├── components/          # Sidebar, StatCard, RiskBadge, charts, alerts panel, live feed
│       ├── services/api.ts      # Axios client with JWT interceptor
│       ├── hooks/useWebSocket.ts# Live transaction feed hook
│       └── types/               # Shared TypeScript interfaces
├── docker/postgres/init.sql    # Full DB schema (8 tables + views + seed data)
├── scripts/
│   ├── setup.sh                  # One-shot setup: infra → topics → train → start
│   ├── generate_test_transactions.py
│   └── sample_transactions.json
├── docker-compose.yml
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (for running scripts locally, optional)

### 1. Clone and configure

```bash
cd fraud-detection
cp .env.example .env
# Edit .env if you want custom passwords/secrets
```

### 2. One-shot setup (recommended)

```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

This will:
1. Start PostgreSQL, Redis, Zookeeper, Kafka, Kafka UI
2. Create the 3 Kafka topics
3. Train the ML models (Isolation Forest + Autoencoder) on a synthetic credit-card-fraud-style dataset and save them to a shared Docker volume
4. Start the backend API, Kafka consumer worker, and frontend

### 3. Manual setup (step by step)

```bash
# Start infrastructure
docker compose up -d postgres redis zookeeper kafka kafka-ui

# Wait ~15s for healthchecks, then create topics
docker exec fraud_kafka kafka-topics --create --if-not-exists \
  --topic transactions.raw --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1
docker exec fraud_kafka kafka-topics --create --if-not-exists \
  --topic transactions.predictions --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1
docker exec fraud_kafka kafka-topics --create --if-not-exists \
  --topic fraud.alerts --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1

# Train ML models
docker compose --profile training run --rm ml-trainer

# Start application services
docker compose up -d backend worker frontend
```

### 4. Access the system

| Service | URL | Notes |
|---|---|---|
| Dashboard | http://localhost:3000 | `admin@frauddetect.io` / `admin123` |
| API Docs (Swagger) | http://localhost:8000/docs | Interactive API explorer |
| API Docs (ReDoc) | http://localhost:8000/redoc | |
| Kafka UI | http://localhost:8080 | Inspect topics/messages |

### 5. Generate test traffic

```bash
pip install requests
python scripts/generate_test_transactions.py --count 50 --api-url http://localhost:8000
```

Watch the dashboard light up with live transactions and fraud alerts in real time.

---

## 🧠 ML Training Pipeline

The training pipeline (`ml-pipeline/train.py`) is **dataset-pluggable**. By default it generates a synthetic dataset shaped like the Kaggle Credit Card Fraud dataset (normal vs. fraud distributions across amount, velocity, geo-anomaly, merchant/customer risk, etc.) so the system works out-of-the-box with zero external downloads.

**To use the real Kaggle Credit Card Fraud dataset instead:**

1. Download `creditcard.csv` from [Kaggle](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud)
2. Place it in `ml-pipeline/data/creditcard.csv`
3. Modify `generate_synthetic_dataset()` in `train.py` to load and feature-engineer from the CSV instead (the `Time`/`V1`-`V28`/`Amount`/`Class` columns map naturally onto the engine's feature pipeline — adapt `FEATURE_COLUMNS` extraction accordingly)
4. Re-run: `docker compose --profile training run --rm ml-trainer`

**What gets trained:**
- **Isolation Forest** (200 estimators, 4% contamination) — unsupervised anomaly detection trained only on normal transactions
- **Autoencoder** (sklearn `MLPRegressor`, 32→16→8→16→32 bottleneck) — reconstruction-error-based anomaly scoring
- **StandardScaler** — feature normalization, persisted alongside models
- **Score range metadata** — the Isolation Forest's `score_samples()` range observed during training, persisted to `metadata.json` so live single-transaction inference can be normalized into a meaningful [0,1] anomaly score (critical — without this, a lone sample has no reference range to scale against)

Models are saved to a shared Docker volume (`ml_models`) so both the API and the Kafka worker can load them.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/login` | Get JWT access token |
| `GET` | `/auth/me` | Current user info |
| `POST` | `/transactions` | Submit transaction → real-time fraud scoring + persistence + Kafka publish |
| `GET` | `/transactions` | List transactions (filterable by risk_level, status) |
| `GET` | `/transactions/{id}` | Full transaction detail incl. SHAP values, risk factors |
| `POST` | `/predict` | Stateless fraud scoring (no persistence) — for pre-auth checks |
| `GET` | `/alerts` | List fraud alerts (filterable by status, severity) |
| `GET` | `/alerts/{id}` | Alert detail |
| `PATCH` | `/alerts/{id}` | Update alert status (analyst/admin only) |
| `GET` | `/analytics` | Summary stats: fraud rate, volumes, open alerts |
| `GET` | `/analytics/timeseries` | Hourly transaction/fraud volume (last 24h) |
| `GET` | `/analytics/risk-distribution` | Safe/Suspicious/Fraud counts |
| `GET` | `/users/{customer_id}/risk-profile` | Behavioral profile: velocity, avg spend, typical countries |
| `WS` | `/ws/transactions` | Live transaction + alert feed |

Full interactive documentation: **http://localhost:8000/docs**

### Example: Submit a transaction

```bash
curl -X POST http://localhost:8000/transactions \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "CUST-0001",
    "merchant_id": "MCH004",
    "amount": 8999.00,
    "currency": "USD",
    "country": "RUS",
    "city": "Moscow",
    "latitude": 55.7558,
    "longitude": 37.6173,
    "device_fingerprint": "dev-unknown-999"
  }'
```

Response:
```json
{
  "transaction_id": "a1b2c3d4-...",
  "risk_level": "fraud",
  "risk_score": 96.4,
  "confidence": 0.93,
  "risk_factors": [
    {"factor": "amount", "weight": 0.31, "direction": "increases_risk"},
    {"factor": "is_new_country", "weight": 0.22, "direction": "increases_risk"},
    {"factor": "merchant_risk_score", "weight": 0.18, "direction": "increases_risk"}
  ],
  "alert_id": "e5f6...",
  "inference_time_ms": 31.4
}
```

---

## 🗄️ Database Schema

8 core tables (see `docker/postgres/init.sql` for full DDL):

| Table | Purpose |
|---|---|
| `system_users` | Analysts/admins with RBAC roles |
| `customers` | Transaction-originating users |
| `merchants` | Merchant registry with computed risk scores |
| `devices` | Device fingerprints, trust status |
| `transactions` | Core transaction records |
| `user_profiles` | Behavioral profiles (avg spend, velocity, typical geo/merchants) |
| `model_predictions` | ML scores, SHAP values, risk factors per transaction |
| `fraud_alerts` | Generated alerts with investigation workflow (open → investigating → resolved/false_positive) |
| `audit_logs` | System action audit trail |
| `prediction_feedback` | Analyst feedback for model retraining |

---

## 🔐 Authentication & RBAC

- JWT bearer tokens (24h expiry by default)
- Roles: `viewer` (read-only), `analyst` (can update alerts), `admin` (full access)
- Default seeded admin: `admin@frauddetect.io` / `admin123` — **change this in production**

---

## ⚙️ Configuration

Key environment variables (see `.env.example` and `backend/.env.example`):

| Variable | Default | Description |
|---|---|---|
| `FRAUD_THRESHOLD_SUSPICIOUS` | 0.4 | Ensemble score above which a transaction is "suspicious" |
| `FRAUD_THRESHOLD_FRAUD` | 0.7 | Ensemble score above which a transaction is "fraud" |
| `MAX_VELOCITY_1H` / `_24H` | 10 / 50 | Velocity thresholds used in behavioral scoring |
| `MAX_TRAVEL_SPEED_KMH` | 900 | Impossible-travel threshold (commercial airline speed) |
| `REDIS_CACHE_TTL` | 3600s | Profile cache TTL |

---

## 🧪 Testing

```bash
# Generate 50 transactions (15% simulated fraud patterns)
python scripts/generate_test_transactions.py --count 50 --fraud-ratio 0.15

# Or load the static sample set
cat scripts/sample_transactions.json
```

`scripts/sample_transactions.json` includes hand-crafted examples demonstrating:
- Normal purchases
- Impossible travel (same customer, San Francisco → Moscow in 10 minutes)
- High-risk merchant + large amount
- Velocity-based fraud (rapid repeated transactions)

---

## 🛠️ Local Development (without Docker)

**Backend:**
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# Ensure Postgres/Redis/Kafka are running (e.g. via docker compose up -d postgres redis kafka)
uvicorn app.main:app --reload
```

**Kafka worker:**
```bash
cd backend
python -m app.kafka.consumer
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev   # http://localhost:5173
```

**ML training:**
```bash
cd ml-pipeline
pip install -r requirements.txt
python train.py   # outputs to ./models
```

---

## 📈 Production Considerations

- **Model versioning**: `metadata.json` tracks `model_version`; extend with a model registry (MLflow, S3-backed versioning) for safe rollouts
- **Autoencoder**: the included `MLPRegressor`-based autoencoder is a lightweight stand-in. For higher-fidelity anomaly detection, swap in a PyTorch autoencoder (the engine's `predict()` interface only requires `.predict(X) -> X_reconstructed`)
- **Kafka partitioning**: topics are created with 3 partitions; scale based on throughput needs and consumer parallelism
- **Secrets**: replace default passwords/`SECRET_KEY` in `.env` before any non-local deployment
- **Horizontal scaling**: the `worker` service can be scaled (`docker compose up -d --scale worker=3`) since consumers share `KAFKA_GROUP_ID`

---

## 📄 License

MIT
