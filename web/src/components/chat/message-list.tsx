"use client";

import { useEffect, useRef } from "react";
import { AlertTriangleIcon } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Skeleton } from "@/components/ui/skeleton";
import { AgentTimeline } from "@/components/chat/agent-timeline";
import { ClarificationCard } from "@/components/chat/clarification-card";
import { FeedbackButtons } from "@/components/chat/feedback-buttons";
import type { Turn } from "@/components/chat/turn";
import type { ChatExecutionState } from "@/lib/chat-reducer";
import type { AgentResult } from "@/lib/types";
import { cn } from "@/lib/utils";

const TERMINAL_STATUSES = new Set(["completed", "partial", "failed"]);

export function MessageList({
  turns,
  onClarificationAnswer,
  onSelectResult,
}: {
  turns: Turn[];
  onClarificationAnswer: (executionId: string, answer: string) => void;
  onSelectResult?: (result: AgentResult) => void;
}) {
  const bottomRef = useRef<HTMLDivElement>(null);
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "end" });
  }, [turns]);

  return (
    <div className="flex flex-col gap-4 p-4">
      {turns.map((turn) => (
        <motion.div
          key={turn.id}
          initial={{ opacity: 0, y: reduceMotion ? 0 : 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: reduceMotion ? 0 : 0.2, ease: "easeOut" }}
        >
          {turn.role === "user" ? (
            <UserMessage text={turn.text} />
          ) : (
            <AssistantMessage
              state={turn.execution}
              onClarificationAnswer={onClarificationAnswer}
              onSelectResult={onSelectResult}
            />
          )}
        </motion.div>
      ))}
      <div ref={bottomRef} />
    </div>
  );
}

function UserMessage({ text }: { text: string }) {
  return (
    <div className="flex items-start justify-end gap-2">
      <div className="max-w-lg rounded-2xl bg-primary px-4 py-2 text-sm text-primary-foreground">
        {text}
      </div>
      <Avatar size="sm">
        <AvatarFallback>You</AvatarFallback>
      </Avatar>
    </div>
  );
}

function AssistantMessage({
  state,
  onClarificationAnswer,
  onSelectResult,
}: {
  state: ChatExecutionState;
  onClarificationAnswer: (executionId: string, answer: string) => void;
  onSelectResult?: (result: AgentResult) => void;
}) {
  const isTerminal = TERMINAL_STATUSES.has(state.status);
  const isThinking = !isTerminal && !state.answer && state.tasks.length === 0;

  return (
    <div className="flex items-start gap-2">
      <Avatar size="sm">
        <AvatarFallback>AI</AvatarFallback>
      </Avatar>
      <div className="flex max-w-xl flex-1 flex-col gap-2">
        {isThinking && (
          <div className="flex flex-col gap-1.5">
            <Skeleton className="h-3 w-48" />
            <Skeleton className="h-3 w-32" />
          </div>
        )}

        {state.tasks.length > 0 && (
          <AgentTimeline
            tasks={state.tasks}
            onSelect={
              onSelectResult
                ? (taskId) => {
                    const result = state.agentResults[taskId];
                    if (result) onSelectResult(result);
                  }
                : undefined
            }
          />
        )}

        {state.answer && (
          <div
            className={cn(
              "rounded-2xl bg-muted px-4 py-2 text-sm whitespace-pre-wrap text-foreground",
            )}
          >
            {state.answer}
          </div>
        )}

        {state.status === "needs_clarification" && state.clarificationQuestion && (
          <ClarificationCard
            question={state.clarificationQuestion}
            onSubmit={(answer) => {
              if (state.executionId) onClarificationAnswer(state.executionId, answer);
            }}
          />
        )}

        {state.errors.map((err, i) => (
          <div
            key={i}
            className="flex items-start gap-2 rounded-lg border border-destructive/30 bg-destructive/5 px-3 py-2 text-xs text-destructive"
          >
            <AlertTriangleIcon className="mt-0.5 size-3.5 shrink-0" />
            <span>{err.message}</span>
          </div>
        ))}

        {isTerminal && state.executionId && state.answer && (
          <FeedbackButtons executionId={state.executionId} />
        )}
      </div>
    </div>
  );
}
