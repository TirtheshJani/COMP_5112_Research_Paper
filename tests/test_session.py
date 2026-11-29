"""Session wiring (P1 S17 to S19): the parts of each mode, the viewer, the mode event, stop and close."""
import socket
import threading
import time
import urllib.request

import cv2
import numpy as np
import pytest

pytest.importorskip("flask")

from test_robot_reachy import StubMedia, StubMini, _fake_sdk, pose  # noqa: E402

from jigsaw.robot.reachy import HeadGestures, ReachyRobot  # noqa: E402
from jigsaw.session import open_session, run_session  # noqa: E402
from jigsaw.sim import Beat, Scene, SimHead, StorySource, render_scene  # noqa: E402
from jigsaw.viewer.audio import BrowserAudio  # noqa: E402
from jigsaw.viewer.commands import Merged  # noqa: E402


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_sim_session_parts_and_mode_event():
    s = open_session("sim", loop=False, viewer_port=free_port())
    try:
        assert isinstance(s.source, StorySource) and isinstance(s.gestures, SimHead)
        assert isinstance(s.audio_out, BrowserAudio) and s.listener is s.commands
        assert s.url.startswith("http://127.0.0.1:")
        assert next(s.bus.subscribe()) == {"type": "mode", "source": "sim"}
        assert urllib.request.urlopen(s.url + "back.png", timeout=5).status == 200
    finally:
        s.close()
        s.close()                                                           # closing twice is safe


def test_sim_session_with_a_daemon_uses_its_head(monkeypatch):
    _fake_sdk(monkeypatch, None)                                            # create_head_pose without reachy_mini
    mini = StubMini(media=None)
    s = open_session("sim", mini=mini, loop=False, viewer_port=free_port())
    try:
        assert isinstance(s.gestures, HeadGestures) and not isinstance(s.gestures, ReachyRobot)
        s.gestures.nod()
        assert len(mini.moves) == 3
    finally:
        s.close()
    assert mini.exited == 0


def test_robot_session_with_a_lent_mini_uses_the_robot_and_leaves_the_mini_open(monkeypatch):
    _fake_sdk(monkeypatch, None)
    mini = StubMini()
    s = open_session("robot", mini=mini, viewer_port=free_port())
    try:
        assert isinstance(s.source, ReachyRobot) and s.gestures is s.source and s.audio_out is s.source
        assert s.listener is s.commands and next(s.bus.subscribe())["source"] == "robot"
    finally:
        s.close()
    assert mini.exited == 0


def test_robot_session_merges_on_screen_commands_with_the_voice(monkeypatch):
    from jigsaw.voice import stt

    class Listener:
        def __init__(self, audio_in, is_muted):
            self.warmed = self.closed = False

        def warm(self):
            self.warmed = True

        def poll(self):
            return None

        def close(self):
            self.closed = True

    _fake_sdk(monkeypatch, None)
    monkeypatch.setattr(stt, "CommandListener", Listener)
    s = open_session("robot", mini=StubMini(), viewer_port=free_port(), voice_in=True)
    voice = s.listener.listeners[1]
    try:
        assert isinstance(s.listener, Merged) and s.listener.listeners[0] is s.commands and voice.warmed
        s.commands.push("again")
        assert s.listener.poll() == "again"
    finally:
        s.close()
    assert voice.closed


def test_replay_session(tmp_path):
    cv2.imwrite(str(tmp_path / "a.png"), np.zeros((48, 64, 3), np.uint8))
    s = open_session("replay", frames_dir=tmp_path, viewer_port=free_port())
    try:
        assert s.source.name == "replay" and next(s.bus.subscribe())["source"] == "replay"
        assert isinstance(s.gestures, SimHead) and isinstance(s.audio_out, BrowserAudio)
    finally:
        s.close()


def test_taken_port_gives_no_url_but_a_working_session():
    port = free_port()
    with socket.socket() as hold:
        hold.bind(("127.0.0.1", port))
        s = open_session("sim", loop=False, viewer_port=port)
        try:
            assert s.url is None and isinstance(s.source, StorySource)
        finally:
            s.close()


def test_looping_story_resets_the_board():
    s = open_session("sim", loop=True, viewer_port=free_port())
    try:
        s.source.on_restart()
        assert s.commands.poll() == "reset"
    finally:
        s.close()


class StopMidSentence:
    """AudioOut around the session's own: sets stop as a sentence starts and counts sentences played to the end."""

    def __init__(self, inner, stop: threading.Event):
        self.inner, self.stop = inner, stop
        self.started = self.finished = 0

    def play(self, pcm, rate):
        self.started += 1
        self.stop.set()
        self.inner.play(pcm, rate)
        time.sleep(0.3)                                                     # longer than the watcher's 0.1 s poll
        self.finished += 1

    def is_playing(self):
        return self.inner.is_playing()


def test_stop_event_during_a_sentence_ends_the_session_after_that_sentence_and_its_nod():
    s = open_session("sim", loop=True, viewer_port=free_port())
    stop = threading.Event()
    s.audio_out = audio = StopMidSentence(s.audio_out, stop)
    nods = []
    head_nod = s.gestures.nod
    s.gestures.nod = lambda: (head_nod(), nods.append(1))
    t0 = time.monotonic()
    try:
        out = run_session(s, stop=stop, max_frames=400)                    # max_frames only keeps a bug from hanging
    finally:
        s.close()
    assert stop.is_set() and audio.started == audio.finished == 1 and len(nods) == 1
    assert len(out["announced"]) == 1 and out["gave_up"] == 0 and out["frames"] < 400
    assert time.monotonic() - t0 < 60


def test_stop_during_a_sentence_on_an_owned_robot_closes_it_only_after_the_sentence_and_the_nod(monkeypatch):
    from jigsaw import session

    beat = Beat(0, 0, 0, seed=1)
    images = [render_scene(Scene(0, beat, 0.0, False, w)) for w in (0.0, 0.5)]    # two, so no frame repeats
    events: list[str] = []
    stop = threading.Event()

    class Media(StubMedia):
        n = 0

        def get_frame(self):
            self.n += 1
            time.sleep(1 / 15)
            return images[self.n % 2]

        def push_audio_sample(self, data):
            events.append("sentence")
            stop.set()

        def stop_playing(self):
            events.append("stop_playing")

    class Mini(StubMini):
        def goto_target(self, head=None, duration=0.5, **kw):
            if self.exited:
                raise RuntimeError("goto_target on a closed ReachyMini")
            time.sleep(0.1)                                                 # the real call blocks for the move
            events.append("move")

        def __exit__(self, *exc):
            events.append("exit")
            self.exited += 1

    mini = Mini(Media())
    monkeypatch.setattr(session, "connect", lambda host: ReachyRobot(mini, pose, owns_mini=True))
    s = open_session("robot", host="stub", viewer_port=free_port())
    try:
        out = run_session(s, stop=stop, max_frames=400)                    # max_frames only keeps a bug from hanging
    finally:
        s.close()
    assert len(out["announced"]) == 1 and out["frames"] < 400
    assert events == ["sentence", "move", "move", "move", "stop_playing", "exit"]


def test_unknown_mode_and_missing_arguments():
    with pytest.raises(ValueError, match="mode"):
        open_session("render")
    with pytest.raises(ValueError, match="frames_dir"):
        open_session("replay")
