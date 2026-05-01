"""SQLAlchemy models for the storage consumer."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Float, Integer, String

from app.db.database import Base


class AirQualityEventRecord(Base):
    __tablename__ = "air_quality_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(64), unique=True, index=True, nullable=False)
    event_type = Column(String(40), index=True, nullable=False)
    city = Column(String(120), index=True, nullable=False)
    location = Column(String(200), nullable=False)
    country = Column(String(8), nullable=False)
    metric = Column(String(20), index=True, nullable=False)
    old_value = Column(Float, nullable=True)
    new_value = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)
    severity = Column(String(10), index=True, nullable=False)
    message = Column(String(500), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    source = Column(String(40), nullable=False, default="OpenAQ")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
