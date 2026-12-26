import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Citations } from "@/components/chat/citations";
import type { Source } from "@/lib/types";

describe("Citations", () => {
  it("shows an empty state when there are no sources", () => {
    render(<Citations sources={[]} />);
    expect(screen.getByText("No sources were cited for this task.")).toBeInTheDocument();
  });

  it("renders a button per source with its title", () => {
    const sources: Source[] = [
      { source_id: "s1", title: "Q3 policy doc", reference: "policy.pdf#p2" },
      { source_id: "s2", title: "Revenue table", reference: "warehouse.revenue" },
    ];
    render(<Citations sources={sources} />);

    expect(screen.getByRole("button", { name: /q3 policy doc/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /revenue table/i })).toBeInTheDocument();
  });
});
