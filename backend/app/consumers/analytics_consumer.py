"""Analytics consumer: maintains in-memory rolling counters."""
from __future__ import annotations

import logging
from collections import Counter, defaultdict
from typing import Dict

from app.config import get_settings
from app.kafka.consumer import KafkaJsonConsumer

log = logging.getLogger(__name__)


class AnalyticsConsumer:
    GROUP_ID = "analytics-service"

    def __init__(self) -> None:
        s = get_settings()
        self._consumer = KafkaJsonConsumer(
            topic=s.kafka_topic,
            group_id=self.GROUP_ID,
            handler=self._handle,
        )
        self.events_by_metric: Counter = Counter()
        self.events_by_severity: Counter = Counter()
        self.events_by_type: Counter = Counter()
        self.latest_value_per_metric: Dict[str, dict] = {}
        self.alerts_by_location: Counter = Counter()
        self.total_events: int = 0

    def start(self) -> None:
        self._consumer.start()

    async def stop(self) -> None:
        await self._consumer.stop()

    async def _handle(self, payload: dict) -> None:
        self.total_events += 1
        metric = payload.get("metric")
        severity = payload.get("severity")
        etype = payload.get("event_type")
        location = payload.get("location")

        if metric:
            self.events_by_metric[metric] += 1
            self.latest_value_per_metric[metric] = {
                "value": payload.get("new_value"),
                "unit": payload.get("unit"),
                "location": location,
                "timestamp": payload.get("timestamp"),
            }
        if severity:
            self.events_by_severity[severity] += 1
        if etype:
            self.events_by_type[etype] += 1
        if severity in ("medium", "high") and location:
            self.alerts_by_location[location] += 1

    def summary(self) -> dict:
        return {
            "total_events": self.total_events,
            "events_by_metric": dict(self.events_by_metric),
            "events_by_severity": dict(self.events_by_severity),
            "events_by_type": dict(self.events_by_type),
            "latest_value_per_metric": self.latest_value_per_metric,
            "top_alert_locations": self.alerts_by_location.most_common(5),
        }
