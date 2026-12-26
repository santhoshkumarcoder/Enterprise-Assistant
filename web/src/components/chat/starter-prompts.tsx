"use client";

import { Button } from "@/components/ui/button";

const PROMPTS = [
  "What was our total revenue last quarter?",
  "Summarize the latest vendor contract for me.",
  "Show me the top 5 customers by order volume this year.",
  "Write a function that validates a US phone number.",
];

export function StarterPrompts({
  onSelect,
}: {
  onSelect: (prompt: string) => void;
}) {
  return (
    <div className="mx-auto flex max-w-lg flex-col items-center gap-4 text-center">
      <div className="space-y-1">
        <h2 className="text-lg font-semibold">How can I help?</h2>
        <p className="text-sm text-muted-foreground">
          Ask about sales data, company documents, or request a small script.
        </p>
      </div>
      <div className="grid w-full gap-2 sm:grid-cols-2">
        {PROMPTS.map((prompt) => (
          <Button
            key={prompt}
            variant="outline"
            className="h-auto justify-start whitespace-normal px-3 py-2 text-left text-sm font-normal"
            onClick={() => onSelect(prompt)}
          >
            {prompt}
          </Button>
        ))}
      </div>
    </div>
  );
}
