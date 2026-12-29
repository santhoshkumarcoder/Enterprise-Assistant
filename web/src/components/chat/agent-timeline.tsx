"use client";

import {
  CheckCircle2Icon,
  CircleDashedIcon,
  HelpCircleIcon,
  Loader2Icon,
  TriangleAlertIcon,
  XCircleIcon,
} from "lucide-react";

import type { TaskRun, TaskRunStatus } from "@/lib/chat-reducer";
import { cn } from "@/lib/utils";

const STATUS_META: Record<
  TaskRunStatus,
  { label: string; icon: typeof CheckCircle2Icon; className: string }
> = {
  waiting: { label: "Waiting", icon: CircleDashedIcon, className: "text-muted-foreground" },
  running: { label: "Running", icon: Loader2Icon, className: "text-blue-600 dark:text-blue-400" },
  success: { label: "Done", icon: CheckCircle2Icon, className: "text-emerald-600 dark:text-emerald-400" },
  partial: { label: "Partial", icon: TriangleAlertIcon, className: "text-amber-600 dark:text-amber-400" },
  no_evidence: { label: "No evidence", icon: HelpCircleIcon, className: "text-amber-600 dark:text-amber-400" },
  failed: { label: "Failed", icon: XCircleIcon, className: "text-destructive" },
  needs_clarification: { label: "Needs input", icon: HelpCircleIcon, className: "text-amber-600 dark:text-amber-400" },
};

const SELECTABLE_STATUSES = new Set<TaskRunStatus>([
  "success",
  "partial",
  "no_evidence",
  "failed",
]);

export function AgentTimeline({
  tasks,
  onSelect,
}: {
  tasks: TaskRun[];
  onSelect?: (taskId: string) => void;
}) {
  if (tasks.length === 0) return null;

  return (
    <ol className="flex flex-col gap-1.5" aria-label="Agent task progress">
      {tasks.map((task) => {
        const meta = STATUS_META[task.status];
        const Icon = meta.icon;
        const selectable = Boolean(onSelect) && SELECTABLE_STATUSES.has(task.status);
        const content = (
          <>
            <Icon
              className={cn(
                "size-3.5 shrink-0",
                meta.className,
                task.status === "running" && "motion-safe:animate-spin",
              )}
            />
            <span className="font-medium text-foreground/80">{task.agent}</span>
            <span className="truncate text-muted-foreground">{task.task}</span>
            <span className={cn("ml-auto shrink-0", meta.className)}>{meta.label}</span>
          </>
        );
        return (
          <li key={task.task_id}>
            {selectable ? (
              <button
                onClick={() => onSelect?.(task.task_id)}
                className="flex w-full items-center gap-2 rounded-md px-1 py-0.5 text-left text-xs hover:bg-muted"
              >
                {content}
              </button>
            ) : (
              <div className="flex items-center gap-2 px-1 py-0.5 text-xs">{content}</div>
            )}
          </li>
        );
      })}
    </ol>
  );
}
