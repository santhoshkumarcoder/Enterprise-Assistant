import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { Composer } from "@/components/chat/composer";

describe("Composer", () => {
  it("sends the trimmed message on Enter and clears the input", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    render(<Composer isStreaming={false} onSend={onSend} onStop={vi.fn()} />);

    const textbox = screen.getByLabelText("Message");
    await user.type(textbox, "  Hello there  {Enter}");

    expect(onSend).toHaveBeenCalledWith("Hello there");
    expect(textbox).toHaveValue("");
  });

  it("does not send on Shift+Enter", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    render(<Composer isStreaming={false} onSend={onSend} onStop={vi.fn()} />);

    await user.type(screen.getByLabelText("Message"), "line one{Shift>}{Enter}{/Shift}");

    expect(onSend).not.toHaveBeenCalled();
  });

  it("shows a stop button while streaming instead of send", () => {
    render(<Composer isStreaming onSend={vi.fn()} onStop={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Stop generating" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Send message" })).not.toBeInTheDocument();
  });
});
