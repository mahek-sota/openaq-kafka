"""FastAPI entry point.

Wires together:
- the OpenAQ -> Kafka producer loop
- four independent Kafka consumers (alert, storage, analytics, dashboard)
- HTTP + WebSocket endpoints used by the React dashboard
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.consumers.alert_consumer import AlertConsumer
from app.consumers.analytics_consumer import AnalyticsConsumer
from app.consumers.dashboard_consumer import DashboardConsumer
from app.consumers.storage_consumer import StorageConsumer
from app.db.database import init_db
from app.producers.openaq_producer import OpenAQProducerLoop
from app.services.websocket_manager import WebSocketManager

settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("app.main")


# Module-level singletons: simpler than dependency injection for a demo.
ws_manager = WebSocketManager()
producer_loop = OpenAQProducerLoop()
alert_consumer = AlertConsumer()
storage_consumer = StorageConsumer()
analytics_consumer = AnalyticsConsumer()
dashboard_consumer = DashboardConsumer(ws_manager)


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("Initializing database...")
    try:
        init_db()
    except Exception:  # noqa: BLE001
        log.exception("DB init failed; storage consumer will retry on each message")

    log.info("Starting consumers and producer...")
    alert_consumer.start()
    storage_consumer.start()
    analytics_consumer.start()
    dashboard_consumer.start()
    producer_loop.start()
    try:
        yield
    finally:
        log.info("Shutting down...")
        await producer_loop.stop()
        await alert_consumer.stop()
        await storage_consumer.stop()
        await analytics_consumer.stop()
        await dashboard_consumer.stop()


app = FastAPI(title="Kafka Air Quality Events", lifespan=lifespan)

# CORS for the Vite dev server.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "city": settings.openaq_city,
        "country": settings.openaq_country,
        "topic": settings.kafka_topic,
        "mock_mode": settings.use_mock_data,
    }


@app.get("/events/latest")
async def events_latest() -> dict:
    return {"event": dashboard_consumer.latest()}


@app.get("/events/history")
async def events_history() -> dict:
    return {"events": dashboard_consumer.history()}


@app.get("/analytics/summary")
async def analytics_summary() -> dict:
    return analytics_consumer.summary()


@app.websocket("/ws/air-quality-events")
async def ws_events(websocket: WebSocket) -> None:
    await ws_manager.connect(websocket)
    # Send any history we already have so a fresh client isn't blank.
    for evt in dashboard_consumer.history():
        try:
            await websocket.send_json(evt)
        except Exception:  # noqa: BLE001
            break
    try:
        while True:
            # We don't expect inbound messages, but keep the socket alive.
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception:  # noqa: BLE001
        await ws_manager.disconnect(websocket)
