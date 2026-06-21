"""
Fraud Detection ML Engine
- Isolation Forest for anomaly detection
- Autoencoder for reconstruction error
- SHAP for explainability
- Ensemble scoring
"""
import os
import time
import json
import numpy as np
import pandas as pd
import joblib
import structlog
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

logger = structlog.get_logger()

# Feature columns used for training and inference
FEATURE_COLUMNS = [
    "amount",
    "amount_log",
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "is_night",
    "merchant_risk_score",
    "customer_risk_score",
    "amount_vs_avg_ratio",
    "amount_vs_max_ratio",
    "velocity_1h",
    "velocity_24h",
    "is_new_merchant",
    "is_new_country",
    "is_new_device",
    "geo_anomaly_score",
    "days_since_last_transaction",
]


@dataclass
class PredictionResult:
    isolation_forest_score: float
    autoencoder_score: float
    ensemble_score: float  # 0–1
    risk_score: float      # 0–100
    risk_level: str        # safe | suspicious | fraud
    confidence: float
    shap_values: Dict
    risk_factors: List[Dict]
    feature_vector: Dict
    inference_time_ms: float
    model_version: str


class FraudDetectionEngine:
    """Production fraud detection engine with ensemble models."""

    MODEL_VERSION = "1.0.0"

    def __init__(self, models_path: str):
        self.models_path = models_path
        self.iso_forest = None
        self.autoencoder = None
        self.scaler = None
        self.shap_explainer = None
        self._loaded = False

    def load_models(self):
        """Load trained models from disk."""
        iso_path = os.path.join(self.models_path, "isolation_forest.pkl")
        scaler_path = os.path.join(self.models_path, "scaler.pkl")
        ae_path = os.path.join(self.models_path, "autoencoder.pkl")
        meta_path = os.path.join(self.models_path, "metadata.json")

        if not os.path.exists(iso_path):
            logger.warning("ML models not found, using fallback heuristic scoring")
            self._loaded = False
            return

        try:
            self.iso_forest = joblib.load(iso_path)
            self.scaler = joblib.load(scaler_path)
            if os.path.exists(ae_path):
                self.autoencoder = joblib.load(ae_path)

            # Load score normalization range computed at training time.
            # Without this, a single live score_samples() call has no
            # meaningful min/max to normalize against.
            self.score_min, self.score_max = -0.6, 0.4  # sane IsolationForest defaults
            if os.path.exists(meta_path):
                with open(meta_path) as f:
                    meta = json.load(f)
                score_range = meta.get("isolation_forest_score_range")
                if score_range:
                    self.score_min = score_range["min"]
                    self.score_max = score_range["max"]

            # Build SHAP explainer on isolation forest
            import shap
            self.shap_explainer = shap.TreeExplainer(self.iso_forest)
            self._loaded = True
            logger.info("ML models loaded successfully", version=self.MODEL_VERSION)
        except Exception as e:
            logger.error("Failed to load ML models", error=str(e))
            self._loaded = False

    def extract_features(self, transaction_data: dict, user_profile: dict, merchant_data: dict) -> np.ndarray:
        """Transform raw transaction + context into feature vector."""
        from datetime import datetime

        ts = transaction_data.get("created_at", datetime.utcnow())
        if isinstance(ts, str):
            ts = datetime.fromisoformat(ts)

        amount = float(transaction_data.get("amount", 0))
        avg_amount = user_profile.get("avg_transaction_amount", amount) or amount
        max_amount = user_profile.get("max_transaction_amount", amount) or amount

        geo_anomaly = self._compute_geo_anomaly(transaction_data, user_profile)
        last_txn = user_profile.get("last_transaction_at")
        days_since = 0
        if last_txn:
            from datetime import timezone
            now = datetime.now(timezone.utc)
            if isinstance(last_txn, str):
                from dateutil import parser
                last_txn = parser.parse(last_txn)
            days_since = (now - last_txn).days

        typical_countries = user_profile.get("typical_countries", [])
        typical_merchants = user_profile.get("typical_merchants", [])

        features = [
            amount,                                                          # amount
            np.log1p(amount),                                                # amount_log
            ts.hour,                                                         # hour_of_day
            ts.weekday(),                                                    # day_of_week
            1.0 if ts.weekday() >= 5 else 0.0,                             # is_weekend
            1.0 if ts.hour < 6 or ts.hour > 22 else 0.0,                  # is_night
            merchant_data.get("risk_score", 0.0),                           # merchant_risk_score
            user_profile.get("risk_score", 0.0),                            # customer_risk_score
            amount / avg_amount if avg_amount > 0 else 1.0,                # amount_vs_avg_ratio
            amount / max_amount if max_amount > 0 else 1.0,                # amount_vs_max_ratio
            float(user_profile.get("velocity_1h", 0)),                     # velocity_1h
            float(user_profile.get("velocity_24h", 0)),                    # velocity_24h
            1.0 if merchant_data.get("external_id") not in typical_merchants else 0.0,  # is_new_merchant
            1.0 if transaction_data.get("country") not in typical_countries else 0.0,   # is_new_country
            1.0 if transaction_data.get("is_new_device", False) else 0.0,  # is_new_device
            geo_anomaly,                                                     # geo_anomaly_score
            float(days_since),                                               # days_since_last_transaction
        ]
        return np.array(features, dtype=np.float32)

    def _compute_geo_anomaly(self, transaction: dict, profile: dict) -> float:
        """Score 0-1 for geographic anomaly using great-circle distance."""
        last_loc = profile.get("last_location", {})
        if not last_loc or not transaction.get("latitude"):
            return 0.0
        try:
            from geopy.distance import geodesic
            from datetime import datetime, timezone
            from dateutil import parser

            lat1, lon1 = last_loc.get("lat"), last_loc.get("lon")
            lat2, lon2 = transaction.get("latitude"), transaction.get("longitude")
            if not all([lat1, lon1, lat2, lon2]):
                return 0.0

            dist_km = geodesic((lat1, lon1), (lat2, lon2)).km

            last_txn_at = profile.get("last_transaction_at")
            if last_txn_at:
                if isinstance(last_txn_at, str):
                    last_txn_at = parser.parse(last_txn_at)
                now = datetime.now(timezone.utc)
                hours = max((now - last_txn_at).total_seconds() / 3600, 0.01)
                speed = dist_km / hours
                # Impossible travel: faster than a commercial plane
                if speed > 900:
                    return 1.0
                return min(speed / 900, 1.0)
        except Exception:
            pass
        return 0.0

    def _heuristic_score(self, features: np.ndarray, feature_names: List[str]) -> Tuple[float, List[Dict]]:
        """Fallback rule-based scoring when ML models aren't loaded."""
        feat = dict(zip(feature_names, features.tolist()))
        score = 0.0
        factors = []

        if feat.get("amount_vs_avg_ratio", 1) > 5:
            score += 0.3
            factors.append({"factor": "High amount vs average", "weight": 0.3, "value": feat["amount_vs_avg_ratio"]})
        if feat.get("is_night", 0):
            score += 0.1
            factors.append({"factor": "Unusual transaction hour", "weight": 0.1})
        if feat.get("geo_anomaly_score", 0) > 0.5:
            score += 0.25
            factors.append({"factor": "Geographic anomaly", "weight": 0.25, "value": feat["geo_anomaly_score"]})
        if feat.get("velocity_1h", 0) > 5:
            score += 0.2
            factors.append({"factor": "High transaction velocity", "weight": 0.2, "value": feat["velocity_1h"]})
        if feat.get("is_new_country", 0):
            score += 0.1
            factors.append({"factor": "New country", "weight": 0.1})
        if feat.get("merchant_risk_score", 0) > 0.7:
            score += 0.15
            factors.append({"factor": "High-risk merchant", "weight": 0.15})

        return min(score, 1.0), factors

    def predict(
        self,
        transaction_data: dict,
        user_profile: dict,
        merchant_data: dict,
    ) -> PredictionResult:
        """Run full prediction pipeline."""
        t0 = time.perf_counter()

        features = self.extract_features(transaction_data, user_profile, merchant_data)
        feature_dict = dict(zip(FEATURE_COLUMNS, features.tolist()))

        if not self._loaded:
            heuristic_score, risk_factors = self._heuristic_score(features, FEATURE_COLUMNS)
            risk_score = heuristic_score * 100
            risk_level = self._classify(heuristic_score)
            return PredictionResult(
                isolation_forest_score=heuristic_score,
                autoencoder_score=heuristic_score,
                ensemble_score=heuristic_score,
                risk_score=risk_score,
                risk_level=risk_level,
                confidence=0.6,
                shap_values={},
                risk_factors=risk_factors,
                feature_vector=feature_dict,
                inference_time_ms=(time.perf_counter() - t0) * 1000,
                model_version="heuristic-fallback",
            )

        # Scale features
        X = self.scaler.transform(features.reshape(1, -1))

        # Isolation Forest: score_samples is HIGHER for normal points and
        # LOWER (more negative) for anomalies. Normalize against the score
        # range observed at training time (self.score_min/self.score_max),
        # then invert so 1.0 = most anomalous / highest fraud risk.
        iso_raw = self.iso_forest.score_samples(X)[0]
        score_range = max(self.score_max - self.score_min, 1e-9)
        normalized = (iso_raw - self.score_min) / score_range  # ~0 (anomalous) .. ~1 (normal)
        iso_score = float(np.clip(1 - normalized, 0, 1))       # invert: 1 = anomalous

        # Autoencoder reconstruction error
        # NOTE: the autoencoder is an sklearn MLPRegressor trained to reconstruct
        # its input (X -> X), so reconstruction uses .predict(), not .transform().
        ae_score = 0.0
        if self.autoencoder is not None:
            X_recon = self.autoencoder.predict(X)
            recon_error = np.mean((X - X_recon) ** 2)
            ae_score = float(np.clip(recon_error * 10, 0, 1))

        # Ensemble: weighted combination
        ensemble = 0.6 * iso_score + 0.4 * ae_score if self.autoencoder else iso_score

        # SHAP values
        # IMPORTANT: shap.TreeExplainer on an IsolationForest explains
        # score_samples() output, where HIGHER = more normal. So a positive
        # SHAP value pushes the point toward "normal" (decreases fraud risk),
        # and a negative SHAP value pushes toward "anomalous" (increases
        # fraud risk). We flip the sign here so direction reflects fraud
        # risk rather than the raw isolation-forest normality score.
        shap_vals = {}
        risk_factors = []
        try:
            raw_shap = self.shap_explainer.shap_values(X)[0]
            risk_shap = -raw_shap  # flip: positive now means "increases fraud risk"
            shap_vals = dict(zip(FEATURE_COLUMNS, risk_shap.tolist()))
            # Top factors by absolute SHAP value
            sorted_factors = sorted(
                [(k, abs(v), v) for k, v in shap_vals.items()],
                key=lambda x: x[1],
                reverse=True,
            )[:5]
            risk_factors = [
                {
                    "factor": name,
                    "weight": round(abs_val, 4),
                    "direction": "increases_risk" if raw_val > 0 else "decreases_risk",
                    "value": feature_dict.get(name, 0),
                }
                for name, abs_val, raw_val in sorted_factors
            ]
        except Exception as e:
            logger.warning("SHAP computation failed", error=str(e))

        return PredictionResult(
            isolation_forest_score=iso_score,
            autoencoder_score=ae_score,
            ensemble_score=ensemble,
            risk_score=round(ensemble * 100, 2),
            risk_level=self._classify(ensemble),
            confidence=round(abs(ensemble - 0.5) * 2, 4),
            shap_values=shap_vals,
            risk_factors=risk_factors,
            feature_vector=feature_dict,
            inference_time_ms=(time.perf_counter() - t0) * 1000,
            model_version=self.MODEL_VERSION,
        )

    def _classify(self, score: float) -> str:
        from app.core.config import settings
        if score >= settings.FRAUD_THRESHOLD_FRAUD:
            return "fraud"
        elif score >= settings.FRAUD_THRESHOLD_SUSPICIOUS:
            return "suspicious"
        return "safe"


# Singleton instance
fraud_engine = FraudDetectionEngine(
    models_path=os.environ.get("ML_MODELS_PATH", "./ml_models")
)
