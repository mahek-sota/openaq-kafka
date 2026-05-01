"""Compare current measurements with previous values and emit events.

This is where Kafka's value really shows up: a single measurement change
becomes a structured event that any number of independent consumers can
react to. The detector itself doesn't know or care who is listening.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Tuple

from app.config import get_settings
from app.schemas.events import AirQualityEvent, Measurement

log = logging.getLogger(__name__)


class EventDetector:
    def __init__(self) -> None:
        self._settings = get_settings()
        # key = (location, parameter), value = last value seen
        self._last_values: Dict[Tuple[str, str], float] = {}

    def detect(self, measurements: List[Measurement]) -> List[AirQualityEvent]:
        events: List[AirQualityEvent] = []
        for m in measurements:
            key = (m.location, m.parameter)
            old = self._last_values.get(key)
            self._last_values[key] = m.value

            # Always emit a snapshot so the dashboard never goes stale.
            events.append(self._make_snapshot(m))

            # Sensor update (low-noise heartbeat for analytics).
            events.append(self._make_event(m, old, "SENSOR_UPDATE", "low",
                                            f"{m.parameter.upper()} reading {m.value} {m.unit}"))

            # Threshold breach events.
            threshold_event = self._maybe_threshold(m)
            if threshold_event:
                events.append(threshold_event)

            # Spike / drop events (need a previous value).
            if old is not None:
                change_event = self._maybe_spike_or_drop(m, old)
                if change_event:
                    events.append(change_event)

        return events

    # ----- helpers -----

    def _make_snapshot(self, m: Measurement) -> AirQualityEvent:
        return AirQualityEvent(
            event_id=str(uuid.uuid4()),
            event_type="AQI_SNAPSHOT",
            city=m.city,
            location=m.location,
            country=m.country,
            metric=m.parameter,
            old_value=None,
            new_value=m.value,
            unit=m.unit,
            severity="low",
            message=f"Snapshot: {m.parameter.upper()} = {m.value} {m.unit} at {m.location}",
            timestamp=datetime.now(timezone.utc),
        )

    def _make_event(
        self,
        m: Measurement,
        old: float | None,
        event_type: str,
        severity: str,
        message: str,
    ) -> AirQualityEvent:
        return AirQualityEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type,  # type: ignore[arg-type]
            city=m.city,
            location=m.location,
            country=m.country,
            metric=m.parameter,
            old_value=old,
            new_value=m.value,
            unit=m.unit,
            severity=severity,  # type: ignore[arg-type]
            message=message,
            timestamp=datetime.now(timezone.utc),
        )

    def _maybe_threshold(self, m: Measurement) -> AirQualityEvent | None:
        threshold = self._settings.high_thresholds.get(m.parameter)
        if threshold is None or m.value < threshold:
            return None
        if m.parameter == "pm25":
            etype, msg = "HIGH_PM25", f"PM2.5 above {threshold} ({m.value} {m.unit}) at {m.location}"
        elif m.parameter == "pm10":
            etype, msg = "HIGH_PM10", f"PM10 above {threshold} ({m.value} {m.unit}) at {m.location}"
        elif m.parameter == "o3":
            etype, msg = "OZONE_ALERT", f"Ozone above {threshold} ({m.value} {m.unit}) at {m.location}"
        else:
            etype, msg = "POLLUTION_SPIKE", f"{m.parameter.upper()} above {threshold} ({m.value} {m.unit})"
        return self._make_event(m, None, etype, "high", msg)

    def _maybe_spike_or_drop(self, m: Measurement, old: float) -> AirQualityEvent | None:
        delta = m.value - old
        if abs(delta) < self._settings.spike_absolute_change:
            return None
        # Avoid divide-by-zero on first reading
        rel = abs(delta) / max(old, 0.01)
        if rel < self._settings.spike_relative_change:
            return None
        if delta > 0:
            return self._make_event(
                m, old, "POLLUTION_SPIKE", "medium",
                f"{m.parameter.upper()} increased from {old} to {m.value} {m.unit}",
            )
        return self._make_event(
            m, old, "POLLUTION_DROP", "low",
            f"{m.parameter.upper()} decreased from {old} to {m.value} {m.unit}",
        )
