/**
 * AgentWatch Dashboard — main page.
 * Displays 24h summary stats, metric charts, and a recent runs table.
 */
"use client";
import React, { useEffect, useState, useCallback } from "react";
import { api, setApiKey } from "../utils/api";
import { StatCard } from "../components/StatCard";
import { MetricsChart } from "../components/MetricsChart";
import { RunsTable } from "../components/RunsTable";
import { TraceViewer } from "../components/TraceViewer";
import type { DashboardSummary, RunDetail, RunSummary } from "../types";

const LOCAL_KEY = "aw_api_key";

export default function Dashboard() {
  const [apiKey, setApiKeyState] = useState<string>(() =>
    typeof window !== "undefined" ? localStorage.getItem(LOCAL_KEY) ?? "" : ""
  );
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [selectedRun, setSelectedRun] = useState<RunDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeChart, setActiveChart] = useState<"runs" | "tokens" | "cost" | "latency">("runs");

  const load = useCallback(async () => {
    if (!apiKey) return;
    setLoading(true);
    setError(null);
    setApiKey(apiKey);
    try {
      const [s, r] = await Promise.all([api.getSummary(), api.getRuns({ limit: 50 })]);
      setSummary(s);
      setRuns(r);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "Failed to load data. Check your API key.");
    } finally {
      setLoading(false);
    }
  }, [apiKey]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleRunSelect(run: RunSummary) {
    try {
      const detail = await api.getRun(run.id);
      setSelectedRun(detail);
    } catch {
      /* ignore */
    }
  }

  function handleApiKeySubmit(e: React.FormEvent) {
    e.preventDefault();
    localStorage.setItem(LOCAL_KEY, apiKey);
    load();
  }

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
            <span className="text-white font-bold text-sm">AW</span>
          </div>
          <h1 className="text-lg font-bold text-gray-900">AgentWatch</h1>
          <span className="text-xs text-gray-400 bg-gray-100 px-2 py-0.5 rounded-full">
            AI Observability
          </span>
        </div>
        <form onSubmit={handleApiKeySubmit} className="flex items-center gap-2">
          <input
            type="password"
            placeholder="API Key (aw_...)"
            value={apiKey}
            onChange={(e) => setApiKeyState(e.target.value)}
            className="text-sm border border-gray-200 rounded-lg px-3 py-1.5 w-56 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <button
            type="submit"
            className="text-sm bg-brand-600 text-white px-4 py-1.5 rounded-lg hover:bg-brand-700 transition"
          >
            Connect
          </button>
          <button
            type="button"
            onClick={load}
            className="text-sm text-gray-500 px-3 py-1.5 rounded-lg hover:bg-gray-100 transition"
          >
            ↻
          </button>
        </form>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8">
        {error && (
          <div className="bg-red-50 text-red-700 rounded-xl border border-red-200 px-4 py-3 text-sm">
            {error}
          </div>
        )}

        {!apiKey && (
          <div className="bg-brand-50 border border-brand-200 rounded-xl px-5 py-6 text-center">
            <p className="text-brand-700 font-medium">Enter your project API key above to connect.</p>
            <p className="text-brand-500 text-sm mt-1">
              Create a project with <code className="bg-white px-1 rounded">POST /projects</code> to get a key.
            </p>
          </div>
        )}

        {/* Summary stats */}
        {summary && (
          <section>
            <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">
              Last 24 Hours
            </h2>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
              <StatCard title="Total Runs" value={summary.total_runs_24h} />
              <StatCard
                title="Success Rate"
                value={`${(summary.success_rate_24h * 100).toFixed(1)}%`}
                trend={summary.success_rate_24h > 0.9 ? "up" : "down"}
              />
              <StatCard
                title="Error Rate"
                value={`${(summary.error_rate_24h * 100).toFixed(1)}%`}
                trend={summary.error_rate_24h > 0.1 ? "down" : "up"}
              />
              <StatCard
                title="Tokens Used"
                value={summary.total_tokens_24h.toLocaleString()}
              />
              <StatCard
                title="Total Cost"
                value={`$${summary.total_cost_24h.toFixed(4)}`}
              />
              <StatCard
                title="Avg Latency"
                value={
                  summary.avg_latency_ms_24h
                    ? `${Math.round(summary.avg_latency_ms_24h)}ms`
                    : "—"
                }
              />
            </div>
          </section>
        )}

        {/* Charts */}
        {summary && summary.hourly_metrics.length > 0 && (
          <section className="bg-white rounded-xl border border-gray-200 p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-gray-700">Hourly Metrics</h2>
              <div className="flex gap-2">
                {(["runs", "tokens", "cost", "latency"] as const).map((m) => (
                  <button
                    key={m}
                    onClick={() => setActiveChart(m)}
                    className={`text-xs px-3 py-1 rounded-full transition ${
                      activeChart === m
                        ? "bg-brand-600 text-white"
                        : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>
            </div>
            <MetricsChart metrics={summary.hourly_metrics} metric={activeChart} />
          </section>
        )}

        {/* Runs table */}
        <section>
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">
            Recent Runs
          </h2>
          {loading ? (
            <p className="text-gray-400 text-sm">Loading…</p>
          ) : (
            <RunsTable runs={runs} onSelect={handleRunSelect} />
          )}
        </section>

        {/* Trace viewer */}
        {selectedRun && (
          <section className="bg-white rounded-xl border border-gray-200 p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-gray-700">
                Trace:{" "}
                <span className="font-mono text-sm text-gray-500">
                  {selectedRun.agent_name || selectedRun.id.slice(0, 12)}
                </span>
              </h2>
              <button
                onClick={() => setSelectedRun(null)}
                className="text-gray-400 hover:text-gray-600 text-lg"
              >
                ×
              </button>
            </div>
            <TraceViewer events={selectedRun.events} />
          </section>
        )}
      </main>
    </div>
  );
}
