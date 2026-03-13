"use client";
import React from "react";
import { formatDistanceToNow } from "date-fns";
import clsx from "clsx";
import type { RunSummary, RunStatus } from "../types";

const STATUS_STYLES: Record<RunStatus, string> = {
  running:   "bg-blue-100 text-blue-700",
  success:   "bg-green-100 text-green-700",
  failed:    "bg-red-100 text-red-700",
  cancelled: "bg-gray-100 text-gray-600",
};

interface RunsTableProps {
  runs: RunSummary[];
  onSelect?: (run: RunSummary) => void;
}

export function RunsTable({ runs, onSelect }: RunsTableProps) {
  if (!runs.length) {
    return (
      <p className="text-sm text-gray-400 italic py-6 text-center">
        No runs yet. Instrument your agent with the AgentWatch SDK to get started.
      </p>
    );
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-gray-200 shadow-sm">
      <table className="min-w-full divide-y divide-gray-100 text-sm">
        <thead className="bg-gray-50">
          <tr>
            {["Agent", "Status", "Events", "Tokens", "Cost", "Latency", "Started"].map((h) => (
              <th key={h} className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wide text-xs">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-50">
          {runs.map((run) => (
            <tr
              key={run.id}
              className="hover:bg-brand-50 cursor-pointer transition-colors"
              onClick={() => onSelect?.(run)}
            >
              <td className="px-4 py-3 font-mono text-xs text-gray-700 max-w-[160px] truncate">
                {run.agent_name || run.external_id || run.id.slice(0, 8)}
              </td>
              <td className="px-4 py-3">
                <span className={clsx("px-2 py-0.5 rounded-full text-xs font-medium", STATUS_STYLES[run.status])}>
                  {run.status}
                </span>
              </td>
              <td className="px-4 py-3 text-gray-600">{run.event_count}</td>
              <td className="px-4 py-3 text-gray-600">{run.total_tokens.toLocaleString()}</td>
              <td className="px-4 py-3 text-gray-600">
                ${run.total_cost_usd.toFixed(4)}
              </td>
              <td className="px-4 py-3 text-gray-600">
                {run.latency_ms != null ? `${run.latency_ms}ms` : "—"}
              </td>
              <td className="px-4 py-3 text-gray-400 whitespace-nowrap">
                {formatDistanceToNow(new Date(run.started_at), { addSuffix: true })}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
