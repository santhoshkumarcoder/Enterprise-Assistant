import { describe, expect, it } from "vitest";

import { applyEvent, fromExecutionView, initialChatExecutionState } from "@/lib/chat-reducer";
import type { ExecutionView, SseEvent } from "@/lib/types";

function evt(event: SseEvent["event"], data: Record<string, unknown>): SseEvent {
  return { event, execution_id: "e1", data };
}

describe("applyEvent", () => {
  it("builds a waiting task list from plan_created", () => {
    const state = applyEvent(initialChatExecutionState, evt("plan_created", {
      intent: "sql",
      tasks: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [] }],
    }));
    expect(state.executionId).toBe("e1");
    expect(state.status).toBe("running");
    expect(state.tasks).toEqual([
      { task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "waiting" },
    ]);
  });

  it("marks a task running on task_started", () => {
    let state = applyEvent(initialChatExecutionState, evt("plan_created", {
      intent: "sql",
      tasks: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [] }],
    }));
    state = applyEvent(state, evt("task_started", { task_id: "t1" }));
    expect(state.tasks[0].status).toBe("running");
  });

  it("stores the full agent result and status on task_finished", () => {
    let state = applyEvent(initialChatExecutionState, evt("plan_created", {
      intent: "sql",
      tasks: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [] }],
    }));
    state = applyEvent(state, evt("task_finished", {
      task_id: "t1", agent_name: "sql", status: "success", summary: "6 rows",
      result: { sql: "SELECT 1" }, sources: [], warnings: [], error: null, duration_ms: 12,
    }));
    expect(state.tasks[0].status).toBe("success");
    expect(state.agentResults.t1.summary).toBe("6 rows");
  });

  it("accumulates answer tokens in order", () => {
    let state = initialChatExecutionState;
    state = applyEvent(state, evt("answer_token", { token: "hello " }));
    state = applyEvent(state, evt("answer_token", { token: "world " }));
    expect(state.answer).toBe("hello world ");
  });

  it("sets clarificationQuestion and status on clarification_needed", () => {
    const state = applyEvent(initialChatExecutionState,
      evt("clarification_needed", { question: "Which period?" }));
    expect(state.clarificationQuestion).toBe("Which period?");
    expect(state.status).toBe("needs_clarification");
  });

  it("collects errors without discarding prior state", () => {
    const err = { code: "x", agent: "sql", message: "bad", retryable: false, task_id: "t1" };
    const state = applyEvent(initialChatExecutionState, evt("error", err));
    expect(state.errors).toEqual([err]);
  });

  it("finalizes status and answer on done", () => {
    const state = applyEvent(initialChatExecutionState,
      evt("done", { status: "completed", answer: "final answer" }));
    expect(state.status).toBe("completed");
    expect(state.answer).toBe("final answer");
  });
});

describe("fromExecutionView", () => {
  it("rebuilds chat state from a non-streaming execution view", () => {
    const view: ExecutionView = {
      execution_id: "e1",
      status: "completed",
      final_answer: "final answer",
      clarification_question: null,
      intent: "sql",
      task_plan: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [] }],
      agent_results: {
        t1: {
          agent_name: "sql", task_id: "t1", status: "success", summary: "6 rows",
          result: { sql: "SELECT 1" }, sources: [], warnings: [], error: null, duration_ms: 12,
        },
      },
      sources: [],
      errors: [],
    };
    const state = fromExecutionView(view);
    expect(state.executionId).toBe("e1");
    expect(state.status).toBe("completed");
    expect(state.answer).toBe("final answer");
    expect(state.tasks).toEqual([
      { task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "success" },
    ]);
    expect(state.agentResults.t1.summary).toBe("6 rows");
  });

  it("marks tasks without a result as waiting", () => {
    const view: ExecutionView = {
      execution_id: "e1",
      status: "running",
      final_answer: null,
      clarification_question: null,
      intent: "sql",
      task_plan: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [] }],
      agent_results: {},
      sources: [],
      errors: [],
    };
    const state = fromExecutionView(view);
    expect(state.tasks[0].status).toBe("waiting");
    expect(state.answer).toBe("");
  });
});
