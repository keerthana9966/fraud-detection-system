"""Application configuration using pydantic-settings."""
from typing import List
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://fraud_user:securepassword@localhost:5432/fraud_detection"

    # Redis
    REDIS_URL: str = "redis://:redispassword@localhost:6379/0"
    REDIS_CACHE_TTL: int = 3600  # 1 hour

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TRANSACTION_TOPIC: str = "transactions.raw"
    KAFKA_PREDICTION_TOPIC: str = "transactions.predictions"
    KAFKA_ALERT_TOPIC: str = "fraud.alerts"
    KAFKA_GROUP_ID: str = "fraud-detection-group"

    # Auth / Security
    SECRET_KEY: str = "supersecretkey-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # CORS
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://frontend:3000",
    ]

    # ML Models
    ML_MODELS_PATH: str = "./ml_models"
    FRAUD_THRESHOLD_SUSPICIOUS: float = 0.4
    FRAUD_THRESHOLD_FRAUD: float = 0.7

    # Behavioral Analysis
    VELOCITY_WINDOW_1H: int = 3600   # seconds
    VELOCITY_WINDOW_24H: int = 86400
    MAX_VELOCITY_1H: int = 10
    MAX_VELOCITY_24H: int = 50

    # Geolocation
    MAX_TRAVEL_SPEED_KMH: float = 900.0  # max realistic speed (plane)

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
