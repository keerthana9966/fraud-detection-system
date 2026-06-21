"""
ML Training Pipeline
- Downloads/generates Credit Card Fraud dataset
- Trains Isolation Forest for anomaly detection
- Trains Autoencoder (via sklearn Pipeline) for reconstruction scoring
- Saves models + scaler to disk
Run: python train.py
"""
import os
import json
import joblib
import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings("ignore")

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    classification_report, roc_auc_score, average_precision_score
)
from sklearn.model_selection import train_test_split
import structlog

logger = structlog.get_logger()

OUTPUT_DIR = os.environ.get("MODELS_OUTPUT", "./models")
os.makedirs(OUTPUT_DIR, exist_ok=True)

FEATURE_COLUMNS = [
    "amount", "amount_log", "hour_of_day", "day_of_week", "is_weekend",
    "is_night", "merchant_risk_score", "customer_risk_score",
    "amount_vs_avg_ratio", "amount_vs_max_ratio", "velocity_1h",
    "velocity_24h", "is_new_merchant", "is_new_country", "is_new_device",
    "geo_anomaly_score", "days_since_last_transaction",
]


def generate_synthetic_dataset(n_normal=10000, n_fraud=500, seed=42):
    """Generate synthetic transaction data for training."""
    rng = np.random.default_rng(seed)

    # ── Normal transactions ──────────────────────────────────
    normal = {
        "amount": rng.lognormal(4.0, 1.0, n_normal),
        "hour_of_day": rng.integers(8, 22, n_normal).astype(float),
        "day_of_week": rng.integers(0, 7, n_normal).astype(float),
        "is_weekend": rng.choice([0.0, 1.0], n_normal, p=[0.7, 0.3]),
        "is_night": rng.choice([0.0, 1.0], n_normal, p=[0.9, 0.1]),
        "merchant_risk_score": rng.beta(1, 10, n_normal),
        "customer_risk_score": rng.beta(1, 10, n_normal),
        "amount_vs_avg_ratio": rng.lognormal(0, 0.5, n_normal),
        "amount_vs_max_ratio": rng.uniform(0.1, 0.9, n_normal),
        "velocity_1h": rng.integers(0, 3, n_normal).astype(float),
        "velocity_24h": rng.integers(0, 10, n_normal).astype(float),
        "is_new_merchant": rng.choice([0.0, 1.0], n_normal, p=[0.8, 0.2]),
        "is_new_country": rng.choice([0.0, 1.0], n_normal, p=[0.95, 0.05]),
        "is_new_device": rng.choice([0.0, 1.0], n_normal, p=[0.9, 0.1]),
        "geo_anomaly_score": rng.beta(1, 20, n_normal),
        "days_since_last_transaction": rng.exponential(3, n_normal),
        "is_fraud": np.zeros(n_normal),
    }

    # ── Fraudulent transactions ───────────────────────────────
    fraud = {
        "amount": rng.lognormal(6.5, 1.5, n_fraud),        # larger amounts
        "hour_of_day": rng.choice(
            list(range(0, 6)) + list(range(22, 24)), n_fraud
        ).astype(float),                                       # late night
        "day_of_week": rng.integers(0, 7, n_fraud).astype(float),
        "is_weekend": rng.choice([0.0, 1.0], n_fraud, p=[0.4, 0.6]),
        "is_night": rng.choice([0.0, 1.0], n_fraud, p=[0.3, 0.7]),
        "merchant_risk_score": rng.beta(5, 2, n_fraud),     # high risk
        "customer_risk_score": rng.beta(5, 2, n_fraud),
        "amount_vs_avg_ratio": rng.lognormal(2.0, 1.0, n_fraud),  # spike
        "amount_vs_max_ratio": rng.uniform(0.8, 3.0, n_fraud),
        "velocity_1h": rng.integers(5, 15, n_fraud).astype(float),
        "velocity_24h": rng.integers(20, 60, n_fraud).astype(float),
        "is_new_merchant": rng.choice([0.0, 1.0], n_fraud, p=[0.3, 0.7]),
        "is_new_country": rng.choice([0.0, 1.0], n_fraud, p=[0.3, 0.7]),
        "is_new_device": rng.choice([0.0, 1.0], n_fraud, p=[0.4, 0.6]),
        "geo_anomaly_score": rng.beta(10, 2, n_fraud),      # anomalous location
        "days_since_last_transaction": rng.exponential(0.5, n_fraud),
        "is_fraud": np.ones(n_fraud),
    }

    df_normal = pd.DataFrame(normal)
    df_fraud = pd.DataFrame(fraud)
    df = pd.concat([df_normal, df_fraud], ignore_index=True)
    df["amount_log"] = np.log1p(df["amount"])
    df = df.sample(frac=1, random_state=seed).reset_index(drop=True)

    logger.info(
        "Synthetic dataset generated",
        total=len(df),
        fraud=int(df["is_fraud"].sum()),
        fraud_rate=f"{df['is_fraud'].mean()*100:.2f}%",
    )
    return df


def train_isolation_forest(X_train: np.ndarray) -> IsolationForest:
    logger.info("Training Isolation Forest...")
    model = IsolationForest(
        n_estimators=200,
        contamination=0.04,       # ~4% fraud rate
        max_samples="auto",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train)
    logger.info("Isolation Forest trained", n_estimators=model.n_estimators)
    return model


def train_autoencoder_sklearn(X_train: np.ndarray):
    """
    Lightweight autoencoder using sklearn MLPRegressor (reconstruction error).
    For production, replace with a PyTorch autoencoder.
    """
    from sklearn.neural_network import MLPRegressor
    logger.info("Training Autoencoder (MLPRegressor)...")
    ae = MLPRegressor(
        hidden_layer_sizes=(32, 16, 8, 16, 32),
        activation="relu",
        solver="adam",
        max_iter=100,
        random_state=42,
        early_stopping=True,
        validation_fraction=0.1,
    )
    ae.fit(X_train, X_train)  # reconstruction target = input
    logger.info("Autoencoder trained")
    return ae


def evaluate_model(model, X_test, y_test, model_name: str):
    scores = model.score_samples(X_test)
    # Convert: more negative = more anomalous → invert
    pred_scores = -scores
    pred_binary = (model.predict(X_test) == -1).astype(int)

    auc = roc_auc_score(y_test, pred_scores)
    ap = average_precision_score(y_test, pred_scores)
    logger.info(
        f"{model_name} Evaluation",
        roc_auc=round(auc, 4),
        avg_precision=round(ap, 4),
    )
    print(f"\n{model_name} Classification Report:")
    print(classification_report(y_test, pred_binary, target_names=["Normal", "Fraud"]))
    return {"roc_auc": auc, "avg_precision": ap}


def main():
    # ── 1. Data ────────────────────────────────────────────────
    df = generate_synthetic_dataset(n_normal=10000, n_fraud=500)
    X = df[FEATURE_COLUMNS].values.astype(np.float32)
    y = df["is_fraud"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Train only on normal transactions (unsupervised)
    X_normal = X_train[y_train == 0]

    # ── 2. Scaler ─────────────────────────────────────────────
    scaler = StandardScaler()
    X_normal_scaled = scaler.fit_transform(X_normal)
    X_test_scaled = scaler.transform(X_test)

    # ── 3. Isolation Forest ────────────────────────────────────
    iso = train_isolation_forest(X_normal_scaled)
    iso_metrics = evaluate_model(iso, X_test_scaled, y_test, "Isolation Forest")

    # Compute score_samples range on a representative sample (train + test)
    # so inference can normalize a single live score into [0,1] anomaly space.
    X_reference = np.vstack([X_normal_scaled, X_test_scaled])
    reference_scores = iso.score_samples(X_reference)
    score_min = float(reference_scores.min())
    score_max = float(reference_scores.max())

    # ── 4. Autoencoder ─────────────────────────────────────────
    ae = train_autoencoder_sklearn(X_normal_scaled)

    # ── 5. Save ────────────────────────────────────────────────
    joblib.dump(iso, os.path.join(OUTPUT_DIR, "isolation_forest.pkl"))
    joblib.dump(scaler, os.path.join(OUTPUT_DIR, "scaler.pkl"))
    joblib.dump(ae, os.path.join(OUTPUT_DIR, "autoencoder.pkl"))

    # Save metadata
    metadata = {
        "model_version": "1.0.0",
        "features": FEATURE_COLUMNS,
        "training_samples": len(X_normal),
        "test_samples": len(X_test),
        "fraud_rate": float(y.mean()),
        "isolation_forest": iso_metrics,
        "isolation_forest_score_range": {
            "min": score_min,
            "max": score_max,
        },
    }
    with open(os.path.join(OUTPUT_DIR, "metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    logger.info(
        "Models saved",
        path=OUTPUT_DIR,
        files=["isolation_forest.pkl", "scaler.pkl", "autoencoder.pkl", "metadata.json"],
    )
    print(f"\n✅ Training complete. Models saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    import structlog
    structlog.configure(processors=[structlog.dev.ConsoleRenderer()])
    main()
