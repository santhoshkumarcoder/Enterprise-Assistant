import type { ChatExecutionState, TaskRunStatus } from "./chat-reducer";
import type { AgentName } from "./types";

export type RoomStatus = "waiting" | "working" | "done" | "not_needed" | "failed";

export interface RoomMeta {
  agent: AgentName;
  label: string;
  colorClass: string;
  color3d: string;
}

export const ROOMS: RoomMeta[] = [
  {
    agent: "research",
    label: "Research",
    colorClass: "border-sky-500/50 bg-sky-500/10 text-sky-700 dark:text-sky-300",
    color3d: "#0ea5e9",
  },
  {
    agent: "sql",
    label: "SQL",
    colorClass: "border-violet-500/50 bg-violet-500/10 text-violet-700 dark:text-violet-300",
    color3d: "#8b5cf6",
  },
  {
    agent: "rag",
    label: "Documents",
    colorClass: "border-emerald-500/50 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
    color3d: "#10b981",
  },
  {
    agent: "coding",
    label: "Coding",
    colorClass: "border-amber-500/50 bg-amber-500/10 text-amber-700 dark:text-amber-300",
    color3d: "#f59e0b",
  },
];

export const RESPONSE_COLOR_CLASS =
  "border-rose-500/50 bg-rose-500/10 text-rose-700 dark:text-rose-300";
export const RESPONSE_COLOR_3D = "#f43f5e";

export const SUPERVISOR_COLOR_3D = "#64748b";
export const NOT_NEEDED_COLOR_3D = "#9ca3af";

export const STATUS_LABEL: Record<RoomStatus, string> = {
  waiting: "Waiting",
  working: "Working",
  done: "Done",
  not_needed: "Not needed",
  failed: "Failed",
};

const TERMINAL_TASK_STATUSES = new Set<TaskRunStatus>(["success", "partial", "no_evidence", "failed"]);

function taskStatusToRoomStatus(status: TaskRunStatus): RoomStatus {
  if (status === "failed") return "failed";
  if (status === "running") return "working";
  if (status === "waiting" || status === "needs_clarification") return "waiting";
  return "done"; // success | partial | no_evidence
}

export function roomStatus(agent: AgentName, state: ChatExecutionState): RoomStatus {
  const task = state.tasks.find((t) => t.agent === agent);
  if (!task) return state.tasks.length === 0 ? "waiting" : "not_needed";
  return taskStatusToRoomStatus(task.status);
}

export function responseRoomStatus(state: ChatExecutionState): RoomStatus {
  switch (state.status) {
    case "failed":
      return "failed";
    case "completed":
    case "partial":
      return "done";
    case "running": {
      const allTasksTerminal =
        state.tasks.length > 0 && state.tasks.every((t) => TERMINAL_TASK_STATUSES.has(t.status));
      return allTasksTerminal ? "working" : "waiting";
    }
    default:
      return "waiting"; // planning | pending | needs_clarification
  }
}

export function supervisorStatus(state: ChatExecutionState): RoomStatus {
  switch (state.status) {
    case "failed":
      return "failed";
    case "completed":
    case "partial":
      return "done";
    case "running":
      return "working";
    default:
      return "waiting"; // planning | pending | needs_clarification
  }
}
