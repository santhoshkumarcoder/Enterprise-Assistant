"use client";

import { useState, type KeyboardEvent } from "react";
import { SendIcon, SquareIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

export function Composer({
  isStreaming,
  onSend,
  onStop,
}: {
  isStreaming: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
}) {
  const [value, setValue] = useState("");

  function handleSend() {
    const text = value.trim();
    if (!text || isStreaming) return;
    onSend(text);
    setValue("");
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  return (
    <div className="flex items-end gap-2 border-t border-border p-3">
      <Textarea
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Ask about sales, documents, or request code…"
        className="max-h-40 flex-1 resize-none"
        aria-label="Message"
      />
      {isStreaming ? (
        <Button variant="outline" onClick={onStop} aria-label="Stop generating">
          <SquareIcon className="size-4" />
          Stop
        </Button>
      ) : (
        <Button onClick={handleSend} disabled={!value.trim()} aria-label="Send message">
          <SendIcon className="size-4" />
          Send
        </Button>
      )}
    </div>
  );
}
