"""Transaction API routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func

from app.db.session import get_db
from app.db.models import Transaction, ModelPrediction, Customer, Merchant
from app.schemas.models import TransactionCreate, TransactionResponse, TransactionDetail
from app.services.transaction import transaction_service
from app.kafka.producer import kafka_producer
from app.core.config import settings
from app.core.auth import get_current_user

router = APIRouter()


@router.post("", response_model=TransactionResponse, status_code=201)
async def submit_transaction(
    payload: TransactionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Submit a new financial transaction for real-time fraud analysis.
    Publishes to Kafka → ML scoring → persist → return risk assessment.
    """
    # Publish raw to Kafka for async consumption
    await kafka_producer.publish(
        settings.KAFKA_TRANSACTION_TOPIC,
        payload.model_dump(),
        key=payload.customer_id,
    )

    # Also process synchronously so caller gets immediate result
    result = await transaction_service.process_transaction(db, payload.model_dump())
    return result


@router.get("/{transaction_id}", response_model=TransactionDetail)
async def get_transaction(
    transaction_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get full transaction detail with ML prediction and context."""
    result = await db.execute(
        select(Transaction).where(
            (Transaction.id == transaction_id) | (Transaction.external_id == transaction_id)
        )
    )
    txn = result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    # Fetch related
    pred_result = await db.execute(
        select(ModelPrediction).where(ModelPrediction.transaction_id == str(txn.id))
    )
    prediction = pred_result.scalar_one_or_none()

    customer = None
    if txn.customer_id:
        c_result = await db.execute(
            select(Customer).where(Customer.id == txn.customer_id)
        )
        customer = c_result.scalar_one_or_none()

    merchant = None
    if txn.merchant_id:
        m_result = await db.execute(
            select(Merchant).where(Merchant.id == txn.merchant_id)
        )
        merchant = m_result.scalar_one_or_none()

    return TransactionDetail(
        id=str(txn.id),
        external_id=txn.external_id,
        amount=float(txn.amount),
        currency=txn.currency,
        status=txn.status,
        risk_level=txn.risk_level,
        risk_score=txn.risk_score or 0.0,
        ip_address=txn.ip_address,
        country=txn.country,
        city=txn.city,
        created_at=txn.created_at,
        processed_at=txn.processed_at,
        prediction={
            "risk_factors": prediction.risk_factors if prediction else [],
            "shap_values": prediction.shap_values if prediction else {},
            "confidence": prediction.confidence if prediction else 0,
            "model_version": prediction.model_version if prediction else "N/A",
            "inference_time_ms": prediction.inference_time_ms if prediction else 0,
        } if prediction else None,
        customer={
            "id": str(customer.id),
            "external_id": customer.external_id,
            "email": customer.email,
            "is_flagged": customer.is_flagged,
            "risk_score": customer.risk_score,
        } if customer else None,
        merchant={
            "id": str(merchant.id),
            "name": merchant.name,
            "category": merchant.category,
            "risk_score": merchant.risk_score,
        } if merchant else None,
    )


@router.get("", response_model=List[dict])
async def list_transactions(
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0),
    risk_level: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """List transactions with optional filters."""
    query = select(Transaction).order_by(desc(Transaction.created_at)).limit(limit).offset(offset)
    if risk_level:
        query = query.where(Transaction.risk_level == risk_level)
    if status:
        query = query.where(Transaction.status == status)

    result = await db.execute(query)
    transactions = result.scalars().all()

    return [
        {
            "id": str(t.id),
            "external_id": t.external_id,
            "amount": float(t.amount),
            "currency": t.currency,
            "status": t.status,
            "risk_level": t.risk_level,
            "risk_score": t.risk_score,
            "country": t.country,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }
        for t in transactions
    ]
