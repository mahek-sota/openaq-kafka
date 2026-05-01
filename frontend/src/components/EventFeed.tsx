import type { AirQualityEvent } from "../types";

interface Props {
  events: AirQualityEvent[];
}

function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString();
  } catch {
    return iso;
  }
}

export default function EventFeed({ events }: Props) {
  if (events.length === 0) {
    return <div style={{ color: "var(--muted)" }}>Waiting for events…</div>;
  }
  return (
    <div className="event-list">
      {events.map((e) => (
        <div key={e.event_id} className={`event ${e.severity}`}>
          <span className="ts">{formatTime(e.timestamp)}</span>
          <span className="type">
            <span className={`severity-pill ${e.severity}`}>{e.severity}</span>{" "}
            {e.event_type}
          </span>
          <span className="msg">{e.message}</span>
        </div>
      ))}
    </div>
  );
}
