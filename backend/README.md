# backend

FastAPI service that runs the OpenAQ → Kafka producer and four independent
Kafka consumers (alert, storage, analytics, dashboard) in the same process.
See the top-level `README.md` for architecture, event schema, and the
end-to-end run instructions.

## Layout

```
app/
  main.py                  FastAPI app + lifespan that starts producer/consumers
  config.py                Env-backed settings (Pydantic), thresholds
  kafka/
    producer.py            JSON wrapper over confluent-kafka Producer
    consumer.py            Async-friendly JSON consumer loop
  producers/
    openaq_producer.py     Polls OpenAQ every N seconds, publishes events
  consumers/
    alert_consumer.py      Group: alert-service
    storage_consumer.py    Group: storage-service (writes Postgres)
    analytics_consumer.py  Group: analytics-service (in-memory counters)
    dashboard_consumer.py  Group: dashboard-service (broadcasts to WS)
  db/
    database.py            SQLAlchemy engine + session
    models.py              air_quality_events table
  services/
    openaq_client.py       httpx client w/ mock-data fallback
    event_detector.py      Compares old/new values, emits typed events
    websocket_manager.py   Tracks connected clients, broadcasts payloads
  schemas/
    events.py              Pydantic models (AirQualityEvent, Measurement)
```

## Endpoints

| Method | Path                          | Notes                                |
|--------|-------------------------------|--------------------------------------|
| GET    | `/health`                     | City being tracked, mock-mode flag   |
| GET    | `/events/latest`              | Last event the dashboard consumer saw|
| GET    | `/events/history`             | Up to 50 most-recent events          |
| GET    | `/analytics/summary`          | Rolling counters, latest values      |
| WS     | `/ws/air-quality-events`      | Live feed for the React UI           |

## Configuration

All knobs are environment variables — see `.env.example` at the repo root.
Severity thresholds (`pm25 ≥ 35`, `pm10 ≥ 100`, etc.) live in
`app/config.py`.

## Running locally without Docker

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Point at a running Kafka and Postgres, then:
uvicorn app.main:app --reload --port 8000
```

Easiest path is still `docker compose up` from the repo root.
