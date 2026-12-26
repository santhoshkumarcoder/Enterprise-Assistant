import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { AgentTimeline } from "@/components/chat/agent-timeline";
import type { TaskRun } from "@/lib/chat-reducer";

describe("AgentTimeline", () => {
  it("renders nothing when there are no tasks", () => {
    const { container } = render(<AgentTimeline tasks={[]} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("shows the agent, description, and status label for each task", () => {
    const tasks: TaskRun[] = [
      { task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "running" },
      { task_id: "t2", agent: "research", task: "Find policy", depends_on: [], status: "success" },
    ];
    render(<AgentTimeline tasks={tasks} />);

    expect(screen.getByText("sql")).toBeInTheDocument();
    expect(screen.getByText("Get revenue")).toBeInTheDocument();
    expect(screen.getByText("Running")).toBeInTheDocument();
    expect(screen.getByText("Done")).toBeInTheDocument();
  });

  it("does not render buttons when onSelect is omitted", () => {
    const tasks: TaskRun[] = [
      { task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "success" },
    ];
    render(<AgentTimeline tasks={tasks} />);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("calls onSelect with the task id when a finished task row is clicked", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    const tasks: TaskRun[] = [
      { task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "success" },
      { task_id: "t2", agent: "research", task: "Still working", depends_on: [], status: "running" },
    ];
    render(<AgentTimeline tasks={tasks} onSelect={onSelect} />);

    expect(screen.getAllByRole("button")).toHaveLength(1);
    await user.click(screen.getByRole("button"));
    expect(onSelect).toHaveBeenCalledWith("t1");
  });
});
