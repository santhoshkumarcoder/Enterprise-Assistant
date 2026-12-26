"use client";

import { useState } from "react";
import { ThumbsDownIcon, ThumbsUpIcon } from "lucide-react";
import { toast } from "sonner";

import { submitFeedback } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function FeedbackButtons({ executionId }: { executionId: string }) {
  const { token } = useAuth();
  const [sent, setSent] = useState<"helpful" | "unhelpful" | null>(null);

  async function send(helpful: boolean) {
    if (!token || sent) return;
    setSent(helpful ? "helpful" : "unhelpful");
    try {
      await submitFeedback(token, { execution_id: executionId, helpful });
      toast.success("Thanks for the feedback.");
    } catch {
      setSent(null);
      toast.error("Could not send feedback. Try again.");
    }
  }

  return (
    <div className="flex items-center gap-1">
      <Button
        variant="ghost"
        size="icon-xs"
        aria-label="This answer was helpful"
        aria-pressed={sent === "helpful"}
        disabled={sent !== null}
        onClick={() => send(true)}
      >
        <ThumbsUpIcon
          className={cn("size-3.5", sent === "helpful" && "fill-current")}
        />
      </Button>
      <Button
        variant="ghost"
        size="icon-xs"
        aria-label="This answer was not helpful"
        aria-pressed={sent === "unhelpful"}
        disabled={sent !== null}
        onClick={() => send(false)}
      >
        <ThumbsDownIcon
          className={cn("size-3.5", sent === "unhelpful" && "fill-current")}
        />
      </Button>
    </div>
  );
}
