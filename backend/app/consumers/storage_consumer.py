"""Storage consumer: persists every event to Postgres."""
from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.db.database import SessionLocal
from app.db.models import AirQualityEventRecord
from app.kafka.consumer import KafkaJsonConsumer

log = logging.getLogger(__name__)


class StorageConsumer:
    GROUP_ID = "storage-service"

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
        ts = payload.get("timestamp")
        try:
            ts_parsed = datetime.fromisoformat(ts) if isinstance(ts, str) else datetime.utcnow()
        except ValueError:
            ts_parsed = datetime.utcnow()

        record = AirQualityEventRecord(
            event_id=payload["event_id"],
            event_type=payload["event_type"],
            city=payload["city"],
            location=payload["location"],
            country=payload["country"],
            metric=payload["metric"],
            old_value=payload.get("old_value"),
            new_value=payload["new_value"],
            unit=payload["unit"],
            severity=payload["severity"],
            message=payload["message"],
            timestamp=ts_parsed,
            source=payload.get("source", "OpenAQ"),
        )
        session = SessionLocal()
        try:
            session.add(record)
            session.commit()
        except IntegrityError:
            # Same event_id already stored — fine, Kafka can replay.
            session.rollback()
        except Exception:  # noqa: BLE001
            session.rollback()
            log.exception("Failed to persist event %s", payload.get("event_id"))
        finally:
            session.close()
