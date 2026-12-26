import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { Sidebar } from "@/components/chat/sidebar";
import type { Conversation } from "@/lib/types";

const CONVERSATIONS: Conversation[] = [
  {
    conversation_id: "c1",
    messages: [
      { execution_id: "e1", message: "Hi there", status: "completed", final_answer: "Hello!", updated_at: null },
    ],
  },
];

describe("Sidebar", () => {
  it("shows an empty state when there are no conversations", () => {
    render(
      <Sidebar
        conversations={[]}
        loading={false}
        activeConversationId={null}
        onSelect={vi.fn()}
        onNewChat={vi.fn()}
      />,
    );
    expect(screen.getByText("No conversations yet.")).toBeInTheDocument();
  });

  it("lists conversations by their last message and selects one on click", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    render(
      <Sidebar
        conversations={CONVERSATIONS}
        loading={false}
        activeConversationId={null}
        onSelect={onSelect}
        onNewChat={vi.fn()}
      />,
    );
    await user.click(screen.getByText("Hi there"));
    expect(onSelect).toHaveBeenCalledWith("c1");
  });

  it("calls onNewChat when the new chat button is clicked", async () => {
    const user = userEvent.setup();
    const onNewChat = vi.fn();
    render(
      <Sidebar
        conversations={[]}
        loading={false}
        activeConversationId={null}
        onSelect={vi.fn()}
        onNewChat={onNewChat}
      />,
    );
    await user.click(screen.getByRole("button", { name: "New chat" }));
    expect(onNewChat).toHaveBeenCalled();
  });
});
