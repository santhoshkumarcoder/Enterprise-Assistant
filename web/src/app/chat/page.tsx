"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { MenuIcon } from "lucide-react";
import { toast } from "sonner";

import { ApiError, listConversations, replyToClarification, streamMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  applyEvent,
  fromExecutionView,
  initialChatExecutionState,
  type ChatExecutionState,
} from "@/lib/chat-reducer";
import type { AgentResult, Conversation } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Composer } from "@/components/chat/composer";
import { MessageList } from "@/components/chat/message-list";
import { RightPanel } from "@/components/chat/right-panel";
import { Sidebar } from "@/components/chat/sidebar";
import { StarterPrompts } from "@/components/chat/starter-prompts";
import type { Turn } from "@/components/chat/turn";

function conversationToTurns(conversation: Conversation): Turn[] {
  return conversation.messages.flatMap((message): Turn[] => [
    { id: `${message.execution_id}-user`, role: "user", text: message.message },
    {
      id: `${message.execution_id}-assistant`,
      role: "assistant",
      execution: {
        ...initialChatExecutionState,
        executionId: message.execution_id,
        answer: message.final_answer ?? "",
        status: message.status ?? "completed",
      },
    },
  ]);
}

export default function ChatPage() {
  const { token } = useAuth();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loadingConversations, setLoadingConversations] = useState(true);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [selectedResult, setSelectedResult] = useState<AgentResult | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const refreshConversations = useCallback(async () => {
    if (!token) return;
    try {
      setConversations(await listConversations(token));
    } catch {
      toast.error("Could not load conversation history.");
    } finally {
      setLoadingConversations(false);
    }
  }, [token]);

  useEffect(() => {
    refreshConversations();
  }, [refreshConversations]);

  function updateExecution(turnId: string, next: ChatExecutionState) {
    setTurns((prev) =>
      prev.map((t) => (t.id === turnId && t.role === "assistant" ? { ...t, execution: next } : t)),
    );
  }

  async function send(text: string) {
    if (!token || isStreaming) return;
    const userTurnId = crypto.randomUUID();
    const assistantTurnId = crypto.randomUUID();
    setTurns((prev) => [
      ...prev,
      { id: userTurnId, role: "user", text },
      { id: assistantTurnId, role: "assistant", execution: initialChatExecutionState },
    ]);
    setIsStreaming(true);
    const controller = new AbortController();
    abortRef.current = controller;
    let state = initialChatExecutionState;
    try {
      const stream = streamMessage(
        token,
        {
          request_id: crypto.randomUUID(),
          message: text,
          conversation_id: activeConversationId,
        },
        controller.signal,
      );
      for await (const event of stream) {
        state = applyEvent(state, event);
        updateExecution(assistantTurnId, state);
        if (!activeConversationId && state.executionId) {
          setActiveConversationId(state.executionId);
        }
      }
      refreshConversations();
    } catch (err) {
      if (!(err instanceof DOMException && err.name === "AbortError")) {
        toast.error(err instanceof ApiError ? err.message : "Something went wrong.");
      }
    } finally {
      setIsStreaming(false);
      abortRef.current = null;
    }
  }

  async function answerClarification(executionId: string, answer: string) {
    if (!token) return;
    try {
      const view = await replyToClarification(token, executionId, answer);
      const assistantTurn = turns.find(
        (t) => t.role === "assistant" && t.execution.executionId === executionId,
      );
      if (assistantTurn) updateExecution(assistantTurn.id, fromExecutionView(view));
      refreshConversations();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not send that answer.");
    }
  }

  function stop() {
    abortRef.current?.abort();
  }

  function newChat() {
    abortRef.current?.abort();
    setTurns([]);
    setActiveConversationId(null);
    setIsStreaming(false);
    setSelectedResult(null);
  }

  function selectConversation(conversationId: string) {
    abortRef.current?.abort();
    const conversation = conversations.find((c) => c.conversation_id === conversationId);
    if (!conversation) return;
    setActiveConversationId(conversationId);
    setTurns(conversationToTurns(conversation));
    setIsStreaming(false);
    setSelectedResult(null);
    setSidebarOpen(false);
  }

  return (
    <div className="relative flex flex-1 overflow-hidden">
      <Sidebar
        conversations={conversations}
        loading={loadingConversations}
        activeConversationId={activeConversationId}
        onSelect={selectConversation}
        onNewChat={() => {
          newChat();
          setSidebarOpen(false);
        }}
        className={cn(
          "fixed inset-y-0 left-0 z-20 transition-transform md:static md:translate-x-0",
          sidebarOpen ? "translate-x-0" : "-translate-x-full",
        )}
      />
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-10 bg-black/40 md:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}
      <div className="flex flex-1 flex-col overflow-hidden">
        <div className="flex items-center gap-2 border-b border-border p-2 md:hidden">
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label="Open conversation history"
            onClick={() => setSidebarOpen(true)}
          >
            <MenuIcon className="size-4" />
          </Button>
          <span className="text-sm font-medium">Chat</span>
        </div>
        <div className="flex-1 overflow-y-auto">
          {turns.length === 0 ? (
            <div className="flex h-full items-center justify-center p-6">
              <StarterPrompts onSelect={send} />
            </div>
          ) : (
            <MessageList
              turns={turns}
              onClarificationAnswer={answerClarification}
              onSelectResult={setSelectedResult}
            />
          )}
        </div>
        <Composer isStreaming={isStreaming} onSend={send} onStop={stop} />
      </div>
      <RightPanel result={selectedResult} onClose={() => setSelectedResult(null)} />
    </div>
  );
}
