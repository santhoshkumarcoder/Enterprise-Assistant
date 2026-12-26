"use client";

import { MessageSquarePlusIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import type { Conversation } from "@/lib/types";
import { cn } from "@/lib/utils";

export function Sidebar({
  conversations,
  loading,
  activeConversationId,
  onSelect,
  onNewChat,
  className,
}: {
  conversations: Conversation[];
  loading: boolean;
  activeConversationId: string | null;
  onSelect: (conversationId: string) => void;
  onNewChat: () => void;
  className?: string;
}) {
  return (
    <aside
      className={cn(
        "flex w-64 shrink-0 flex-col border-r border-border bg-background",
        className,
      )}
    >
      <div className="p-2">
        <Button variant="outline" className="w-full justify-start" onClick={onNewChat}>
          <MessageSquarePlusIcon className="size-4" />
          New chat
        </Button>
      </div>
      <ScrollArea className="flex-1">
        <nav className="flex flex-col gap-0.5 p-2 pt-0" aria-label="Conversation history">
          {loading &&
            Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-9 w-full" />
            ))}
          {!loading && conversations.length === 0 && (
            <p className="px-2 py-4 text-center text-xs text-muted-foreground">
              No conversations yet.
            </p>
          )}
          {!loading &&
            conversations.map((conversation) => {
              const last = conversation.messages[conversation.messages.length - 1];
              const active = conversation.conversation_id === activeConversationId;
              return (
                <button
                  key={conversation.conversation_id}
                  onClick={() => onSelect(conversation.conversation_id)}
                  aria-current={active ? "true" : undefined}
                  className={cn(
                    "truncate rounded-md px-2 py-2 text-left text-sm transition-colors",
                    active
                      ? "bg-muted text-foreground"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground",
                  )}
                >
                  {last?.message ?? "New conversation"}
                </button>
              );
            })}
        </nav>
      </ScrollArea>
    </aside>
  );
}
