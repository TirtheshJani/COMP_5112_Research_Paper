# HANDOFF P1: session wiring and the simulation

Branch `polish/p1-session-sim`, worktree `.worktrees/p1-session-sim`, cut from `main` at `ac743d7` (P0 baseline handoff).
Plan `docs/jigsaw/polish/plans/2026-11-25-p1-session-sim.md`, spec `docs/jigsaw/polish/specs/P1_session_sim.md`,
contract `docs/jigsaw/polish/CONTRACT_CHANGE_P.md`. Tasks 1 to 8 done. By instruction, the reviewer-subagent step,
the merge and any push are left to the orchestrator.

## What was built

| Task | Commit | What |
|---|---|---|
| 1 | `c97c20c` | `TURN_ROTATE_DEG = {0: 0, 1: 90, 2: 180, 3: -90}` next to `TURN_SENTENCE` in `jigsaw/voice/phrases.py` |
| 2 | `c839cf1` | `jigsaw/app.py`: frame events carry `cells`, announce events carry `rotate_deg`, `listener.poll() == "reset"` clears the board, `Stable`, the last sentence and the reject reason, then publishes the empty board |
| 3 | `7cf5790` | `jigsaw/viewer/commands.py` (`CommandQueue`, `Merged`), `jigsaw/viewer/audio.py` (`AudioStore`, `BrowserAudio`), `EventBus` remembers `mode` and replays it first, server routes `POST /command`, `POST /reset` (to the queue when there is one), `GET /audio/<id>.wav`, `GET /back.png` |
| 4 | `54eed78` | `jigsaw/sim.py`: `script`, `scene_at`, `render_scene` (thumb drawn by sim.py, slide by `warpAffine` with the edge repeated), `StorySource` paced by the clock, `SimHead` |
| 5 | `c9290fc` | `jigsaw/viewer/head.py` (`HeadPublisher`); `jigsaw/robot/reachy.py`: `HeadGestures` base class with the gesture code moved unchanged plus `current_head_pose`, `ReachyRobot(..., owns_mini=True)` |
| 6 | `6628af4` | `jigsaw/voice/pack.py` (`build_pack`, `load_pack`, `synthesizer`), `scripts/build_speech_pack.py`, `.gitignore` line, a paragraph in `assets/voice/README.md` |
| 7 | `59d18ff` | `jigsaw/session.py` (`Session`, `open_session`, `run_session`) building exactly the S17 table; `Merged.close()` |
| 8 | this commit | `docs/jigsaw/CONTRACTS.md` "v3 additions (polish, 25 Nov)" (the body of CONTRACT_CHANGE_P plus a list of the additive extras below), this file |

New tests: `tests/test_sim.py`, `tests/test_session.py`, `tests/test_viewer_commands.py`, `tests/test_viewer_audio.py`,
`tests/test_viewer_head.py`, `tests/test_voice_pack.py`; added to `tests/test_app.py`, `tests/test_viewer_events.py`,
`tests/test_viewer_server.py`, `tests/test_robot_reachy.py`, `tests/test_voice_phrases.py`. 58 tests in all (405 -> 463).

Every test was written first and seen to fail for the expected reason (missing name or module, `KeyError: 'cells'`,
`KeyError: 'rotate_deg'`, wrong board list, announce not split by reset) before the code was written.

## Commands and their output

Setup (plan Global Constraints): `uv sync --inexact --extra dev --extra viewer --extra experiment --extra print`.

Baseline `uv run pytest` before any change (the plan expected `403 passed, 3 skipped`; P0 added the bench_reader
tests since). The run collected the Task 1 test file after I had appended its RED test, so that one failure is the
intended RED of Task 1, not a failure of main:

```
FAILED tests/test_voice_phrases.py::test_rotation_table_matches_the_sentences
1 failed, 405 passed, 3 skipped in 503.57s (0:08:23)
```

Full suite after Task 3 (`uv run pytest --ignore=tests/test_sim.py`, the ignored file being Task 4's uncommitted RED test):

```
426 passed, 3 skipped in 450.86s (0:07:30)
```

Full suite after Task 7 (`uv run pytest`):

```
463 passed, 3 skipped in 513.85s (0:08:33)
```

Final full suite (`uv run pytest`, after `uv sync --inexact ... --extra voice` for the speech pack below; with the voice
extra installed one of the 3 earlier skips runs and passes, hence 464 and 2):

```
464 passed, 2 skipped in 526.63s (0:08:46)
```

`uv run ruff check .`:

```
All checks passed!
```

Frozen core, the command from the orchestrator's task (prints nothing):

```
$ git diff --stat main -- jigsaw/types.py jigsaw/patch.py jigsaw/geometry.py jigsaw/decode.py jigsaw/vision.py jigsaw/render.py jigsaw/reader.py jigsaw/pose.py jigsaw/stable.py jigsaw/experiment results/sim_puzzle.csv results/sim_dense.csv results/sim_summary.md
```

The plan's wider Step 2 command (adds `results scripts/run_demo.py viewer-ui`) prints one line against `main`, because
`main` moved on after this branch was cut (`da308fb` added `results/probes/r0_bench_robot.txt`). Against the branch
point it prints nothing, so this branch changes nothing there:

```
$ git diff --stat main -- jigsaw/types.py ... jigsaw/experiment results scripts/run_demo.py viewer-ui
 results/probes/r0_bench_robot.txt | Bin 506 -> 0 bytes
 1 file changed, 0 insertions(+), 0 deletions(-)
$ git diff --stat ac743d7 -- results viewer-ui scripts/run_demo.py scripts/bench_reader.py tests/test_bench_reader.py
```

The three commits on `main` since the branch point touch `.github/workflows/ci.yml`, `docs/jigsaw/handoff/DECISIONS.md`,
`docs/jigsaw/handoff/HANDOFF_P0.md` and `results/probes/r0_bench_robot.txt`; none of them is touched here, so the merge has no overlap.

Lazy imports (plan Task 8 Step 3):

```
$ uv run python -c "import jigsaw.session, jigsaw.sim, sys; assert not {'reachy_mini', 'piper', 'faster_whisper'} & set(sys.modules); print('lazy imports ok')"
lazy imports ok
```

Rule 6 (`grep -rln "goto_target\|push_audio_sample" jigsaw scripts`, .py files): `jigsaw/robot/reachy.py`,
`scripts/probes/p4_nod.py`, `scripts/probes/p5_motion_media.py` (the two probes were already on main; nothing new).

Speech pack on this laptop (plan Task 6 Step 4), with the voice files of the main checkout:

```
$ JIGSAW_PIPER_VOICE=C:/Users/TJ/Documents/GitHub/COMP_5112_Research_Paper/assets/voice/en_US-lessac-medium.onnx uv run python scripts/build_speech_pack.py
143 sentences, 12.1 MB -> assets/voice/speech_pack.npz
```

The pack sits in the worktree's `assets/voice/` and is git-ignored; copy it to the main checkout's `assets/voice/` or
rebuild it there after the merge.

Smoke run of a sim session with the real pack (no robot, nothing moved), `open_session("sim", loop=False)` then
`run_session(s, max_frames=60)`:

```
pack sentences: 143
url: True frames: 60 dropped: 7 announced: [Read(row=0, col=0, turn=0), Read(row=1, col=2, turn=1), Read(row=3, col=4, turn=2)]
events: ['mode', 'head', ('announce', 0, 0, 0, 0), 'audio', 'head', 'head', 'head', 'head', 'head', 'head', 'head', 'head'] ... 25.4 s
```

`tests/test_sim.py::test_demo_story_plays_out` (fake clock, 4 frames per second of story time) passes: the five demo
beats are announced as `(0,0,0) (1,2,1) (3,4,2) (5,1,0) (6,3,3)` with one give-up "Move your fingers to the edge of
the piece." before the fourth. No wrong read was seen anywhere, so nothing went to `results/findings/`.

## Decisions taken without TJ

1. `test_reset_forgets_the_run_being_counted` uses `n=4` frames, not the plan's `n=3`. With 3 frames and reset on the
   3rd poll only two frames are read, so the test would pass even if reset did not renew `Stable`; the plan's own
   comment ("two equal reads, reset, one more read") needs 4. The test also checks that 3 frame events were published.
2. `tests/test_app.py::test_events_follow_the_contract_and_are_json` compared exact key sets and exact dicts, so its three
   assertions now include `cells` and `rotate_deg`. The plan expected every earlier test to pass unchanged; the new keys
   are what CONTRACT_CHANGE_P section 1 adds, so the assertions follow the contract.
3. `StorySource` detects a loop restart by whole stories elapsed (`int(t // story_length)`), not by "the index
   dropping": with the one-beat story of `test_story_source_restarts_and_closes` the index never drops.
4. `tests/test_voice_pack.py::test_synthesizer_prefers_the_pack` checks the median level (0.4) and that the returned
   clip equals the packed clip, instead of `pcm.max()` within 0.01 of 0.4. The fake tone has hard edges and the existing
   `robot.reachy.resample` (windowed sinc, zero-padded convolution) rings about 6 percent there (max 0.4236).
   `resample` is unchanged; Piper clips start and end near silence.
5. `FakeMini` in the plan is the existing `StubMini` of `tests/test_robot_reachy.py`. Its `media` default is now a
   sentinel so that `StubMini(media=None)` means no camera and no audio; it gained `get_current_head_pose()` (returns
   `np.eye(4)`); it already counted `exited`; its existing `moves` list is what the plan calls `goto_calls`.
6. In `sim` mode with a `mini`, and in `robot` mode with a lent `mini`, the session imports
   `reachy_mini.utils.create_head_pose` inside a function, as `connect()` does. reachy_mini is not installed in this
   environment, so `test_sim_session_with_a_daemon_uses_its_head` installs the fake SDK module with the existing
   `_fake_sdk` helper of `tests/test_robot_reachy.py` (it takes `monkeypatch`, which the plan's version did not).
7. Additive extras beyond CONTRACT_CHANGE_P, listed at the end of the CONTRACTS.md v3 block: `Merged.close()` (so
   `Session.close()` closes the voice listener inside a `Merged`), `Session.server` and `Session.publisher` (default
   None), `beat_length`, `story_length`, and the module constants of `sim.py` and `pack.py`.
8. Extra tests beyond the plan: AudioStore clipping, `/command` with a non-object JSON body, `/audio` without a store,
   `SimHead.shake`, `HeadGestures.current_head_pose` returning None when the SDK raises, `ReachyRobot` is a
   `HeadGestures`, a missing pack loads as None, tts errors other than FileNotFoundError and ImportError are not
   hidden, two robot-mode session tests (lent mini left open; voice merged after the on-screen queue and closed).
9. The full suite ran after Tasks 1 to 3 (one run, because the baseline run was still going when Tasks 1 and 2 were
   committed), after Task 7 (covering Tasks 4 to 7) and once at the end, not once per task: each run takes 8 to 9
   minutes. Each task's own test file ran green before its commit, and `tests/test_viewer_*.py` and
   `tests/test_robot_probes.py` ran with the tasks that touch them.

## UNVERIFIED marks added

- `jigsaw/sim.py` `SimHead.pose`: "same sign as reachy_mini.utils.create_head_pose(pitch=...); P3 Task 4 compares it
  with the simulated daemon".
- `jigsaw/robot/reachy.py` `HeadGestures.current_head_pose`: "reachy_mini.py:953 get_current_head_pose, row-major 4 x 4,
  safe from a second thread; P4 step 6b".
- `jigsaw/session.py` `_create_head_pose`: the import path `reachy_mini.utils.create_head_pose` (reachy-mini 1.15.0),
  the same one `connect()` already uses.

## Noticed outside these files

- `.gitignore` already ignores everything under `assets/voice/` except README.md and .gitignore (via
  `assets/voice/.gitignore`), so the new root line for `speech_pack.npz` is a second, explicit guard.
- In robot mode, `run_session(stop=...)` closes the source from the watcher thread as S19 asks. The source there is the
  `ReachyRobot`, so if `stop` is set while a sentence plays, `close()` stops the robot's audio and, when the session
  owns the mini (it called `connect`), exits it before the nod that follows; that nod could then raise. With a lent
  mini (`owns_mini=False`, the Reachy Mini app path) the mini stays open. Worth a look in P3 or P4 on the robot.
- The frames in the smoke run arrived about 2.4 per second on this laptop (60 frames in 25 s including three spoken
  sentences): `PieceReader` on a 1280 x 720 frame is the slow part, which S1's pacing allows for.

## Open questions

- Should `run_session` in robot mode close the source only after the app loop has returned (see above)?

## Review findings

The reviewer reported four findings; two were confirmed and fixed, two were not confirmed and were left alone.

| id | confirmed | summary | what happened |
|----|-----------|---------|---------------|
| F1 | yes | `test_stop_event_ends_the_session` set stop 1 s in, during the empty-mat beat, so no sentence was playing | Fixed in `4ec640d`. The test is now `test_stop_event_during_a_sentence_ends_the_session_after_that_sentence_and_its_nod`: an AudioOut wrapper sets stop as the first sentence starts, and the test checks that the sentence played to its end, the nod finished, exactly one Read was announced and the session ended. |
| F2 | yes | the stop watcher closed the source from its own thread while the app could be in `play()` or a nod; in robot mode with an owned mini that cut the sentence and exited the mini under `goto_target` | Fixed in `f6ef1fe`. `run_session` hands `app.run` a wrapper whose `frames()` holds a lock while the app works on each frame; the watcher pushes `"stop"`, then closes the source only once it holds that lock (the app is waiting for a frame) or the app has returned. New test `test_stop_during_a_sentence_on_an_owned_robot_closes_it_only_after_the_sentence_and_the_nod`. This also answers the open question above. |
| F3 | no | `test_looping_story_resets_the_board` calls `on_restart()` by hand, so it checks only the lambda wiring | Not changed (not confirmed by the review). |
| F4 | no | `test_synthesizer_prefers_the_pack` was weakened to a median check because resample rings about 6 percent | Not changed (not confirmed by the review). |

### How each fix was checked

F1, the old timing with the new assertions (scratch script, stop at 1.0 s):

```
{'frames': 6, 'announced': 0, 'started': 0, 'finished': 0}
AssertionError: no sentence was playing when stop was set
```

F1, the new test against a mutant `run_session` that ignores stop (watcher thread not started), then restored:

```
>       assert stop.is_set() and audio.started == audio.finished == 1 and len(nods) == 1
E       assert (True and 20 == 1)
1 failed, 8 deselected in 190.71s (0:03:10)
```

F2, the new test before the fix:

```
E           RuntimeError: goto_target on a closed ReachyMini
1 failed, 9 deselected in 5.99s
```

After the fix, `uv run pytest tests/test_session.py`: `10 passed in 15.15s`; the two stop tests three times in a row:
`2 passed, 8 deselected` each time.

Full suite, `uv run pytest`: `465 passed, 2 skipped in 504.56s (0:08:24)`. `uv run ruff check .`: `All checks passed!`.
The frozen-core `git diff --stat main -- ...` printed nothing.

### Decisions taken without TJ

- Spec S19 says `run_session` "pushes "stop" and closes the source". The fix keeps both, but closes the source only
  between frames (or after the app returns) instead of at once. `run_session`'s signature in CONTRACTS.md is
  unchanged; the docstring says why.
- The F2 test stands in for the robot with `StubMini`/`StubMedia` and `session.connect` patched to return a
  `ReachyRobot` with `owns_mini=True`; its `goto_target` raises once the mini is exited, as the finding describes. It
  has not run against the real robot.
