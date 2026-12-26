import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { TopNav } from "@/components/top-nav";

const setTheme = vi.fn();
const clearToken = vi.fn();
let pathname = "/";

vi.mock("next/navigation", () => ({
  usePathname: () => pathname,
}));

vi.mock("next-themes", () => ({
  useTheme: () => ({ theme: "light", setTheme }),
}));

vi.mock("@/lib/auth", () => ({
  useAuth: () => ({ clearToken }),
}));

describe("TopNav", () => {
  it("marks the current tab as active", () => {
    pathname = "/chat";
    render(<TopNav />);
    expect(screen.getByRole("link", { name: "Chat" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "Office" })).not.toHaveAttribute("aria-current");
  });

  it("toggles the theme when the theme button is clicked", async () => {
    pathname = "/";
    const user = userEvent.setup();
    render(<TopNav />);
    await user.click(screen.getByRole("button", { name: "Toggle theme" }));
    expect(setTheme).toHaveBeenCalledWith("dark");
  });

  it("disconnects when the disconnect button is clicked", async () => {
    pathname = "/";
    const user = userEvent.setup();
    render(<TopNav />);
    await user.click(screen.getByRole("button", { name: "Disconnect" }));
    expect(clearToken).toHaveBeenCalled();
  });
});
