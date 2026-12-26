import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { StarterPrompts } from "@/components/chat/starter-prompts";

describe("StarterPrompts", () => {
  it("calls onSelect with the clicked prompt's text", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    render(<StarterPrompts onSelect={onSelect} />);

    const button = screen.getAllByRole("button")[0];
    await user.click(button);

    expect(onSelect).toHaveBeenCalledWith(button.textContent);
  });
});
