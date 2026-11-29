import { describe, expect, it } from "vitest";
import { arrivalKind, caption } from "./BoardPanel";

describe("board", () => {
  it("V12: caption", () => {
    expect(caption(2, 35)).toBe("2 of 35 placed");
    expect(caption(35, 35)).toBe("Puzzle complete");
  });

  it("V11: arrival kind", () => {
    expect(arrivalKind({ rotateDeg: 90, at: 1000 }, 1500)).toBe("turn");
    expect(arrivalKind({ rotateDeg: 0, at: 1000 }, 1500)).toBe("fade");
    expect(arrivalKind({ rotateDeg: 90, at: 1000 }, 1900)).toBe("none"); // older than ARRIVAL_MS
    expect(arrivalKind(undefined, 1500)).toBe("none"); // late join: placed by a board event
  });
});
