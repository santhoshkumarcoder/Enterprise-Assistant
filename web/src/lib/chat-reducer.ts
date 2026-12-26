import type {
  AgentResult,
  AgentStatus,
  ErrorRecord,
  ExecutionView,
  Intent,
  SseEvent,
  Task,
  WorkflowStatus,
} from "./types";

export type TaskRunStatus = "waiting" | "running" | AgentStatus;

export interface TaskRun extends Task {
  status: TaskRunStatus;
}

export interface ChatExecutionState {
  executionId: string | null;
  intent: Intent | null;
  tasks: TaskRun[];
  agentResults: Record<string, AgentResult>;
  answer: string;
  clarificationQuestion: string | null;
  errors: ErrorRecord[];
  status: "planning" | WorkflowStatus;
}

export const initialChatExecutionState: ChatExecutionState = {
  executionId: null,
  intent: null,
  tasks: [],
  agentResults: {},
  answer: "",
  clarificationQuestion: null,
  errors: [],
  status: "planning",
};

export function applyEvent(
  state: ChatExecutionState,
  event: SseEvent,
): ChatExecutionState {
  const executionId = state.executionId ?? event.execution_id;
  switch (event.event) {
    case "plan_created":
      return {
        ...state,
        executionId,
        intent: (event.data.intent as Intent) ?? null,
        tasks: (event.data.tasks as Task[]).map((t) => ({ ...t, status: "waiting" })),
        status: "running",
      };
    case "task_started":
      return {
        ...state,
        executionId,
        tasks: state.tasks.map((t) =>
          t.task_id === event.data.task_id ? { ...t, status: "running" } : t,
        ),
      };
    case "task_finished": {
      const result = event.data as unknown as AgentResult;
      return {
        ...state,
        executionId,
        tasks: state.tasks.map((t) =>
          t.task_id === result.task_id ? { ...t, status: result.status } : t,
        ),
        agentResults: { ...state.agentResults, [result.task_id]: result },
      };
    }
    case "clarification_needed":
      return {
        ...state,
        executionId,
        clarificationQuestion: event.data.question as string,
        status: "needs_clarification",
      };
    case "answer_token":
      return { ...state, executionId, answer: state.answer + (event.data.token as string) };
    case "error":
      return { ...state, executionId, errors: [...state.errors, event.data as unknown as ErrorRecord] };
    case "done":
      return {
        ...state,
        executionId,
        status: event.data.status as ChatExecutionState["status"],
        answer: (event.data.answer as string) ?? state.answer,
      };
    default:
      return state;
  }
}

export function fromExecutionView(view: ExecutionView): ChatExecutionState {
  return {
    executionId: view.execution_id,
    intent: view.intent,
    tasks: view.task_plan.map((t) => ({
      ...t,
      status: view.agent_results[t.task_id]?.status ?? "waiting",
    })),
    agentResults: view.agent_results,
    answer: view.final_answer ?? "",
    clarificationQuestion: view.clarification_question,
    errors: view.errors,
    status: view.status ?? "planning",
  };
}
