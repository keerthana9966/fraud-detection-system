# API Documentation

Base URL: `http://localhost:8000`

Interactive docs available at `/docs` (Swagger UI) and `/redoc`.

All endpoints except `/auth/login` and `/health` require a JWT bearer token:
```
Authorization: Bearer <access_token>
```

---

## Authentication

### `POST /auth/login`
Authenticate and receive a JWT.

**Request:**
```json
{ "email": "admin@frauddetect.io", "password": "admin123" }
```

**Response `200`:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

### `GET /auth/me`
Returns the authenticated user's profile.

---

## Transactions

### `POST /transactions`
Submit a transaction for real-time fraud scoring. Synchronously processes the transaction (resolves customer/merchant/device, runs the ML engine, persists results, creates an alert if needed) **and** publishes the raw event to the `transactions.raw` Kafka topic for async consumers.

**Request:**
```json
{
  "transaction_id": "TXN-001",
  "customer_id": "CUST-0001",
  "merchant_id": "MCH001",
  "amount": 45.99,
  "currency": "USD",
  "ip_address": "192.168.1.10",
  "latitude": 37.7749,
  "longitude": -122.4194,
  "country": "USA",
  "city": "San Francisco",
  "device_fingerprint": "dev-001",
  "customer_email": "user@example.com",
  "metadata": { "channel": "web" }
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `customer_id` | string | ✅ | External customer ID; auto-creates customer if new |
| `merchant_id` | string | ✅ | External merchant ID |
| `amount` | float | ✅ | Must be > 0 |
| `currency` | string | — | Default `USD` |
| `transaction_id` | string | — | Auto-generated UUID if omitted |
| `latitude`/`longitude` | float | — | Used for geo-anomaly / impossible travel detection |
| `device_fingerprint` | string | — | Used for device trust scoring |

**Response `201`:**
```json
{
  "transaction_id": "uuid",
  "external_id": "TXN-001",
  "amount": 45.99,
  "currency": "USD",
  "status": "completed",
  "risk_level": "safe",
  "risk_score": 12.3,
  "confidence": 0.21,
  "risk_factors": [],
  "alert_id": null,
  "processed_at": "2026-06-19T10:00:00Z",
  "inference_time_ms": 28.4
}
```

### `GET /transactions`
List transactions. Query params: `limit` (≤200), `offset`, `risk_level`, `status`.

### `GET /transactions/{id}`
Full detail including SHAP values, customer/merchant context, model metadata. Accepts either the internal UUID or the `external_id`.

---

## Predictions

### `POST /predict`
Stateless fraud scoring — same input as `POST /transactions`, but **does not persist** anything. Useful for pre-authorization checks.

**Response `200`:**
```json
{
  "risk_level": "fraud",
  "risk_score": 96.4,
  "confidence": 0.93,
  "isolation_forest_score": 0.97,
  "autoencoder_score": 0.94,
  "ensemble_score": 0.964,
  "shap_values": { "amount": 0.31, "is_new_country": 0.22, "...": "..." },
  "risk_factors": [
    { "factor": "amount", "weight": 0.31, "direction": "increases_risk", "value": 8999.0 }
  ],
  "feature_vector": { "...": "..." },
  "model_version": "1.0.0",
  "inference_time_ms": 31.4
}
```

---

## Alerts

### `GET /alerts`
Query params: `status` (`open`/`investigating`/`resolved`/`false_positive`), `severity` (`safe`/`suspicious`/`fraud`), `limit`, `offset`.

### `GET /alerts/{id}`
Single alert detail.

### `PATCH /alerts/{id}`  *(analyst/admin only)*
```json
{ "status": "resolved", "resolution_notes": "Confirmed legitimate with customer via phone." }
```

---

## Analytics

### `GET /analytics`
```json
{
  "total_transactions": 1250,
  "fraud_count": 38,
  "suspicious_count": 94,
  "safe_count": 1118,
  "fraud_rate": 3.04,
  "total_amount": 158230.50,
  "blocked_amount": 9120.00,
  "avg_risk_score": 18.7,
  "alerts_open": 12,
  "model_accuracy": null
}
```

### `GET /analytics/timeseries`
Hourly buckets for the last 24h: `[{ "timestamp", "count", "fraud_count", "avg_risk_score" }, ...]`

### `GET /analytics/risk-distribution`
`{ "safe": 1118, "suspicious": 94, "fraud": 38 }`

---

## Users / Risk Profiles

### `GET /users/{customer_id}/risk-profile`
Accepts internal UUID or external customer ID.

```json
{
  "customer_id": "CUST-0001",
  "risk_score": 0.05,
  "is_flagged": false,
  "total_transactions": 47,
  "fraud_count": 0,
  "avg_amount": 62.30,
  "max_amount": 410.00,
  "velocity_1h": 1,
  "velocity_24h": 4,
  "typical_countries": ["USA"],
  "last_transaction_at": "2026-06-19T09:45:00Z"
}
```

---

## WebSocket

### `WS /ws/transactions`
Live feed. Messages:
```json
{ "type": "transaction", "data": { "...transaction event..." } }
{ "type": "alert", "data": { "...alert event..." } }
{ "type": "ping" }
```

---

## Error Format

```json
{ "detail": "Human-readable error message" }
```

| Status | Meaning |
|---|---|
| 401 | Missing/invalid/expired JWT |
| 403 | Insufficient role (RBAC) |
| 404 | Resource not found |
| 422 | Validation error (Pydantic) |
| 500 | Internal server error (logged with structlog) |
