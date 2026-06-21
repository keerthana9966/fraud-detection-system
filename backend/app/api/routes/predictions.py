"""Predictions API route - stateless risk scoring without persistence."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.models import PredictRequest, PredictResponse
from app.ml.fraud_engine import fraud_engine
from app.services.behavioral import behavioral_service
from app.core.auth import get_current_user

router = APIRouter()


@router.post("", response_model=PredictResponse)
async def predict_fraud(
    payload: PredictRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Stateless fraud prediction - score without persisting the transaction.
    Useful for pre-authorization checks.
    """
    merchant_data = await behavioral_service.get_merchant_data(
        db, payload.merchant_id
    )
    user_profile = await behavioral_service.get_or_create_profile(
        db, payload.customer_id
    )

    txn_dict = {**payload.model_dump(), "is_new_device": False}
    result = fraud_engine.predict(txn_dict, user_profile, merchant_data)

    return PredictResponse(
        risk_level=result.risk_level,
        risk_score=result.risk_score,
        confidence=result.confidence,
        isolation_forest_score=result.isolation_forest_score,
        autoencoder_score=result.autoencoder_score,
        ensemble_score=result.ensemble_score,
        shap_values=result.shap_values,
        risk_factors=result.risk_factors,
        feature_vector=result.feature_vector,
        model_version=result.model_version,
        inference_time_ms=result.inference_time_ms,
    )
