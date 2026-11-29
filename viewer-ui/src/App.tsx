import { BoardPanel } from "./BoardPanel";
import { CameraPanel } from "./CameraPanel";
import { Controls, ModeBadge } from "./Controls";
import { ScenePanel } from "./ScenePanel";
import { SoundBar } from "./SoundBar";
import { StatusLine } from "./StatusLine";
import { useAudio } from "./useAudio";
import { useCommands } from "./useCommands";
import { useViewer } from "./useViewer";

// ?mute=1 turns the page's sound off and hides the sound bar.
const MUTED = new URLSearchParams(window.location.search).get("mute") === "1";

export function App() {
  const { state, connected } = useViewer();
  const { send, failed } = useCommands();
  const { locked, unlock } = useAudio(state.audio, MUTED);
  const bar = locked && !MUTED;
  return (
    <div className={`app${bar ? " with-bar" : ""}`}>
      {bar && <SoundBar onUnlock={unlock} />}
      <StatusLine status={state.status} />
      <main>
        <CameraPanel frame={state.frame} />
        <ScenePanel frame={state.frame} headPose={state.headPose} />
        <BoardPanel placed={state.placed} highlight={state.highlight} arrivals={state.arrivals} />
      </main>
      <footer>
        <div className="link">
          <span className={`connection ${connected ? "up" : "down"}`} data-testid="connection">
            {connected ? "live" : "disconnected, retrying"}
          </span>
          {failed && (
            <span className="cmd-failed" data-testid="cmd-failed" role="status">
              command not sent
            </span>
          )}
        </div>
        <ModeBadge mode={state.mode} />
        <Controls send={send} />
      </footer>
    </div>
  );
}
