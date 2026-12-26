import type { ReactNode } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

vi.mock("@react-three/fiber", () => ({
  Canvas: ({ children }: { children: ReactNode }) => <div data-testid="canvas">{children}</div>,
  useFrame: () => {},
}));

vi.mock("@react-three/drei", () => ({
  Html: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  Line: () => null,
}));

import { OfficeView3D } from "@/components/office/office-view-3d";
import type { OfficeRoomView } from "@/components/office/office-view";

function makeRooms(overrides: Partial<OfficeRoomView>[] = []): OfficeRoomView[] {
  const base: OfficeRoomView[] = [
    { key: "research", label: "Research", colorClass: "", color3d: "#0ea5e9", status: "waiting" },
    { key: "sql", label: "SQL", colorClass: "", color3d: "#8b5cf6", status: "working" },
    { key: "rag", label: "Documents", colorClass: "", color3d: "#10b981", status: "done" },
    { key: "coding", label: "Coding", colorClass: "", color3d: "#f59e0b", status: "not_needed" },
  ];
  return base.map((room, i) => ({ ...room, ...overrides[i] }));
}

describe("OfficeView3D", () => {
  it("shows the supervisor and every room's label and status", () => {
    render(
      <OfficeView3D
        rooms={makeRooms()}
        supervisor={{ status: "working", color: "#64748b" }}
        reduceMotion={false}
      />,
    );

    expect(screen.getByText("Supervisor")).toBeInTheDocument();
    expect(screen.getByText("Research")).toBeInTheDocument();
    expect(screen.getByText("SQL")).toBeInTheDocument();
    expect(screen.getByText("Documents")).toBeInTheDocument();
    expect(screen.getByText("Coding")).toBeInTheDocument();
    expect(screen.getAllByText("Working")).toHaveLength(2);
    expect(screen.getByText("Not needed")).toBeInTheDocument();
  });

  it("renders a clickable button for a selectable room and calls onSelect", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    const rooms = makeRooms([{}, {}, { onSelect, status: "done" }]);
    render(
      <OfficeView3D rooms={rooms} supervisor={{ status: "waiting", color: "#64748b" }} reduceMotion={false} />,
    );

    const button = screen.getByRole("button", { name: /view documents agent details/i });
    await user.click(button);
    expect(onSelect).toHaveBeenCalledTimes(1);
  });

  it("does not render a button for a room without onSelect", () => {
    render(
      <OfficeView3D rooms={makeRooms()} supervisor={{ status: "waiting", color: "#64748b" }} reduceMotion={false} />,
    );

    expect(screen.queryByRole("button", { name: /view research agent details/i })).not.toBeInTheDocument();
  });

  it("rotates left and right without throwing", async () => {
    const user = userEvent.setup();
    render(
      <OfficeView3D rooms={makeRooms()} supervisor={{ status: "waiting", color: "#64748b" }} reduceMotion={false} />,
    );

    await user.click(screen.getByRole("button", { name: /rotate left/i }));
    await user.click(screen.getByRole("button", { name: /rotate right/i }));
  });

  it("shows a spin/pause toggle that can be clicked when motion is allowed", async () => {
    const user = userEvent.setup();
    render(
      <OfficeView3D rooms={makeRooms()} supervisor={{ status: "waiting", color: "#64748b" }} reduceMotion={false} />,
    );

    const spinButton = screen.getByRole("button", { name: "Spin" });
    await user.click(spinButton);
    expect(screen.getByRole("button", { name: "Pause rotation" })).toBeInTheDocument();
  });

  it("hides the spin/pause toggle entirely when reduced motion is requested", () => {
    render(
      <OfficeView3D rooms={makeRooms()} supervisor={{ status: "waiting", color: "#64748b" }} reduceMotion={true} />,
    );

    expect(screen.queryByRole("button", { name: /spin|pause rotation/i })).not.toBeInTheDocument();
  });
});
