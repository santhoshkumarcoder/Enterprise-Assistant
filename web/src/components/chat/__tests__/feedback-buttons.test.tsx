import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi, beforeEach } from "vitest";

import { FeedbackButtons } from "@/components/chat/feedback-buttons";
import { submitFeedback } from "@/lib/api";

vi.mock("@/lib/api", () => ({
  submitFeedback: vi.fn(),
}));

vi.mock("@/lib/auth", () => ({
  useAuth: () => ({ token: "tok_test" }),
}));

const mockSubmitFeedback = vi.mocked(submitFeedback);

beforeEach(() => {
  mockSubmitFeedback.mockReset();
});

describe("FeedbackButtons", () => {
  it("submits helpful feedback and disables both buttons", async () => {
    const user = userEvent.setup();
    mockSubmitFeedback.mockResolvedValue(undefined);
    render(<FeedbackButtons executionId="e1" />);

    await user.click(screen.getByRole("button", { name: "This answer was helpful" }));

    expect(mockSubmitFeedback).toHaveBeenCalledWith("tok_test", {
      execution_id: "e1",
      helpful: true,
    });
    expect(screen.getByRole("button", { name: "This answer was helpful" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "This answer was not helpful" })).toBeDisabled();
  });

  it("submits unhelpful feedback", async () => {
    const user = userEvent.setup();
    mockSubmitFeedback.mockResolvedValue(undefined);
    render(<FeedbackButtons executionId="e1" />);

    await user.click(screen.getByRole("button", { name: "This answer was not helpful" }));

    expect(mockSubmitFeedback).toHaveBeenCalledWith("tok_test", {
      execution_id: "e1",
      helpful: false,
    });
  });

  it("re-enables the buttons if the submission fails", async () => {
    const user = userEvent.setup();
    mockSubmitFeedback.mockRejectedValue(new Error("network error"));
    render(<FeedbackButtons executionId="e1" />);

    await user.click(screen.getByRole("button", { name: "This answer was helpful" }));

    expect(screen.getByRole("button", { name: "This answer was helpful" })).not.toBeDisabled();
  });
});
