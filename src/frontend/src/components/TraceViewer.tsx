"use client";
import React, { useState } from "react";
import clsx from "clsx";
import type { AgentEvent, EventType } from "../types";

const EVENT_COLORS: Record<EventType, string> = {
  llm_call:    "bg-blue-500",
  tool_call:   "bg-orange-500",
  tool_result: "bg-amber-400",
  message:     "bg-green-500",
  error:       "bg-red-500",
  custom:      "bg-gray-400",
};

const EVENT_LABELS: Record<EventType, string> = {
  llm_call:    "LLM",
  tool_call:   "Tool",
  tool_result: "Result",
  message:     "Msg",
  error:       "Error",
  custom:      "Custom",
};

interface TraceViewerProps {
  events: AgentEvent[];
}

export function TraceViewer({ events }: TraceViewerProps) {
  const [expanded, setExpanded] = useState<string | null>(null);

  if (!events.length) {
    return <p className="text-sm text-gray-400 italic">No events recorded for this run.</p>;
  }

  return (
    <ol className="relative border-l border-gray-200 ml-4">
      {events.map((ev) => (
        <li key={ev.id} className="mb-6 ml-6">
          {/* Timeline dot */}
          <span
            className={clsx(
              "absolute -left-2.5 flex items-center justify-center w-5 h-5 rounded-full ring-2 ring-white text-white text-[9px] font-bold",
              EVENT_COLORS[ev.event_type]
            )}
          >
            {EVENT_LABELS[ev.event_type]}
          </span>

          <div
            className="p-3 bg-white border border-gray-100 rounded-lg shadow-sm cursor-pointer hover:border-brand-300 transition"
            onClick={() => setExpanded(expanded === ev.id ? null : ev.id)}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-semibold text-gray-700">
                  #{ev.sequence} {ev.name || ev.event_type}
                </span>
                {ev.error && (
                  <span className="text-xs text-red-500 font-medium">⚠ error</span>
                )}
              </div>
              <div className="flex items-center gap-3 text-xs text-gray-400">
                {ev.tokens_used > 0 && <span>{ev.tokens_used} tok</span>}
                {ev.cost_usd > 0 && <span>${ev.cost_usd.toFixed(5)}</span>}
                {ev.latency_ms != null && <span>{ev.latency_ms}ms</span>}
              </div>
            </div>

            {/* Expandable payload */}
            {expanded === ev.id && (
              <div className="mt-3 space-y-2 text-xs">
                {ev.input_payload && (
                  <div>
                    <p className="font-medium text-gray-500 mb-1">Input</p>
                    <pre className="bg-gray-50 rounded p-2 overflow-auto max-h-40 text-gray-700">
                      {JSON.stringify(ev.input_payload, null, 2)}
                    </pre>
                  </div>
                )}
                {ev.output_payload && (
                  <div>
                    <p className="font-medium text-gray-500 mb-1">Output</p>
                    <pre className="bg-gray-50 rounded p-2 overflow-auto max-h-40 text-gray-700">
                      {JSON.stringify(ev.output_payload, null, 2)}
                    </pre>
                  </div>
                )}
                {ev.error && (
                  <pre className="bg-red-50 text-red-700 rounded p-2 overflow-auto max-h-24">
                    {ev.error}
                  </pre>
                )}
              </div>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}
