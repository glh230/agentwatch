import React from "react";
import clsx from "clsx";

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  trend?: "up" | "down" | "neutral";
  className?: string;
}

export function StatCard({ title, value, subtitle, trend, className }: StatCardProps) {
  return (
    <div
      className={clsx(
        "bg-white rounded-xl border border-gray-200 p-5 shadow-sm",
        className
      )}
    >
      <p className="text-sm font-medium text-gray-500 truncate">{title}</p>
      <p
        className={clsx("mt-1 text-2xl font-bold", {
          "text-green-600": trend === "up",
          "text-red-500": trend === "down",
          "text-gray-900": !trend || trend === "neutral",
        })}
      >
        {value}
      </p>
      {subtitle && <p className="mt-1 text-xs text-gray-400">{subtitle}</p>}
    </div>
  );
}
