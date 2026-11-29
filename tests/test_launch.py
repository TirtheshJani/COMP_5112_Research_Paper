import socket
import time
import types

import pytest

from jigsaw import launch
from jigsaw.launch import free_app_slot, main, pick_mode, probe_robot


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def FakeSession():
    return types.SimpleNamespace(url=None, close=lambda: None)


NOTHING = {"frames": 0, "dropped": 0, "announced": [], "gave_up": 0}


def test_pick_mode():
    assert pick_mode(None) == "sim"
    assert pick_mode({"simulation_enabled": False, "mockup_sim_enabled": False}) == "robot"
    assert pick_mode({"simulation_enabled": True}) == "sim"
    assert pick_mode({"simulation_enabled": None, "mockup_sim_enabled": True}) == "sim"


def test_probe_returns_the_status_or_none():
    urls = []

    def get(url, timeout):
        urls.append(url)
        return {"state": "running"}

    assert probe_robot("10.0.0.100", get=get) == {"state": "running"}
    assert urls == ["http://10.0.0.100:8000/api/daemon/status"]

    def refused(url, timeout):
        raise OSError("refused")

    assert probe_robot("10.0.0.100", get=refused) is None


def test_probe_returns_none_fast_on_a_name_that_does_not_resolve():
    t0 = time.monotonic()
    assert probe_robot("no-such-host.invalid", timeout=2.0) is None
    assert time.monotonic() - t0 < 5


def test_free_app_slot_stops_a_running_app_and_waits(capsys):
    state = [{"info": {"name": "reachy_mini_conversation_app"}, "state": "running"}] * 2 + [None]
    posts = []
    ok = free_app_slot("h", get=lambda u, t: state.pop(0), post=lambda u, t: posts.append(u) or {}, sleep=lambda s: None)
    assert ok and posts == ["http://h:8000/api/apps/stop-current-app"]
    assert "reachy_mini_conversation_app" in capsys.readouterr().out


def test_free_app_slot_does_nothing_when_the_slot_is_free():
    posts = []
    assert free_app_slot("h", get=lambda u, t: None, post=lambda u, t: posts.append(u), sleep=lambda s: None) and posts == []


def test_free_app_slot_gives_up_after_wait_s():
    busy = {"info": {"name": "x"}, "state": "running"}
    clock = iter(range(100))
    assert free_app_slot("h", get=lambda u, t: busy, post=lambda u, t: {}, wait_s=3, sleep=lambda s: next(clock)) is False


def test_sim_runs_and_exits_with_max_frames(capsys):
    assert main(["--mode", "sim", "--max-frames", "3", "--no-browser", "--port", str(free_port())]) == 0
    assert "3 frames" in capsys.readouterr().out


def test_auto_without_a_robot_says_so_and_simulates(capsys, monkeypatch):
    monkeypatch.delenv("JIGSAW_HOST", raising=False)
    code = main(["--max-frames", "2", "--no-browser", "--port", str(free_port())], probe=lambda host, **k: None)
    out = capsys.readouterr().out
    assert code == 0 and "no robot at reachy-mini.local" in out and "simulation" in out and "--host" in out
    assert "JIGSAW_HOST" in out


def test_auto_uses_jigsaw_host(monkeypatch):
    seen = []
    monkeypatch.setenv("JIGSAW_HOST", "10.0.0.100")
    main(["--max-frames", "1", "--no-browser", "--port", str(free_port())], probe=lambda host, **k: seen.append(host))
    assert seen == ["10.0.0.100"]


def test_auto_with_a_real_robot_frees_the_slot_then_opens_robot_mode(monkeypatch):
    calls = []
    monkeypatch.setattr(launch, "open_session", lambda mode, **kw: calls.append((mode, kw["host"])) or FakeSession())
    monkeypatch.setattr(launch, "run_session", lambda s, **kw: NOTHING)
    main(["--host", "10.0.0.100", "--max-frames", "1", "--no-browser"],
         probe=lambda host, **k: {"simulation_enabled": False}, free=lambda host, **k: calls.append("free") or True)
    assert calls == ["free", ("robot", "10.0.0.100")]


def test_keep_app_skips_the_slot(monkeypatch):
    calls = []
    monkeypatch.setattr(launch, "open_session", lambda mode, **kw: calls.append((mode, kw["host"])) or FakeSession())
    monkeypatch.setattr(launch, "run_session", lambda s, **kw: NOTHING)
    main(["--host", "10.0.0.100", "--keep-app", "--max-frames", "1", "--no-browser"],
         probe=lambda host, **k: {"simulation_enabled": False}, free=lambda host, **k: calls.append("free") or True)
    assert calls == [("robot", "10.0.0.100")]


def test_robot_failure_exits_2_or_falls_back(monkeypatch, capsys):
    real = launch.open_session

    def flaky(mode, **kw):
        if mode == "robot":
            raise ConnectionError("no camera frame arrived in 5 s. Check three things: ...")
        return real(mode, **kw)

    monkeypatch.setattr(launch, "open_session", flaky)
    robot = lambda host, **k: {"simulation_enabled": False}  # noqa: E731
    assert main(["--mode", "robot", "--no-browser"], probe=robot, free=lambda *a, **k: True) == 2
    assert "Check three things" in capsys.readouterr().out
    assert main(["--max-frames", "1", "--no-browser", "--port", str(free_port())], probe=robot, free=lambda *a, **k: True) == 0
    assert "falling back to the simulation" in capsys.readouterr().out


def test_taken_port_is_reported(capsys):
    port = free_port()
    with socket.socket() as hold:
        hold.bind(("127.0.0.1", port))
        assert main(["--mode", "sim", "--max-frames", "1", "--no-browser", "--port", str(port)]) == 0
    assert f"port {port} is in use" in capsys.readouterr().out


def test_browser_opens_at_the_viewer_url():
    opened = []
    port = free_port()
    main(["--mode", "sim", "--max-frames", "1", "--port", str(port)], open_browser=opened.append)
    assert opened == [f"http://127.0.0.1:{port}/"]


def test_keyboard_interrupt_is_a_clean_exit(monkeypatch, capsys):
    def interrupted(s, **kw):
        raise KeyboardInterrupt

    monkeypatch.setattr(launch, "run_session", interrupted)
    assert main(["--mode", "sim", "--no-browser", "--port", str(free_port())]) == 0
    captured = capsys.readouterr()
    assert "Traceback" not in captured.err and "head pose" in captured.out


def test_viewer_stays_up_until_ctrl_c_unless_max_frames(monkeypatch):
    waits = []
    monkeypatch.setattr(launch, "run_session", lambda s, **kw: NOTHING)
    main(["--mode", "sim", "--once", "--no-browser", "--port", str(free_port())], wait=lambda: waits.append(1))
    main(["--mode", "sim", "--max-frames", "1", "--no-browser", "--port", str(free_port())], wait=lambda: waits.append(2))
    assert waits == [1]


def test_replay_needs_frames():
    with pytest.raises(SystemExit):
        main(["--mode", "replay", "--no-browser"])


def test_an_unreachable_daemon_while_freeing_the_slot_exits_2_or_falls_back(monkeypatch, capsys):
    """Review finding F1: --mode robot skips the probe, so freeing the app slot is the first HTTP call."""
    def unreachable(host, **k):
        raise OSError("<urlopen error [Errno 11001] getaddrinfo failed>")

    assert main(["--mode", "robot", "--host", "no-such-host.invalid", "--no-browser"], free=unreachable) == 2
    out = capsys.readouterr().out
    assert "getaddrinfo failed" in out and "--host" in out
    robot = lambda host, **k: {"simulation_enabled": False}  # noqa: E731
    assert main(["--max-frames", "1", "--no-browser", "--port", str(free_port())], probe=robot, free=unreachable) == 0
    assert "falling back to the simulation" in capsys.readouterr().out
