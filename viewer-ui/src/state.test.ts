import { describe, expect, it } from "vitest";
import { describeDecision, initialState, reduce, reduceAction, type ViewerEvent } from "./state";

const run = (events: ViewerEvent[], now = 0) => events.reduce((s, e) => reduce(s, e, now), initialState);

describe("reduce", () => {
  it("fills and highlights an announced cell, once", () => {
    const a: ViewerEvent = { type: "announce", row: 3, col: 1, turn: 2, text: "Row 4, column 2." };
    const s = run([a, a], 10);
    expect(s.placed).toEqual(["3,1"]);
    expect(s.highlight).toEqual({ key: "3,1", at: 10 });
    expect(s.status).toEqual({ kind: "announce", text: "Row 4, column 2." });
  });

  it("takes the board event as the full set and an empty board clears everything", () => {
    let s = run([
      { type: "announce", row: 0, col: 4, turn: 0, text: "x" },
      { type: "board", placed: [[0, 4], [6, 2]] },
    ]);
    expect(s.placed).toEqual(["0,4", "6,2"]);
    expect(s.highlight?.key).toBe("0,4");
    s = reduce(s, { type: "board", placed: [] }, 0);
    expect(s.placed).toEqual([]);
    expect(s.highlight).toBeNull();
    expect(s.status).toBeNull();
  });

  it("shows the give-up sentence", () => {
    expect(run([{ type: "give_up", text: "Show me again." }]).status).toEqual({ kind: "give_up", text: "Show me again." });
  });

  it("stores the mode and keeps it across a board reset", () => {
    const s = run([{ type: "mode", source: "sim" }, { type: "board", placed: [] }]);
    expect(s.mode).toBe("sim");
  });

  it("records each audio clip with its arrival time", () => {
    expect(run([{ type: "audio", id: 7, seconds: 2.9 }], 123).audio).toEqual({ id: 7, at: 123 });
  });

  it("records how an announced piece arrives, and forgets it when the board empties", () => {
    let s = run([{ type: "announce", row: 1, col: 2, turn: 1, text: "x", rotate_deg: 90 }], 50);
    expect(s.arrivals["1,2"]).toEqual({ rotateDeg: 90, at: 50 });
    s = reduce(s, { type: "board", placed: [[1, 2], [0, 0]] }, 60);
    expect(Object.keys(s.arrivals)).toEqual(["1,2"]); // the board event adds no arrival
    s = reduce(s, { type: "board", placed: [] }, 70);
    expect(s.arrivals).toEqual({});
  });

  it("an announce without rotate_deg fades in upright", () => {
    expect(run([{ type: "announce", row: 0, col: 0, turn: 0, text: "x" }]).arrivals["0,0"].rotateDeg).toBe(0);
  });

  it("ignores unknown events and missing keys", () => {
    const s = run([
      { type: "surprise" } as never,
      { type: "frame", t: 1, grid: null, rvec: null, tvec: null, decision: { kind: "reject", reason: "no_grid" } },
    ]);
    expect(s.frame?.cells ?? null).toBeNull();
    expect(s.mode).toBeNull();
  });
});

describe("describeDecision", () => {
  it("is one-based for reads and readable for rejects", () => {
    expect(describeDecision({ kind: "read", row: 3, col: 1, turn: 2 })).toBe("Row 4, column 2, turn 2");
    expect(describeDecision({ kind: "reject", reason: "no_grid" })).toBe("no grid");
  });
});

describe("reduceAction", () => {
  it("a reset drops a stale board and status, as after reconnecting to a restarted server", () => {
    const s = run([{ type: "announce", row: 3, col: 1, turn: 2, text: "x" }]);
    expect(s.placed).toEqual(["3,1"]);
    expect(reduceAction(s, { type: "reset" }, 0)).toEqual(initialState);
  });

  it("passes viewer events through to reduce", () => {
    const e: ViewerEvent = { type: "give_up", text: "Show me again." };
    expect(reduceAction(initialState, e, 0)).toEqual(reduce(initialState, e, 0));
  });
});
