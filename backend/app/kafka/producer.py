"""Thin wrapper around confluent-kafka Producer for JSON events."""
from __future__ import annotations

import json
import logging
from typing import Optional

from confluent_kafka import Producer

from app.config import get_settings

log = logging.getLogger(__name__)


class KafkaJsonProducer:
    def __init__(self, bootstrap_servers: Optional[str] = None) -> None:
        settings = get_settings()
        self._producer = Producer(
            {
                "bootstrap.servers": bootstrap_servers or settings.kafka_bootstrap_servers,
                "client.id": "openaq-event-producer",
                "linger.ms": 50,
            }
        )

    def _delivery(self, err, msg) -> None:
        if err is not None:
            log.error("Kafka delivery failed: %s", err)
        else:
            log.debug("Delivered to %s [%d] @ %d", msg.topic(), msg.partition(), msg.offset())

    def publish(self, topic: str, key: str, payload: dict) -> None:
        self._producer.produce(
            topic=topic,
            key=key.encode("utf-8") if key else None,
            value=json.dumps(payload, default=str).encode("utf-8"),
            callback=self._delivery,
        )
        # Trigger delivery callbacks. Non-blocking.
        self._producer.poll(0)

    def flush(self, timeout: float = 5.0) -> None:
        self._producer.flush(timeout)
