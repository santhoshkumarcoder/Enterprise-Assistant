import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ClarificationCard } from "@/components/chat/clarification-card";

describe("ClarificationCard", () => {
  it("renders the question and submits the trimmed answer", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<ClarificationCard question="Which period?" onSubmit={onSubmit} />);

    expect(screen.getByText("Which period?")).toBeInTheDocument();
    await user.type(screen.getByLabelText("Clarification answer"), "  last quarter  ");
    await user.click(screen.getByRole("button", { name: "Reply" }));

    expect(onSubmit).toHaveBeenCalledWith("last quarter");
  });

  it("disables the reply button until an answer is entered", () => {
    render(<ClarificationCard question="Which period?" onSubmit={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Reply" })).toBeDisabled();
  });
});
