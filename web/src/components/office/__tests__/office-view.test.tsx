import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { OfficeView } from "@/components/office/office-view";
import { initialChatExecutionState, type ChatExecutionState } from "@/lib/chat-reducer";
import type { AgentResult } from "@/lib/types";

function makeResult(overrides: Partial<AgentResult> = {}): AgentResult {
  return {
    agent_name: "sql",
    task_id: "t1",
    status: "success",
    summary: "Found quarterly revenue.",
    result: {},
    sources: [],
    warnings: [],
    error: null,
    duration_ms: 42,
    ...overrides,
  };
}

describe("OfficeView", () => {
  it("shows the supervisor and all five rooms, waiting when there's no plan yet", () => {
    render(<OfficeView state={initialChatExecutionState} />);
    const office = within(screen.getByLabelText("Agent office"));

    expect(office.getByText("Supervisor")).toBeInTheDocument();
    expect(office.getByText("Research")).toBeInTheDocument();
    expect(office.getByText("SQL")).toBeInTheDocument();
    expect(office.getByText("Documents")).toBeInTheDocument();
    expect(office.getByText("Coding")).toBeInTheDocument();
    expect(office.getByText("Response")).toBeInTheDocument();
    expect(office.getAllByText("Waiting")).toHaveLength(6);
  });

  it("marks a room not_needed when the plan doesn't use that agent", () => {
    const state: ChatExecutionState = {
      ...initialChatExecutionState,
      status: "running",
      tasks: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "running" }],
    };
    render(<OfficeView state={state} />);
    const office = within(screen.getByLabelText("Agent office"));

    expect(office.getAllByText("Not needed")).toHaveLength(3);
  });

  it("lets a user select a finished room's result", async () => {
    const user = userEvent.setup();
    const onSelectResult = vi.fn();
    const result = makeResult();
    const state: ChatExecutionState = {
      ...initialChatExecutionState,
      status: "running",
      tasks: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "success" }],
      agentResults: { t1: result },
    };
    render(<OfficeView state={state} onSelectResult={onSelectResult} />);
    const office = within(screen.getByLabelText("Agent office"));

    await user.click(office.getByRole("button", { name: /view sql agent details/i }));
    expect(onSelectResult).toHaveBeenCalledWith(result);
  });

  it("does not render a button for a room that hasn't finished", () => {
    const state: ChatExecutionState = {
      ...initialChatExecutionState,
      status: "running",
      tasks: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "running" }],
    };
    render(<OfficeView state={state} onSelectResult={vi.fn()} />);

    expect(screen.queryByRole("button", { name: /view sql agent details/i })).not.toBeInTheDocument();
  });

  it("shows a mobile agent status list with the same rooms and statuses", () => {
    render(<OfficeView state={initialChatExecutionState} />);
    const list = within(screen.getByLabelText("Agent status list"));

    expect(list.getByText("Supervisor")).toBeInTheDocument();
    expect(list.getByText("Research")).toBeInTheDocument();
    expect(list.getByText("Response")).toBeInTheDocument();
    expect(list.getAllByText("Waiting")).toHaveLength(6);
  });

  it("lets a user select a finished room's result from the mobile list", async () => {
    const user = userEvent.setup();
    const onSelectResult = vi.fn();
    const result = makeResult();
    const state: ChatExecutionState = {
      ...initialChatExecutionState,
      status: "running",
      tasks: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "success" }],
      agentResults: { t1: result },
    };
    render(<OfficeView state={state} onSelectResult={onSelectResult} />);
    const list = within(screen.getByLabelText("Agent status list"));

    await user.click(list.getByRole("button", { name: /view sql agent details/i }));
    expect(onSelectResult).toHaveBeenCalledWith(result);
  });
});
