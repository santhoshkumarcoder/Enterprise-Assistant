import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { SqlViewer } from "@/components/chat/sql-viewer";
import type { SqlResult } from "@/lib/types";

vi.mock("next-themes", () => ({
  useTheme: () => ({ resolvedTheme: "dark" }),
}));

const baseResult: SqlResult = {
  sql: "SELECT region, revenue FROM sales",
  columns: ["region", "revenue"],
  rows: [
    ["west", 20],
    ["east", 10],
  ],
  row_count: 2,
  truncated: false,
  duration_ms: 12,
  source_database: "warehouse",
  assumptions: ["Assumed current fiscal year"],
};

function bodyRows() {
  return screen.getAllByRole("row").slice(1);
}

describe("SqlViewer", () => {
  it("renders the SQL, assumptions, and table rows", () => {
    render(<SqlViewer result={baseResult} />);
    expect(screen.getByText("SQL · warehouse")).toBeInTheDocument();
    expect(screen.getByText("Assumed current fiscal year")).toBeInTheDocument();
    expect(bodyRows()).toHaveLength(2);
  });

  it("shows a truncation notice only when results were truncated", () => {
    render(<SqlViewer result={{ ...baseResult, truncated: true }} />);
    expect(screen.getByText(/results were truncated/i)).toBeInTheDocument();
  });

  it("sorts rows when a column header is clicked", async () => {
    const user = userEvent.setup();
    render(<SqlViewer result={baseResult} />);

    await user.click(screen.getByRole("button", { name: /sort by revenue/i }));
    expect(within(bodyRows()[0]).getByText("10")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /sort by revenue/i }));
    expect(within(bodyRows()[0]).getByText("20")).toBeInTheDocument();
  });
});
