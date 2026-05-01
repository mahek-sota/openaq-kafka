"""Alert consumer: prints formatted alerts for high-severity / threshold events."""
from __future__ import annotations

import logging

from app.config import get_settings
from app.kafka.consumer import KafkaJsonConsumer

log = logging.getLogger(__name__)

ALERT_TYPES = {"POLLUTION_SPIKE", "HIGH_PM25", "HIGH_PM10", "OZONE_ALERT"}


class AlertConsumer:
    GROUP_ID = "alert-service"

    def __init__(self) -> None:
        s = get_settings()
        self._consumer = KafkaJsonConsumer(
            topic=s.kafka_topic,
            group_id=self.GROUP_ID,
            handler=self._handle,
        )

    def start(self) -> None:
        self._consumer.start()

    async def stop(self) -> None:
        await self._consumer.stop()

    async def _handle(self, payload: dict) -> None:
        if payload.get("event_type") not in ALERT_TYPES:
            return
        sev = payload.get("severity", "low").upper()
        marker = "!!!" if sev == "HIGH" else "!"
        log.warning(
            "%s ALERT [%s] %s @ %s — %s",
            marker, sev, payload.get("event_type"),
            payload.get("location"), payload.get("message"),
        )
