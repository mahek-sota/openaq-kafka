import type { AnalyticsSummary } from "../types";

interface Props {
  latest: AnalyticsSummary["latest_value_per_metric"] | undefined;
}

const METRICS: { key: string; label: string }[] = [
  { key: "pm25", label: "PM2.5" },
  { key: "pm10", label: "PM10" },
  { key: "no2", label: "NO₂" },
  { key: "o3", label: "O₃" },
  { key: "co", label: "CO" },
];

export default function MetricCards({ latest }: Props) {
  return (
    <div className="metric-cards">
      {METRICS.map((m) => {
        const data = latest?.[m.key];
        return (
          <div key={m.key} className="metric-card">
            <div className="label">{m.label}</div>
            <div className="value">
              {data ? data.value : "—"}
              {data && <span className="unit">{data.unit}</span>}
            </div>
            <div className="loc">{data?.location ?? "no data yet"}</div>
          </div>
        );
      })}
    </div>
  );
}
