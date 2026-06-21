"""
Transaction Processing Service
Orchestrates: behavioral analysis → ML prediction → alert generation → persistence
"""
import uuid
import structlog
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.models import (
    Transaction, Customer, Merchant, ModelPrediction, FraudAlert
)
from app.ml.fraud_engine import fraud_engine
from app.services.behavioral import behavioral_service
from app.kafka.producer import kafka_producer
from app.db.redis_client import redis_client
from app.core.config import settings

logger = structlog.get_logger()


class TransactionService:

    async def process_transaction(
        self, db: AsyncSession, payload: dict
    ) -> dict:
        """Full transaction processing pipeline."""

        # ── 1. Resolve / create customer ───────────────────────────
        customer = await self._get_or_create_customer(db, payload)

        # ── 2. Resolve merchant ────────────────────────────────────
        merchant_data = await behavioral_service.get_merchant_data(
            db, payload.get("merchant_id", "UNKNOWN")
        )

        # ── 3. Check device ────────────────────────────────────────
        device_info = {}
        if payload.get("device_fingerprint"):
            device_info = await behavioral_service.check_device(
                db, payload["device_fingerprint"], str(customer.id)
            )

        # ── 4. Get behavioral profile ──────────────────────────────
        user_profile = await behavioral_service.get_or_create_profile(
            db, str(customer.id)
        )

        # ── 5. Build transaction dict for ML ───────────────────────
        txn_dict = {
            **payload,
            "created_at": datetime.now(timezone.utc),
            "is_new_device": device_info.get("is_new", False),
        }

        # ── 6. Run ML prediction ───────────────────────────────────
        prediction = fraud_engine.predict(txn_dict, user_profile, merchant_data)

        # ── 7. Persist transaction ─────────────────────────────────
        status = "blocked" if prediction.risk_level == "fraud" else (
            "flagged" if prediction.risk_level == "suspicious" else "completed"
        )

        transaction = Transaction(
            external_id=payload.get("transaction_id", str(uuid.uuid4())),
            customer_id=str(customer.id),
            amount=float(payload["amount"]),
            currency=payload.get("currency", "USD"),
            status=status,
            risk_level=prediction.risk_level,
            risk_score=prediction.risk_score,
            ip_address=payload.get("ip_address"),
            latitude=payload.get("latitude"),
            longitude=payload.get("longitude"),
            country=payload.get("country"),
            city=payload.get("city"),
            metadata_=payload.get("metadata", {}),
            processed_at=datetime.now(timezone.utc),
        )

        # Link merchant if found
        if merchant_data.get("name") != "Unknown":
            result = await db.execute(
                select(Merchant).where(
                    Merchant.external_id == payload.get("merchant_id", "")
                )
            )
            merchant = result.scalar_one_or_none()
            if merchant:
                transaction.merchant_id = str(merchant.id)

        db.add(transaction)
        await db.flush()

        # ── 8. Persist ML prediction ───────────────────────────────
        model_pred = ModelPrediction(
            transaction_id=str(transaction.id),
            isolation_forest_score=prediction.isolation_forest_score,
            autoencoder_score=prediction.autoencoder_score,
            ensemble_score=prediction.ensemble_score,
            risk_level=prediction.risk_level,
            confidence=prediction.confidence,
            shap_values=prediction.shap_values,
            risk_factors=prediction.risk_factors,
            feature_vector=prediction.feature_vector,
            model_version=prediction.model_version,
            inference_time_ms=prediction.inference_time_ms,
        )
        db.add(model_pred)

        # ── 9. Create fraud alert if needed ───────────────────────
        alert = None
        if prediction.risk_level in ("suspicious", "fraud"):
            alert = await self._create_alert(
                db, transaction, customer, prediction
            )

        await db.flush()

        # ── 10. Update behavioral profile ─────────────────────────
        await behavioral_service.update_profile_after_transaction(
            db,
            str(customer.id),
            {**txn_dict, "merchant_external_id": payload.get("merchant_id")},
            is_fraud=prediction.risk_level == "fraud",
        )

        # ── 11. Publish to Kafka ───────────────────────────────────
        event = self._build_event(transaction, prediction, alert)
        await kafka_producer.publish(settings.KAFKA_PREDICTION_TOPIC, event)
        if alert:
            await kafka_producer.publish(settings.KAFKA_ALERT_TOPIC, {
                "alert_id": str(alert.id),
                "transaction_id": str(transaction.id),
                "risk_level": prediction.risk_level,
                "risk_score": prediction.risk_score,
            })

        # ── 12. Cache result ───────────────────────────────────────
        await redis_client.set(
            f"txn:{transaction.id}",
            event,
            ttl=600,
        )

        logger.info(
            "transaction_processed",
            transaction_id=str(transaction.id),
            risk_level=prediction.risk_level,
            risk_score=prediction.risk_score,
            inference_ms=round(prediction.inference_time_ms, 2),
        )

        return event

    async def _get_or_create_customer(
        self, db: AsyncSession, payload: dict
    ) -> Customer:
        customer_ext_id = payload.get("customer_id", str(uuid.uuid4()))
        result = await db.execute(
            select(Customer).where(Customer.external_id == customer_ext_id)
        )
        customer = result.scalar_one_or_none()
        if not customer:
            customer = Customer(
                external_id=customer_ext_id,
                email=payload.get("customer_email"),
                country=payload.get("country"),
            )
            db.add(customer)
            await db.flush()
        return customer

    async def _create_alert(
        self, db: AsyncSession, transaction: Transaction, customer: Customer, prediction
    ) -> FraudAlert:
        reasons = [r.get("factor", "") for r in prediction.risk_factors[:3]]
        alert = FraudAlert(
            transaction_id=str(transaction.id),
            customer_id=str(customer.id),
            alert_type="ml_detection",
            severity=prediction.risk_level,
            title=f"{'🚨 Fraud' if prediction.risk_level == 'fraud' else '⚠️ Suspicious'} Transaction Detected",
            description=(
                f"Transaction of {transaction.amount} {transaction.currency} "
                f"scored {prediction.risk_score:.1f}/100 risk. "
                f"Top factors: {', '.join(reasons)}"
            ),
            reasons=prediction.risk_factors,
        )
        db.add(alert)
        return alert

    def _build_event(self, transaction, prediction, alert) -> dict:
        return {
            "transaction_id": str(transaction.id),
            "external_id": transaction.external_id,
            "amount": float(transaction.amount),
            "currency": transaction.currency,
            "status": transaction.status,
            "risk_level": prediction.risk_level,
            "risk_score": prediction.risk_score,
            "confidence": prediction.confidence,
            "risk_factors": prediction.risk_factors,
            "alert_id": str(alert.id) if alert else None,
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "inference_time_ms": round(prediction.inference_time_ms, 2),
        }


transaction_service = TransactionService()
