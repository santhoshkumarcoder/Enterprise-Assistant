"use client";

import { FileTextIcon } from "lucide-react";

import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import type { Source } from "@/lib/types";

export function Citations({ sources }: { sources: Source[] }) {
  if (sources.length === 0) {
    return <p className="text-sm text-muted-foreground">No sources were cited for this task.</p>;
  }

  return (
    <ul className="flex flex-col gap-2">
      {sources.map((source) => (
        <li key={source.source_id}>
          <Tooltip>
            <TooltipTrigger
              render={
                <button className="flex w-full items-start gap-2 rounded-lg border border-border px-3 py-2 text-left text-sm hover:bg-muted" />
              }
            >
              <FileTextIcon className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
              <span className="truncate font-medium">{source.title}</span>
            </TooltipTrigger>
            <TooltipContent side="left">{source.reference}</TooltipContent>
          </Tooltip>
        </li>
      ))}
    </ul>
  );
}
