"""Analytics API route."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text

from app.db.session import get_db
from app.db.models import Transaction, FraudAlert, ModelPrediction
from app.schemas.models import AnalyticsSummary
from app.core.auth import get_current_user

router = APIRouter()


@router.get("", response_model=AnalyticsSummary)
async def get_analytics(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Overall fraud detection analytics summary."""
    total = await db.scalar(select(func.count(Transaction.id)))
    fraud_count = await db.scalar(
        select(func.count(Transaction.id)).where(Transaction.risk_level == "fraud")
    )
    suspicious_count = await db.scalar(
        select(func.count(Transaction.id)).where(Transaction.risk_level == "suspicious")
    )
    safe_count = await db.scalar(
        select(func.count(Transaction.id)).where(Transaction.risk_level == "safe")
    )
    total_amount = await db.scalar(select(func.sum(Transaction.amount))) or 0
    blocked_amount = await db.scalar(
        select(func.sum(Transaction.amount)).where(Transaction.status == "blocked")
    ) or 0
    avg_risk = await db.scalar(select(func.avg(Transaction.risk_score))) or 0
    open_alerts = await db.scalar(
        select(func.count(FraudAlert.id)).where(FraudAlert.status == "open")
    )

    return AnalyticsSummary(
        total_transactions=total or 0,
        fraud_count=fraud_count or 0,
        suspicious_count=suspicious_count or 0,
        safe_count=safe_count or 0,
        fraud_rate=round((fraud_count or 0) / max(total or 1, 1) * 100, 2),
        total_amount=float(total_amount),
        blocked_amount=float(blocked_amount),
        avg_risk_score=round(float(avg_risk), 2),
        alerts_open=open_alerts or 0,
        model_accuracy=None,
    )


@router.get("/timeseries")
async def get_timeseries(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Hourly transaction volume + fraud count for last 24h."""
    result = await db.execute(text("""
        SELECT
            date_trunc('hour', created_at) AS hour,
            COUNT(*) AS total,
            SUM(CASE WHEN risk_level = 'fraud' THEN 1 ELSE 0 END) AS fraud_count,
            AVG(risk_score) AS avg_risk
        FROM transactions
        WHERE created_at >= NOW() - INTERVAL '24 hours'
        GROUP BY hour
        ORDER BY hour
    """))
    rows = result.fetchall()
    return [
        {
            "timestamp": row[0].isoformat(),
            "count": int(row[1]),
            "fraud_count": int(row[2]),
            "avg_risk_score": round(float(row[3] or 0), 2),
        }
        for row in rows
    ]


@router.get("/risk-distribution")
async def get_risk_distribution(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Risk level distribution across all transactions."""
    result = await db.execute(
        select(Transaction.risk_level, func.count(Transaction.id))
        .group_by(Transaction.risk_level)
    )
    rows = result.fetchall()
    return {row[0]: row[1] for row in rows}
