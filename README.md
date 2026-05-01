# kafka-air-quality-events

A small, self-contained learning project that demonstrates **Apache Kafka as
an event backbone** — not just a logging system. The pipeline polls
[OpenAQ](https://openaq.org) for air-quality measurements, converts
meaningful changes into structured events, and publishes them to a single
Kafka topic. Four independent services consume the same stream and each
react differently:

- **alert-service** — prints formatted alerts for spikes and threshold breaches
- **storage-service** — persists every event into PostgreSQL
- **analytics-service** — maintains rolling counters served via REST
- **dashboard-service** — pushes events to the React UI over WebSocket

The whole thing runs locally with `docker compose up`.

---

## Why Kafka?

If we just polled OpenAQ from the React app every minute, we would get a
single consumer doing one thing. With Kafka the picture changes:

1. **One change → many reactions.** A PM2.5 spike fans out to alerting,
   storage, analytics, and the dashboard — independently, without the
   producer knowing or caring who is listening.
2. **Decoupling.** Adding a new consumer (say, an SMS notifier) only requires
   subscribing to the topic with a new consumer group. The producer doesn't
   change.
3. **Replay.** Each consumer group keeps its own offset. A new analytics
   service can rewind to the start of the topic and recompute without
   bothering the producer.
4. **Backpressure tolerance.** A slow consumer doesn't block the others.

This is the difference between *querying* an API and *streaming* events.

## Architecture

```
+-----------------+      +---------+      +---------+
|  OpenAQ API     | ---> | OpenAQ  | ---> |         |  air-quality-events
| (or mock data)  |      | Producer|----> |  KAFKA  | ---------------------+
+-----------------+      +---------+      |  topic  |                      |
                              ^           +---------+                      |
                              | poll every 60s            +---------------+|
                                                          |               ||
                            +-----------------+-----------+               ||
                            |                 |           |               ||
                  +---------v----+  +---------v----+  +---v---------+  +--v----------+
                  | alert-service|  |storage-service| |analytics-svc|  |dashboard-svc|
                  | (group 1)    |  | (group 2)     | |(group 3)    |  |(group 4)    |
                  +--------------+  +-------+-------+ +------+------+  +------+------+
                                            |                |                 |
                                       +----v-----+    +-----v-----+   +-------v-----+
                                       |Postgres  |    | in-memory |   | WebSocket   |
                                       |events tbl|    | counters  |   | -> React UI |
                                       +----------+    +-----------+   +-------------+
```

## Event schema

```json
{
  "event_id": "uuid",
  "event_type": "POLLUTION_SPIKE",
  "city": "Los Angeles",
  "location": "Downtown LA",
  "country": "US",
  "metric": "pm25",
  "old_value": 12.4,
  "new_value": 35.8,
  "unit": "µg/m³",
  "severity": "medium",
  "message": "PM2.5 increased from 12.4 to 35.8 µg/m³",
  "timestamp": "2025-09-12T14:32:11.000Z",
  "source": "OpenAQ"
}
```

Event types: `AQI_SNAPSHOT`, `POLLUTION_SPIKE`, `POLLUTION_DROP`,
`HIGH_PM25`, `HIGH_PM10`, `OZONE_ALERT`, `SENSOR_UPDATE`.

Severity (configurable in `backend/app/config.py`):
- `low` — small change or routine snapshot
- `medium` — a meaningful relative spike (default ≥30% and ≥5 absolute)
- `high` — threshold breach (e.g. PM2.5 ≥ 35 µg/m³ or PM10 ≥ 100 µg/m³)

## How each consumer works

| Consumer | Group ID | Responsibility |
|---|---|---|
| Alert | `alert-service` | Filters to `POLLUTION_SPIKE`, `HIGH_PM25`, `HIGH_PM10`, `OZONE_ALERT` and prints them with severity markers |
| Storage | `storage-service` | Inserts every event into the `air_quality_events` Postgres table |
| Analytics | `analytics-service` | Updates rolling Counters; exposes `/analytics/summary` |
| Dashboard | `dashboard-service` | Keeps the last 50 events and broadcasts each new one to all connected WebSocket clients |

Because each one uses a **distinct consumer group**, Kafka delivers a copy
of every message to each. Within a group, partitions would be load-balanced
across instances — for the demo each runs as a single consumer.

## Running locally

Prerequisites: Docker + Docker Compose.

```bash
cd kafka-air-quality-events
docker compose up --build
```

Services started:

- Kafka + Zookeeper
- PostgreSQL (`localhost:5432`, user/pass `airquality/airquality`)
- Backend FastAPI (`http://localhost:8000`)
- Frontend React (`http://localhost:5173`)

Open `http://localhost:5173` for the dashboard.

If OpenAQ is unreachable from your network (or rate-limited) the OpenAQ
client falls back to plausible mock data so the pipeline keeps producing
events. You can also force mock mode by setting `USE_MOCK_DATA=true` in
the backend service environment.

## Testing the API

```bash
# health
curl http://localhost:8000/health

# latest event seen by the dashboard consumer
curl http://localhost:8000/events/latest

# rolling history (max 50)
curl http://localhost:8000/events/history

# analytics summary
curl http://localhost:8000/analytics/summary
```

### Testing the WebSocket

Using `websocat` (or any WS client):

```bash
websocat ws://localhost:8000/ws/air-quality-events
```

You should see every event as soon as the producer publishes it.

### Inspecting Postgres

```bash
docker exec -it kafka-aq-postgres psql -U airquality -d airquality \
  -c "SELECT event_type, severity, metric, new_value, location \
      FROM air_quality_events ORDER BY id DESC LIMIT 20;"
```

### Inspecting Kafka

```bash
docker exec -it kafka-aq-kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 --topic air-quality-events --from-beginning
```

## Configuration

All knobs live in environment variables (see `.env.example`). The most
useful ones:

| Variable | Default | Purpose |
|---|---|---|
| `OPENAQ_CITY` | `Los Angeles` | City to track |
| `OPENAQ_COUNTRY` | `US` | Country code |
| `POLL_INTERVAL_SECONDS` | `60` | How often to fetch OpenAQ |
| `USE_MOCK_DATA` | `false` | Skip OpenAQ entirely and use generated data |
| `KAFKA_TOPIC` | `air-quality-events` | Topic name |

Severity thresholds are in `backend/app/config.py`.

## Future extensions

- A second producer (e.g. weather or wildfire) emitting onto the same topic
- Geo-fencing: alert only on events within a bounding box
- A Slack/Discord webhook consumer
- Persisting analytics in Postgres (or TimescaleDB) for historical charts
- Multiple cities at once, partitioned by `city:metric`
- Replay tooling: a CLI that resets a consumer group's offsets
