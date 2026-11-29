import { BoardPanel } from "./BoardPanel";
import { CameraPanel } from "./CameraPanel";
import { Controls, ModeBadge } from "./Controls";
import { ScenePanel } from "./ScenePanel";
import { StatusLine } from "./StatusLine";
import { useCommands } from "./useCommands";
import { useViewer } from "./useViewer";

export function App() {
  const { state, connected } = useViewer();
  const { send, failed } = useCommands();
  return (
    <div className="app">
      <StatusLine status={state.status} />
      <main>
        <CameraPanel frame={state.frame} />
        <ScenePanel frame={state.frame} headPose={state.headPose} />
        <BoardPanel placed={state.placed} highlight={state.highlight} />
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
