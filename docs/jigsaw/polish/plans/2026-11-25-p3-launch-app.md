# P3 Launcher and Reachy Mini App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Start the demo with one action, from a file on the laptop or from Reachy Mini Control, and prove the second path end to end against a simulated daemon before the robot session.

**Architecture:** `jigsaw/launch.py` is a thin command line over `jigsaw.session` (P1): it finds a daemon, frees the app slot, picks the mode, opens the browser. `apps/reachy_jigsaw/` is a second small distribution whose `ReachyMiniApp` calls the same session with the `ReachyMini` it is handed. Both are installed editable, so data paths stay repo-relative.

**Tech Stack:** Python 3.12, `urllib` (no new dependency), reachy-mini 1.15.0 (the `robot` extra), pytest.

**Spec:** `docs/jigsaw/polish/specs/P3_launch_app.md` and `docs/jigsaw/polish/CONTRACT_CHANGE_P.md` sections 4 and 6.

## Global Constraints

- Starts after P1 is merged into `main`. Task 4 also needs P2 merged (the page it serves). Worktree `.worktrees/p3-launch-app`, branch `polish/p3-launch-app`. Setup: `uv sync --inexact --extra dev --extra viewer --extra print --extra experiment --extra robot`, then `uv run pytest`.
- Edit only: `jigsaw/launch.py`, `pyproject.toml` (the `[project.scripts]` table only), `uv.lock` (as `uv lock` rewrites it), `Start Jigsaw Demo.cmd`, `apps/reachy_jigsaw/**`, `scripts/bench_reader.py`, `scripts/check_app_sim.py`, `tests/test_launch.py`, `tests/test_reachy_app.py`, `tests/test_bench_reader.py`, `START_HERE.md`, `docs/jigsaw/polish/DEPLOY_ROBOT.md`, `docs/jigsaw/handoff/HANDOFF_P3.md`, `agents.local.md`. One exception: Task 4 may flip the pitch sign in `jigsaw/sim.py` and its test if the check shows a mismatch.
- `import jigsaw.launch` works without `reachy_mini`. `jigsaw` never imports `reachy_jigsaw`.
- Never call `wake_up`, `goto_sleep`, `play_move`, `play_sound`, `start_head_tracking`, `enable_wobbling` (CLAUDE.md rule 7).
- Nothing is published to Hugging Face. Do not pass `--publish`.
- Anything about the daemon that was read from the SDK and not yet run is marked `# UNVERIFIED:` with the file it came from (rule 8).
- No em dashes. Commit messages `feat(P3): ...`, `test(P3): ...`, `docs(P3): ...`.

## Review Focus

1. Daemon answers, camera does not: exit 2 in `robot` mode, simulation in `auto`. Pinned by Task 2 `test_robot_failure_exits_2_or_falls_back`.
2. Viewer port taken: terminal names the port, demo still runs. Pinned by Task 2 `test_taken_port_is_reported`.
3. Ctrl+C mid-sentence: clean exit, no traceback. Pinned by Task 2 `test_keyboard_interrupt_is_a_clean_exit`.
4. Daemon stops the app while it speaks: exits within 10 s. Pinned by Task 4, the stop phase of `check_app_sim.py`.
5. `reachy-mini.local` does not resolve: fast failure, message names `--host` and `JIGSAW_HOST`. Pinned by Task 1 `test_probe_returns_none_fast_on_a_name_that_does_not_resolve`.

---

### Task 1: Find the robot, free its app slot, pick the mode

**Files:**
- Create: `jigsaw/launch.py`
- Test: `tests/test_launch.py`

**Interfaces:**
- Produces:
  ```python
  DEFAULT_HOST = "reachy-mini.local"
  def probe_robot(host: str, timeout: float = 2.0, get: Callable[[str, float], dict] = http_get) -> dict | None
  def free_app_slot(host: str, get=http_get, post=http_post, wait_s: float = 10.0, sleep=time.sleep) -> bool
  def pick_mode(status: Mapping | None) -> str      # "robot" | "sim"
  ```
  `http_get(url, timeout) -> dict` and `http_post(url, timeout) -> dict` wrap `urllib.request` and parse JSON (`null` gives None).

- [ ] **Step 1: Write the failing tests**

```python
def test_pick_mode():
    assert pick_mode(None) == "sim"
    assert pick_mode({"simulation_enabled": False, "mockup_sim_enabled": False}) == "robot"
    assert pick_mode({"simulation_enabled": True}) == "sim"
    assert pick_mode({"simulation_enabled": None, "mockup_sim_enabled": True}) == "sim"

def test_probe_returns_the_status_or_none():
    urls = []
    def get(url, timeout): urls.append(url); return {"state": "running"}
    assert probe_robot("10.0.0.100", get=get) == {"state": "running"}
    assert urls == ["http://10.0.0.100:8000/api/daemon/status"]
    def refused(url, timeout): raise OSError("refused")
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
```

- [ ] **Step 2:** Run `uv run pytest tests/test_launch.py`. Expected: FAIL, `ModuleNotFoundError: No module named 'jigsaw.launch'`.
- [ ] **Step 3:** Implement. `probe_robot` catches `OSError`, `ValueError` and `TimeoutError` and returns None. `free_app_slot` reads `GET /api/apps/current-app-status`; if not None prints `stopping the running app: <name>`, posts `stop-current-app`, then polls once per second until None or `wait_s` polls have passed. Mark both REST paths `# UNVERIFIED: docs/source/SDK/apps.md "Via the REST API" (reachy-mini 1.15.0); P4 step 6b runs it on the robot`.
- [ ] **Step 4:** Run the file. Expected: PASS.
- [ ] **Step 5:** `git commit -m "feat(P3): find the daemon, free the app slot, pick the mode"`

### Task 2: The `jigsaw-demo` command and the double-click file

**Files:**
- Modify: `jigsaw/launch.py`, `pyproject.toml`, `uv.lock`
- Create: `Start Jigsaw Demo.cmd`
- Test: `tests/test_launch.py`

**Interfaces:**
- Consumes: `open_session`, `run_session` (P1); Task 1
- Produces: `main(argv=None, *, probe=probe_robot, free=free_app_slot, open_browser=webbrowser.open, wait=wait_for_ctrl_c) -> int` with the flags of spec L4. Exit codes: 0 done, 2 robot unreachable in `--mode robot`, 130 never (Ctrl+C returns 0).

- [ ] **Step 1: Write the failing tests.** Every call passes `--no-browser` unless it tests the browser, a free `--port`, and `wait=lambda: None`. `FakeSession` is a `types.SimpleNamespace(url=None, close=lambda: None)`.

```python
def test_sim_runs_and_exits_with_max_frames(capsys):
    assert main(["--mode", "sim", "--max-frames", "3", "--no-browser", "--port", str(free_port())]) == 0
    assert "3 frames" in capsys.readouterr().out

def test_auto_without_a_robot_says_so_and_simulates(capsys):
    code = main(["--max-frames", "2", "--no-browser", "--port", str(free_port())], probe=lambda host, **k: None)
    out = capsys.readouterr().out
    assert code == 0 and "no robot at reachy-mini.local" in out and "simulation" in out and "--host" in out

def test_auto_uses_jigsaw_host(monkeypatch):
    seen = []
    monkeypatch.setenv("JIGSAW_HOST", "10.0.0.100")
    main(["--max-frames", "1", "--no-browser", "--port", str(free_port())], probe=lambda host, **k: seen.append(host))
    assert seen == ["10.0.0.100"]

def test_auto_with_a_real_robot_frees_the_slot_then_opens_robot_mode(monkeypatch):
    calls = []
    monkeypatch.setattr(launch, "open_session", lambda mode, **kw: calls.append((mode, kw["host"])) or FakeSession())
    monkeypatch.setattr(launch, "run_session", lambda s, **kw: {"frames": 0, "dropped": 0, "announced": [], "gave_up": 0})
    main(["--host", "10.0.0.100", "--max-frames", "1", "--no-browser"],
         probe=lambda host, **k: {"simulation_enabled": False}, free=lambda host, **k: calls.append("free") or True)
    assert calls == ["free", ("robot", "10.0.0.100")]

def test_keep_app_skips_the_slot(monkeypatch):
    calls = []
    monkeypatch.setattr(launch, "open_session", lambda mode, **kw: calls.append((mode, kw["host"])) or FakeSession())
    monkeypatch.setattr(launch, "run_session", lambda s, **kw: {"frames": 0, "dropped": 0, "announced": [], "gave_up": 0})
    main(["--host", "10.0.0.100", "--keep-app", "--max-frames", "1", "--no-browser"],
         probe=lambda host, **k: {"simulation_enabled": False}, free=lambda host, **k: calls.append("free") or True)
    assert calls == [("robot", "10.0.0.100")]

def test_robot_failure_exits_2_or_falls_back(monkeypatch, capsys):
    real = launch.open_session
    def flaky(mode, **kw):
        if mode == "robot": raise ConnectionError("no camera frame arrived in 5 s. Check three things: ...")
        return real(mode, **kw)
    monkeypatch.setattr(launch, "open_session", flaky)
    robot = lambda host, **k: {"simulation_enabled": False}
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
    def interrupted(s, **kw): raise KeyboardInterrupt
    monkeypatch.setattr(launch, "run_session", interrupted)
    assert main(["--mode", "sim", "--no-browser", "--port", str(free_port())]) == 0
    assert "Traceback" not in capsys.readouterr().err

def test_viewer_stays_up_until_ctrl_c_unless_max_frames(monkeypatch):
    waits = []
    monkeypatch.setattr(launch, "run_session", lambda s, **kw: {"frames": 0, "dropped": 0, "announced": [], "gave_up": 0})
    main(["--mode", "sim", "--once", "--no-browser", "--port", str(free_port())], wait=lambda: waits.append(1))
    main(["--mode", "sim", "--max-frames", "1", "--no-browser", "--port", str(free_port())], wait=lambda: waits.append(2))
    assert waits == [1]

def test_replay_needs_frames():
    with pytest.raises(SystemExit): main(["--mode", "replay", "--no-browser"])
```

- [ ] **Step 2:** Run the file. Expected: the new tests FAIL (`main` missing).
- [ ] **Step 3:** Implement `main`. Order: parse; resolve host (`--host`, else `$JIGSAW_HOST`, else `DEFAULT_HOST`); in `auto` call `probe(host)` and `pick_mode`; print one line saying the mode and why; in `robot` mode call `free(host)` unless `--keep-app`; `open_session(mode, host=..., frames_dir=..., seed=..., loop=not once, viewer_port=port, voice_in=voice_in)`; report the URL or the taken port; open the browser; `run_session(s, max_frames=...)`; print the same one-line summary `scripts/run_demo.py` prints; if `--max-frames` was not given call `wait()` (blocks until Ctrl+C); always `s.close()` in a `finally`. Catch `KeyboardInterrupt` around the whole run and return 0.
- [ ] **Step 4:** Add to `pyproject.toml`:

```toml
[project.scripts]
jigsaw-demo = "jigsaw.launch:main"
```

  Run `uv lock` then `uv sync --inexact --extra dev --extra viewer --extra print --extra experiment --extra robot`.
- [ ] **Step 5:** Create `Start Jigsaw Demo.cmd` with exactly:

```bat
@echo off
cd /d "%~dp0"
set SSL_CERT_FILE=
uv run --no-sync jigsaw-demo %*
echo.
pause
```

- [ ] **Step 6:** Run `uv run pytest tests/test_launch.py`. Expected: PASS. Run `uv run jigsaw-demo --mode sim --once --max-frames 40 --no-browser`. Expected: a line with `simulation`, the viewer URL, then `40 frames, ... announced: R1 C1 turn 0`.
- [ ] **Step 7:** `git commit -m "feat(P3): jigsaw-demo command and double-click launcher"`

### Task 3: The Reachy Mini app

**Files:**
- Create: `apps/reachy_jigsaw/` (generated), then edit `apps/reachy_jigsaw/reachy_jigsaw/main.py`, `apps/reachy_jigsaw/pyproject.toml`, `apps/reachy_jigsaw/README.md`
- Test: `tests/test_reachy_app.py`

**Interfaces:**
- Consumes: `jigsaw.launch.pick_mode`, `jigsaw.session.open_session`, `run_session`
- Produces: entry point `reachy_jigsaw = "reachy_jigsaw.main:ReachyJigsaw"` in group `reachy_mini_apps`

- [ ] **Step 1: Generate the skeleton.** Run `uv run reachy-mini-app-assistant create reachy_jigsaw apps`. Expected: a folder `apps/reachy_jigsaw/` with `pyproject.toml`, `README.md`, `index.html`, `style.css`, `reachy_jigsaw/__init__.py`, `reachy_jigsaw/main.py`, `reachy_jigsaw/static/`. If the command asks a question or fails, stop and ask TJ to run it in a terminal (SDK guide, AGENTS.md). Delete `apps/reachy_jigsaw/reachy_jigsaw/static/` (our viewer is the page) and any `.git` folder the assistant created inside `apps/reachy_jigsaw`.
- [ ] **Step 2: Write the failing test**

```python
reachy_mini = pytest.importorskip("reachy_mini")
sys.path.insert(0, str(ROOT / "apps" / "reachy_jigsaw"))
from reachy_jigsaw import main as app_main                                   # noqa: E402

def test_class_attributes_and_the_sdk_regex():
    assert app_main.ReachyJigsaw.custom_app_url == "http://0.0.0.0:8042"
    assert app_main.ReachyJigsaw.dont_start_webserver is True
    text = Path(app_main.__file__).read_text(encoding="utf-8")
    m = re.search(r'custom_app_url\s*(?::\s*[^=]+)?\s*=\s*["\']([^"\']+)["\']', text)   # local_common_venv.py:226
    assert m and m.group(1) == "http://0.0.0.0:8042"

def test_entry_point_is_declared():
    cfg = tomllib.loads((ROOT / "apps/reachy_jigsaw/pyproject.toml").read_text())
    assert cfg["project"]["entry-points"]["reachy_mini_apps"] == {"reachy_jigsaw": "reachy_jigsaw.main:ReachyJigsaw"}
    assert "reachy_mini_python_app" in (ROOT / "apps/reachy_jigsaw/README.md").read_text()

@pytest.mark.parametrize("status,mode", [({"mockup_sim_enabled": True}, "sim"), ({"simulation_enabled": False, "mockup_sim_enabled": False}, "robot")])
def test_run_opens_the_right_session_and_always_closes_it(monkeypatch, status, mode):
    calls, closed = [], []
    session = types.SimpleNamespace(close=lambda: closed.append(1), url="http://127.0.0.1:8042/")
    monkeypatch.setattr(app_main, "open_session", lambda m, **kw: calls.append((m, kw)) or session)
    def boom(s, stop=None): raise RuntimeError("camera lost")
    monkeypatch.setattr(app_main, "run_session", boom)
    mini = types.SimpleNamespace(client=types.SimpleNamespace(get_status=lambda: types.SimpleNamespace(model_dump=lambda: status)))
    app = app_main.ReachyJigsaw()
    with pytest.raises(RuntimeError):
        app.run(mini, threading.Event())
    (m, kw), = calls
    assert m == mode and kw == {"mini": mini, "viewer_host": "0.0.0.0", "viewer_port": 8042, "voice_in": False}
    assert closed == [1]
```

- [ ] **Step 3:** Run `uv run pytest tests/test_reachy_app.py`. Expected: FAIL (the generated `main.py` has the template class and attributes).
- [ ] **Step 4:** Replace `reachy_jigsaw/main.py` with:

```python
"""Reachy Jigsaw as a Reachy Mini app: the same session the laptop launcher runs (docs/jigsaw/polish)."""
import threading

from reachy_mini import ReachyMini, ReachyMiniApp

from jigsaw.launch import pick_mode
from jigsaw.session import open_session, run_session


class ReachyJigsaw(ReachyMiniApp):
    custom_app_url: str | None = "http://0.0.0.0:8042"   # our Flask viewer; read by the daemon with a regex
    dont_start_webserver: bool = True                    # so the SDK does not start a second server on 8042

    def run(self, reachy_mini: ReachyMini, stop_event: threading.Event) -> None:
        # UNVERIFIED: client.get_status() returns a pydantic DaemonStatus (io/ws_client.py:256, io/protocol.py:173)
        status = reachy_mini.client.get_status().model_dump()
        session = open_session(pick_mode(status), mini=reachy_mini, viewer_host="0.0.0.0", viewer_port=8042, voice_in=False)
        try:
            run_session(session, stop=stop_event)
        finally:
            session.close()


if __name__ == "__main__":
    app = ReachyJigsaw()
    try:
        app.wrapped_run()
    except KeyboardInterrupt:
        app.stop()
```

  In `apps/reachy_jigsaw/pyproject.toml` set `description = "Reachy Mini reads the back of a jigsaw piece and says where it goes"`, `requires-python = ">=3.11"`, `dependencies = ["reachy-mini", "jigsaw[viewer]"]`; keep the generated entry point, keywords and package settings. In the README keep the generated front matter (it carries the `reachy_mini_python_app` tag) and write three lines: what the app does, that it is installed from the COMP 5112 repo and not published, and the two install commands from Task 5's deploy note.
- [ ] **Step 5:** Run `uv run pytest tests/test_reachy_app.py`. Expected: PASS. Run `uv run reachy-mini-app-assistant check apps/reachy_jigsaw` and save its output for the handoff; a message about a missing Hugging Face repository is expected.
- [ ] **Step 6:** `git commit -m "feat(P3): Reachy Mini app on top of the session"`

### Task 4: Prove it against a simulated daemon

**Files:**
- Create: `scripts/check_app_sim.py`
- Modify (only on a mismatch): `jigsaw/sim.py`, `tests/test_sim.py`

**Interfaces:**
- Consumes: the daemon REST API (`/api/daemon/status`, `/api/apps/start-app/<name>`, `/api/apps/current-app-status`, `/api/apps/stop-current-app`), the viewer's `/events`
- Produces: `uv run python scripts/check_app_sim.py` printing `PASS` or `FAIL: <reason>`, exit code 0 or 1

- [ ] **Step 1:** Install the app into this environment: `uv pip install -e apps/reachy_jigsaw`. Check: `uv run python -c "from importlib.metadata import entry_points; print([e.name for e in entry_points(group='reachy_mini_apps')])"`. Expected: a list containing `reachy_jigsaw`.
- [ ] **Step 2:** Confirm the daemon flags: `uv run reachy-mini-daemon --help`. Expected: the help lists `--mockup-sim` and `--no-media`.
- [ ] **Step 3:** Write `scripts/check_app_sim.py`. Sequence, each wait with its own timeout and a `FAIL:` message naming the step:
  1. start `reachy-mini-daemon --mockup-sim --no-media` as a subprocess, its output to `results/probes/check_app_sim_daemon.log`;
  2. poll `GET http://127.0.0.1:8000/api/daemon/status` up to 60 s until `state` is `running`; require `mockup_sim_enabled` true;
  3. `POST /api/apps/start-app/reachy_jigsaw`;
  4. poll `http://127.0.0.1:8042/` up to 30 s;
  5. read `/events` for up to 60 s: the first data event must be `{"type": "mode", "source": "sim"}`; collect until one `announce` and at least five `head` events with a non-identity pose have arrived; require the announce to be row 0, col 0, turn 0;
  6. from the collected head poses take the one with the largest `abs(pose[8])` and print `head pitch sign: daemon <sign of -pose[8]>, SimHead <sign at the same point of the nod>` and `MATCH` or `MISMATCH`;
  7. `POST /api/apps/stop-current-app`, then poll `current-app-status` up to 10 s until null;
  8. terminate the daemon; print `PASS`.
  Use only the standard library. Always terminate the daemon in a `finally`.
- [ ] **Step 4:** Run `uv run python scripts/check_app_sim.py`. Expected: `PASS`. If a step fails, read the daemon log, use `systematic-debugging`, fix, rerun. If the daemon cannot start on this machine at all, stop and report: the same check can be run by TJ on the laptop, where p1 and p4 already ran against this simulator.
- [ ] **Step 5:** If step 6 printed `MISMATCH`: flip the pitch sign in `SimHead.pose` and in `test_sim_head_follows_the_nod_table`, rerun `uv run pytest tests/test_sim.py -k head` and the check. Either way remove the `UNVERIFIED` mark on the pitch sign in `jigsaw/sim.py`, and the one in `reachy_jigsaw/main.py` (the check exercised `get_status().model_dump()`).
- [ ] **Step 6:** Write the manual step for TJ into `docs/jigsaw/handoff/HANDOFF_P3.md` under "Try it in Reachy Mini Control": (1) in a terminal in the repo, `uv run reachy-mini-daemon --mockup-sim --no-media`; (2) open Reachy Mini Control and connect to the local daemon; (3) Applications, Reachy Jigsaw, Start; (4) the page opens in the app with the SIMULATION badge; click it once for sound; (5) Stop. Leave an "Outcome:" line for TJ.
- [ ] **Step 7:** `git add -f results/probes/check_app_sim_daemon.log scripts/check_app_sim.py && git commit -m "test(P3): app started through a simulated daemon, end to end"`

### Task 5: Benchmark and robot deployment note

**Files:**
- Create: `scripts/bench_reader.py`, `docs/jigsaw/polish/DEPLOY_ROBOT.md`
- Test: `tests/test_bench_reader.py`

**Interfaces:**
- Produces: `bench(frames: int = 20, seed: int = 0) -> dict` with keys `frames`, `correct`, `seconds`, `reads_per_s`; command line prints `20 frames, 20 correct, 5.4 s, 3.7 reads per second`

- [ ] **Step 1: Write the failing test**

```python
def test_bench_reads_every_rendered_frame_correctly():
    out = bench(frames=3, seed=0)
    assert out["frames"] == 3 and out["correct"] == 3 and out["reads_per_s"] > 0
    source = (ROOT / "scripts" / "bench_reader.py").read_text()
    assert "flask" not in source and "reachy_mini" not in source           # it must run in the robot's bare app environment
```
- [ ] **Step 2:** Run `uv run pytest tests/test_bench_reader.py`. Expected: FAIL, module missing.
- [ ] **Step 3:** Implement: frames are `jigsaw.sim.render_scene(Scene(i, beat, 0.0, False, 0.0))` for the first `frames` beats of `script(seed)`, rendered before the clock starts; time only `PieceReader.read`; count a frame correct when the decision equals `Read(beat.row, beat.col, beat.turn)`.
- [ ] **Step 4:** Run the test (PASS), then `uv run python scripts/bench_reader.py`. Record the laptop figure for the handoff.
- [ ] **Step 5:** Write `DEPLOY_ROBOT.md` with these commands, each followed by what to expect, all marked "not yet run on the robot":

```bash
# from the repo root, Git Bash; <IP> is the robot (password: root)
git archive --format=tar HEAD | ssh pollen@<IP> "rm -rf ~/reachy_jigsaw_src && mkdir ~/reachy_jigsaw_src && tar -x -C ~/reachy_jigsaw_src"
scp assets/voice/speech_pack.npz pollen@<IP>:~/reachy_jigsaw_src/assets/voice/
ssh pollen@<IP> "/venvs/apps_venv/bin/pip install -e ~/reachy_jigsaw_src[viewer] && /venvs/apps_venv/bin/pip install -e ~/reachy_jigsaw_src/apps/reachy_jigsaw"
ssh pollen@<IP> "cd ~/reachy_jigsaw_src && /venvs/apps_venv/bin/python -c 'import cv2, jigsaw.session; print(cv2.__version__)'"
ssh pollen@<IP> "cd ~/reachy_jigsaw_src && /venvs/apps_venv/bin/python scripts/bench_reader.py"
# remove everything again
ssh pollen@<IP> "/venvs/apps_venv/bin/pip uninstall -y reachy_jigsaw jigsaw && rm -rf ~/reachy_jigsaw_src"
```

  Notes to include: the robot needs internet for the first install (OpenCV and Flask are not in the SDK's dependencies); if `import cv2` fails on a missing `libGL`, run `pip uninstall -y opencv-python && pip install opencv-python-headless` in that environment; `git archive` copies committed files only, so commit first; the install changes the robot's app environment, which is why the last command exists.
- [ ] **Step 6:** `git commit -m "feat(P3): reader benchmark and robot deployment note"`

### Task 6: How-to, frozen-core proof, handoff, merge

**Files:**
- Modify: `START_HERE.md` (a "Run the demo" section at the top), `agents.local.md` (one line: the app name, port 8042, the launcher)
- Create: `docs/jigsaw/handoff/HANDOFF_P3.md`

- [ ] **Step 1:** "Run the demo" in `START_HERE.md`, six lines: double-click `Start Jigsaw Demo.cmd`; it finds the robot or starts the simulation; `--mode sim` forces the simulation; `--host <IP>` names the robot; the page is at `http://127.0.0.1:8765`; Reachy Mini Control lists the same demo as Reachy Jigsaw once installed (pointer to `DEPLOY_ROBOT.md` and to the handoff's "Try it in Reachy Mini Control").
- [ ] **Step 2:** Run `uv run pytest` and `uv run ruff check .`. Expected: all passed, 3 skipped (4 if `reachy_mini` is absent); `All checks passed!`
- [ ] **Step 3:** Run `git diff --stat main -- jigsaw/types.py jigsaw/patch.py jigsaw/geometry.py jigsaw/decode.py jigsaw/vision.py jigsaw/render.py jigsaw/reader.py jigsaw/pose.py jigsaw/stable.py jigsaw/experiment results`. Expected: no output.
- [ ] **Step 4:** Run `uv run python -c "import jigsaw.launch, sys; assert 'reachy_mini' not in sys.modules; print('ok')"`. Expected: `ok`.
- [ ] **Step 5:** Write the handoff: what was built, the commands above and in Task 4 with their real output, the `check` output from Task 3, the laptop benchmark figure, every `UNVERIFIED` mark that remains (the two REST paths in `launch.py`), the manual step waiting for TJ.
- [ ] **Step 6:** `git commit -m "docs(P3): how to run, handoff"`; `reviewer` subagent on `git diff main..HEAD`; fix confirmed findings; `git merge --no-ff polish/p3-launch-app` into `main`; push.
