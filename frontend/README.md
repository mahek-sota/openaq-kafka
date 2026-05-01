# frontend

React + Vite + TypeScript dashboard for the kafka-air-quality-events
pipeline. Subscribes to the backend's WebSocket and renders a live feed,
metric cards, alerts, and rolling analytics. See the top-level `README.md`
for the full architecture.

## Layout

```
src/
  main.tsx                  React entry
  App.tsx                   Top-level layout, WS + REST wiring
  styles.css                Dark-theme styles
  types.ts                  Shared TS types (event, analytics, health)
  components/
    ConnectionStatus.tsx    WS status pill
    MetricCards.tsx         Latest PM2.5, PM10, NO2, O3, CO
    EventFeed.tsx           Live event list (auto-trims to 100)
    AlertPanel.tsx          Medium/high severity events
    AnalyticsPanel.tsx      Counters from /analytics/summary
```

## Environment variables

| Variable             | Default                                         |
|----------------------|-------------------------------------------------|
| `VITE_API_BASE_URL`  | `http://localhost:8000`                         |
| `VITE_WS_URL`        | `ws://localhost:8000/ws/air-quality-events`     |

## Running locally without Docker

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173. The backend must be reachable at
`VITE_API_BASE_URL`. Easiest path is still `docker compose up` from the
repo root.

## Build

```bash
npm run build
```

Produces a static bundle in `dist/`.
