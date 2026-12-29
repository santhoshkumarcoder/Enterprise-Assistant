"use client";

import {
  CheckCircle2Icon,
  CircleDashedIcon,
  Loader2Icon,
  MinusCircleIcon,
  WorkflowIcon,
  XCircleIcon,
} from "lucide-react";

import type { ChatExecutionState } from "@/lib/chat-reducer";
import {
  RESPONSE_COLOR_CLASS,
  ROOMS,
  STATUS_LABEL,
  responseRoomStatus,
  roomStatus,
  supervisorStatus,
  type RoomStatus,
} from "@/lib/office-rooms";
import type { AgentResult } from "@/lib/types";
import { cn } from "@/lib/utils";

const SELECTABLE_STATUSES = new Set<RoomStatus>(["done", "failed"]);

export interface OfficeRoomView {
  key: string;
  label: string;
  colorClass: string;
  status: RoomStatus;
  onSelect?: () => void;
}

const STATUS_ICON: Record<RoomStatus, typeof CheckCircle2Icon> = {
  waiting: CircleDashedIcon,
  working: Loader2Icon,
  done: CheckCircle2Icon,
  not_needed: MinusCircleIcon,
  failed: XCircleIcon,
};

const STATUS_TEXT_CLASS: Record<RoomStatus, string> = {
  waiting: "text-muted-foreground",
  working: "text-blue-600 dark:text-blue-400",
  done: "text-emerald-600 dark:text-emerald-400",
  not_needed: "text-muted-foreground/70",
  failed: "text-destructive",
};

export function OfficeView({
  state,
  onSelectResult,
}: {
  state: ChatExecutionState;
  onSelectResult?: (result: AgentResult) => void;
}) {
  const rooms: OfficeRoomView[] = ROOMS.map((room) => {
    const task = state.tasks.find((t) => t.agent === room.agent);
    const status = roomStatus(room.agent, state);
    const result = task ? state.agentResults[task.task_id] : undefined;
    return {
      key: room.agent,
      label: room.label,
      colorClass: room.colorClass,
      status,
      onSelect:
        onSelectResult && result && SELECTABLE_STATUSES.has(status)
          ? () => onSelectResult(result)
          : undefined,
    };
  });

  const responseRoom: OfficeRoomView = {
    key: "response",
    label: "Response",
    colorClass: RESPONSE_COLOR_CLASS,
    status: responseRoomStatus(state),
    onSelect: undefined,
  };

  const supStatus = supervisorStatus(state);

  return (
    <>
      <div
        className="hidden flex-col items-center gap-8 py-10 md:flex"
        aria-label="Agent office"
      >
        <div
          className={cn(
            "flex flex-col items-center gap-1 rounded-2xl border px-6 py-4 text-center",
            supStatus === "working" ? "border-primary bg-primary/5" : "border-border",
          )}
        >
          <WorkflowIcon
            className={cn(
              "size-6",
              supStatus === "working" && "text-primary motion-safe:animate-pulse",
            )}
          />
          <span className="text-sm font-semibold">Supervisor</span>
          <RoomStatusBadge status={supStatus} />
        </div>

        <div className="flex flex-wrap items-start justify-center gap-6">
          {[...rooms, responseRoom].map(({ key, colorClass, label, status, onSelect }) => (
            <RoomNode
              key={key}
              label={label}
              colorClass={colorClass}
              status={status}
              onSelect={onSelect}
            />
          ))}
        </div>
      </div>

      <ul className="flex flex-col gap-2 py-4 md:hidden" aria-label="Agent status list">
        <AgentListRow label="Supervisor" status={supStatus} />
        {[...rooms, responseRoom].map(({ key, label, status, onSelect }) => (
          <AgentListRow key={key} label={label} status={status} onSelect={onSelect} />
        ))}
      </ul>
    </>
  );
}

function AgentListRow({
  label,
  status,
  onSelect,
}: {
  label: string;
  status: RoomStatus;
  onSelect?: () => void;
}) {
  const content = (
    <div className="flex w-full items-center justify-between rounded-lg border border-border px-3 py-2">
      <span className="text-sm font-medium">{label}</span>
      <RoomStatusBadge status={status} />
    </div>
  );
  return (
    <li>
      {onSelect ? (
        <button
          type="button"
          onClick={onSelect}
          aria-label={`View ${label} agent details`}
          className="w-full text-left"
        >
          {content}
        </button>
      ) : (
        content
      )}
    </li>
  );
}

function RoomNode({
  label,
  colorClass,
  status,
  onSelect,
}: {
  label: string;
  colorClass: string;
  status: RoomStatus;
  onSelect?: () => void;
}) {
  const isActive = status === "working";
  const content = (
    <div
      className={cn(
        "flex w-28 flex-col items-center gap-1 rounded-xl border px-3 py-3 text-center transition-colors",
        colorClass,
        isActive && "ring-2 ring-primary/40",
      )}
    >
      <span className="text-xs font-semibold">{label}</span>
      <RoomStatusBadge status={status} />
    </div>
  );

  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative h-6 w-px bg-border" aria-hidden="true">
        {isActive && (
          <span className="absolute left-1/2 size-1.5 -translate-x-1/2 rounded-full bg-primary motion-safe:animate-[office-flow_1.1s_linear_infinite]" />
        )}
      </div>
      {onSelect ? (
        <button type="button" onClick={onSelect} aria-label={`View ${label} agent details`}>
          {content}
        </button>
      ) : (
        content
      )}
    </div>
  );
}

function RoomStatusBadge({ status }: { status: RoomStatus }) {
  const Icon = STATUS_ICON[status];
  return (
    <span className={cn("flex items-center gap-1 text-[11px] font-medium", STATUS_TEXT_CLASS[status])}>
      <Icon className={cn("size-3", status === "working" && "motion-safe:animate-spin")} />
      {STATUS_LABEL[status]}
    </span>
  );
}
