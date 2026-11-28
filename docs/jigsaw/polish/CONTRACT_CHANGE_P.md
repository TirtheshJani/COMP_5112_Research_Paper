# CONTRACT_CHANGE_P: additions for the presentation polish (25 Nov 2026)

Requested under CLAUDE.md rule 1. Every item adds something. No existing signature, dataclass, event key or CSV column changes or disappears. Approved when TJ signs off the polish package; P1 Task 8 then copies this text into `docs/jigsaw/CONTRACTS.md` as "v3 additions".

## 1. Viewer events (CONTRACTS section 5)

New event types:

```json
{"type": "mode", "source": "robot"}
{"type": "audio", "id": 7, "seconds": 2.91}
```

- `mode.source` is `"robot"`, `"sim"` or `"replay"`. Published once when a session opens. The bus remembers it and replays it first to every new subscriber.
- `audio` tells the page to play `GET /audio/7.wav`. Not remembered.
- `head` (already in the contract) is now produced: 16 numbers, row-major 4 x 4, robot frame, published only when the pose changed.

New keys on existing events (old readers ignore them):

```json
{"type": "frame", "...": "...", "cells": [10, 10]}
{"type": "announce", "...": "...", "rotate_deg": 90}
```

- `frame.cells` is `[rows, cols]` of the read grid (`GridRead.cells.shape`), or null when `grid` is null.
- `announce.rotate_deg` is the rotation the person applies, seen from the picture side, counter-clockwise positive: 0, 90, 180 or -90. It comes from `TURN_ROTATE_DEG` in `jigsaw/voice/phrases.py`, which sits next to `TURN_SENTENCE` and must be swapped together with it if Friday's turn check fails.

## 2. App loop

`jigsaw.app.run`: `listener.poll()` may also return `"reset"`. The loop then clears its board, starts a new `Stable`, forgets the last sentence and publishes `{"type": "board", "placed": []}`. `Command` and `match_command` are unchanged: `"reset"` never comes from speech.

## 3. Viewer server

```python
create_app(bus, static_dir=STATIC, picture=PICTURE, heartbeat=HEARTBEAT_S, commands=None, audio=None) -> Flask
serve(bus, port=8765, host="127.0.0.1", picture=PICTURE, commands=None, audio=None) -> BaseWSGIServer | None
```

New routes:

| Route | Behaviour |
|---|---|
| `POST /command` | JSON `{"command": "ask" | "again" | "next" | "reset"}` goes to `commands.push`; 204. 400 for any other word (including `"stop"`), 415 without a JSON body, 404 when `commands` is None |
| `POST /reset` | With `commands`: pushes `"reset"` and publishes nothing itself. Without: publishes an empty board, as before |
| `GET /audio/<id>.wav` | 16-bit mono WAV from `audio.get(id)`; 404 if unknown or `audio` is None |
| `GET /back.png` | The printed back grid, one pixel per cell (52 wide, 72 high), white for 1 |

## 4. New modules

```python
# jigsaw/viewer/commands.py
class CommandQueue:            # thread-safe
    def push(self, command: str) -> None
    def poll(self) -> str | None
class Merged:                  # first non-None poll() of its listeners, in order
    def __init__(self, *listeners) -> None
    def poll(self) -> str | None

# jigsaw/viewer/audio.py
class AudioStore:              # keeps the last 8 clips
    def put(self, pcm: np.ndarray, rate: int) -> int
    def get(self, clip_id: int) -> bytes | None
class BrowserAudio:            # AudioOut: publishes an audio event, then blocks for the clip's length
    def __init__(self, bus, store: AudioStore, clock=time.monotonic, sleep=time.sleep) -> None
    def play(self, pcm: np.ndarray, rate: int) -> None
    def is_playing(self) -> bool

# jigsaw/viewer/head.py
class HeadPublisher:           # polls get_pose at hz in a daemon thread, publishes head events on change
    def __init__(self, bus, get_pose: Callable[[], Sequence[float] | None], hz: float = 20.0) -> None
    def tick(self) -> bool     # one poll; True if it published
    def start(self) -> None
    def stop(self) -> None

# jigsaw/sim.py
K_SIM: np.ndarray              # [[667, 0, 640], [0, 667, 360], [0, 0, 1]]
SIZE = (1280, 720)
@dataclass(frozen=True)
class Beat: row: int; col: int; turn: int; finger_s: float = 0.0; seed: int = 0
@dataclass(frozen=True)
class Scene: index: int; beat: Beat | None; slide: float; finger: bool; wobble_deg: float
DEMO_BEATS: tuple[Beat, ...]
def script(seed: int) -> list[Beat]
def scene_at(t: float, beats: Sequence[Beat], loop: bool) -> Scene | None
def render_scene(scene: Scene) -> np.ndarray
class StorySource:             # FrameSource, name = "sim"
    def __init__(self, seed=0, loop=True, beats=None, on_restart=None, clock=time.monotonic, sleep=time.sleep, fps=15.0)
class SimHead:                 # Gestures without a robot, plus pose()
    def __init__(self, clock=time.monotonic, sleep=time.sleep)
    def nod(self) -> None
    def shake(self) -> None
    def pose(self) -> list[float]

# jigsaw/voice/pack.py
PACK: Path                     # assets/voice/speech_pack.npz, git-ignored
def build_pack(path=PACK, synthesize=tts.synthesize) -> int
def load_pack(path=PACK) -> dict[str, np.ndarray] | None
def synthesizer(path=PACK) -> Callable[[str], tuple[np.ndarray, int]]

# jigsaw/session.py
@dataclass
class Session: mode: str; source; gestures; audio_out; listener; bus; commands; url: str | None
    def close(self) -> None
def open_session(mode, *, mini=None, host=None, frames_dir=None, seed=0, loop=True,
                 viewer_host="127.0.0.1", viewer_port=8765, voice_in=False) -> Session
def run_session(s: Session, stop: threading.Event | None = None, max_frames: int | None = None) -> dict

# jigsaw/launch.py
def probe_robot(host: str, timeout: float = 2.0, get=...) -> dict | None
def free_app_slot(host: str, get=..., post=..., wait_s: float = 10.0) -> bool
def pick_mode(status: dict | None) -> str          # "robot" | "sim"
def main(argv: list[str] | None = None) -> int
```

## 5. Robot adapter

`jigsaw/robot/reachy.py` gains a base class; `ReachyRobot` keeps every member it has today.

```python
class HeadGestures:            # Gestures over a connected ReachyMini; needs no camera or audio
    def __init__(self, mini, head_pose: Callable[..., object]) -> None
    def nod(self) -> None
    def shake(self) -> None
    def current_head_pose(self) -> list[float] | None     # 16 numbers, row-major
class ReachyRobot(HeadGestures):
    def __init__(self, mini, head_pose, clock=time.monotonic, sleep=time.sleep, owns_mini: bool = True) -> None
```

`close()` calls `mini.__exit__` only when `owns_mini` is true. CLAUDE.md rule 6 still holds: `goto_target` and `push_audio_sample` are called only in this module.

## 6. Packaging

`pyproject.toml` gains `[project.scripts] jigsaw-demo = "jigsaw.launch:main"`. A second small distribution, `apps/reachy_jigsaw/`, holds the Reachy Mini app and its `reachy_mini_apps` entry point; it depends on `jigsaw[viewer]` and `reachy-mini`.

## What does not change

Sections 2, 3, 4, 6 and 7 of CONTRACTS.md, every core module, every experiment script and every file under `results/`.
