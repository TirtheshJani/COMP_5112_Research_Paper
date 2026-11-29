"""Scripted simulation for showing the demo without a robot (P1 S1 to S9).

StorySource is a FrameSource that plays a story of beats, one piece per beat: empty mat, the piece slides in,
it is held still (wobbling a little), it slides out. Frames are rendered for the current time by the unchanged
render.photograph, so a slow reader skips moments instead of falling behind (S1). Each beat renders with its own
seed, so the piece position, tilt and mat brightness stay put while only the angle and the slide change (S4).

SimHead is a Gestures without a robot: nod() and shake() block as long as the robot's gestures (the NOD and
SHAKE tables of jigsaw.robot.reachy), and pose() gives the head pose at any moment for the 3D view.
"""
import math
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np

from jigsaw.render import photograph, piece_back
from jigsaw.robot.reachy import NOD, SHAKE
from jigsaw.types import PUZZLE_COLS, PUZZLE_ROWS, Frame

K_SIM = np.array([[667.0, 0.0, 640.0], [0.0, 667.0, 360.0], [0.0, 0.0, 1.0]])
SIZE = (1280, 720)

EMPTY_S = 1.2           # empty mat before each piece
ENTER_S = 0.6           # slide in
HOLD_S = 7.0            # held still (a finger beat holds finger_s longer)
EXIT_S = 0.6            # slide out
WOBBLE_DEG = 2.5        # largest wobble during the hold
WOBBLE_HZ = 0.4
PX_PER_CELL = 16.0
TILT = 0.03
THUMB_PX = 90           # 0.4 of the piece: no_window, not no_grid (spec S5a)
THUMB_BGR = (110, 140, 200)


@dataclass(frozen=True)
class Beat:
    row: int
    col: int
    turn: int
    finger_s: float = 0.0
    seed: int = 0


@dataclass(frozen=True)
class Scene:
    index: int              # the beat shown, or for an empty mat the beat that follows
    beat: Beat | None       # None: empty mat
    slide: float            # 0 in place, 1 fully out to the right
    finger: bool
    wobble_deg: float


# The pieces and turns of DEMO_CHECKLIST, in its order; the fourth is held with a thumb for its first 8 s.
DEMO_BEATS: tuple[Beat, ...] = (Beat(0, 0, 0, seed=1), Beat(1, 2, 1, seed=2), Beat(3, 4, 2, seed=3),
                                Beat(5, 1, 0, finger_s=8.0, seed=4), Beat(6, 3, 3, seed=5))


def script(seed: int) -> list[Beat]:
    """35 beats, one per piece: DEMO_BEATS, then the other 30 pieces in an order and with turns drawn from seed."""
    rng = np.random.default_rng(seed)
    shown = {(b.row, b.col) for b in DEMO_BEATS}
    rest = [(r, c) for r in range(PUZZLE_ROWS) for c in range(PUZZLE_COLS) if (r, c) not in shown]
    beats = list(DEMO_BEATS)
    for k in rng.permutation(len(rest)):
        r, c = rest[int(k)]
        beats.append(Beat(r, c, int(rng.integers(4)), seed=int(rng.integers(1, 2**31))))
    return beats


def beat_length(beat: Beat) -> float:
    return EMPTY_S + ENTER_S + beat.finger_s + HOLD_S + EXIT_S


def story_length(beats: Sequence[Beat]) -> float:
    return sum(beat_length(b) for b in beats)


def scene_at(t: float, beats: Sequence[Beat], loop: bool) -> Scene | None:
    """What the camera sees t seconds into the story; None once a story without loop is over."""
    total = story_length(beats)
    if t >= total:
        if not loop:
            return None
        t = t % total
    start = 0.0
    for i, b in enumerate(beats):
        u = t - start
        start += beat_length(b)
        if u >= beat_length(b):
            continue
        if u < EMPTY_S:
            return Scene(i, None, 1.0, False, 0.0)
        u -= EMPTY_S
        if u < ENTER_S:
            return Scene(i, b, 1.0 - u / ENTER_S, False, 0.0)
        u -= ENTER_S
        hold = b.finger_s + HOLD_S
        if u < hold:
            wobble = WOBBLE_DEG * math.sin(2 * math.pi * WOBBLE_HZ * u)
            return Scene(i, b, 0.0, u < b.finger_s, wobble)
        return Scene(i, b, (u - hold) / EXIT_S, False, 0.0)
    return None


@lru_cache(maxsize=None)
def _back(row: int, col: int) -> tuple[np.ndarray, np.ndarray]:
    return piece_back(row, col, PX_PER_CELL)


def _slide(image: np.ndarray, slide: float) -> np.ndarray:
    """The frame moved slide * width to the right, its left edge colour repeated (spec S8)."""
    if slide <= 0:
        return image
    M = np.float32([[1, 0, slide * SIZE[0]], [0, 1, 0]])
    return cv2.warpAffine(image, M, SIZE, borderMode=cv2.BORDER_REPLICATE)


def render_scene(scene: Scene) -> np.ndarray:
    """BGR frame (720, 1280, 3) of the scene. The same scene always gives the same frame."""
    if scene.beat is None:
        image = photograph(*_back(0, 0), np.random.default_rng(0), 0.0, tilt=TILT, size=SIZE)
        return _slide(image, 1.0)
    b = scene.beat
    gray, alpha = _back(b.row, b.col)
    # a fresh generator per frame keeps the placement, tilt and mat brightness of the beat fixed (S4)
    image, M = photograph(gray, alpha, np.random.default_rng(b.seed), 90 * b.turn + scene.wobble_deg,
                          tilt=TILT, size=SIZE, return_transform=True)
    if scene.finger:
        h, w = gray.shape
        p = M @ np.array([w / 2, h / 2, 1.0])
        tip = (int(round(p[0] / p[2])), int(round(p[1] / p[2])))
        cv2.line(image, tip, (tip[0], SIZE[1] - 1), THUMB_BGR, THUMB_PX)
        cv2.circle(image, tip, THUMB_PX // 2, THUMB_BGR, -1)
    return _slide(image, scene.slide)


class StorySource:
    """FrameSource that plays the story at most fps frames per second of the clock (S1, S6, S7)."""

    name = "sim"

    def __init__(self, seed: int = 0, loop: bool = True, beats: Sequence[Beat] | None = None,
                 on_restart: Callable[[], None] | None = None, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep, fps: float = 15.0):
        self.beats = list(beats) if beats is not None else script(seed)
        self.loop, self.on_restart, self.fps = loop, on_restart, fps
        self._clock, self._sleep = clock, sleep
        self._closed = False

    def frames(self) -> Iterator[Frame]:
        t0 = self._clock()
        total = story_length(self.beats)
        cycle = 0
        while not self._closed:
            t = self._clock() - t0
            scene = scene_at(t, self.beats, self.loop)
            if scene is None:
                return
            # a restart is counted by whole stories elapsed, so a one-beat story restarts too
            if self.loop and int(t // total) > cycle:
                cycle = int(t // total)
                if self.on_restart is not None:
                    self.on_restart()
            image = render_scene(scene)
            stamp = self._clock()
            yield Frame(image, stamp, K_SIM, None)
            if self._closed:
                return
            self._sleep(max(0.0, 1.0 / self.fps - (self._clock() - stamp)))

    def close(self) -> None:
        self._closed = True


def _rot(pitch_deg: float, yaw_deg: float) -> list[float]:
    """Row-major 4 x 4 of R_z(yaw) @ R_y(pitch) in the robot frame (x forward, y left, z up)."""
    p, y = math.radians(pitch_deg), math.radians(yaw_deg)
    ry = np.array([[math.cos(p), 0, math.sin(p)], [0, 1, 0], [-math.sin(p), 0, math.cos(p)]])
    rz = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
    m = np.eye(4)
    m[:3, :3] = rz @ ry
    return [float(v) for v in m.ravel()]


IDENTITY = [float(v) for v in np.eye(4).ravel()]


class SimHead:
    """Gestures without a robot, plus pose(): the head pose of the gesture in progress, identity when idle (S9)."""

    def __init__(self, clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep):
        self._clock, self._sleep = clock, sleep
        self._move: tuple[float, tuple] | None = None     # (start, steps), replaced as one object
        self._lock = threading.Lock()

    def _gesture(self, steps) -> None:
        start = self._clock()
        with self._lock:
            self._move = (start, steps)
        total = sum(d for _, d in steps)
        while (left := total - (self._clock() - start)) > 0:
            self._sleep(min(0.02, left))

    def nod(self) -> None:
        self._gesture(NOD)

    def shake(self) -> None:
        self._gesture(SHAKE)

    def pose(self) -> list[float]:
        with self._lock:
            move = self._move
        if move is None:
            return list(IDENTITY)
        start, steps = move
        u = self._clock() - start
        if u >= sum(d for _, d in steps):           # the same end test as the sleep loop in _gesture
            return list(IDENTITY)
        prev = {"pitch": 0.0, "yaw": 0.0}
        for kw, duration in steps:
            target = {"pitch": float(kw.get("pitch", 0)), "yaw": float(kw.get("yaw", 0))}
            if u < duration:
                f = u / duration
                # Same pitch sign as the simulated daemon reports for create_head_pose(pitch=...): checked by
                # scripts/check_app_sim.py, output in results/probes/check_app_sim.txt (P3 Task 4)
                return _rot(prev["pitch"] + f * (target["pitch"] - prev["pitch"]),
                            prev["yaw"] + f * (target["yaw"] - prev["yaw"]))
            u -= duration
            prev = target
        return list(IDENTITY)
