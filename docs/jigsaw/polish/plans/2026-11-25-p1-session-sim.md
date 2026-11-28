# P1 Session and Simulation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One session module that runs the demo loop against the robot, a paced scripted simulation, or saved frames, with head motion, browser sound and on-screen commands.

**Architecture:** `jigsaw.app.run` stays the only loop. New small modules supply its parts: `sim.py` (frames and a head with no robot), `viewer/commands.py`, `viewer/audio.py`, `viewer/head.py`, `voice/pack.py`. `session.py` picks the parts for a mode and starts the viewer. No core module changes.

**Tech Stack:** Python 3.12, numpy, OpenCV, Flask, pytest, ruff. No new dependency.

**Spec:** `docs/jigsaw/polish/specs/P1_session_sim.md` and `docs/jigsaw/polish/CONTRACT_CHANGE_P.md` (exact signatures).

## Global Constraints

- Worktree `.worktrees/p1-session-sim`, branch `polish/p1-session-sim` from `main` after P0. Setup: `uv sync --inexact --extra dev --extra viewer --extra experiment --extra print`, then `uv run pytest` (expect `403 passed, 3 skipped`).
- Never edit: `jigsaw/types.py`, `patch.py`, `geometry.py`, `decode.py`, `vision.py`, `render.py`, `reader.py`, `pose.py`, `stable.py`, `jigsaw/experiment/`, `results/`, `scripts/run_demo.py`, `viewer-ui/`.
- `import jigsaw.session` must work without `reachy_mini`, `piper`, `faster_whisper` (CLAUDE.md rules 2 and 3): import them inside functions.
- Only `jigsaw/robot/reachy.py` calls `goto_target` and `push_audio_sample` (rule 6).
- No em dashes. Commit messages `feat(P1): ...`, `test(P1): ...`, `fix(P1): ...`, `docs(P1): ...`.
- While working run one test file; run the full suite once per finished task.

## Review Focus

1. No page open or sound never unlocked: story pace unchanged. Pinned by Task 3 `test_browser_audio_blocks_without_any_subscriber`.
2. Two pages open: each gets mode, board, audio. Pinned by Task 3 `test_two_subscribers_both_get_mode_and_audio`.
3. Reset during a sentence: board clears, no announce for the old piece. Pinned by Task 2 `test_reset_forgets_the_run_being_counted`.
4. Stop while `play` blocks: ends after that sentence. Pinned by Task 7 `test_stop_event_ends_the_session`.
5. `get_pose` raises on the publisher thread: one warning, no crash. Pinned by Task 5 `test_tick_survives_a_failing_get_pose`.

---

### Task 1: Turn rotation table

**Files:**
- Modify: `jigsaw/voice/phrases.py` (after `TURN_SENTENCE`)
- Test: `tests/test_voice_phrases.py`

**Interfaces:**
- Produces: `TURN_ROTATE_DEG: dict[int, int] = {0: 0, 1: 90, 2: 180, 3: -90}`

- [ ] **Step 1: Write the failing test**

```python
def test_rotation_table_matches_the_sentences():
    from jigsaw.voice.phrases import TURN_ROTATE_DEG, TURN_SENTENCE
    assert set(TURN_ROTATE_DEG) == set(TURN_SENTENCE) == {0, 1, 2, 3}
    for turn, deg in TURN_ROTATE_DEG.items():
        s = TURN_SENTENCE[turn]
        assert ("to the left" in s) == (deg == 90)
        assert ("to the right" in s) == (deg == -90)
        assert ("upside down" in s) == (deg == 180)
        assert ("right way up" in s) == (deg == 0)
```

- [ ] **Step 2:** Run `uv run pytest tests/test_voice_phrases.py`. Expected: FAIL, `ImportError: cannot import name 'TURN_ROTATE_DEG'`.
- [ ] **Step 3:** Add the table with a comment: counter-clockwise positive, seen from the picture side; swap entries 1 and 3 here whenever `TURN_SENTENCE` entries 1 and 3 are swapped (FRIDAY_RUNBOOK step 5).
- [ ] **Step 4:** Run the file again. Expected: PASS.
- [ ] **Step 5:** `git commit -m "feat(P1): rotation table next to the turn sentences"`

### Task 2: App loop additions (reset, cells, rotate_deg)

**Files:**
- Modify: `jigsaw/app.py` (`frame_event`, `announce`, the command block of `run`)
- Test: `tests/test_app.py`

**Interfaces:**
- Consumes: `TURN_ROTATE_DEG` (Task 1)
- Produces: frame events carry `"cells": [rows, cols] | None`; announce events carry `"rotate_deg"`; `listener.poll() == "reset"` clears the board

- [ ] **Step 1: Write the failing tests.** Reuse the file's `ListBus` and `silent`. Add three small helpers at the top of the file if it has no equivalent: `piece_frames(row, col, turn, n)` (n rendered frames of one piece with `K`, as the existing tests build them), `run_frames(frames, listener=None)` returning `(out, bus)` from `app.run` with `FakeGestures`, `FakeAudioOut`, `synthesize=silent` and a fake clock that never advances (so the settle time drops no frame), and `run_one_piece(...)` returning the bus. `ScriptedListener(commands)` returns `commands[i]` on poll `i`, then None.

```python
def test_frame_event_carries_the_grid_shape():
    bus = run_one_piece(row=1, col=2, turn=1, frames=4)         # existing helper pattern in this file
    frames = [e for e in bus.events if e["type"] == "frame" and e["grid"] is not None]
    assert frames and all(len(e["cells"]) == 2 and min(e["cells"]) >= 10 for e in frames)
    empty = app.frame_event(Frame(np.zeros((8, 8, 3), np.uint8), 0.0, None, None), Reject("no_grid"), None)
    assert empty["cells"] is None

def test_announce_event_carries_rotate_deg():
    bus = run_one_piece(row=1, col=2, turn=1, frames=4)
    (a,) = [e for e in bus.events if e["type"] == "announce"]
    assert a["rotate_deg"] == 90

def test_reset_clears_the_board_and_lets_the_piece_be_announced_again():
    # 4 frames of piece (1, 2), then "reset" on the 5th poll, then 4 more frames of the same piece
    out, bus = run_frames(piece_frames(1, 2, 1, n=9), listener=ScriptedListener([None] * 4 + ["reset"]))
    boards = [e["placed"] for e in bus.events if e["type"] == "board"]
    assert boards == [[], [[1, 2]], [], [[1, 2]]]
    assert len(out["announced"]) == 2

def test_reset_forgets_the_run_being_counted():
    # two equal reads, reset, one more read: 3 equal reads in total but no announce, because reset split them
    out, bus = run_frames(piece_frames(1, 2, 1, n=3), listener=ScriptedListener([None, None, "reset"]))
    assert out["announced"] == []
```

- [ ] **Step 2:** Run `uv run pytest tests/test_app.py`. Expected: the four new tests FAIL (`KeyError: 'cells'`, `KeyError: 'rotate_deg'`, wrong board list).
- [ ] **Step 3:** Implement. In `frame_event` add `"cells": list(grid.cells.shape)` or None. In `announce` add `"rotate_deg": TURN_ROTATE_DEG[read.turn]`. In `run`, next to the other commands: on `"reset"` set `placed.clear()`, `stable = Stable()`, `last_text = None`, `reason = ""`, publish the empty board, and `continue` to the next frame.
- [ ] **Step 4:** Run the file. Expected: PASS, including every test that passed before.
- [ ] **Step 5:** `git commit -m "feat(P1): reset command, grid shape and rotation in app events"`

### Task 3: Commands, browser audio, bus mode, server routes

**Files:**
- Create: `jigsaw/viewer/commands.py`, `jigsaw/viewer/audio.py`
- Modify: `jigsaw/viewer/events.py` (remember `mode`), `jigsaw/viewer/server.py` (routes, `commands` and `audio` arguments)
- Test: `tests/test_viewer_commands.py`, `tests/test_viewer_audio.py`, `tests/test_viewer_events.py`, `tests/test_viewer_server.py`

**Interfaces:**
- Produces: `CommandQueue`, `Merged`, `AudioStore`, `BrowserAudio`, `create_app(..., commands=None, audio=None)`, `serve(..., commands=None, audio=None)` as in CONTRACT_CHANGE_P sections 3 and 4

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_viewer_commands.py
def test_queue_is_first_in_first_out_and_empty_is_none():
    q = CommandQueue(); q.push("again"); q.push("next")
    assert [q.poll(), q.poll(), q.poll()] == ["again", "next", None]

def test_merged_returns_the_first_listener_with_a_command():
    a, b = CommandQueue(), CommandQueue(); b.push("ask")
    m = Merged(a, b)
    assert m.poll() == "ask" and m.poll() is None
    a.push("next"); b.push("again")
    assert m.poll() == "next"

# tests/test_viewer_audio.py
def test_store_returns_wav_and_keeps_only_the_last_eight():
    s = AudioStore()
    ids = [s.put(np.zeros(1600, np.float32), 16000) for _ in range(9)]
    assert s.get(ids[0]) is None
    wav = s.get(ids[-1])
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()) == (16000, 1, 2, 1600)

def test_browser_audio_blocks_without_any_subscriber():
    bus, slept = EventBus(), []
    t = [100.0]
    out = BrowserAudio(bus, AudioStore(), clock=lambda: t[0], sleep=slept.append)
    out.play(np.zeros(8000, np.float32), 16000)
    assert slept == [0.5] and out.is_playing()
    t[0] = 100.6
    assert not out.is_playing()

def test_two_subscribers_both_get_mode_and_audio():
    bus = EventBus()
    bus.publish({"type": "mode", "source": "sim"})
    a, b = bus.subscribe(), bus.subscribe()
    BrowserAudio(bus, AudioStore(), sleep=lambda s: None).play(np.zeros(160, np.float32), 16000)
    for sub in (a, b):
        assert next(sub) == {"type": "mode", "source": "sim"}
        e = next(sub)
        assert e["type"] == "audio" and e["seconds"] == 0.01

# tests/test_viewer_events.py
def test_mode_is_replayed_first_to_a_late_subscriber():
    bus = EventBus()
    bus.publish({"type": "board", "placed": [[0, 0]]})
    bus.publish({"type": "mode", "source": "robot"})
    sub = bus.subscribe()
    assert next(sub)["type"] == "mode" and next(sub)["type"] == "board"

# tests/test_viewer_server.py (client built with commands=CommandQueue(), audio=AudioStore())
def test_command_goes_to_the_queue(cmd_client, queue):
    assert cmd_client.post("/command", json={"command": "again"}).status_code == 204
    assert queue.poll() == "again"

@pytest.mark.parametrize("body,code", [({"command": "stop"}, 400), ({"command": "dance"}, 400), ({}, 400)])
def test_command_refuses_other_words(cmd_client, queue, body, code):
    assert cmd_client.post("/command", json=body).status_code == code and queue.poll() is None

def test_command_needs_json_and_a_queue(cmd_client, client):
    assert cmd_client.post("/command", data={"command": "again"}).status_code == 415
    assert client.post("/command", json={"command": "again"}).status_code == 404

def test_reset_with_a_queue_pushes_reset_and_publishes_nothing(cmd_client, queue, bus):
    sub = bus.subscribe(heartbeat=0.05)
    assert cmd_client.post("/reset", json={}).status_code == 204
    assert queue.poll() == "reset" and next(sub) is None

def test_audio_route(cmd_client, store):
    clip = store.put(np.zeros(160, np.float32), 16000)
    r = cmd_client.get(f"/audio/{clip}.wav")
    assert r.status_code == 200 and r.data[:4] == b"RIFF" and r.mimetype == "audio/wav"
    assert cmd_client.get("/audio/999.wav").status_code == 404

def test_back_png_is_the_printed_grid(client):
    img = cv2.imdecode(np.frombuffer(client.get("/back.png").data, np.uint8), cv2.IMREAD_GRAYSCALE)
    assert img.shape == (72, 52)
    assert np.array_equal(img > 127, back_grid() == 1)
```

- [ ] **Step 2:** Run the four files. Expected: FAIL with `ModuleNotFoundError: jigsaw.viewer.commands` and `jigsaw.viewer.audio`, then 404s.
- [ ] **Step 3:** Implement. `CommandQueue` is a `collections.deque` under a lock. `AudioStore.put` clips to [-1, 1], writes int16 mono with the `wave` module, numbers clips from 1, keeps a dict of the last 8. `BrowserAudio.play` sets `_until = clock() + n / rate`, publishes `{"type": "audio", "id": id, "seconds": round(n / rate, 2)}`, then `sleep(n / rate)`. In `EventBus` add `"mode"` to the remembered kinds and replay in the order `("mode", "board", "status", "head")`. Server: the four routes exactly as the table in CONTRACT_CHANGE_P section 3; allowed commands are the set `{"ask", "again", "next", "reset"}`.
- [ ] **Step 4:** Run the four files, then `uv run pytest tests/test_viewer_*.py`. Expected: PASS; the existing reset tests still pass (no queue means the old behaviour).
- [ ] **Step 5:** `git commit -m "feat(P1): command queue, browser audio, mode replay and their routes"`

### Task 4: Scripted simulation

**Files:**
- Create: `jigsaw/sim.py`
- Test: `tests/test_sim.py`

**Interfaces:**
- Consumes: `render.piece_back`, `render.photograph(..., return_transform=True)`, `robot.reachy.NOD`, `SHAKE`
- Produces: everything under `# jigsaw/sim.py` in CONTRACT_CHANGE_P section 4. Constants: `EMPTY_S = 1.2`, `ENTER_S = 0.6`, `HOLD_S = 7.0`, `EXIT_S = 0.6`, `WOBBLE_DEG = 2.5`, `WOBBLE_HZ = 0.4`, `PX_PER_CELL = 16.0`, `TILT = 0.03`, `THUMB_PX = 90`, `THUMB_BGR = (110, 140, 200)`, `DEMO_BEATS = (Beat(0, 0, 0, seed=1), Beat(1, 2, 1, seed=2), Beat(3, 4, 2, seed=3), Beat(5, 1, 0, finger_s=8.0, seed=4), Beat(6, 3, 3, seed=5))`

- [ ] **Step 1: Write the failing tests.** `FakeClock` goes at the top of the test file: `now = 0.0`; calling it returns `now`; `sleep(s)` adds `s` to `now` and then calls `on_sleep()` if one is set. No real time passes in these tests. `ListBus`, `silent`, `FakeGestures` and `FakeAudioOut` are the ones `tests/test_app.py` uses.

```python
def test_script_opens_with_the_demo_beats_and_covers_every_piece_once():
    beats = script(0)
    assert tuple(beats[:5]) == DEMO_BEATS and len(beats) == 35
    assert {(b.row, b.col) for b in beats} == {(r, c) for r in range(7) for c in range(5)}
    assert script(0) == script(0) and script(0)[5:] != script(1)[5:]

def test_timeline_of_one_beat():
    b = [Beat(1, 2, 1)]
    assert scene_at(0.5, b, loop=False).beat is None                       # empty mat
    s = scene_at(1.2 + 0.3, b, loop=False); assert s.beat == b[0] and 0 < s.slide < 1
    s = scene_at(1.2 + 0.6 + 1.0, b, loop=False); assert s.slide == 0 and not s.finger and abs(s.wobble_deg) <= 2.5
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
    clock = FakeClock()                                                     # .now, sleep(s) advances now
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
    for _ in range(25): next(it)                                            # 12.5 s: into the second loop
    assert restarts == [1]
    src.close()
    assert list(it) == []

def test_sim_head_follows_the_nod_table():
    clock = FakeClock(); head = SimHead(clock=clock, sleep=clock.sleep)
    assert head.pose() == IDENTITY16
    seen = []
    clock.on_sleep = lambda: seen.append(head.pose())                       # sample while nod() sleeps
    head.nod()
    assert clock.now == pytest.approx(0.9)                                  # 0.3 + 0.3 + 0.3
    pitches = [math.degrees(math.asin(-p[8])) for p in seen]                # R_y(pitch): m[2][0] = -sin(pitch)
    assert max(pitches) == pytest.approx(10, abs=0.5) and min(pitches) == pytest.approx(-6, abs=0.5)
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
```

- [ ] **Step 2:** Run `uv run pytest tests/test_sim.py`. Expected: FAIL, `ModuleNotFoundError: No module named 'jigsaw.sim'`.
- [ ] **Step 3:** Implement `jigsaw/sim.py`. Decisions the tests do not fix:
  - `script(seed)`: `rng = np.random.default_rng(seed)`; the 30 remaining pieces in `rng.permutation` order, turn `int(rng.integers(4))`, seed `int(rng.integers(1, 2**31))`.
  - `scene_at`: beat length is `EMPTY_S + ENTER_S + finger_s + HOLD_S + EXIT_S`; `slide` goes linearly 1 to 0 on entry and 0 to 1 on exit; `wobble_deg = WOBBLE_DEG * sin(2 * pi * WOBBLE_HZ * t_in_hold)`; an empty-mat scene has `beat=None, slide=1.0` and the index of the beat that follows.
  - `render_scene`: for `beat=None` render any piece with seed 0 and shift it fully out. Otherwise `photograph(*piece_back(row, col, PX_PER_CELL), np.random.default_rng(beat.seed), 90 * turn + wobble_deg, tilt=TILT, size=SIZE, return_transform=True)`; a fresh generator per call is what keeps the placement fixed (S4). Thumb: map the centre of the `piece_back` image through `M`, draw `cv2.line` from that point straight down to the bottom edge with `THUMB_BGR` and thickness `THUMB_PX`, and a filled circle of radius `THUMB_PX // 2` at the point. Slide: `cv2.warpAffine` by `slide * 1280` px to the right with `cv2.BORDER_REPLICATE`. Cache `piece_back` per piece.
  - `StorySource.frames`: `t0 = clock()`; each turn compute `scene_at(clock() - t0, ...)`, stop on None, detect a loop restart by the index dropping and call `on_restart`, yield `Frame(image, clock(), K_SIM, None)`, then `sleep` whatever is left of `1 / fps` since the previous yield.
  - `SimHead`: `nod()` and `shake()` record `(start, steps)` and call `sleep` in slices of 0.02 s until the table's total duration has passed; `pose()` interpolates linearly between the step targets (`NOD`, `SHAKE` from `jigsaw.robot.reachy`, degrees) and returns a row-major 4 x 4 built from `R_z(yaw) @ R_y(pitch)` in the robot frame (x forward, y left, z up), identity when idle. Mark the sign of pitch `# UNVERIFIED: same sign as reachy_mini.utils.create_head_pose(pitch=...); P3 Task 4 compares it with the simulated daemon`.
- [ ] **Step 4:** Run `uv run pytest tests/test_sim.py`. Expected: PASS (the last test takes about a minute).
- [ ] **Step 5:** `git commit -m "feat(P1): paced scripted simulation with a synthetic camera and head"`

### Task 5: Head publisher and gesture base class

**Files:**
- Create: `jigsaw/viewer/head.py`
- Modify: `jigsaw/robot/reachy.py` (extract `HeadGestures`, add `owns_mini`)
- Test: `tests/test_viewer_head.py`, `tests/test_robot_reachy.py`

**Interfaces:**
- Produces: `HeadPublisher`, `HeadGestures`, `ReachyRobot(..., owns_mini=True)` as in CONTRACT_CHANGE_P sections 4 and 5

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_viewer_head.py
def test_tick_publishes_only_when_the_pose_changed():
    bus, poses = ListBus(), [I16, I16, TILTED, TILTED, None, I16]
    pub = HeadPublisher(bus, lambda: poses.pop(0))
    assert [pub.tick() for _ in range(6)] == [True, False, True, False, False, True]
    assert [e["pose"] for e in bus.events] == [I16, TILTED, I16]

def test_tick_survives_a_failing_get_pose(caplog):
    def boom(): raise RuntimeError("socket closed")
    pub = HeadPublisher(ListBus(), boom)
    assert pub.tick() is False and pub.tick() is False
    assert sum("head pose unavailable" in r.message for r in caplog.records) == 1

def test_start_and_stop():
    bus = ListBus(); pub = HeadPublisher(bus, lambda: I16, hz=200.0)
    pub.start(); time.sleep(0.1); pub.stop()
    assert len(bus.events) == 1 and not pub._thread.is_alive()

# tests/test_robot_reachy.py (FakeMini stands for the fake ReachyMini this file already defines; extend it so that
# media=None means "no camera, no audio", and so that it counts __exit__ calls in `exited` and records goto_target calls)
def test_head_gestures_need_no_media():
    mini = FakeMini(media=None)
    g = HeadGestures(mini, fake_head_pose)
    g.nod()
    assert len(mini.goto_calls) == 3
    assert g.current_head_pose() == list(np.eye(4).ravel())

def test_close_leaves_a_borrowed_mini_open():
    mini = FakeMini()
    ReachyRobot(mini, fake_head_pose, owns_mini=False).close()
    assert mini.exited == 0
    ReachyRobot(mini, fake_head_pose).close()
    assert mini.exited == 1
```

- [ ] **Step 2:** Run both files. Expected: FAIL on the imports.
- [ ] **Step 3:** Implement. `HeadPublisher.tick` compares with `np.allclose(..., atol=1e-4)`. Move `_gesture`, `nod`, `shake` unchanged into `HeadGestures`; `current_head_pose` returns `np.asarray(mini.get_current_head_pose(), float).ravel().tolist()` and None on any exception, marked `# UNVERIFIED: reachy_mini.py:953 get_current_head_pose, row-major 4 x 4, safe from a second thread; P4 step 6b`. Add `get_current_head_pose` returning `np.eye(4)` and an `exited` counter to `FakeMini` if it lacks them.
- [ ] **Step 4:** Run `uv run pytest tests/test_viewer_head.py tests/test_robot_reachy.py tests/test_robot_probes.py`. Expected: PASS, with every earlier robot test unchanged.
- [ ] **Step 5:** `git commit -m "feat(P1): head pose publisher; gestures usable without media"`

### Task 6: Speech pack

**Files:**
- Create: `jigsaw/voice/pack.py`, `scripts/build_speech_pack.py`
- Modify: `.gitignore` (add `assets/voice/speech_pack.npz`), `assets/voice/README.md` (one paragraph: how to build the pack)
- Test: `tests/test_voice_pack.py`

**Interfaces:**
- Consumes: `tts.all_sentences()`, `tts.synthesize`, `robot.reachy.resample`
- Produces: `PACK`, `build_pack`, `load_pack`, `synthesizer` as in CONTRACT_CHANGE_P section 4. Pack format: `np.savez_compressed` with `texts` (array of str) and `clip_<i>` (int16, 16 kHz) per sentence. `PACK_RATE = 16000`, `SILENT_S_PER_CHAR = 0.06`

- [ ] **Step 1: Write the failing tests**

```python
def tone(text):                                   # fake synthesize: 0.1 s at 22,050 Hz, amplitude from the text length
    return np.full(2205, min(0.9, len(text) / 100), np.float32), 22050

def test_pack_round_trip(tmp_path):
    n = build_pack(tmp_path / "p.npz", synthesize=tone)
    assert n == 143
    clips = load_pack(tmp_path / "p.npz")
    text = "Row 2, column 3. Turn it a quarter turn to the left."
    assert clips[text].dtype == np.int16 and len(clips[text]) == 1600

def test_synthesizer_prefers_the_pack(tmp_path, monkeypatch):
    build_pack(tmp_path / "p.npz", synthesize=tone)
    monkeypatch.setattr(tts, "synthesize", lambda t: pytest.fail("tts called"))
    pcm, rate = synthesizer(tmp_path / "p.npz")("Row 1, column 1. It is the right way up.")
    assert rate == 16000 and pcm.dtype == np.float32 and len(pcm) == 1600 and abs(float(pcm.max()) - 0.4) < 0.01

def test_synthesizer_falls_back_to_tts_then_to_silence(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(tts, "synthesize", tone)
    say = synthesizer(tmp_path / "missing.npz")
    assert say("hello")[1] == 22050
    def no_voice(text): raise FileNotFoundError("Piper voice not found")
    monkeypatch.setattr(tts, "synthesize", no_voice)
    say = synthesizer(tmp_path / "missing.npz")
    pcm, rate = say("x" * 50)
    assert rate == 16000 and len(pcm) == 48000 and not pcm.any()            # 50 chars x 0.06 s
    say("again")
    assert sum("speech is silent" in r.message for r in caplog.records) == 1
```

- [ ] **Step 2:** Run `uv run pytest tests/test_voice_pack.py`. Expected: FAIL, module missing.
- [ ] **Step 3:** Implement. The silent fallback catches `FileNotFoundError` and `ImportError` only. `scripts/build_speech_pack.py` calls `build_pack()` and prints `143 sentences, <MB> MB -> assets/voice/speech_pack.npz`.
- [ ] **Step 4:** Run the test file. Expected: PASS. Then, on TJ's laptop only (it has the voice file): `uv run python scripts/build_speech_pack.py`; expected output starts with `143 sentences`.
- [ ] **Step 5:** `git commit -m "feat(P1): prebuilt speech pack with Piper and silent fallbacks"`

### Task 7: Session

**Files:**
- Create: `jigsaw/session.py`
- Test: `tests/test_session.py`

**Interfaces:**
- Consumes: Tasks 2 to 6; `robot.reachy.connect`, `ReachyRobot`, `HeadGestures`; `robot.sources.ReplaySource`; `voice.stt.CommandListener`
- Produces: `Session`, `open_session`, `run_session` as in CONTRACT_CHANGE_P section 4

- [ ] **Step 1: Write the failing tests** (`free_port()` binds port 0 and returns the number)

```python
def test_sim_session_parts_and_mode_event():
    s = open_session("sim", loop=False, viewer_port=free_port())
    try:
        assert isinstance(s.source, StorySource) and isinstance(s.gestures, SimHead)
        assert isinstance(s.audio_out, BrowserAudio) and s.listener is s.commands
        assert s.url.startswith("http://127.0.0.1:")
        assert next(s.bus.subscribe()) == {"type": "mode", "source": "sim"}
        assert urllib.request.urlopen(s.url + "back.png", timeout=5).status == 200
    finally:
        s.close(); s.close()                                                # closing twice is safe

def test_sim_session_with_a_daemon_uses_its_head():
    mini = FakeMini(media=None)
    s = open_session("sim", mini=mini, loop=False, viewer_port=free_port())
    try:
        assert isinstance(s.gestures, HeadGestures) and not isinstance(s.gestures, ReachyRobot)
        s.gestures.nod(); assert len(mini.goto_calls) == 3
    finally:
        s.close()
    assert mini.exited == 0

def test_replay_session(tmp_path):
    cv2.imwrite(str(tmp_path / "a.png"), np.zeros((48, 64, 3), np.uint8))
    s = open_session("replay", frames_dir=tmp_path, viewer_port=free_port())
    try:
        assert s.source.name == "replay" and next(s.bus.subscribe())["source"] == "replay"
    finally:
        s.close()

def test_taken_port_gives_no_url_but_a_working_session():
    port = free_port()
    with socket.socket() as hold:
        hold.bind(("127.0.0.1", port))
        s = open_session("sim", loop=False, viewer_port=port)
        try: assert s.url is None and isinstance(s.source, StorySource)
        finally: s.close()

def test_looping_story_resets_the_board(monkeypatch):
    s = open_session("sim", loop=True, viewer_port=free_port())
    try:
        s.source.on_restart()
        assert s.commands.poll() == "reset"
    finally:
        s.close()

def test_stop_event_ends_the_session():
    s = open_session("sim", loop=True, viewer_port=free_port())
    stop = threading.Event()
    threading.Timer(1.0, stop.set).start()
    t0 = time.monotonic()
    out = run_session(s, stop=stop)
    s.close()
    assert time.monotonic() - t0 < 10 and out["frames"] >= 1

def test_unknown_mode_and_missing_arguments():
    with pytest.raises(ValueError, match="mode"): open_session("render")
    with pytest.raises(ValueError, match="frames_dir"): open_session("replay")
```

- [ ] **Step 2:** Run `uv run pytest tests/test_session.py`. Expected: FAIL, module missing.
- [ ] **Step 3:** Implement the table in spec S17 and nothing more. `open_session` creates `EventBus`, `CommandQueue`, `AudioStore`; calls `serve(bus, port, host, commands=..., audio=...)`; `url = f"http://{'127.0.0.1' if host == '0.0.0.0' else host}:{server.server_port}/"` or None; publishes the mode event; starts a `HeadPublisher` on the head-pose source of the table. In `robot` mode: `ReachyRobot(mini, create_head_pose, owns_mini=False)` when `mini` is given, else `connect(host)`; listener is `Merged(commands, CommandListener(robot, robot.is_playing))` when `voice_in` (warm it), else `commands`. `StorySource(seed=seed, loop=loop, on_restart=lambda: commands.push("reset"))`. `Session.close` stops the publisher, closes the listener if it has `close`, closes the source, shuts the server down; a flag makes the second call a no-op. `run_session`: if `stop` is given start a daemon thread that waits on it, then pushes `"stop"` and closes the source; call `app.run(s.source, s.gestures, s.audio_out, bus=s.bus, listener=s.listener, max_frames=max_frames, synthesize=synthesizer())`.
- [ ] **Step 4:** Run the file, then the full suite: `uv run pytest`. Expected: PASS, total about `403 + 45 passed, 3 skipped`.
- [ ] **Step 5:** `git commit -m "feat(P1): session wiring for robot, simulation and replay"`

### Task 8: Contract, frozen-core proof, handoff

**Files:**
- Modify: `docs/jigsaw/CONTRACTS.md` (append "v3 additions (polish, 25 Nov)" with the body of CONTRACT_CHANGE_P)
- Create: `docs/jigsaw/handoff/HANDOFF_P1.md`

- [ ] **Step 1:** Run `uv run ruff check .`. Expected: `All checks passed!`
- [ ] **Step 2:** Run `git diff --stat main -- jigsaw/types.py jigsaw/patch.py jigsaw/geometry.py jigsaw/decode.py jigsaw/vision.py jigsaw/render.py jigsaw/reader.py jigsaw/pose.py jigsaw/stable.py jigsaw/experiment results scripts/run_demo.py viewer-ui`. Expected: no output.
- [ ] **Step 3:** Run `uv run python -c "import jigsaw.session, jigsaw.sim, sys; assert not {'reachy_mini', 'piper', 'faster_whisper'} & set(sys.modules); print('lazy imports ok')"`. Expected: `lazy imports ok`.
- [ ] **Step 4:** Write the handoff: what was built, the commands above with their real output, every `UNVERIFIED` mark added (the two in Tasks 4 and 5), anything noticed outside these files.
- [ ] **Step 5:** `git commit -m "docs(P1): contract v3 additions and handoff"`; ask the `reviewer` subagent to review `git diff main..HEAD`; fix confirmed findings; then merge into `main` with `git merge --no-ff polish/p1-session-sim`.
