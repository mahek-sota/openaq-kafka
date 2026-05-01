"""Generic JSON Kafka consumer used by every service."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Awaitable, Callable, Optional

from confluent_kafka import Consumer, KafkaError, KafkaException

from app.config import get_settings

log = logging.getLogger(__name__)

Handler = Callable[[dict], Awaitable[None]]


class KafkaJsonConsumer:
    """Run a long-lived consume loop in an asyncio task."""

    def __init__(
        self,
        topic: str,
        group_id: str,
        handler: Handler,
        bootstrap_servers: Optional[str] = None,
    ) -> None:
        settings = get_settings()
        self._topic = topic
        self._group_id = group_id
        self._handler = handler
        self._consumer = Consumer(
            {
                "bootstrap.servers": bootstrap_servers or settings.kafka_bootstrap_servers,
                "group.id": group_id,
                "auto.offset.reset": "earliest",
                "enable.auto.commit": True,
            }
        )
        self._task: Optional[asyncio.Task] = None
        self._stop = asyncio.Event()

    def start(self) -> None:
        if self._task is not None:
            return
        self._consumer.subscribe([self._topic])
        self._task = asyncio.create_task(self._run(), name=f"consumer-{self._group_id}")
        log.info("Started consumer group=%s topic=%s", self._group_id, self._topic)

    async def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            await asyncio.gather(self._task, return_exceptions=True)
        try:
            self._consumer.close()
        except Exception:  # noqa: BLE001
            pass

    async def _run(self) -> None:
        loop = asyncio.get_running_loop()
        while not self._stop.is_set():
            # poll() is blocking; offload to a thread so the event loop stays responsive.
            msg = await loop.run_in_executor(None, self._consumer.poll, 1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    continue
                log.error("Kafka error in %s: %s", self._group_id, msg.error())
                continue
            try:
                payload = json.loads(msg.value().decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                log.warning("Skipping malformed message in %s: %s", self._group_id, exc)
                continue
            try:
                await self._handler(payload)
            except Exception:  # noqa: BLE001 — never let one bad event kill the loop
                log.exception("Handler error in %s", self._group_id)
