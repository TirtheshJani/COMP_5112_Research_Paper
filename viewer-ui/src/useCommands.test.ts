import { describe, expect, it } from "vitest";
import { commandForKey } from "./useCommands";

const key = (k: string) => ({ key: k, ctrlKey: false, metaKey: false, altKey: false, target: null as EventTarget | null });
// vitest runs in node (no DOM package is installed), so a text field is stood in for by its tag name.
const input = { tagName: "INPUT" } as unknown as EventTarget;

describe("commandForKey", () => {
  it("maps the four keys and nothing else", () => {
    expect(commandForKey(key("w"))).toBe("ask");
    expect(commandForKey(key("a"))).toBe("again");
    expect(commandForKey(key("n"))).toBe("next");
    expect(commandForKey(key("R"))).toBe("reset"); // case-insensitive
    expect(commandForKey(key("s"))).toBeNull(); // no stop key
    expect(commandForKey({ ...key("r"), ctrlKey: true })).toBeNull(); // Ctrl+R reloads, it is not a reset
    expect(commandForKey({ ...key("a"), target: input })).toBeNull();
  });
});
