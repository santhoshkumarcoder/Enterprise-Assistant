"use client";

import { useState } from "react";
import { useTheme } from "next-themes";
import { CheckIcon, CopyIcon } from "lucide-react";
import { Highlight, themes, type Language } from "prism-react-renderer";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function CodeBlock({
  code,
  label,
  language = "python",
}: {
  code: string;
  label?: string;
  language?: Language;
}) {
  const [copied, setCopied] = useState(false);
  const { resolvedTheme } = useTheme();

  async function copy() {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="overflow-hidden rounded-lg border border-border">
      <div className="flex items-center justify-between border-b border-border bg-muted/50 px-3 py-1.5">
        <span className="text-xs text-muted-foreground">{label ?? "Code"}</span>
        <Button variant="ghost" size="icon-xs" aria-label="Copy code" onClick={copy}>
          {copied ? (
            <CheckIcon className="size-3.5 text-emerald-600 dark:text-emerald-400" />
          ) : (
            <CopyIcon className="size-3.5" />
          )}
        </Button>
      </div>
      <Highlight
        code={code}
        language={language}
        theme={resolvedTheme === "light" ? themes.github : themes.vsDark}
      >
        {({ className, style, tokens, getLineProps, getTokenProps }) => (
          <pre
            className={cn(className, "overflow-x-auto p-3 font-mono text-xs leading-relaxed")}
            style={{ ...style, background: "transparent" }}
          >
            {tokens.map((line, i) => (
              <div key={i} {...getLineProps({ line })}>
                {line.map((token, key) => (
                  <span key={key} {...getTokenProps({ token })} />
                ))}
              </div>
            ))}
          </pre>
        )}
      </Highlight>
    </div>
  );
}
