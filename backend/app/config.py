"""Centralized configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from typing import Dict

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Kafka
    kafka_bootstrap_servers: str = "kafka:29092"
    kafka_topic: str = "air-quality-events"

    # Postgres
    database_url: str = (
        "postgresql+psycopg2://airquality:airquality@postgres:5432/airquality"
    )

    # OpenAQ
    openaq_base_url: str = "https://api.openaq.org/v2"
    openaq_city: str = "Los Angeles"
    openaq_country: str = "US"
    poll_interval_seconds: int = 60

    # If OpenAQ is down or rate-limited we fall back to mock data so the
    # whole pipeline keeps producing events and the demo stays usable.
    use_mock_data: bool = False

    log_level: str = "INFO"

    # Pollutants we care about. OpenAQ uses lowercase names.
    tracked_parameters: tuple[str, ...] = ("pm25", "pm10", "no2", "o3", "co")

    # Severity thresholds. Tunable here so the demo can be tweaked easily.
    # Values are in OpenAQ's typical units (µg/m³ for particulate matter,
    # ppm/ppb for gases). These are intentionally simple, not regulatory.
    high_thresholds: Dict[str, float] = {
        "pm25": 35.0,
        "pm10": 100.0,
        "no2": 100.0,
        "o3": 70.0,
        "co": 9.0,
    }

    # A relative change (>=) of this size counts as a "spike" or "drop".
    spike_relative_change: float = 0.30   # 30%
    spike_absolute_change: float = 5.0    # ignore tiny noise below this

    # How often the producer emits a snapshot event even when nothing changed,
    # so the dashboard never goes stale. Multiplier of poll interval.
    snapshot_every_n_polls: int = 1


@lru_cache
def get_settings() -> Settings:
    return Settings()
