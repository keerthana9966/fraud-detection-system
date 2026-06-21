"""
Test Transaction Generator
Sends sample transactions (normal + fraudulent patterns) to the API
to demonstrate the fraud detection system end-to-end.

Usage:
    python scripts/generate_test_transactions.py --count 50 --api-url http://localhost:8000
"""
import argparse
import json
import random
import time
import uuid
from datetime import datetime

import requests

MERCHANTS = ["MCH001", "MCH002", "MCH003", "MCH004", "MCH005"]
COUNTRIES_NORMAL = ["USA", "GBR", "CAN", "DEU"]
COUNTRIES_RISKY = ["RUS", "NGA", "PRK", "IRN"]
CUSTOMERS = [f"CUST-{i:04d}" for i in range(1, 21)]


def random_normal_transaction():
    return {
        "transaction_id": f"TXN-{uuid.uuid4().hex[:12]}",
        "customer_id": random.choice(CUSTOMERS),
        "merchant_id": random.choice(MERCHANTS[:3]),  # normal merchants
        "amount": round(random.uniform(5, 300), 2),
        "currency": "USD",
        "ip_address": f"192.168.{random.randint(0,255)}.{random.randint(0,255)}",
        "latitude": 37.7749 + random.uniform(-0.5, 0.5),
        "longitude": -122.4194 + random.uniform(-0.5, 0.5),
        "country": random.choice(COUNTRIES_NORMAL),
        "city": "San Francisco",
        "device_fingerprint": f"dev-{random.randint(1,20)}",
        "customer_email": f"user{random.randint(1,20)}@example.com",
        "metadata": {"channel": "web"},
    }


def random_fraud_transaction():
    return {
        "transaction_id": f"TXN-{uuid.uuid4().hex[:12]}",
        "customer_id": random.choice(CUSTOMERS),
        "merchant_id": "MCH004",  # high-risk crypto merchant
        "amount": round(random.uniform(2000, 9999), 2),
        "currency": "USD",
        "ip_address": f"45.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(0,255)}",
        "latitude": 55.7558 + random.uniform(-1, 1),
        "longitude": 37.6173 + random.uniform(-1, 1),
        "country": random.choice(COUNTRIES_RISKY),
        "city": "Unknown",
        "device_fingerprint": f"dev-new-{uuid.uuid4().hex[:6]}",
        "customer_email": f"user{random.randint(1,20)}@example.com",
        "metadata": {"channel": "mobile", "note": "rapid_succession"},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--fraud-ratio", type=float, default=0.15)
    parser.add_argument("--delay", type=float, default=0.3)
    parser.add_argument("--token", default=None, help="Bearer token (or auto-login as admin)")
    args = parser.parse_args()

    token = args.token
    if not token:
        resp = requests.post(
            f"{args.api_url}/auth/login",
            json={"email": "admin@frauddetect.io", "password": "admin123"},
        )
        resp.raise_for_status()
        token = resp.json()["access_token"]

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    print(f"🚀 Sending {args.count} test transactions to {args.api_url}")
    fraud_sent = 0
    for i in range(args.count):
        is_fraud = random.random() < args.fraud_ratio
        payload = random_fraud_transaction() if is_fraud else random_normal_transaction()

        try:
            resp = requests.post(f"{args.api_url}/transactions", json=payload, headers=headers)
            result = resp.json()
            risk = result.get("risk_level", "?")
            score = result.get("risk_score", 0)
            icon = "🚨" if risk == "fraud" else ("⚠️" if risk == "suspicious" else "✅")
            print(f"{icon} [{i+1}/{args.count}] {payload['transaction_id']} | ${payload['amount']:.2f} | risk={risk} ({score:.1f})")
            if is_fraud:
                fraud_sent += 1
        except Exception as e:
            print(f"❌ Failed: {e}")

        time.sleep(args.delay)

    print(f"\n✅ Done. Sent {args.count} transactions ({fraud_sent} simulated fraud patterns).")


if __name__ == "__main__":
    main()
