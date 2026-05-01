import type { AirQualityEvent } from "../types";

interface Props {
  events: AirQualityEvent[];
}

export default function AlertPanel({ events }: Props) {
  const alerts = events.filter(
    (e) => e.severity === "medium" || e.severity === "high"
  );
  if (alerts.length === 0) {
    return <div style={{ color: "var(--muted)" }}>No active alerts.</div>;
  }
  return (
    <div className="alert-list">
      {alerts.slice(0, 15).map((e) => (
        <div key={e.event_id} className={`alert-item ${e.severity}`}>
          <div className="alert-head">
            <span>{e.event_type}</span>
            <span className={`severity-pill ${e.severity}`}>{e.severity}</span>
          </div>
          <div>{e.message}</div>
          <div style={{ color: "var(--muted)", fontSize: 11, marginTop: 4 }}>
            {e.location} · {new Date(e.timestamp).toLocaleString()}
          </div>
        </div>
      ))}
    </div>
  );
}
