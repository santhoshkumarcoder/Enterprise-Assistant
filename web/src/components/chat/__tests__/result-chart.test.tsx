import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ResultChart, numericChartData } from "@/components/chat/result-chart";

describe("numericChartData", () => {
  it("returns null when there are fewer than two columns", () => {
    expect(numericChartData(["only"], [["a"]])).toBeNull();
  });

  it("returns null when there are no rows", () => {
    expect(numericChartData(["label", "value"], [])).toBeNull();
  });

  it("returns null when the last column isn't numeric", () => {
    expect(numericChartData(["label", "value"], [["a", "not-a-number"]])).toBeNull();
  });

  it("builds chart data keyed by the first and last columns", () => {
    const result = numericChartData(
      ["region", "revenue"],
      [
        ["east", 10],
        ["west", 20],
      ],
    );
    expect(result).toEqual({
      labelKey: "region",
      valueKey: "revenue",
      data: [
        { region: "east", revenue: 10 },
        { region: "west", revenue: 20 },
      ],
    });
  });
});

describe("ResultChart", () => {
  it("renders nothing when the data isn't chartable", () => {
    const { container } = render(<ResultChart columns={["label"]} rows={[]} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("renders a labeled chart region when the data is chartable", () => {
    render(
      <ResultChart
        columns={["region", "revenue"]}
        rows={[
          ["east", 10],
          ["west", 20],
        ]}
      />,
    );
    expect(screen.getByRole("img", { name: /bar chart of revenue by region/i })).toBeInTheDocument();
  });
});
