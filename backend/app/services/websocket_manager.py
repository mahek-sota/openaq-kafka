"""Keep track of connected WebSocket clients and broadcast events to them."""
from __future__ import annotations

import asyncio
import logging
from typing import Set

from fastapi import WebSocket

log = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self) -> None:
        self._clients: Set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._clients.add(ws)
        log.info("WebSocket connected (%d total)", len(self._clients))

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self._clients.discard(ws)
        log.info("WebSocket disconnected (%d remaining)", len(self._clients))

    async def broadcast(self, payload: dict) -> None:
        if not self._clients:
            return
        async with self._lock:
            targets = list(self._clients)
        dead: list[WebSocket] = []
        for client in targets:
            try:
                await client.send_json(payload)
            except Exception:  # noqa: BLE001
                dead.append(client)
        if dead:
            async with self._lock:
                for c in dead:
                    self._clients.discard(c)
