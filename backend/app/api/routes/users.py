"""Users & risk profile routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models import Customer, UserProfile
from app.schemas.models import UserRiskProfile, FeedbackCreate
from app.services.behavioral import behavioral_service
from app.core.auth import get_current_user

router = APIRouter()


@router.get("/{customer_id}/risk-profile", response_model=UserRiskProfile)
async def get_risk_profile(
    customer_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get behavioral risk profile for a customer."""
    result = await db.execute(
        select(Customer).where(
            (Customer.id == customer_id) | (Customer.external_id == customer_id)
        )
    )
    customer = result.scalar_one_or_none()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    profile = await behavioral_service.get_or_create_profile(db, str(customer.id))

    prof_result = await db.execute(
        select(UserProfile).where(UserProfile.customer_id == str(customer.id))
    )
    prof_db = prof_result.scalar_one_or_none()

    return UserRiskProfile(
        customer_id=customer.external_id,
        risk_score=customer.risk_score or 0.0,
        is_flagged=customer.is_flagged,
        total_transactions=profile.get("total_transactions", 0),
        fraud_count=prof_db.total_fraud_count if prof_db else 0,
        avg_amount=profile.get("avg_transaction_amount", 0.0),
        max_amount=profile.get("max_transaction_amount", 0.0),
        velocity_1h=profile.get("velocity_1h", 0),
        velocity_24h=profile.get("velocity_24h", 0),
        typical_countries=profile.get("typical_countries", []),
        last_transaction_at=prof_db.last_transaction_at if prof_db else None,
    )
