export type RunStatus = "running" | "success" | "failed" | "cancelled";
export type EventType = "llm_call" | "tool_call" | "tool_result" | "message" | "error" | "custom";

export interface RunSummary {
  id: string;
  external_id?: string;
  agent_name?: string;
  status: RunStatus;
  total_tokens: number;
  total_cost_usd: number;
  latency_ms?: number;
  started_at: string;
  ended_at?: string;
  event_count: number;
}

export interface AgentEvent {
  id: string;
  run_id: string;
  sequence: number;
  event_type: EventType;
  name?: string;
  input_payload?: Record<string, unknown>;
  output_payload?: Record<string, unknown>;
  tokens_used: number;
  cost_usd: number;
  latency_ms?: number;
  error?: string;
  timestamp: string;
}

export interface RunDetail extends RunSummary {
  input_payload?: Record<string, unknown>;
  output_payload?: Record<string, unknown>;
  error?: string;
  events: AgentEvent[];
}

export interface HourlyMetric {
  bucket: string;
  total_runs: number;
  successful_runs: number;
  failed_runs: number;
  total_events: number;
  total_tokens: number;
  total_cost_usd: number;
  avg_latency_ms?: number;
  p95_latency_ms?: number;
}

export interface DashboardSummary {
  total_runs_24h: number;
  success_rate_24h: number;
  total_tokens_24h: number;
  total_cost_24h: number;
  avg_latency_ms_24h?: number;
  error_rate_24h: number;
  hourly_metrics: HourlyMetric[];
}
