"""Kafka async producer for publishing transaction events."""
import json
import structlog
from aiokafka import AIOKafkaProducer
from app.core.config import settings

logger = structlog.get_logger()


class KafkaProducerClient:
    def __init__(self):
        self._producer: AIOKafkaProducer | None = None

    async def start(self):
        self._producer = AIOKafkaProducer(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8") if k else None,
            compression_type="gzip",
            acks="all",  # strongest delivery guarantee
            max_batch_size=32768,
            linger_ms=5,
        )
        await self._producer.start()
        logger.info("Kafka producer started", servers=settings.KAFKA_BOOTSTRAP_SERVERS)

    async def stop(self):
        if self._producer:
            await self._producer.stop()

    async def publish(self, topic: str, value: dict, key: str = None):
        if not self._producer:
            logger.warning("Kafka producer not started, skipping publish")
            return
        try:
            await self._producer.send_and_wait(topic, value=value, key=key)
            logger.debug("kafka_published", topic=topic, key=key)
        except Exception as e:
            logger.error("kafka_publish_failed", topic=topic, error=str(e))


kafka_producer = KafkaProducerClient()
