import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { OfficeView } from "@/components/office/office-view";
import { initialChatExecutionState, type ChatExecutionState } from "@/lib/chat-reducer";
import * as webglModule from "@/lib/webgl";
import type { AgentResult } from "@/lib/types";

vi.mock("@/components/office/office-view-3d", () => ({
  OfficeView3D: ({ rooms }: { rooms: { label: string }[] }) => (
    <div data-testid="office-view-3d-mock">{rooms.map((r) => r.label).join(",")}</div>
  ),
}));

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

  it("defaults to the 2D view with the 3D toggle disabled when WebGL is unavailable", () => {
    vi.spyOn(webglModule, "hasWebGL").mockReturnValue(false);
    render(<OfficeView state={initialChatExecutionState} />);
    const office = within(screen.getByLabelText("Agent office"));

    expect(office.getByRole("button", { name: "2D" })).toHaveAttribute("aria-pressed", "true");
    const threeDButton = office.getByRole("button", { name: "3D" });
    expect(threeDButton).toHaveAttribute("aria-pressed", "false");
    expect(threeDButton).toBeDisabled();
  });

  it("switches to the 3D view when WebGL is available and the 3D toggle is clicked", async () => {
    vi.spyOn(webglModule, "hasWebGL").mockReturnValue(true);
    const user = userEvent.setup();
    render(<OfficeView state={initialChatExecutionState} />);
    const office = within(screen.getByLabelText("Agent office"));

    const threeDButton = await screen.findByRole("button", { name: "3D" });
    expect(threeDButton).toBeEnabled();
    await user.click(threeDButton);

    expect(threeDButton).toHaveAttribute("aria-pressed", "true");
    expect(office.getByRole("button", { name: "2D" })).toHaveAttribute("aria-pressed", "false");
    expect(await screen.findByTestId("office-view-3d-mock")).toHaveTextContent(
      "Research,SQL,Documents,Coding,Response",
    );
  });
});
