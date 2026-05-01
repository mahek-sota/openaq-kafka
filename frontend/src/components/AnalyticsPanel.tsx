import type { AnalyticsSummary } from "../types";

interface Props {
  data: AnalyticsSummary | null;
}

export default function AnalyticsPanel({ data }: Props) {
  if (!data) {
    return <div style={{ color: "var(--muted)" }}>Loading analytics…</div>;
  }

  return (
    <div>
      <div className="kv">
        <span className="k">Total events</span>
        <span className="v">{data.total_events}</span>
      </div>

      <div className="section-title">Events by metric</div>
      <div className="kv">
        {Object.entries(data.events_by_metric).map(([k, v]) => (
          <span key={k} className="k">
            {k.toUpperCase()}
            <span className="v" style={{ float: "right" }}>{v}</span>
          </span>
        ))}
      </div>

      <div className="section-title">Events by severity</div>
      <div className="kv">
        {(["low", "medium", "high"] as const).map((s) => (
          <span key={s} className="k">
            {s}
            <span className="v" style={{ float: "right" }}>
              {data.events_by_severity[s] ?? 0}
            </span>
          </span>
        ))}
      </div>

      <div className="section-title">Latest values</div>
      <div className="kv">
        {Object.entries(data.latest_value_per_metric).map(([k, v]) => (
          <span key={k} className="k">
            {k.toUpperCase()}
            <span className="v" style={{ float: "right" }}>
              {v.value} {v.unit}
            </span>
          </span>
        ))}
      </div>

      {data.top_alert_locations.length > 0 && (
        <>
          <div className="section-title">Top alert locations</div>
          <div className="kv">
            {data.top_alert_locations.map(([loc, n]) => (
              <span key={loc} className="k">
                {loc}
                <span className="v" style={{ float: "right" }}>{n}</span>
              </span>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
