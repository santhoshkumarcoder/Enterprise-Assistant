import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { RightPanel } from "@/components/chat/right-panel";
import type { AgentResult } from "@/lib/types";

vi.mock("next-themes", () => ({
  useTheme: () => ({ resolvedTheme: "dark" }),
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

describe("RightPanel", () => {
  it("renders nothing when there is no result", () => {
    const { container } = render(<RightPanel result={null} onClose={() => {}} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("shows the summary, agent badge, and warnings", () => {
    render(
      <RightPanel
        result={makeResult({ warnings: ["Partial data for March"] })}
        onClose={() => {}}
      />,
    );
    expect(screen.getByText("sql")).toBeInTheDocument();
    expect(screen.getByText("Found quarterly revenue.")).toBeInTheDocument();
    expect(screen.getByText("Partial data for March")).toBeInTheDocument();
  });

  it("renders the SQL viewer only when the result contains a SQL payload", () => {
    const { rerender } = render(<RightPanel result={makeResult()} onClose={() => {}} />);
    expect(screen.queryByText("SQL query")).not.toBeInTheDocument();

    rerender(
      <RightPanel
        result={makeResult({
          result: { sql: "SELECT 1", columns: ["x"], rows: [[1]], row_count: 1, truncated: false, duration_ms: 1, source_database: "db", assumptions: [] },
        })}
        onClose={() => {}}
      />,
    );
    expect(screen.getByText("SQL query")).toBeInTheDocument();
  });

  it("renders proposed code only when present", () => {
    render(
      <RightPanel
        result={makeResult({ result: { proposed_code: "print('hi')" } })}
        onClose={() => {}}
      />,
    );
    expect(screen.getByText("Proposed code")).toBeInTheDocument();
  });

  it("calls onClose when the close button is clicked", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    render(<RightPanel result={makeResult()} onClose={onClose} />);
    await user.click(screen.getByRole("button", { name: /close panel/i }));
    expect(onClose).toHaveBeenCalled();
  });
});
