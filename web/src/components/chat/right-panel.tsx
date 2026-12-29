"use client";

import dynamic from "next/dynamic";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { XIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { Citations } from "@/components/chat/citations";
import type { AgentResult, SqlResult } from "@/lib/types";

// Deferred: pulls in recharts + prism-react-renderer, only needed once a
// SQL or code result is actually selected.
const CodeBlock = dynamic(
  () => import("@/components/chat/code-block").then((m) => m.CodeBlock),
  { loading: () => <Skeleton className="h-32 w-full" /> },
);
const SqlViewer = dynamic(
  () => import("@/components/chat/sql-viewer").then((m) => m.SqlViewer),
  { loading: () => <Skeleton className="h-48 w-full" /> },
);

function isSqlResult(result: Record<string, unknown>): boolean {
  return typeof result.sql === "string" && Array.isArray(result.columns);
}

function proposedCode(result: Record<string, unknown>): string | null {
  return typeof result.proposed_code === "string" && result.proposed_code.trim()
    ? result.proposed_code
    : null;
}

export function RightPanel({
  result,
  onClose,
}: {
  result: AgentResult | null;
  onClose: () => void;
}) {
  const reduceMotion = useReducedMotion();
  const code = result ? proposedCode(result.result) : null;
  const sql = result && isSqlResult(result.result) ? (result.result as unknown as SqlResult) : null;

  return (
    <AnimatePresence>
      {result && (
        <>
          <div
            className="fixed inset-0 z-10 bg-black/40 md:hidden"
            onClick={onClose}
            aria-hidden="true"
          />
          <motion.aside
            initial={{ x: reduceMotion ? 0 : 320, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: reduceMotion ? 0 : 320, opacity: 0 }}
            transition={{ duration: reduceMotion ? 0 : 0.25, ease: "easeOut" }}
            className="fixed inset-y-0 right-0 z-20 flex w-full max-w-sm flex-col border-l border-border bg-background md:static md:z-auto md:w-96 md:max-w-none"
            aria-label="Task details"
          >
            <div className="flex items-center justify-between border-b border-border p-3">
              <div className="flex items-center gap-2">
                <Badge variant="outline">{result.agent_name}</Badge>
                <span className="text-sm font-medium">Task details</span>
              </div>
              <Button variant="ghost" size="icon-xs" aria-label="Close panel" onClick={onClose}>
                <XIcon className="size-4" />
              </Button>
            </div>
            <ScrollArea className="flex-1">
              <div className="flex flex-col gap-4 p-3">
                <section>
                  <h3 className="mb-1 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
                    Summary
                  </h3>
                  <p className="text-sm">{result.summary}</p>
                  {result.warnings.length > 0 && (
                    <ul className="mt-2 list-disc space-y-0.5 pl-4 text-xs text-amber-600 dark:text-amber-400">
                      {result.warnings.map((w, i) => (
                        <li key={i}>{w}</li>
                      ))}
                    </ul>
                  )}
                </section>

                {sql && (
                  <section>
                    <h3 className="mb-1 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
                      SQL query
                    </h3>
                    <SqlViewer result={sql} />
                  </section>
                )}

                {code && (
                  <section>
                    <h3 className="mb-1 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
                      Proposed code
                    </h3>
                    <CodeBlock code={code} label="python" language="python" />
                  </section>
                )}

                <section>
                  <h3 className="mb-1 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
                    Sources
                  </h3>
                  <Citations sources={result.sources} />
                </section>
              </div>
            </ScrollArea>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}
