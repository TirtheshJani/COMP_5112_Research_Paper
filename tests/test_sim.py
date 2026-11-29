"""Scripted simulation (P1 S1 to S9): paced story frames read by the unchanged PieceReader, and a head with no robot.

No real time passes: FakeClock advances only when something sleeps.
"""
import math

import numpy as np
import pytest
from test_app import ListBus, silent

from jigsaw import app
from jigsaw.fakes import FakeAudioOut, FakeGestures
from jigsaw.reader import PieceReader
from jigsaw.sim import DEMO_BEATS, K_SIM, Beat, Scene, SimHead, StorySource, render_scene, scene_at, script
from jigsaw.types import Read, Reject

IDENTITY16 = [float(v) for v in np.eye(4).ravel()]


class FakeClock:
    """Calling it returns now; sleep(s) adds s to now, then calls on_sleep() if one is set."""

    def __init__(self):
        self.now = 0.0
        self.on_sleep = None

    def __call__(self):
        return self.now

    def sleep(self, s):
        self.now += s
        if self.on_sleep is not None:
            self.on_sleep()


def test_script_opens_with_the_demo_beats_and_covers_every_piece_once():
    beats = script(0)
    assert tuple(beats[:5]) == DEMO_BEATS and len(beats) == 35
    assert {(b.row, b.col) for b in beats} == {(r, c) for r in range(7) for c in range(5)}
    assert script(0) == script(0) and script(0)[5:] != script(1)[5:]


def test_timeline_of_one_beat():
    b = [Beat(1, 2, 1)]
    assert scene_at(0.5, b, loop=False).beat is None                       # empty mat
    s = scene_at(1.2 + 0.3, b, loop=False)
    assert s.beat == b[0] and 0 < s.slide < 1
    s = scene_at(1.2 + 0.6 + 1.0, b, loop=False)
    assert s.slide == 0 and not s.finger and abs(s.wobble_deg) <= 2.5
    assert scene_at(9.4 + 0.01, b, loop=False) is None                      # story over
    assert scene_at(9.4 + 0.5, b, loop=True).index == 0                     # looped


def test_finger_covers_only_the_start_of_the_hold():
    b = [Beat(5, 1, 0, finger_s=8.0)]
    assert scene_at(1.8 + 7.9, b, loop=False).finger
    assert not scene_at(1.8 + 8.1, b, loop=False).finger
    assert scene_at(1.8 + 14.9, b, loop=False).slide == 0                   # hold lasts finger_s + 7


@pytest.mark.parametrize("beat", DEMO_BEATS)
def test_held_frames_read_as_the_beat(beat):
    reader = PieceReader()
    for wobble in (-2.5, 0.0, 2.5):
        d = reader.read(render_scene(Scene(0, beat, slide=0.0, finger=False, wobble_deg=wobble)))
        assert d == Read(beat.row, beat.col, beat.turn)


def test_empty_mat_and_thumb_reject_for_the_right_reasons():
    reader = PieceReader()
    assert reader.read(render_scene(Scene(0, None, 1.0, False, 0.0))) == Reject("no_grid")
    for wobble in (-2.5, 0.0, 2.5):
        assert reader.read(render_scene(Scene(3, DEMO_BEATS[3], 0.0, True, wobble))) == Reject("no_window")


def test_frames_within_a_beat_keep_the_piece_in_place():
    a = render_scene(Scene(0, DEMO_BEATS[1], 0.0, False, 0.0))
    b = render_scene(Scene(0, DEMO_BEATS[1], 0.0, False, 0.0))
    assert a.shape == (720, 1280, 3) and np.array_equal(a, b)


def test_story_source_is_paced_and_carries_k():
    clock = FakeClock()
    src = StorySource(beats=[Beat(1, 2, 1)], loop=False, clock=clock, sleep=clock.sleep, fps=10.0)
    frames = list(src.frames())
    assert np.array_equal(frames[0].K, K_SIM) and frames[0].D is None
    assert len(frames) == pytest.approx(94, abs=2)                          # 9.4 s at 10 per second
    assert all(b.t - a.t >= 0.1 - 1e-9 for a, b in zip(frames, frames[1:]))


def test_story_source_restarts_and_closes():
    clock, restarts = FakeClock(), []
    src = StorySource(beats=[Beat(1, 2, 1)], loop=True, on_restart=lambda: restarts.append(1),
                      clock=clock, sleep=clock.sleep, fps=2.0)
    it = src.frames()
    for _ in range(25):                                                     # 12.5 s: into the second loop
        next(it)
    assert restarts == [1]
    src.close()
    assert list(it) == []


def test_sim_head_follows_the_nod_table():
    clock = FakeClock()
    head = SimHead(clock=clock, sleep=clock.sleep)
    assert head.pose() == IDENTITY16
    seen = []
    clock.on_sleep = lambda: seen.append(head.pose())                       # sample while nod() sleeps
    head.nod()
    assert clock.now == pytest.approx(0.9)                                  # 0.3 + 0.3 + 0.3
    pitches = [math.degrees(math.asin(-p[8])) for p in seen]                # R_y(pitch): m[2][0] = -sin(pitch)
    assert max(pitches) == pytest.approx(10, abs=0.5) and min(pitches) == pytest.approx(-6, abs=0.5)
    assert head.pose() == IDENTITY16


def test_sim_head_shake_turns_the_head_both_ways():
    clock = FakeClock()
    head = SimHead(clock=clock, sleep=clock.sleep)
    seen = []
    clock.on_sleep = lambda: seen.append(head.pose())
    head.shake()
    assert clock.now == pytest.approx(1.0)                                  # 0.3 + 0.4 + 0.3
    yaws = [math.degrees(math.atan2(p[4], p[0])) for p in seen]             # R_z(yaw): m[1][0] = sin(yaw)
    assert max(yaws) == pytest.approx(10, abs=0.5) and min(yaws) == pytest.approx(-10, abs=0.5)
    assert head.pose() == IDENTITY16


def test_demo_story_plays_out():                                            # the one slow test (about a minute)
    clock = FakeClock()
    src = StorySource(beats=DEMO_BEATS, loop=False, clock=clock, sleep=clock.sleep, fps=4.0)   # a frame every 0.25 s of story time
    bus = ListBus()
    out = app.run(src, FakeGestures(), FakeAudioOut(), bus=bus, synthesize=silent, clock=clock)
    assert out["announced"] == [Read(0, 0, 0), Read(1, 2, 1), Read(3, 4, 2), Read(5, 1, 0), Read(6, 3, 3)]
    assert out["gave_up"] == 1
    kinds = [e["type"] for e in bus.events if e["type"] in ("announce", "give_up")]
    assert kinds == ["announce", "announce", "announce", "give_up", "announce", "announce"]
    (g,) = [e for e in bus.events if e["type"] == "give_up"]
    assert g["text"] == "Move your fingers to the edge of the piece."
    assert any(e["type"] == "frame" and e["tvec"] for e in bus.events)
