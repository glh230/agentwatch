import axios from "axios";
import type { DashboardSummary, HourlyMetric, RunDetail, RunSummary } from "../types";

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const client = axios.create({
  baseURL: BASE,
  headers: {
    "Content-Type": "application/json",
  },
});

/** Attach the project API key to every request */
export function setApiKey(key: string) {
  client.defaults.headers["X-API-Key"] = key;
}

export const api = {
  async getSummary(): Promise<DashboardSummary> {
    const { data } = await client.get("/dashboard/summary");
    return data;
  },

  async getRuns(params?: {
    limit?: number;
    offset?: number;
    status?: string;
    agent_name?: string;
  }): Promise<RunSummary[]> {
    const { data } = await client.get("/dashboard/runs", { params });
    return data;
  },

  async getRun(id: string): Promise<RunDetail> {
    const { data } = await client.get(`/dashboard/runs/${id}`);
    return data;
  },

  async getMetrics(hours = 24): Promise<HourlyMetric[]> {
    const { data } = await client.get("/dashboard/metrics", { params: { hours } });
    return data;
  },
};

/** Subscribe to SSE live events from the dashboard stream */
export function subscribeToEvents(
  onMessage: (data: unknown) => void,
  onError?: (e: Event) => void
): () => void {
  const apiKey = client.defaults.headers["X-API-Key"];
  const url = `${BASE}/dashboard/stream`;
  const es = new EventSource(url, {
    // EventSource doesn't support custom headers natively;
    // use a query-param token as fallback in production
  } as EventSourceInit);
  es.onmessage = (e) => {
    try {
      onMessage(JSON.parse(e.data));
    } catch {
      /* ignore parse errors */
    }
  };
  if (onError) es.onerror = onError;
  return () => es.close();
}
