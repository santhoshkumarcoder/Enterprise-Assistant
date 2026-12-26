"use client";

import { useState, type FormEvent } from "react";
import { HelpCircleIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function ClarificationCard({
  question,
  onSubmit,
  disabled,
}: {
  question: string;
  onSubmit: (answer: string) => void;
  disabled?: boolean;
}) {
  const [answer, setAnswer] = useState("");

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!answer.trim()) return;
    onSubmit(answer.trim());
    setAnswer("");
  }

  return (
    <Card className="border-amber-500/40 bg-amber-500/5">
      <CardContent className="space-y-3">
        <div className="flex items-start gap-2">
          <HelpCircleIcon className="mt-0.5 size-4 shrink-0 text-amber-600 dark:text-amber-400" />
          <p className="text-sm">{question}</p>
        </div>
        <form onSubmit={handleSubmit} className="flex gap-2">
          <Input
            autoFocus
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            placeholder="Your answer"
            disabled={disabled}
            aria-label="Clarification answer"
          />
          <Button type="submit" disabled={disabled || !answer.trim()}>
            Reply
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
