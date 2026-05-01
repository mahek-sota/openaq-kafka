"""HTTP client for OpenAQ.

OpenAQ v2 has occasionally changed shape and is sometimes rate limited.
The client is defensive: it normalizes whatever it gets, and falls back
to mock data if the API is unreachable or USE_MOCK_DATA is true.
"""
from __future__ import annotations

import logging
import random
from datetime import datetime, timezone
from typing import List

import httpx

from app.config import get_settings
from app.schemas.events import Measurement

log = logging.getLogger(__name__)


class OpenAQClient:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._client = httpx.AsyncClient(timeout=15.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def fetch_latest(self) -> List[Measurement]:
        """Return latest measurements for the configured city.

        Falls back to mock data on any error (or when USE_MOCK_DATA is set),
        so the rest of the pipeline always has something to react to.
        """
        if self._settings.use_mock_data:
            return self._mock_measurements()

        try:
            url = f"{self._settings.openaq_base_url}/latest"
            params = {
                "city": self._settings.openaq_city,
                "country": self._settings.openaq_country,
                "limit": 50,
                "parameter": list(self._settings.tracked_parameters),
            }
            resp = await self._client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            measurements = self._normalize(data)
            if not measurements:
                log.warning("OpenAQ returned no measurements; using mock data")
                return self._mock_measurements()
            return measurements
        except (httpx.HTTPError, ValueError) as exc:
            log.warning("OpenAQ fetch failed (%s); using mock data", exc)
            return self._mock_measurements()

    # ----- helpers -----

    def _normalize(self, data: dict) -> List[Measurement]:
        out: List[Measurement] = []
        for result in data.get("results", []):
            location = result.get("location") or "Unknown station"
            city = result.get("city") or self._settings.openaq_city
            country = result.get("country") or self._settings.openaq_country
            for m in result.get("measurements", []) or []:
                parameter = (m.get("parameter") or "").lower()
                if parameter not in self._settings.tracked_parameters:
                    continue
                value = m.get("value")
                unit = m.get("unit") or ""
                last_updated = m.get("lastUpdated")
                if value is None:
                    continue
                try:
                    ts = (
                        datetime.fromisoformat(last_updated.replace("Z", "+00:00"))
                        if last_updated
                        else datetime.now(timezone.utc)
                    )
                except ValueError:
                    ts = datetime.now(timezone.utc)
                out.append(
                    Measurement(
                        city=city,
                        country=country,
                        location=location,
                        parameter=parameter,
                        value=float(value),
                        unit=unit,
                        timestamp=ts,
                    )
                )
        return out

    def _mock_measurements(self) -> List[Measurement]:
        """Generate plausible mock data so the demo runs without internet."""
        s = self._settings
        baseline = {"pm25": 15.0, "pm10": 30.0, "no2": 25.0, "o3": 40.0, "co": 1.0}
        units = {"pm25": "µg/m³", "pm10": "µg/m³", "no2": "ppb", "o3": "ppb", "co": "ppm"}
        stations = ["Downtown LA", "Long Beach", "Pasadena"]
        now = datetime.now(timezone.utc)
        out: List[Measurement] = []
        for station in stations:
            for param in s.tracked_parameters:
                # Add some random walk so the event detector has something to do.
                jitter = random.uniform(-0.4, 0.6) * baseline[param]
                value = max(0.1, baseline[param] + jitter)
                out.append(
                    Measurement(
                        city=s.openaq_city,
                        country=s.openaq_country,
                        location=station,
                        parameter=param,
                        value=round(value, 2),
                        unit=units[param],
                        timestamp=now,
                    )
                )
        return out
