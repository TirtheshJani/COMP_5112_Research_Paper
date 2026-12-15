import { useCallback, useEffect, useRef, useState } from "react";

// Commands the page can send (CONTRACTS v3 additions section 3, POST /command). There is no stop.
export type Command = "ask" | "again" | "next" | "reset";

export const KEYMAP = { w: "ask", a: "again", n: "next", r: "reset" } as const;

export const FAILED_MS = 2000;

const TYPING = ["INPUT", "TEXTAREA", "SELECT"];

// The command for a key press, or null: modified keys (Ctrl+R reloads) and keys typed into a field are not commands.
export function commandForKey(e: {
  key: string;
  ctrlKey: boolean;
  metaKey: boolean;
  altKey: boolean;
  target: EventTarget | null;
}): Command | null {
  if (e.ctrlKey || e.metaKey || e.altKey) return null;
  const t = e.target as { tagName?: string; isContentEditable?: boolean } | null;
  if (t && (TYPING.includes(t.tagName ?? "") || t.isContentEditable)) return null;
  const k = e.key.toLowerCase();
  return k in KEYMAP ? KEYMAP[k as keyof typeof KEYMAP] : null;
}

const post = (url: string, body: unknown) =>
  fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

// Sends a command; an older server without /command (404, or 405 from its static route) still resets
// through POST /reset. Any failure shows `failed` for FAILED_MS. Keys W, A, N, R send too.
export function useCommands(): { send(c: Command): void; failed: boolean } {
  const [failed, setFailed] = useState(false);
  const timer = useRef<number | undefined>(undefined);

  const fail = useCallback(() => {
    setFailed(true);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setFailed(false), FAILED_MS);
  }, []);

  const send = useCallback(
    (c: Command) => {
      post("/command", { command: c })
        .then((r) => {
          if (r.ok) return;
          if (c === "reset" && (r.status === 404 || r.status === 405)) {
            return post("/reset", {}).then((old) => {
              if (!old.ok) fail();
            });
          }
          fail();
        })
        .catch(fail);
    },
    [fail],
  );

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat) return;
      const c = commandForKey(e);
      if (c) send(c);
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.clearTimeout(timer.current);
    };
  }, [send]);

  return { send, failed };
}
