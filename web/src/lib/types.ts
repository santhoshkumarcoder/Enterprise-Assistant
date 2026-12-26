export type AgentName = "research" | "sql" | "rag" | "coding";
export type Intent =
  | "research"
  | "sql"
  | "rag"
  | "coding"
  | "mixed"
  | "general"
  | "out_of_scope"
  | "clarification_required";
export type AgentStatus = "success" | "partial" | "no_evidence" | "failed" | "needs_clarification";
export type WorkflowStatus =
  | "pending"
  | "running"
  | "completed"
  | "partial"
  | "failed"
  | "needs_clarification";

export interface Task {
  task_id: string;
  agent: AgentName;
  task: string;
  depends_on: string[];
}

export interface Source {
  source_id: string;
  title: string;
  reference: string;
}

export interface ErrorRecord {
  code: string;
  agent: string;
  message: string;
  retryable: boolean;
  task_id: string | null;
}

export interface AgentResult {
  agent_name: string;
  task_id: string;
  status: AgentStatus;
  summary: string;
  result: Record<string, unknown>;
  sources: Source[];
  warnings: string[];
  error: ErrorRecord | null;
  duration_ms: number;
}

export interface SqlResult {
  sql: string;
  columns: string[];
  rows: unknown[][];
  row_count: number;
  truncated: boolean;
  duration_ms: number;
  source_database: string;
  assumptions: string[];
}

export interface ExecutionView {
  execution_id: string;
  status: WorkflowStatus | null;
  final_answer: string | null;
  clarification_question: string | null;
  intent: Intent | null;
  task_plan: Task[];
  agent_results: Record<string, AgentResult>;
  sources: Source[];
  errors: ErrorRecord[];
}

export interface ConversationMessage {
  execution_id: string;
  message: string;
  status: WorkflowStatus | null;
  final_answer: string | null;
  updated_at: string | null;
}

export interface Conversation {
  conversation_id: string;
  messages: ConversationMessage[];
}

export type SseEventName =
  | "plan_created"
  | "task_started"
  | "task_finished"
  | "clarification_needed"
  | "answer_token"
  | "error"
  | "done";

export interface SseEvent {
  event: SseEventName;
  execution_id: string;
  data: Record<string, unknown>;
}
