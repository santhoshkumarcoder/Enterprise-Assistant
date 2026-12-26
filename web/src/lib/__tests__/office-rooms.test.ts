import { describe, expect, it } from "vitest";

import { initialChatExecutionState, type ChatExecutionState, type TaskRun } from "@/lib/chat-reducer";
import { responseRoomStatus, roomStatus, supervisorStatus } from "@/lib/office-rooms";

function state(overrides: Partial<ChatExecutionState>): ChatExecutionState {
  return { ...initialChatExecutionState, ...overrides };
}

function task(overrides: Partial<TaskRun>): TaskRun {
  return { task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "waiting", ...overrides };
}

describe("roomStatus", () => {
  it("is waiting when no plan has been made yet", () => {
    expect(roomStatus("sql", state({ tasks: [] }))).toBe("waiting");
  });

  it("is not_needed when a plan exists but doesn't use this agent", () => {
    expect(roomStatus("coding", state({ tasks: [task({ agent: "sql" })] }))).toBe("not_needed");
  });

  it.each([
    ["waiting", "waiting"],
    ["running", "working"],
    ["needs_clarification", "waiting"],
    ["success", "done"],
    ["partial", "done"],
    ["no_evidence", "done"],
    ["failed", "failed"],
  ] as const)("maps task status %s to room status %s", (taskStatus, expected) => {
    expect(roomStatus("sql", state({ tasks: [task({ agent: "sql", status: taskStatus })] }))).toBe(expected);
  });
});

describe("responseRoomStatus", () => {
  it("is waiting while planning", () => {
    expect(responseRoomStatus(state({ status: "planning" }))).toBe("waiting");
  });

  it("is waiting while tasks are still running", () => {
    expect(
      responseRoomStatus(
        state({ status: "running", tasks: [task({ status: "running" })] }),
      ),
    ).toBe("waiting");
  });

  it("is working once every task has reached a terminal status", () => {
    expect(
      responseRoomStatus(
        state({ status: "running", tasks: [task({ status: "success" })] }),
      ),
    ).toBe("working");
  });

  it("is done when the workflow completed or finished partially", () => {
    expect(responseRoomStatus(state({ status: "completed" }))).toBe("done");
    expect(responseRoomStatus(state({ status: "partial" }))).toBe("done");
  });

  it("is failed when the workflow failed", () => {
    expect(responseRoomStatus(state({ status: "failed" }))).toBe("failed");
  });
});

describe("supervisorStatus", () => {
  it.each([
    ["planning", "waiting"],
    ["pending", "waiting"],
    ["running", "working"],
    ["needs_clarification", "waiting"],
    ["completed", "done"],
    ["partial", "done"],
    ["failed", "failed"],
  ] as const)("maps workflow status %s to %s", (workflowStatus, expected) => {
    expect(supervisorStatus(state({ status: workflowStatus }))).toBe(expected);
  });
});
