"use client";

import { useRef, useState } from "react";
import { AlertTriangleIcon } from "lucide-react";
import { toast } from "sonner";

import { ApiError, replyToClarification, streamMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  applyEvent,
  initialChatExecutionState,
  fromExecutionView,
  type ChatExecutionState,
} from "@/lib/chat-reducer";
import type { AgentResult } from "@/lib/types";
import { ClarificationCard } from "@/components/chat/clarification-card";
import { Composer } from "@/components/chat/composer";
import { RightPanel } from "@/components/chat/right-panel";
import { OfficeView } from "@/components/office/office-view";

const STATUS_MESSAGE: Record<ChatExecutionState["status"], string> = {
  planning: "Idle. Ask a question below to see the office go to work.",
  pending: "Queued…",
  running: "Working on it…",
  needs_clarification: "Needs a bit more information.",
  completed: "Done.",
  partial: "Done, with some gaps.",
  failed: "Something went wrong.",
};

export default function Home() {
  const { token } = useAuth();
  const [state, setState] = useState<ChatExecutionState>(initialChatExecutionState);
  const [isStreaming, setIsStreaming] = useState(false);
  const [selectedResult, setSelectedResult] = useState<AgentResult | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  async function send(text: string) {
    if (!token || isStreaming) return;
    setState(initialChatExecutionState);
    setSelectedResult(null);
    setIsStreaming(true);
    const controller = new AbortController();
    abortRef.current = controller;
    let next = initialChatExecutionState;
    try {
      const stream = streamMessage(
        token,
        { request_id: crypto.randomUUID(), message: text },
        controller.signal,
      );
      for await (const event of stream) {
        next = applyEvent(next, event);
        setState(next);
      }
    } catch (err) {
      if (!(err instanceof DOMException && err.name === "AbortError")) {
        toast.error(err instanceof ApiError ? err.message : "Something went wrong.");
      }
    } finally {
      setIsStreaming(false);
      abortRef.current = null;
    }
  }

  async function answerClarification(answer: string) {
    if (!token || !state.executionId) return;
    try {
      const view = await replyToClarification(token, state.executionId, answer);
      setState(fromExecutionView(view));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not send that answer.");
    }
  }

  function stop() {
    abortRef.current?.abort();
  }

  return (
    <div className="flex flex-1 overflow-hidden">
      <div className="flex flex-1 flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto">
          <OfficeView state={state} onSelectResult={setSelectedResult} />

          <div className="mx-auto w-full max-w-xl px-4 pb-6">
            <p className="pb-3 text-center text-sm text-muted-foreground">
              {STATUS_MESSAGE[state.status]}
            </p>

            {state.errors.map((err, i) => (
              <div
                key={i}
                className="mb-3 flex items-start gap-2 rounded-lg border border-destructive/30 bg-destructive/5 px-3 py-2 text-xs text-destructive"
              >
                <AlertTriangleIcon className="mt-0.5 size-3.5 shrink-0" />
                <span>{err.message}</span>
              </div>
            ))}

            {state.status === "needs_clarification" && state.clarificationQuestion && (
              <div className="mb-3">
                <ClarificationCard
                  question={state.clarificationQuestion}
                  onSubmit={answerClarification}
                />
              </div>
            )}

            {state.answer && (
              <div className="rounded-2xl bg-muted px-4 py-3 text-sm whitespace-pre-wrap text-foreground">
                {state.answer}
              </div>
            )}
          </div>
        </div>
        <Composer isStreaming={isStreaming} onSend={send} onStop={stop} />
      </div>
      <RightPanel result={selectedResult} onClose={() => setSelectedResult(null)} />
    </div>
  );
}
