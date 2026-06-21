"""
Kafka Consumer Worker
Consumes raw transaction events → runs fraud detection → persists results
Run as: python -m app.kafka.consumer
"""
import asyncio
import json
import signal
import structlog
from aiokafka import AIOKafkaConsumer

from app.core.config import settings
from app.core.logging import setup_logging
from app.db.session import AsyncSessionLocal
from app.db.redis_client import redis_client
from app.services.transaction import transaction_service
from app.ml.fraud_engine import fraud_engine

logger = structlog.get_logger()
_running = True


async def handle_transaction_event(message_value: dict):
    """Process a single transaction event from Kafka."""
    # Allow synchronous API call to write and commit the transaction first
    await asyncio.sleep(1)
    
    async with AsyncSessionLocal() as db:
        try:
            # Check if transaction already exists in database
            txn_id = message_value.get("transaction_id")
            if txn_id:
                from sqlalchemy import select
                from app.db.models import Transaction
                exist_result = await db.execute(
                    select(Transaction).where(Transaction.external_id == txn_id)
                )
                if exist_result.scalar_one_or_none():
                    logger.info("kafka_transaction_already_processed", transaction_id=txn_id)
                    return

            result = await transaction_service.process_transaction(db, message_value)
            await db.commit()
            logger.info(
                "kafka_transaction_processed",
                transaction_id=result.get("transaction_id"),
                risk_level=result.get("risk_level"),
            )
        except Exception as e:
            await db.rollback()
            logger.error("kafka_transaction_failed", error=str(e), payload=message_value)


async def consume_transactions():
    """Main consumer loop for transaction events."""
    consumer = AIOKafkaConsumer(
        settings.KAFKA_TRANSACTION_TOPIC,
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        group_id=settings.KAFKA_GROUP_ID,
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        max_poll_records=10,
        session_timeout_ms=30000,
        heartbeat_interval_ms=10000,
    )

    await consumer.start()
    logger.info(
        "Kafka consumer started",
        topic=settings.KAFKA_TRANSACTION_TOPIC,
        group=settings.KAFKA_GROUP_ID,
    )

    try:
        async for msg in consumer:
            if not _running:
                break
            logger.debug(
                "kafka_message_received",
                topic=msg.topic,
                partition=msg.partition,
                offset=msg.offset,
            )
            await handle_transaction_event(msg.value)
    finally:
        await consumer.stop()
        logger.info("Kafka consumer stopped")


async def main():
    setup_logging()

    # Connect dependencies
    await redis_client.connect()
    fraud_engine.load_models()

    def shutdown(sig, frame):
        global _running
        logger.info("Shutdown signal received")
        _running = False

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    await consume_transactions()

    await redis_client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
