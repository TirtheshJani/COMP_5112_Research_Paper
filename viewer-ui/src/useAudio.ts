import { useEffect, useRef, useState } from "react";

type AudioWindow = Window & { __audioPlayed?: number[] };

// Plays each `audio` event's clip, GET /audio/<id>.wav, once. Browsers block sound until the page gets a
// click or a key press, so `locked` starts true and turns false on the first click or keydown. (Not on
// pointerdown: removing the bar between pointerdown and click would send the click to whatever lies beneath.)
// A clip that arrives while locked or muted is skipped, not queued: a sentence played late is worse than a
// sentence missed. A failed fetch or a blocked play() is ignored. Ids whose play() resolved are appended to
// window.__audioPlayed for the tests.
export function useAudio(audio: { id: number; at: number } | null, muted: boolean): { locked: boolean; unlock(): void } {
  const [locked, setLocked] = useState(true);
  const silent = useRef(true); // locked or muted, read by the clip effect without re-running it on unlock
  const played = useRef(new Set<number>());
  silent.current = locked || muted;

  useEffect(() => {
    if (muted || !locked) return;
    const unlock = () => setLocked(false);
    window.addEventListener("click", unlock, true);
    window.addEventListener("keydown", unlock, true);
    return () => {
      window.removeEventListener("click", unlock, true);
      window.removeEventListener("keydown", unlock, true);
    };
  }, [locked, muted]);

  const id = audio?.id;
  const at = audio?.at;
  useEffect(() => {
    // the page-local reset on reconnect clears `audio`; a restarted server may count its clips from 1 again
    if (id === undefined) {
      played.current.clear();
      return;
    }
    if (silent.current || played.current.has(id)) return;
    played.current.add(id);
    const w = window as AudioWindow;
    w.__audioPlayed ??= [];
    try {
      new Audio(`/audio/${id}.wav`)
        .play()
        .then(() => w.__audioPlayed!.push(id))
        .catch(() => undefined);
    } catch {
      // no audio support at all: stay silent
    }
  }, [id, at]);

  return { locked, unlock: () => setLocked(false) };
}
