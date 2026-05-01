import { useEffect, useRef, useState } from "react";
import ConnectionStatus from "./components/ConnectionStatus";
import MetricCards from "./components/MetricCards";
import EventFeed from "./components/EventFeed";
import AlertPanel from "./components/AlertPanel";
import AnalyticsPanel from "./components/AnalyticsPanel";
import type { AirQualityEvent, AnalyticsSummary, HealthInfo } from "./types";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ??
  "http://localhost:8000";
const WS_URL =
  (import.meta.env.VITE_WS_URL as string | undefined) ??
  "ws://localhost:8000/ws/air-quality-events";

const MAX_EVENTS = 100;

export default function App() {
  const [events, setEvents] = useState<AirQualityEvent[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  // Initial fetches.
  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealth(null));

    fetch(`${API_BASE}/events/history`)
      .then((r) => r.json())
      .then((d) => {
        if (Array.isArray(d.events)) {
          setEvents([...d.events].reverse().slice(0, MAX_EVENTS));
        }
      })
      .catch(() => undefined);
  }, []);

  // Periodic analytics polling.
  useEffect(() => {
    const fetchAnalytics = () =>
      fetch(`${API_BASE}/analytics/summary`)
        .then((r) => r.json())
        .then(setAnalytics)
        .catch(() => undefined);
    fetchAnalytics();
    const id = window.setInterval(fetchAnalytics, 5000);
    return () => window.clearInterval(id);
  }, []);

  // WebSocket with simple reconnect.
  useEffect(() => {
    let cancelled = false;
    let retry: number | undefined;

    const connect = () => {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => setConnected(true);
      ws.onclose = () => {
        setConnected(false);
        if (!cancelled) retry = window.setTimeout(connect, 2000);
      };
      ws.onerror = () => ws.close();
      ws.onmessage = (msg) => {
        try {
          const evt = JSON.parse(msg.data) as AirQualityEvent;
          setEvents((prev) => [evt, ...prev].slice(0, MAX_EVENTS));
        } catch {
          /* ignore malformed */
        }
      };
    };

    connect();
    return () => {
      cancelled = true;
      if (retry) window.clearTimeout(retry);
      wsRef.current?.close();
    };
  }, []);

  return (
    <div className="app">
      <header>
        <div>
          <h1>Real-Time Air Quality Event Dashboard</h1>
          <div className="city">
            Tracking: {health ? `${health.city}, ${health.country}` : "…"}
            {health?.mock_mode && " · MOCK DATA"}
          </div>
        </div>
        <ConnectionStatus connected={connected} />
      </header>

      <div className="intro">
        This project polls OpenAQ air quality measurements, converts meaningful
        changes into Kafka events, and lets independent services consume the
        same event stream for alerts, storage, analytics, and live dashboard
        updates.
      </div>

      <div className="panel">
        <h2>Latest Readings</h2>
        <MetricCards latest={analytics?.latest_value_per_metric} />
      </div>

      <div className="grid">
        <div>
          <div className="panel">
            <h2>Live Event Feed</h2>
            <EventFeed events={events} />
          </div>
        </div>
        <div>
          <div className="panel">
            <h2>Alerts</h2>
            <AlertPanel events={events} />
          </div>
          <div className="panel">
            <h2>Analytics</h2>
            <AnalyticsPanel data={analytics} />
          </div>
        </div>
      </div>

      <footer>
        Kafka topic: <code>air-quality-events</code> · Consumers: alert,
        storage, analytics, dashboard
      </footer>
    </div>
  );
}
