#!/usr/bin/env bash
# ============================================================
# Fraud Detection System - One-shot Setup Script
# ============================================================
set -e

echo "🛡️  Fraud Detection System - Setup"
echo "===================================="

# ── 1. Environment file ──────────────────────────────────────
if [ ! -f .env ]; then
  echo "📝 Creating .env from template..."
  cp .env.example .env
fi

# ── 2. Start infrastructure ──────────────────────────────────
echo "🐳 Starting Docker infrastructure (Postgres, Redis, Kafka)..."
docker compose up -d postgres redis zookeeper kafka kafka-ui

echo "⏳ Waiting for services to become healthy..."
sleep 15

# ── 3. Create Kafka topics ───────────────────────────────────
echo "📬 Creating Kafka topics..."
docker exec fraud_kafka kafka-topics --create --if-not-exists \
  --topic transactions.raw --bootstrap-server localhost:9092 \
  --partitions 3 --replication-factor 1

docker exec fraud_kafka kafka-topics --create --if-not-exists \
  --topic transactions.predictions --bootstrap-server localhost:9092 \
  --partitions 3 --replication-factor 1

docker exec fraud_kafka kafka-topics --create --if-not-exists \
  --topic fraud.alerts --bootstrap-server localhost:9092 \
  --partitions 3 --replication-factor 1

# ── 4. Train ML models ───────────────────────────────────────
echo "🧠 Training fraud detection models (Isolation Forest + Autoencoder)..."
docker compose --profile training run --rm ml-trainer

# ── 5. Start backend + worker + frontend ─────────────────────
echo "🚀 Starting backend API, Kafka worker, and frontend..."
docker compose up -d backend worker frontend

echo ""
echo "✅ Setup complete!"
echo ""
echo "   📊 Dashboard:    http://localhost:3000"
echo "   🔌 API Docs:     http://localhost:8000/docs"
echo "   📬 Kafka UI:     http://localhost:8080"
echo ""
echo "   Default login:   admin@frauddetect.io / admin123"
echo ""
echo "   Send test transactions:"
echo "   python scripts/generate_test_transactions.py --count 50"
echo ""
