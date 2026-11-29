import type { Mode } from "./state";
import type { Command } from "./useCommands";

const BUTTONS: { command: Command; label: string; key: string }[] = [
  { command: "ask", label: "Where does it go?", key: "W" },
  { command: "again", label: "Say it again", key: "A" },
  { command: "next", label: "Next piece", key: "N" },
  { command: "reset", label: "Reset board", key: "R" },
];

const BADGE: Record<Mode, string> = { sim: "SIMULATION", robot: "LIVE ROBOT", replay: "REPLAY" };

// Says in words whether the page shows the robot, the simulation or a replay. Absent before a mode event.
export function ModeBadge({ mode }: { mode: Mode | null }) {
  if (!mode) return null;
  return (
    <span className={`mode-badge ${mode}`} data-testid="mode-badge">
      {BADGE[mode]}
    </span>
  );
}

// The four footer buttons, each with its key. The key letter is hidden from the accessible name.
export function Controls({ send }: { send: (c: Command) => void }) {
  return (
    <div className="controls">
      {BUTTONS.map((b) => (
        <button key={b.command} type="button" data-testid={`cmd-${b.command}`} onClick={() => send(b.command)}>
          {b.label} <kbd aria-hidden="true">{b.key}</kbd>
        </button>
      ))}
    </div>
  );
}
