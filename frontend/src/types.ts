export type Severity = "low" | "medium" | "high";

export type EventType =
  | "AQI_SNAPSHOT"
  | "POLLUTION_SPIKE"
  | "POLLUTION_DROP"
  | "HIGH_PM25"
  | "HIGH_PM10"
  | "OZONE_ALERT"
  | "SENSOR_UPDATE";

export interface AirQualityEvent {
  event_id: string;
  event_type: EventType;
  city: string;
  location: string;
  country: string;
  metric: string;
  old_value: number | null;
  new_value: number;
  unit: string;
  severity: Severity;
  message: string;
  timestamp: string;
  source: string;
}

export interface AnalyticsSummary {
  total_events: number;
  events_by_metric: Record<string, number>;
  events_by_severity: Record<string, number>;
  events_by_type: Record<string, number>;
  latest_value_per_metric: Record<
    string,
    { value: number; unit: string; location: string; timestamp: string }
  >;
  top_alert_locations: [string, number][];
}

export interface HealthInfo {
  status: string;
  city: string;
  country: string;
  topic: string;
  mock_mode: boolean;
}
