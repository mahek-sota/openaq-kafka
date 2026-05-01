"""Background task that polls OpenAQ and publishes events to Kafka."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Optional

from app.config import get_settings
from app.kafka.producer import KafkaJsonProducer
from app.services.event_detector import EventDetector
from app.services.openaq_client import OpenAQClient

log = logging.getLogger(__name__)


class OpenAQProducerLoop:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._client = OpenAQClient()
        self._detector = EventDetector()
        self._producer = KafkaJsonProducer()
        self._task: Optional[asyncio.Task] = None
        self._stop = asyncio.Event()

    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run(), name="openaq-producer")
            log.info(
                "Started OpenAQ producer loop (city=%s, interval=%ss)",
                self._settings.openaq_city,
                self._settings.poll_interval_seconds,
            )

    async def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            await asyncio.gather(self._task, return_exceptions=True)
        await self._client.close()
        self._producer.flush()

    async def _run(self) -> None:
        while not self._stop.is_set():
            try:
                await self._tick()
            except Exception:  # noqa: BLE001
                log.exception("Producer tick failed")
            try:
                await asyncio.wait_for(
                    self._stop.wait(), timeout=self._settings.poll_interval_seconds
                )
            except asyncio.TimeoutError:
                pass

    async def _tick(self) -> None:
        measurements = await self._client.fetch_latest()
        if not measurements:
            log.warning("No measurements available this tick")
            return

        events = self._detector.detect(measurements)
        for evt in events:
            payload = json.loads(evt.model_dump_json())
            self._producer.publish(
                topic=self._settings.kafka_topic,
                key=f"{evt.location}:{evt.metric}",
                payload=payload,
            )
            log.info(
                "Published %s severity=%s metric=%s value=%s loc=%s",
                evt.event_type, evt.severity, evt.metric, evt.new_value, evt.location,
            )
        self._producer.flush()
