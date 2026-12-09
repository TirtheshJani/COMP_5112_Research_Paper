"""One demo session: the parts of jigsaw.app.run for a mode, the viewer, and a clean stop (P1 S17 to S19).

| mode                  | frames        | gestures         | audio out    | head pose from      | voice in       |
|-----------------------|---------------|------------------|--------------|---------------------|----------------|
| robot                 | ReachyRobot   | the robot        | the robot    | current_head_pose   | if voice_in    |
| sim, no mini          | StorySource   | SimHead          | BrowserAudio | SimHead.pose        | never          |
| sim, mini (sim daemon)| StorySource   | HeadGestures     | BrowserAudio | current_head_pose   | never          |
| replay                | ReplaySource  | SimHead          | BrowserAudio | SimHead.pose        | never          |

On-screen commands (POST /command) always reach the app; in robot mode with voice_in they are merged with the
voice listener. reachy_mini and faster_whisper are imported inside functions, so `import jigsaw.session` needs
neither (docs/DESIGN_RULES.md rules 2 and 3).
"""
import logging
import threading
from dataclasses import dataclass, field
from pathlib import Path

from jigsaw import app
from jigsaw.robot.reachy import HeadGestures, ReachyRobot, connect
from jigsaw.robot.sources import ReplaySource
from jigsaw.sim import SimHead, StorySource
from jigsaw.viewer.audio import AudioStore, BrowserAudio
from jigsaw.viewer.commands import CommandQueue, Merged
from jigsaw.viewer.events import EventBus
from jigsaw.viewer.head import HeadPublisher
from jigsaw.viewer.server import serve
from jigsaw.voice.pack import synthesizer

log = logging.getLogger(__name__)

MODES = ("robot", "sim", "replay")


@dataclass
class Session:
    mode: str
    source: object
    gestures: object
    audio_out: object
    listener: object
    bus: EventBus
    commands: CommandQueue
    url: str | None
    server: object = None
    publisher: HeadPublisher | None = None
    _closed: bool = field(default=False, init=False, repr=False)

    def close(self) -> None:
        """Stop the head publisher, the listener, the source and the viewer. A second call does nothing."""
        if self._closed:
            return
        self._closed = True
        if self.publisher is not None:
            self.publisher.stop()
        if hasattr(self.listener, "close"):
            self.listener.close()
        self.source.close()
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()


def _create_head_pose():
    from reachy_mini.utils import create_head_pose  # UNVERIFIED: reachy_mini/utils (reachy-mini 1.15.0), as in connect()

    return create_head_pose


def open_session(mode: str, *, mini=None, host: str | None = None, frames_dir: str | Path | None = None,
                 seed: int = 0, loop: bool = True, viewer_host: str = "127.0.0.1", viewer_port: int = 8765,
                 voice_in: bool = False) -> Session:
    """Build the parts of the table above for mode, start the viewer and the head publisher.

    mini is a connected ReachyMini lent by the caller (a Reachy Mini app or a simulated daemon); the session never
    closes it. host is the robot to connect to in robot mode when no mini is given. If the viewer port is taken,
    Session.url is None and the session still runs.
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
    if mode == "replay" and frames_dir is None:
        raise ValueError("replay mode needs frames_dir")
    bus, commands, store = EventBus(), CommandQueue(), AudioStore()
    listener = commands
    if mode == "robot":
        robot = ReachyRobot(mini, _create_head_pose(), owns_mini=False) if mini is not None else connect(host)
        source = gestures = audio_out = robot
        get_pose = robot.current_head_pose
        if voice_in:
            from jigsaw.voice.stt import CommandListener

            voice = CommandListener(robot, robot.is_playing)
            voice.warm()
            listener = Merged(commands, voice)
    else:
        if mode == "sim":
            source = StorySource(seed=seed, loop=loop, on_restart=lambda: commands.push("reset"))
        else:
            source = ReplaySource(frames_dir)
        audio_out = BrowserAudio(bus, store)
        if mode == "sim" and mini is not None:
            gestures = HeadGestures(mini, _create_head_pose())
            get_pose = gestures.current_head_pose
        else:
            gestures = SimHead()
            get_pose = gestures.pose
    server = serve(bus, viewer_port, viewer_host, commands=commands, audio=store)
    url = None
    if server is not None:
        shown = "127.0.0.1" if viewer_host == "0.0.0.0" else viewer_host
        url = f"http://{shown}:{server.server_port}/"
    bus.publish({"type": "mode", "source": mode})
    publisher = HeadPublisher(bus, get_pose)
    publisher.start()
    log.info("session %s: viewer %s", mode, url)
    return Session(mode, source, gestures, audio_out, listener, bus, commands, url, server, publisher)


def run_session(s: Session, stop: threading.Event | None = None, max_frames: int | None = None) -> dict:
    """jigsaw.app.run over the session's parts with synthesizer(). When stop is set, "stop" is pushed and the
    source closed, so the loop ends after the sentence in progress.

    The source is closed only while the app waits for a frame or after it returned, never while it works on a
    frame: in robot mode the source is the ReachyRobot, whose close() would cut the sentence and close the mini
    under a running nod."""
    done = threading.Event()
    busy = threading.Lock()                     # held while the app works on a frame (speech and gestures too)

    class Gated:
        def frames(self):
            for frame in s.source.frames():
                with busy:
                    yield frame

    def watch() -> None:
        while not stop.wait(0.1):
            if done.is_set():
                return
        s.commands.push("stop")
        held = False
        while not done.is_set() and not (held := busy.acquire(timeout=0.1)):
            pass
        try:
            s.source.close()
        finally:
            if held:
                busy.release()

    if stop is not None:
        threading.Thread(target=watch, name="session-stop", daemon=True).start()
    try:
        return app.run(Gated(), s.gestures, s.audio_out, bus=s.bus, listener=s.listener, max_frames=max_frames,
                       synthesize=synthesizer())
    finally:
        done.set()
