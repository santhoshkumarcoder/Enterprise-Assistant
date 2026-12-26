"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { useReducedMotion } from "motion/react";
import {
  BoxIcon,
  CheckCircle2Icon,
  CircleDashedIcon,
  Loader2Icon,
  MinusCircleIcon,
  SquareIcon,
  WorkflowIcon,
  XCircleIcon,
} from "lucide-react";

import type { ChatExecutionState } from "@/lib/chat-reducer";
import {
  RESPONSE_COLOR_3D,
  RESPONSE_COLOR_CLASS,
  ROOMS,
  STATUS_LABEL,
  SUPERVISOR_COLOR_3D,
  responseRoomStatus,
  roomStatus,
  supervisorStatus,
  type RoomStatus,
} from "@/lib/office-rooms";
import type { AgentResult } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { hasWebGL } from "@/lib/webgl";

const SELECTABLE_STATUSES = new Set<RoomStatus>(["done", "failed"]);

export interface OfficeRoomView {
  key: string;
  label: string;
  colorClass: string;
  color3d: string;
  status: RoomStatus;
  onSelect?: () => void;
}

const OfficeView3D = dynamic(
  () => import("@/components/office/office-view-3d").then((m) => m.OfficeView3D),
  {
    ssr: false,
    loading: () => <Skeleton className="h-96 w-full rounded-2xl" />,
  },
);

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
  const [mode, setMode] = useState<"2d" | "3d">("2d");
  const [webglOk, setWebglOk] = useState(false);
  const reduceMotion = Boolean(useReducedMotion());

  useEffect(() => {
    setWebglOk(hasWebGL());
  }, []);

  const rooms: OfficeRoomView[] = ROOMS.map((room) => {
    const task = state.tasks.find((t) => t.agent === room.agent);
    const status = roomStatus(room.agent, state);
    const result = task ? state.agentResults[task.task_id] : undefined;
    return {
      key: room.agent,
      label: room.label,
      colorClass: room.colorClass,
      color3d: room.color3d,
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
    color3d: RESPONSE_COLOR_3D,
    status: responseRoomStatus(state),
    onSelect: undefined,
  };

  const supStatus = supervisorStatus(state);

  return (
    <>
      <div
        className="hidden flex-col items-center gap-4 py-10 md:flex"
        aria-label="Agent office"
      >
        <div className="flex items-center gap-1 self-center rounded-lg border border-border p-0.5">
          <Button
            variant={mode === "2d" ? "secondary" : "ghost"}
            size="sm"
            aria-pressed={mode === "2d"}
            onClick={() => setMode("2d")}
          >
            <SquareIcon className="size-3.5" />
            2D
          </Button>
          <Button
            variant={mode === "3d" ? "secondary" : "ghost"}
            size="sm"
            aria-pressed={mode === "3d"}
            disabled={!webglOk}
            title={webglOk ? undefined : "3D view needs WebGL, which isn't available on this device"}
            onClick={() => setMode("3d")}
          >
            <BoxIcon className="size-3.5" />
            3D
          </Button>
        </div>

        {mode === "3d" && webglOk ? (
          <OfficeView3D
            rooms={[...rooms, responseRoom]}
            supervisor={{ status: supStatus, color: SUPERVISOR_COLOR_3D }}
            reduceMotion={reduceMotion}
          />
        ) : (
          <div className="flex flex-col items-center gap-8">
            <div
              className={cn(
                "flex flex-col items-center gap-1 rounded-2xl border px-6 py-4 text-center",
                supStatus === "working" ? "border-primary bg-primary/5" : "border-border",
              )}
            >
              <WorkflowIcon
                className={cn("size-6", supStatus === "working" && "animate-pulse text-primary")}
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
        )}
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
          <span className="absolute left-1/2 size-1.5 -translate-x-1/2 rounded-full bg-primary animate-[office-flow_1.1s_linear_infinite]" />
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
      <Icon className={cn("size-3", status === "working" && "animate-spin")} />
      {STATUS_LABEL[status]}
    </span>
  );
}
