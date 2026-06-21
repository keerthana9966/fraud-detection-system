"""
Behavioral Analytics Service
- User spending profile generation
- Transaction velocity detection
- Geolocation anomaly detection
- Impossible travel detection
- Device fingerprinting
- Merchant risk scoring
"""
import structlog
from datetime import datetime, timezone
from typing import Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.models import Customer, UserProfile, Transaction, Merchant, Device
from app.db.redis_client import redis_client
from app.core.config import settings

logger = structlog.get_logger()


class BehavioralAnalyticsService:

    async def get_or_create_profile(
        self, db: AsyncSession, customer_id: str
    ) -> Dict:
        """Return cached or freshly computed behavioral profile."""
        cached = await redis_client.get_user_profile_cache(customer_id)
        if cached:
            return cached

        result = await db.execute(
            select(UserProfile).where(UserProfile.customer_id == customer_id)
        )
        profile = result.scalar_one_or_none()

        if not profile:
            profile_data = self._empty_profile(customer_id)
        else:
            profile_data = {
                "customer_id": str(profile.customer_id),
                "avg_transaction_amount": profile.avg_transaction_amount,
                "max_transaction_amount": profile.max_transaction_amount,
                "typical_merchants": profile.typical_merchants or [],
                "typical_countries": profile.typical_countries or [],
                "typical_hours": profile.typical_hours or {},
                "transaction_velocity_1h": profile.transaction_velocity_1h,
                "transaction_velocity_24h": profile.transaction_velocity_24h,
                "total_transactions": profile.total_transactions,
                "last_transaction_at": profile.last_transaction_at.isoformat() if profile.last_transaction_at else None,
                "last_location": profile.last_location or {},
                "risk_score": 0.0,
            }

        # Enrich with live velocity from Redis
        profile_data["velocity_1h"] = await redis_client.get_velocity(customer_id, "1h")
        profile_data["velocity_24h"] = await redis_client.get_velocity(customer_id, "24h")

        await redis_client.cache_user_profile(customer_id, profile_data)
        return profile_data

    async def update_profile_after_transaction(
        self,
        db: AsyncSession,
        customer_id: str,
        transaction: dict,
        is_fraud: bool,
    ):
        """Update behavioral profile post-transaction."""
        result = await db.execute(
            select(UserProfile).where(UserProfile.customer_id == customer_id)
        )
        profile = result.scalar_one_or_none()

        if not profile:
            profile = UserProfile(customer_id=customer_id)
            db.add(profile)

        amount = float(transaction.get("amount", 0))
        n = profile.total_transactions or 0

        # Incremental average
        avg_amt = profile.avg_transaction_amount or 0.0
        profile.avg_transaction_amount = (
            (avg_amt * n + amount) / (n + 1)
        )
        profile.max_transaction_amount = max(
            profile.max_transaction_amount or 0.0, amount
        )
        profile.total_transactions = n + 1
        if is_fraud:
            profile.total_fraud_count = (profile.total_fraud_count or 0) + 1

        # Update typical merchants
        merchant_id = transaction.get("merchant_external_id")
        if merchant_id:
            merchants = list(profile.typical_merchants or [])
            if merchant_id not in merchants:
                merchants.append(merchant_id)
                profile.typical_merchants = merchants[-20:]  # keep last 20

        # Update typical countries
        country = transaction.get("country")
        if country:
            countries = list(profile.typical_countries or [])
            if country not in countries:
                countries.append(country)
                profile.typical_countries = countries[-10:]

        # Update last location
        if transaction.get("latitude") and transaction.get("longitude"):
            profile.last_location = {
                "lat": transaction["latitude"],
                "lon": transaction["longitude"],
                "country": transaction.get("country"),
                "city": transaction.get("city"),
            }

        profile.last_transaction_at = datetime.now(timezone.utc)
        profile.updated_at = datetime.now(timezone.utc)

        await db.flush()

        # Update Redis velocity
        await redis_client.increment_velocity(customer_id, "1h", settings.VELOCITY_WINDOW_1H)
        await redis_client.increment_velocity(customer_id, "24h", settings.VELOCITY_WINDOW_24H)

        # Invalidate cache
        await redis_client.delete(f"profile:{customer_id}")

    async def get_merchant_data(self, db: AsyncSession, merchant_external_id: str) -> Dict:
        """Fetch merchant risk profile."""
        result = await db.execute(
            select(Merchant).where(Merchant.external_id == merchant_external_id)
        )
        merchant = result.scalar_one_or_none()
        if not merchant:
            return {"external_id": merchant_external_id, "risk_score": 0.1, "name": "Unknown"}

        fraud_rate = (
            merchant.fraud_count / merchant.transaction_count
            if merchant.transaction_count > 0
            else 0.0
        )
        return {
            "external_id": merchant.external_id,
            "name": merchant.name,
            "category": merchant.category,
            "country": merchant.country,
            "risk_score": min(fraud_rate * 2, 1.0),
            "transaction_count": merchant.transaction_count,
            "fraud_count": merchant.fraud_count,
        }

    async def check_device(
        self, db: AsyncSession, fingerprint: str, customer_id: str
    ) -> Dict:
        """Check device trustworthiness."""
        result = await db.execute(
            select(Device).where(Device.fingerprint == fingerprint)
        )
        device = result.scalar_one_or_none()
        if not device:
            return {"is_new": True, "is_trusted": False, "fraud_count": 0}
        is_new_for_customer = str(device.customer_id) != customer_id
        return {
            "is_new": False,
            "is_trusted": device.is_trusted,
            "is_new_for_customer": is_new_for_customer,
            "fraud_count": device.fraud_count,
        }

    def _empty_profile(self, customer_id: str) -> Dict:
        return {
            "customer_id": customer_id,
            "avg_transaction_amount": 0.0,
            "max_transaction_amount": 0.0,
            "typical_merchants": [],
            "typical_countries": [],
            "typical_hours": {},
            "transaction_velocity_1h": 0,
            "transaction_velocity_24h": 0,
            "total_transactions": 0,
            "last_transaction_at": None,
            "last_location": {},
            "risk_score": 0.0,
            "velocity_1h": 0,
            "velocity_24h": 0,
        }


behavioral_service = BehavioralAnalyticsService()
