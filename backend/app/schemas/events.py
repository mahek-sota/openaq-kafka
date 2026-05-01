"""Pydantic schemas for air quality events flowing through Kafka."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

EventType = Literal[
    "AQI_SNAPSHOT",
    "POLLUTION_SPIKE",
    "POLLUTION_DROP",
    "HIGH_PM25",
    "HIGH_PM10",
    "OZONE_ALERT",
    "SENSOR_UPDATE",
]

Severity = Literal["low", "medium", "high"]


class AirQualityEvent(BaseModel):
    event_id: str
    event_type: EventType
    city: str
    location: str
    country: str
    metric: str
    old_value: Optional[float] = None
    new_value: float
    unit: str
    severity: Severity
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    source: str = "OpenAQ"


class Measurement(BaseModel):
    """Normalized OpenAQ measurement used internally before becoming an event."""

    city: str
    country: str
    location: str
    parameter: str
    value: float
    unit: str
    timestamp: datetime
