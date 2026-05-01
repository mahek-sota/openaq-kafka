"""Dashboard consumer: keeps recent events and pushes them to WebSocket clients."""
from __future__ import annotations

import logging
from collections import deque
from typing import Deque, List

from app.config import get_settings
from app.kafka.consumer import KafkaJsonConsumer
from app.services.websocket_manager import WebSocketManager

log = logging.getLogger(__name__)

MAX_HISTORY = 50


class DashboardConsumer:
    GROUP_ID = "dashboard-service"

    def __init__(self, ws_manager: WebSocketManager) -> None:
        s = get_settings()
        self._ws = ws_manager
        self._consumer = KafkaJsonConsumer(
            topic=s.kafka_topic,
            group_id=self.GROUP_ID,
            handler=self._handle,
        )
        self._history: Deque[dict] = deque(maxlen=MAX_HISTORY)

    def start(self) -> None:
        self._consumer.start()

    async def stop(self) -> None:
        await self._consumer.stop()

    async def _handle(self, payload: dict) -> None:
        self._history.append(payload)
        await self._ws.broadcast(payload)

    def latest(self) -> dict | None:
        return self._history[-1] if self._history else None

    def history(self) -> List[dict]:
        return list(self._history)
