import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { CodeBlock } from "@/components/chat/code-block";

vi.mock("next-themes", () => ({
  useTheme: () => ({ resolvedTheme: "dark" }),
}));

describe("CodeBlock", () => {
  it("shows the given label and the code contents", () => {
    render(<CodeBlock code="SELECT 1" label="SQL · warehouse" language="sql" />);
    expect(screen.getByText("SQL · warehouse")).toBeInTheDocument();
    expect(screen.getByText("SELECT", { exact: false })).toBeInTheDocument();
  });

  it("defaults the label to 'Code' when none is given", () => {
    render(<CodeBlock code="print(1)" />);
    expect(screen.getByText("Code")).toBeInTheDocument();
  });

  it("copies the code to the clipboard and shows a confirmation icon", async () => {
    const user = userEvent.setup();
    const writeText = vi.spyOn(navigator.clipboard, "writeText").mockResolvedValue(undefined);

    render(<CodeBlock code="print(1)" />);
    await user.click(screen.getByRole("button", { name: /copy code/i }));

    expect(writeText).toHaveBeenCalledWith("print(1)");
  });
});
