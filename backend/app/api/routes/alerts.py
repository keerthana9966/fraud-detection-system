"""Fraud alerts API routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.db.session import get_db
from app.db.models import FraudAlert
from app.schemas.models import AlertResponse, AlertUpdate
from app.core.auth import get_current_user, require_role

router = APIRouter()


@router.get("", response_model=List[AlertResponse])
async def list_alerts(
    status: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """List fraud alerts with optional filters."""
    query = (
        select(FraudAlert)
        .order_by(desc(FraudAlert.created_at))
        .limit(limit)
        .offset(offset)
    )
    if status:
        query = query.where(FraudAlert.status == status)
    if severity:
        query = query.where(FraudAlert.severity == severity)

    result = await db.execute(query)
    alerts = result.scalars().all()
    return [
        AlertResponse(
            id=str(a.id),
            transaction_id=str(a.transaction_id),
            alert_type=a.alert_type,
            severity=a.severity,
            status=a.status,
            title=a.title,
            description=a.description,
            reasons=a.reasons or [],
            created_at=a.created_at,
            updated_at=a.updated_at,
        )
        for a in alerts
    ]


@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert(
    alert_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = await db.execute(
        select(FraudAlert).where(FraudAlert.id == alert_id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return AlertResponse(
        id=str(alert.id),
        transaction_id=str(alert.transaction_id),
        alert_type=alert.alert_type,
        severity=alert.severity,
        status=alert.status,
        title=alert.title,
        description=alert.description,
        reasons=alert.reasons or [],
        created_at=alert.created_at,
        updated_at=alert.updated_at,
    )


@router.patch("/{alert_id}", response_model=AlertResponse)
async def update_alert(
    alert_id: str,
    update: AlertUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("analyst", "admin")),
):
    """Update alert status (analyst/admin only)."""
    result = await db.execute(
        select(FraudAlert).where(FraudAlert.id == alert_id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = update.status
    if update.resolution_notes:
        alert.resolution_notes = update.resolution_notes
    if update.status in ("resolved", "false_positive"):
        from datetime import datetime, timezone
        alert.resolved_at = datetime.now(timezone.utc)
        alert.resolved_by = current_user.id

    await db.flush()
    return AlertResponse(
        id=str(alert.id),
        transaction_id=str(alert.transaction_id),
        alert_type=alert.alert_type,
        severity=alert.severity,
        status=alert.status,
        title=alert.title,
        description=alert.description,
        reasons=alert.reasons or [],
        created_at=alert.created_at,
        updated_at=alert.updated_at,
    )
