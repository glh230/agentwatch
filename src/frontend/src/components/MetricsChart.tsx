"use client";
import React from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { format } from "date-fns";
import type { HourlyMetric } from "../types";

interface MetricsChartProps {
  metrics: HourlyMetric[];
  metric: "runs" | "tokens" | "cost" | "latency";
}

export function MetricsChart({ metrics, metric }: MetricsChartProps) {
  const data = metrics.map((m) => ({
    time: format(new Date(m.bucket), "HH:mm"),
    Successful: m.successful_runs,
    Failed: m.failed_runs,
    Tokens: m.total_tokens,
    "Cost ($)": parseFloat(m.total_cost_usd.toFixed(4)),
    "Avg Latency (ms)": m.avg_latency_ms ? Math.round(m.avg_latency_ms) : 0,
    "P95 Latency (ms)": m.p95_latency_ms ? Math.round(m.p95_latency_ms) : 0,
  }));

  const chartConfig: Record<string, { keys: string[]; colors: string[] }> = {
    runs:    { keys: ["Successful", "Failed"], colors: ["#22c55e", "#ef4444"] },
    tokens:  { keys: ["Tokens"], colors: ["#0ea5e9"] },
    cost:    { keys: ["Cost ($)"], colors: ["#f59e0b"] },
    latency: { keys: ["Avg Latency (ms)", "P95 Latency (ms)"], colors: ["#8b5cf6", "#c084fc"] },
  };

  const { keys, colors } = chartConfig[metric];

  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={data} margin={{ top: 4, right: 16, left: 0, bottom: 0 }}>
        <defs>
          {keys.map((key, i) => (
            <linearGradient key={key} id={`grad-${i}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={colors[i]} stopOpacity={0.25} />
              <stop offset="95%" stopColor={colors[i]} stopOpacity={0} />
            </linearGradient>
          ))}
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis dataKey="time" tick={{ fontSize: 11 }} />
        <YAxis tick={{ fontSize: 11 }} />
        <Tooltip />
        <Legend />
        {keys.map((key, i) => (
          <Area
            key={key}
            type="monotone"
            dataKey={key}
            stroke={colors[i]}
            fill={`url(#grad-${i})`}
            strokeWidth={2}
          />
        ))}
      </AreaChart>
    </ResponsiveContainer>
  );
}
