"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function numericChartData(
  columns: string[],
  rows: unknown[][],
): { labelKey: string; valueKey: string; data: Record<string, string | number>[] } | null {
  if (columns.length < 2 || rows.length === 0) return null;
  const valueIndex = columns.length - 1;
  const valuesAreNumeric = rows.every((row) => typeof row[valueIndex] === "number");
  if (!valuesAreNumeric) return null;

  return {
    labelKey: columns[0],
    valueKey: columns[valueIndex],
    data: rows.map((row) => ({
      [columns[0]]: String(row[0]),
      [columns[valueIndex]]: row[valueIndex] as number,
    })),
  };
}

export function ResultChart({
  columns,
  rows,
}: {
  columns: string[];
  rows: unknown[][];
}) {
  const chart = numericChartData(columns, rows);
  if (!chart) return null;

  return (
    <div className="h-56 w-full" role="img" aria-label={`Bar chart of ${chart.valueKey} by ${chart.labelKey}`}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={chart.data} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
          <XAxis
            dataKey={chart.labelKey}
            tick={{ fontSize: 11 }}
            className="fill-muted-foreground"
          />
          <YAxis tick={{ fontSize: 11 }} className="fill-muted-foreground" />
          <Tooltip
            contentStyle={{
              fontSize: 12,
              borderRadius: 8,
              border: "1px solid var(--border)",
              background: "var(--popover)",
              color: "var(--popover-foreground)",
            }}
          />
          <Bar dataKey={chart.valueKey} fill="var(--primary)" radius={4} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
