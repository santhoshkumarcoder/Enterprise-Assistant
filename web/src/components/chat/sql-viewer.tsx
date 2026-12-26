"use client";

import { useMemo, useState } from "react";
import { ArrowDownIcon, ArrowUpIcon } from "lucide-react";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { CodeBlock } from "@/components/chat/code-block";
import { ResultChart } from "@/components/chat/result-chart";
import type { SqlResult } from "@/lib/types";
import { cn } from "@/lib/utils";

function compareValues(a: unknown, b: unknown): number {
  if (typeof a === "number" && typeof b === "number") return a - b;
  return String(a).localeCompare(String(b));
}

export function SqlViewer({ result }: { result: SqlResult }) {
  const [sort, setSort] = useState<{ column: number; direction: "asc" | "desc" } | null>(null);

  const rows = useMemo(() => {
    if (!sort) return result.rows;
    const sorted = [...result.rows].sort((a, b) => compareValues(a[sort.column], b[sort.column]));
    return sort.direction === "asc" ? sorted : sorted.reverse();
  }, [result.rows, sort]);

  function toggleSort(column: number) {
    setSort((prev) =>
      prev?.column === column
        ? { column, direction: prev.direction === "asc" ? "desc" : "asc" }
        : { column, direction: "asc" },
    );
  }

  return (
    <div className="flex flex-col gap-3">
      <CodeBlock code={result.sql} label={`SQL · ${result.source_database}`} language="sql" />

      {result.assumptions.length > 0 && (
        <ul className="list-disc space-y-0.5 pl-4 text-xs text-muted-foreground">
          {result.assumptions.map((a, i) => (
            <li key={i}>{a}</li>
          ))}
        </ul>
      )}

      <div className="overflow-hidden rounded-lg border border-border">
        <Table>
          <TableHeader>
            <TableRow>
              {result.columns.map((col, i) => (
                <TableHead key={col}>
                  <button
                    className="flex items-center gap-1 font-medium"
                    onClick={() => toggleSort(i)}
                    aria-label={`Sort by ${col}`}
                  >
                    {col}
                    {sort?.column === i &&
                      (sort.direction === "asc" ? (
                        <ArrowUpIcon className="size-3" />
                      ) : (
                        <ArrowDownIcon className="size-3" />
                      ))}
                  </button>
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((row, i) => (
              <TableRow key={i}>
                {row.map((cell, j) => (
                  <TableCell key={j} className={cn(typeof cell === "number" && "text-right")}>
                    {String(cell)}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {result.truncated && (
        <p className="text-xs text-muted-foreground">
          Showing {result.row_count} rows; results were truncated.
        </p>
      )}

      <ResultChart columns={result.columns} rows={result.rows} />
    </div>
  );
}
