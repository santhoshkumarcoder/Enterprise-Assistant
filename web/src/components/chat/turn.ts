import type { ChatExecutionState } from "@/lib/chat-reducer";

export type Turn =
  | { id: string; role: "user"; text: string }
  | { id: string; role: "assistant"; execution: ChatExecutionState };
