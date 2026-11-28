# Presentation polish: audit, specs and plans (25 Nov 2026)

Planning only. Nothing in the code was changed. This folder is the whole package: what the audit found, five specs, five implementation plans, and one contract change note. Read this file first, then sign off or correct it before any plan is executed.

Goal in one sentence: on 30 Nov the demo starts with one click, either from Reachy Mini Control or from one file on the laptop, shows a simulation that looks finished when no robot is present, and nothing in it can change a number the paper reports.

## What the audit found

Checked on `main` at `ebb4dfd` (a fresh clone in a clean environment, plus the working folder).

Working today:

- The test suite passes: `403 passed, 3 skipped in 220.81s`. The three skips are the Piper voice file and the live robot tests.
- The core (decoder, reader, renderer, experiments) is merged, reviewed and reproduced. All 13 feature and fix branches are merged into `main`.
- The viewer serves, reconnects and fills the board from a recorded event file.

Broken or weak, with evidence:

| # | Finding | Evidence |
|---|---|---|
| A1 | CI is red on `main`: one lint error | `uv run ruff check .` gives `E501 Line too long (164 > 160)` at `jigsaw/voice/stt.py:40`; the workflow runs `ruff check .` before the tests |
| A2 | The simulation (`run_demo.py --source render`) races and skips pieces | 60 frames ran in 5.4 s, 44 of them dropped, and one of six pieces got a single frame and was never announced. Frames have no pacing, so the quiet period after each sentence eats the next piece |
| A3 | The 3D panel never shows a piece in simulation or replay | `rvec` was null on every frame event: `RenderSource` and `ReplaySource` give `K = None`, so `piece_pose` returns None and the panel says "No piece pose" |
| A4 | The 3D head never moves, in any mode | Nothing in `jigsaw/` or `scripts/` publishes a `head` event; the viewer only listens for one |
| A5 | The 3D panel is a grey ellipsoid and a wireframe | Screenshot of the viewer at 1600 x 900. The field of view is a 70 degree placeholder marked UNVERIFIED; the probe gives fx 667.27 at 1280 px, which is 87.6 degrees |
| A6 | Simulation and replay are silent | `SilentAudio` in `scripts/run_demo.py`; the audio fallback (`scripts/say.py`) has never been run |
| A7 | "Reset board" clears the page but not the app | `POST /reset` only publishes an empty board (HANDOFF_S7 open question); the checklist works around it by restarting the app |
| A8 | The viewer stops when the frames run out | The server is a daemon thread of `run_demo.py`; the page then shows "disconnected, retrying" |
| A9 | Starting the demo takes five manual steps | DEMO_CHECKLIST "Thirty minutes before": stop the conversation app in the dashboard, clear an environment variable, type a long command, open a browser, restart to clear the board |
| A10 | Spoken commands are the only controls and are unmeasured | `tiny.en`, untuned threshold, V8 target never measured (HANDOFF_S4). A noisy room has no fallback |
| A11 | There is no Reachy Mini app | No `reachy_mini_apps` entry point, no `ReachyMiniApp` subclass. Reachy Mini Control cannot list or start the project |
| A12 | The package only works from the repo folder | `patch.PATTERNS`, `server.PICTURE` and `tts.VOICE_DIR` are paths relative to the repo; `jigsaw/viewer/static` is not package data. Fine for an editable install, wrong for a wheel |
| A13 | 21 `UNVERIFIED` marks wait for the robot | Listed in VERIFICATION_REPORT Q8; the Friday runbook clears most of them |
| A14 | Local clutter | 13 stale worktree entries marked prunable, clone folders under `results/_repro/`, untracked `presentation/`, `print/contrado/`, `docs/jigsaw/MEGA_PROMPT.md`, a one-space edit to `LICENSE` |
| A15 | Status tables are stale | `START_HERE.md` and `docs/jigsaw/README.md` still list S2, S4, S6, S7, S8 as "To do" |
| A16 | The paper outline and the runs differ | DECISIONS entry 33 (20,000 reads against 300, 40 pieces against 35). Not a code problem; your decision, and the slides must use the numbers the runs produced |

## How Reachy Mini Control starts apps (what the desktop launch has to satisfy)

Read from the SDK you have installed (reachy-mini 1.15.0) and its docs:

- The daemon finds apps through the Python entry point group `reachy_mini_apps` and starts one as `python -u -m <app>.main`. The app is a `ReachyMiniApp` subclass in `<app>/main.py`, and it is stopped with SIGINT.
- If the class sets `custom_app_url`, Reachy Mini Control opens that page as the app's interface. The URL is read from `main.py` with a regular expression, so it must be a literal string.
- An editable install is supported, so the app can run from a copy of this repo without building a wheel.
- **On the Wireless robot, apps run on the robot's own Raspberry Pi CM4**, in `/venvs/apps_venv`. Today all computation runs on the laptop. Nobody has measured the reader on the CM4. On the laptop one read takes about 0.27 s.
- With a simulated daemon on the laptop (`reachy-mini-daemon --mockup-sim` or `--sim`), Reachy Mini Control connects to it and runs apps on the laptop.

## The approach I chose, and what would change it

1. **One app, three ways to start it, same code path.** A new `jigsaw.session` wires source, gestures, audio and viewer. The laptop launcher and the Reachy Mini app both call it.
2. **Simulation is a first-class mode.** A scripted presenter shows pieces at real-time pace with a synthetic camera matrix, so the 3D view, the board, the voice and the nod all work with no robot. It is labelled SIMULATION on screen, so nobody can mistake it for a robot result.
3. **Launch from Reachy Mini Control works in two settings.** With the simulated daemon it runs on the laptop and is fully testable before Friday. With the real robot it runs on the robot, and that is gated by a benchmark on Friday: at 1.5 reads per second or more it is the main demo path; below that the laptop launcher stays the main path and the app stays as a labelled extra.
4. **The core is frozen.** No plan edits `types`, `patch`, `geometry`, `decode`, `vision`, `render`, `reader`, `pose`, `stable`, `jigsaw/experiment/` or `results/`. Every plan ends by proving that with a diff. The paper's numbers cannot move.
5. **No publishing.** The app is installed from your own folder. Nothing goes to Hugging Face unless you ask.

What would change this: if you want the real robot launch without any on-robot computation, that needs a relay design (robot app streams, laptop computes) that I judged too risky for four days. Say so and I will spec it.

## Files in this folder

| File | What it is |
|---|---|
| `CONTRACT_CHANGE_P.md` | The additive changes to `CONTRACTS.md` that P1 to P3 rely on. CLAUDE.md rule 1 requires this note |
| `specs/P0_baseline.md` | Green CI, clean repo, current status tables |
| `specs/P1_session_sim.md` | Session wiring, scripted simulation, head events, browser audio, on-screen commands, speech pack |
| `specs/P2_viewer.md` | Viewer: robot model, smooth motion, sound, controls, mode badge, turn animation |
| `specs/P3_launch_app.md` | One-click launcher, Reachy Mini app, simulated-daemon check, robot deployment |
| `specs/P4_robot_rehearsal.md` | Friday additions, the go or no-go gate, demo checklist v2, fallbacks |
| `plans/2026-11-25-p0-baseline.md` to `...-p4-robot-rehearsal.md` | One implementation plan per spec, task by task, test first |

## Order and timing

```
Wed 25 / Thu 26   P0  (30 min, on main, first)
Thu 26            P1 and P2 in parallel (two terminals, two worktrees; they share only CONTRACT_CHANGE_P.md)
Thu 26 evening    merge P1 then P2, then P3 (needs P1 merged; the simulated-daemon check needs both)
Fri 27            P4 with the robot: the existing Friday runbook, then the on-robot gate
Sat 28 / Sun 29   buffer, rehearsal, clip, slides
Mon 30            talk
```

P1 and P2 never touch the same file. P2 tests against mocked routes and a recorded event file, so it does not wait for P1.

Worktrees follow the repo's convention: `.worktrees/<name>` (already ignored), one branch per plan, `uv sync --inexact` with the extras the plan names, baseline `uv run pytest` before the first edit.

| Plan | Branch | Worktree | Suggested model |
|---|---|---|---|
| P0 | `main` | none | Sonnet 5.5 |
| P1 | `polish/p1-session-sim` | `.worktrees/p1-session-sim` | Opus 5.5 |
| P2 | `polish/p2-viewer` | `.worktrees/p2-viewer` | Sonnet 5.5 |
| P3 | `polish/p3-launch-app` | `.worktrees/p3-launch-app` | Opus 5.5 |
| P4 | `polish/p4-rehearsal` | none (you and Claude, with the robot) | Opus 5.5 |

Prompt for each terminal (replace `<N>` and the file name):

```
Read CLAUDE.md, docs/jigsaw/polish/CONTRACT_CHANGE_P.md, docs/jigsaw/polish/specs/P<N>_*.md and
docs/jigsaw/polish/plans/2026-11-25-p<N>-*.md. Load karpathy-guidelines, test-driven-development,
verification-before-completion and executing-plans. Create the worktree the plan names, run the
baseline, then execute the plan task by task. Stop and ask if the spec and the code disagree.
```

## Questions for you

Only the first one blocks execution.

1. Is the approach above what you want, in particular item 3 (the real robot launch is gated by Friday's benchmark)?
2. `LICENSE` has an uncommitted one-space change. P0 leaves it alone unless you say commit or discard.
3. DECISIONS entry 33: do the slides follow the runs (n = 300, 35 pieces)? I assumed yes.
