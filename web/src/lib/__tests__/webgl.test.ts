import { describe, expect, it, vi, afterEach } from "vitest";

import { hasWebGL } from "@/lib/webgl";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("hasWebGL", () => {
  it("returns true when the canvas can provide a webgl context", () => {
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(
      {} as RenderingContext,
    );
    expect(hasWebGL()).toBe(true);
  });

  it("returns false when no webgl context is available", () => {
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(null);
    expect(hasWebGL()).toBe(false);
  });

  it("returns false if getContext throws", () => {
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockImplementation(() => {
      throw new Error("no gpu");
    });
    expect(hasWebGL()).toBe(false);
  });
});
