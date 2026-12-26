import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { MessageList } from "@/components/chat/message-list";
import { initialChatExecutionState } from "@/lib/chat-reducer";
import type { Turn } from "@/components/chat/turn";
import type { AgentResult } from "@/lib/types";

vi.mock("@/lib/auth", () => ({
  useAuth: () => ({ token: "tok_test" }),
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

describe("MessageList", () => {
  it("renders user and assistant turns in order", () => {
    const turns: Turn[] = [
      { id: "u1", role: "user", text: "What was Q3 revenue?" },
      {
        id: "a1",
        role: "assistant",
        execution: { ...initialChatExecutionState, status: "completed", answer: "It was $4M." },
      },
    ];
    render(<MessageList turns={turns} onClarificationAnswer={vi.fn()} />);

    expect(screen.getByText("What was Q3 revenue?")).toBeInTheDocument();
    expect(screen.getByText("It was $4M.")).toBeInTheDocument();
  });

  it("shows a thinking skeleton while a turn has no tasks or answer yet", () => {
    const turns: Turn[] = [
      { id: "a1", role: "assistant", execution: { ...initialChatExecutionState, status: "running" } },
    ];
    const { container } = render(<MessageList turns={turns} onClarificationAnswer={vi.fn()} />);

    expect(container.querySelectorAll('[data-slot="skeleton"]').length).toBeGreaterThan(0);
  });

  it("lets a user select a finished task's result from the timeline", async () => {
    const user = userEvent.setup();
    const onSelectResult = vi.fn();
    const result = makeResult();
    const turns: Turn[] = [
      {
        id: "a1",
        role: "assistant",
        execution: {
          ...initialChatExecutionState,
          status: "completed",
          tasks: [{ task_id: "t1", agent: "sql", task: "Get revenue", depends_on: [], status: "success" }],
          agentResults: { t1: result },
        },
      },
    ];
    render(
      <MessageList turns={turns} onClarificationAnswer={vi.fn()} onSelectResult={onSelectResult} />,
    );

    await user.click(screen.getByRole("button", { name: /sql.*get revenue.*done/i }));
    expect(onSelectResult).toHaveBeenCalledWith(result);
  });

  it("submits a clarification answer for the right execution", async () => {
    const user = userEvent.setup();
    const onClarificationAnswer = vi.fn();
    const turns: Turn[] = [
      {
        id: "a1",
        role: "assistant",
        execution: {
          ...initialChatExecutionState,
          executionId: "e1",
          status: "needs_clarification",
          clarificationQuestion: "Which quarter?",
        },
      },
    ];
    render(<MessageList turns={turns} onClarificationAnswer={onClarificationAnswer} />);

    await user.type(screen.getByRole("textbox"), "Q3");
    await user.click(screen.getByRole("button", { name: /reply/i }));

    expect(onClarificationAnswer).toHaveBeenCalledWith("e1", "Q3");
  });
});
