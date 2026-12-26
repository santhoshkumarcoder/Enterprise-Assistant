import { describe, expect, it } from "vitest";

import { parseSseChunk } from "@/lib/api";

describe("parseSseChunk", () => {
  it("parses a single complete frame", () => {
    const { events, rest } = parseSseChunk(
      'event: done\ndata: {"event":"done","execution_id":"e1","data":{"status":"completed"}}\n\n',
    );
    expect(events).toEqual([
      { event: "done", execution_id: "e1", data: { status: "completed" } },
    ]);
    expect(rest).toBe("");
  });

  it("holds back an incomplete trailing frame", () => {
    const { events, rest } = parseSseChunk(
      'event: done\ndata: {"event":"done","execution_id":"e1","data":{}}\n\nevent: task_s',
    );
    expect(events).toHaveLength(1);
    expect(rest).toBe("event: task_s");
  });

  it("parses multiple frames delivered in one chunk", () => {
    const chunk =
      'event: plan_created\ndata: {"event":"plan_created","execution_id":"e1","data":{"intent":"sql"}}\n\n' +
      'event: done\ndata: {"event":"done","execution_id":"e1","data":{"status":"completed"}}\n\n';
    const { events, rest } = parseSseChunk(chunk);
    expect(events).toHaveLength(2);
    expect(events[0].event).toBe("plan_created");
    expect(events[1].event).toBe("done");
    expect(rest).toBe("");
  });
});
