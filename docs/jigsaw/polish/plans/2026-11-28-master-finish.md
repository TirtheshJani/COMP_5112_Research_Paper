# Finish the Reachy Jigsaw: master plan (28 Nov to 1 Dec 2026)

> **For agentic workers:** REQUIRED SUB-SKILLS: `karpathy-guidelines`, `test-driven-development`, `verification-before-completion`, `executing-plans` (or `subagent-driven-development` under Ultracode). Load `systematic-debugging` only when a test fails for a reason you cannot see. Steps use checkbox (`- [ ]`) syntax. This plan orchestrates the five detailed plans in this folder (`2026-11-25-p0` to `p4`); those hold the task-level code and tests and are executed as written unless this file overrides them.

**Goal:** By the talk on Tuesday 1 Dec 2026, TJ starts "Reachy Jigsaw" from Reachy Mini Control (the Reachy Mini desktop app), a page with the camera, the board and the 3D view opens inside it, the robot places cardstock pieces correctly, the physical experiment is measured, and the paper reports the numbers the runs produced.

**Architecture:** One `jigsaw.session` wires source, gestures, audio and viewer. Three starters call it: the Reachy Mini app `apps/reachy_jigsaw` (the main path), `jigsaw-demo` on the laptop, and `Start Jigsaw Demo.cmd`. The core modules and `results/` stay frozen so no reported number can move. The paper is finished last, from committed CSVs only.

**Tech stack:** Python 3.12, uv, pytest, ruff, Flask viewer, viewer-ui (three.js), reachy-mini 1.15.0, LaTeX (`paper/12outline.tex`).

---

## Decisions already made (grilling, 28 Nov)

| # | Decision | Source |
|---|---|---|
| G1 | The Friday 27 Nov robot session did not happen. Runbook steps 1 to 7 are still ahead. | TJ |
| G2 | The talk is 1 Dec. The jigsaw is one part of the whole talk and paper (the tori results are the rest). | TJ |
| G3 | The demo must start from inside Reachy Mini Control and show the GUI with the 3D view there. The laptop launcher is the fallback, not the headline. | TJ |
| G4 | The puzzle is the 35-piece Letter cardstock print (`print/reachy_debruijn_jigsaw.pdf`). Contrado is out of scope. | TJ |
| G5 | The paper follows the runs: n = 300 per condition, 6 x 6 tori with one 3 x 3 window and the single decoder for the dense experiment, 35 pieces. DECISIONS entry 33 is closed this way. | TJ ("do what's recommended") |
| G6 | Execution is in Claude Code on TJ's PC, Opus with Ultracode. | TJ |

## What G3 changes in the 25 Nov package

On the Wireless robot, an app started from Reachy Mini Control runs on the robot's Raspberry Pi CM4, and nobody has measured the reader there (0.27 s per read on the laptop). The 25 Nov plan treated the app as optional behind a gate. G3 makes it the main path, so:

1. **The benchmark moves to the front.** `scripts/bench_reader.py` (P3 Task 5) is written in Phase 0 and run on the robot at the start of the robot session, before anything is built on top of an unknown.
2. **The gate has a third row that still satisfies G3.** See Phase 4. If the CM4 is too slow, the plan does not silently fall back to the laptop file; it stops at decision point D1 and TJ chooses.
3. **Simulation inside Reachy Mini Control is guaranteed regardless.** With `reachy-mini-daemon --mockup-sim` on the laptop, Reachy Mini Control lists and starts the same app and the same page. This is proven by a script (P3 Task 4) before the robot is touched.

### Decision point D1 (only if the CM4 benchmark is below 1.5 reads per second)

Ordered by risk, lowest first. TJ picks; the worker does not.

- **D1a, read fewer frames on the robot.** The session reads every Nth frame so the announce latency stays under 2 s. Adapter-level, no core change. Use if the benchmark is 0.8 to 1.5.
- **D1b, relay.** The app on the robot streams JPEG frames to a compute process on the laptop and serves the same page. Needs a new spec (about half a day) and a second thing running on the laptop. Use only if the benchmark is below 0.8 and TJ insists on the real robot launching from the app.
- **D1c, split the story.** Reachy Mini Control starts the app in simulation (guaranteed), and the live robot part is started with `Start Jigsaw Demo.cmd`. Zero new code.

## Hard rules (unchanged, repeated because workers start cold)

- CLAUDE.md applies in full. No em dashes. Never tune a threshold to remove a wrong read (rule 5): save the frame, stop, report.
- Frozen: `jigsaw/types.py`, `patch.py`, `geometry.py`, `decode.py`, `vision.py`, `render.py`, `reader.py`, `pose.py`, `stable.py`, `jigsaw/experiment/`, `results/sim_*.csv`, `results/sim_summary.md`, `results/fig_*.pdf`. Every phase ends with `git diff --stat ebb4dfd -- <those paths>` printing nothing.
- A phase is done only when its "Verify" command has been run and its real output pasted into the handoff note.
- Test reruns: while fixing, rerun only what failed. The full suite runs once per finished task.

## Two lanes

The robot session needs TJ's hands for about three hours and uses scripts that already exist. The build needs no robot. They run at the same time in two Claude Code terminals.

| Lane | Terminal | Where | Who |
|---|---|---|---|
| **B (build)** | Opus, Ultracode on | worktrees under `.worktrees/` | agents, unattended |
| **R (robot)** | Opus, Ultracode off | `main` | TJ and Claude, step by step |

Lane R commits small fixes on `main` (UNVERIFIED marks, `SETTLE_S`, possibly the turn sentences). Lane B branches rebase onto `main` before each merge. The files both lanes can touch are `jigsaw/robot/reachy.py`, `jigsaw/app.py` and `jigsaw/voice/phrases.py`; on a conflict, lane R's measured value wins and lane B's structure wins.

## Timeline (America/Toronto)

```
Sat 28, afternoon   Phase 0 (30 min). Then lane B starts Phase 1. TJ cuts the pieces, finds the green card.
Sat 28, evening     Lane R: Phase 2 steps R0 to R7 (about 3 h). Lane B: Phase 1 finishes, Phase 3 starts.
Sat 28, overnight   Clean-clone reproduction (50 min, unattended, laptop otherwise idle).
Sun 29, morning     Merge. Phase 3 proof against the simulated daemon. TJ does the click-through once.
Sun 29, midday      Phase 4 with the robot: deploy, gate, five pieces from Reachy Mini Control, clips, tag.
Sun 29, afternoon   Phase 5: paper experiments section and the number trace.
Mon 30              Phase 5: rest of the paper. Phase 6: slides. Rehearsal on the room's network.
Tue 1 Dec           Talk. Nothing is updated after the tag.
```

If Saturday evening is not possible for lane R, it moves to Sunday morning and Phase 4 follows it directly; Phase 5 then starts Sunday evening. That is the last workable slot.

---

## Phase 0: green baseline and the benchmark script (30 minutes, `main`)

**Executes:** `plans/2026-11-25-p0-baseline.md` Tasks 1 to 5, plus P3 Task 5's `scripts/bench_reader.py` pulled forward.

- [ ] **0.1** Run P0 Tasks 1 to 5 as written (lint fix at `jigsaw/voice/stt.py:40`, commit the polish package and `MEGA_PROMPT.md`, prune the 13 worktrees, status tables, baseline).
- [ ] **0.2** Commit the `LICENSE` edit (it adds TJ's copyright line; TJ approved by choosing this plan) and `presentation/`, `print/contrado/`.
- [ ] **0.3** Fetch the Contrado branch so the clone is complete, without merging it: `git fetch origin feat/contrado-edition`. It stays unmerged (G4).
- [ ] **0.4** Write `scripts/bench_reader.py` and its test exactly as P3 Task 5 gives them. It imports only `jigsaw`.
- [ ] **0.5** Append G1 to G6 and this file's name to `docs/jigsaw/handoff/DECISIONS.md` as entry 37.

**Verify:**
```
uv run ruff check . && uv run pytest
uv run python scripts/bench_reader.py --frames 20 --seed 0
git status --short
```
Expected: ruff clean, `0 failed` (the 25 Nov count was 403 passed, 3 skipped, plus the new benchmark test), the benchmark prints reads per second near 3.7 on the laptop with 20 of 20 correct, and `git status` prints nothing.

## Phase 1: session, simulation and viewer (lane B, two worktrees in parallel)

**Executes:** `plans/2026-11-25-p1-session-sim.md` (branch `polish/p1-session-sim`) and `plans/2026-11-25-p2-viewer.md` (branch `polish/p2-viewer`). They share no file; P2 tests against mocked routes.

- [ ] **1.1** P1 Tasks 1 to 8 in `.worktrees/p1-session-sim`.
- [ ] **1.2** P2 Tasks 1 to 6 in `.worktrees/p2-viewer`, at the same time.
- [ ] **1.3** One reviewer agent per branch against the plan's "Review Focus" list; a fixer on the same branch for confirmed findings only.
- [ ] **1.4** Rebase each on `main`, merge P1 then P2, full suite once.

**Verify:**
```
uv run pytest && uv run ruff check .
uv run python -c "from jigsaw.session import open_session, run_session; s = open_session('sim', loop=False); print(run_session(s, max_frames=400)); s.close()"
git diff --stat ebb4dfd -- jigsaw/types.py jigsaw/patch.py jigsaw/geometry.py jigsaw/decode.py jigsaw/vision.py jigsaw/render.py jigsaw/reader.py jigsaw/pose.py jigsaw/stable.py jigsaw/experiment results/sim_puzzle.csv results/sim_dense.csv results/sim_summary.md
```
Expected: `0 failed`; the session summary shows every scripted piece announced and none skipped (this is audit finding A2); the diff prints nothing. Note: `stable.py` gained nothing in P1; if the diff lists it, stop.

## Phase 2: robot session with the cardstock puzzle (lane R, about 3 hours, TJ present)

**Executes:** `docs/jigsaw/FRIDAY_RUNBOOK.md` steps 1 to 7 unchanged, with one step added in front. Stop rules 1 to 3 of the runbook apply.

Bring: the 35 cut cardstock pieces, a green card about 15 cm square, something plainly red, a tape measure, a phone.

- [ ] **R0 (new, 20 minutes): benchmark on the robot.** Copy the repo to the robot and run the reader there. This needs only Phase 0.
  ```
  ssh pollen@10.0.0.100 "mkdir -p ~/jigsaw_bench"
  scp -r jigsaw scripts pyproject.toml assets pollen@10.0.0.100:~/jigsaw_bench/
  ssh pollen@10.0.0.100 "cd ~/jigsaw_bench && /venvs/apps_venv/bin/pip install -e . && /venvs/apps_venv/bin/python scripts/bench_reader.py --frames 20 --seed 0"
  ```
  The user name, the venv path and whether `pip install -e .` works there are UNVERIFIED (from the SDK docs); if any differs, record what worked. Write the reads per second and the correct count in DECISIONS entry 38. **1.5 or more: continue. Below 1.5: tell TJ at once and open decision point D1; lane B keeps building meanwhile.**
- [ ] **R1 to R7:** runbook steps 1 (status, red object, nod), 2 (live tests), 3 (settling time), 4 (focus distance), 5 (turn sentences, A13), 6 (five-piece dry run), 7 (capture dry run, full capture of 35 pieces x 8 angles x 5 frames, decode). Fill in every "Outcome" line.
- [ ] **R8:** runbook step 9: force-add the evidence, fill "Physical results" in `VERIFICATION_REPORT.md` from `results/physical.csv` and `results/physical_summary.md` (exact counts, Wilson intervals, only what the CSV supports), review, commit, push.
- [ ] **R9 (overnight, unattended):** `unset SSL_CERT_FILE && uv run python scripts/reproduce_all.py --workers 6` with other programs closed. Closes S8 Q1 and Q2.

**Verify:** `results/physical.csv` has 1,400 rows; `uv run python scripts/decode_physical.py` exited 0 (exit 2 means a wrong frame: stop rule 1, nothing else proceeds); `results/_repro/report.md` says `Result: PASS`.

If the cardstock reads poorly (curl, glare, low contrast), that is a result, not a bug: report the rejection rate. The only allowed remedies are physical (distance from step 4, light, a flat backing card).

## Phase 3: launcher and the Reachy Mini app (lane B, after Phase 1 is merged)

**Executes:** `plans/2026-11-25-p3-launch-app.md` Tasks 1 to 4 and 6 (Task 5's benchmark is already done; its `DEPLOY_ROBOT.md` is written here using what R0 learned).

- [ ] **3.1** P3 Tasks 1 to 3: `jigsaw/launch.py`, `jigsaw-demo`, `Start Jigsaw Demo.cmd`, `apps/reachy_jigsaw/` with `custom_app_url = "http://0.0.0.0:8042"`.
- [ ] **3.2** P3 Task 4: `scripts/check_app_sim.py` against `reachy-mini-daemon --mockup-sim --no-media`.
- [ ] **3.3** `docs/jigsaw/polish/DEPLOY_ROBOT.md` with the commands R0 proved, plus the app install and the speech pack copy.
- [ ] **3.4** P3 Task 6: how-to, frozen-core proof, handoff, merge.
- [ ] **3.5 (TJ, 5 minutes):** start the simulated daemon, open Reachy Mini Control, connect to it, Applications, Reachy Jigsaw, Start. The page opens inside the app with the SIMULATION badge, the board fills, the 3D head nods, sound plays after one click on the page.

**Verify:**
```
uv run python scripts/check_app_sim.py
uv run pytest && uv run ruff check .
```
Expected: `PASS` (first event is `mode` with source `sim`; an `announce` and a `head` event within 60 s; app slot free within 10 s after stop), `0 failed`, and TJ confirms 3.5 by eye.

## Phase 4: the app on the real robot, rehearsal, freeze (TJ present, about 90 minutes)

**Executes:** `plans/2026-11-25-p4-robot-rehearsal.md` Tasks 2 to 5 (Task 1's runbook edits are superseded by this file).

- [ ] **4.1** Deploy with `DEPLOY_ROBOT.md`. Start Reachy Jigsaw from Reachy Mini Control connected to the real robot. Present five pieces at five different turns over the green card.
- [ ] **4.2** Checks from P4 spec R2: the app slot is freed without the dashboard, the 3D head nods the same way the robot nods, the on-screen buttons work while the robot speaks.
- [ ] **4.3** Gate, logged in DECISIONS entry 39:

  | Result | Main path on 1 Dec |
  |---|---|
  | 5 of 5 correct, each announced within 3 s of holding still | Reachy Mini Control, real robot |
  | Correct but slower, or D1a was applied | Reachy Mini Control, real robot, with the pace rehearsed |
  | Install failure or D1c chosen | Reachy Mini Control in simulation, then `Start Jigsaw Demo.cmd` for the robot |
  | Any wrong announcement | Stop. Finding under rule 5. No live robot demo until it is explained |

- [ ] **4.4** Demo checklist v2 (P4 Task 4) with the fallback ladder, each rung one action: (1) the main path, (2) the other starter, (3) simulation, (4) the recorded clip.
- [ ] **4.5** Two 60 s recordings: the robot demo by phone, the simulation screen with sound.
- [ ] **4.6** UNVERIFIED sweep (P4 Task 5), then tag and push: `git tag demo-2026-12-01 && git push origin main --tags`.

**Verify:** the checklist has been walked once with every line ticked or annotated; both clips play on the laptop; `git describe --tags` prints `demo-2026-12-01`.

## Phase 5: the paper (starts when `results/physical.csv` is committed)

Source: `paper/12outline.tex` (740 lines, 13 `\todo` marks at lines 98, 176, 249, 436, 445, 453, 466, 475, 562, 641, 656, 689, 738). The tori material already exists in `COMP5112_context_pack/context_pack/07_paper_draft3.md`, `06_results.md` and `12_numbers.md`; the jigsaw numbers are in `results/sim_summary.md`, `results/physical_summary.md` and `VERIFICATION_REPORT.md`. Skills: `scientific-writing`, `avoid-ai-writing`, `citation-check`. Work on branch `paper/final`.

Rules for this phase: every number in the text is copied from a committed file and listed in a trace table; no citation is added that is not already in `refs.bib` or supplied by TJ as a Google Scholar export (course rule); no claim goes beyond what DECISIONS entries 11, 19, 20 and 34 allow.

- [ ] **5.1 Inventory (30 minutes).** For each `\todo`, write in `paper/FINISH_NOTES.md` where its content comes from (file and section) or "needs TJ". List every citation the todos ask for and whether a key already exists in `refs.bib`. Give TJ one list of the Scholar exports still needed (expected: Wilson score interval, a SAT solver, jigsaw solvers, thresholding, homography, pose estimation, speech recognition).
- [ ] **5.2 Experiments section to match the runs (G5).** Rewrite Table `tab:experiments`, the design paragraphs and prediction 2 (`12outline.tex:595-641`): n = 300 per condition; 72 rendered conditions, two patterns, two decoders; dense tori 6 x 6 with one 3 x 3 window, the single decoder, a forced-one-cell arm and five noise levels (0.01 to 0.2); robot 35 pieces, 8 angles, 5 frames each, `PieceReader` only. State that the four-window half of prediction 2 was not run.
- [ ] **5.3 Results.** Replace "Preliminary Results" with the three experiments. Simulation numbers verbatim from `sim_summary.md` (0 of 21,436 for each decoder on the strong pattern; 67 of 300 against 0 of 300 in the forced arm; exhaustive 296 of 1,296 against 0 of 1,296; 0 of 21,600 per pattern and decoder). State that the rendered puzzle cannot separate the patterns and that the dense arms carry prediction 1. Physical numbers from `physical_summary.md`, with prediction 4 answered as the Wilson comparison says, whichever way it falls. Include `fig_puzzle.pdf` and `fig_dense.pdf`.
- [ ] **5.4 Number trace.** Write `scripts/check_paper_numbers.py`: it reads `paper/number_trace.csv` (columns `tex_line, value, source_file, source_filter`) and fails if a value is not found in its source or not found on its tex line. Test first, with one deliberately wrong row.
- [ ] **5.5 Reading system and threats.** Update "Reading System" (`:548`) to the system that was built (green mat, 1280 x 720, measured distance from runbook step 4, local speech) and "Threats to Validity" with one robot, one room, cardstock, hand positioning, and the unverified 720p K correction (nothing reported relies on it).
- [ ] **5.6 The tori sections.** Fill lines 436 to 475 and 689 from draft 3 and the results files, applying the 11 sentence fixes in `context_pack/11_open_items_and_fixes.md`. Proof text is ported, not re-derived; anything that does not port cleanly is listed for TJ instead of being rewritten.
- [ ] **5.7 Introduction answer and final remarks.** Line 176 (the answer to the reader question) and the summary, written after 5.3 so they say only what was measured.
- [ ] **5.8 Programs appendix** (line 738): the two decoders with `minted`, taken from `jigsaw/decode.py` unchanged.
- [ ] **5.9 Build and checks.**
  ```
  cd paper && latexmk -pdf -shell-escape 12outline.tex
  grep -c '\\todo{' 12outline.tex
  grep -n -- '---' 12outline.tex
  uv run python scripts/check_paper_numbers.py
  ```
  Expected: a PDF with no undefined references or citations in the log; the todo count is 1 (the macro definition) or only items marked "needs TJ"; no em dashes; the trace passes. Then `citation-check` over `refs.bib`.
- [ ] **5.10 TJ's own items** (cannot be delegated): the AI-use statement, the data statement, the four Assignment 3 summaries, the author line. The worker leaves clearly marked places for them and does not write them.

## Phase 6: slides and rehearsal (Monday)

- [ ] **6.1** Update slides 2 to 4 of the animation deck ("expected result" becomes the measured result) by editing `presentation/animation_build/slides.py`, rebuilding, and updating the Google Slides copy in place so the link and animations survive.
- [ ] **6.2** Evening before: on the room's network or a travel router, run the checklist once from a cold start. Laptop audio to the right output. One click on the page for sound.
- [ ] **6.3** Nothing after the tag. If something breaks on the day, go down the ladder; do not fix.

---

## Ultracode prompt for lane B (paste into Claude Code in the repo folder, Opus)

```
ultracode. Read CLAUDE.md, docs/jigsaw/polish/plans/2026-11-28-master-finish.md,
docs/jigsaw/polish/CONTRACT_CHANGE_P.md and the P0 to P3 specs and plans it names.
Load karpathy-guidelines, test-driven-development, verification-before-completion.

Run Phase 0 yourself on main and show me its Verify output. Then run a workflow:
Phase 1 as two parallel pipelines (P1 in .worktrees/p1-session-sim, P2 in
.worktrees/p2-viewer), each implement, then review against the plan's Review Focus,
then fix confirmed findings only. Merge P1 then P2 after rebasing on main. Then
Phase 3 in .worktrees/p3-launch-app the same way. Keep it under 10 agents.

Stop and ask me if a spec and the code disagree, if the frozen-core diff is not
empty, or if any Verify command does not give the expected output. Do not touch
Phase 2, 4, 5 or 6: those need me. Never claim a phase is done without pasting
the real output of its Verify block.
```

## Prompt for lane R (second terminal, Opus, no Ultracode)

```
Read CLAUDE.md and docs/jigsaw/polish/plans/2026-11-28-master-finish.md, Phase 2,
and docs/jigsaw/FRIDAY_RUNBOOK.md. I have the robot, the 35 cardstock pieces and the
green card here. Walk me through R0 then runbook steps 1 to 7 one step at a time:
say what to do and what to watch, wait for me, write the Outcome line, commit, then
the next step. Apply the stop rules. Work on main only.
```

## Open questions (do not block Phase 0 to 3)

1. When is the paper due: with the talk on 1 Dec, or later? If later, Phase 5.6 to 5.8 move after the talk and Monday goes to rehearsal.
2. Are the 35 pieces cut, and is there a green card? Lane R cannot start without both.
3. Voice commands in the room: the buttons are the reliable control. Voice input stays off unless runbook step 6 measures nine of ten.

## Self-review against the specs (done 28 Nov)

- Audit findings A1 to A16: A1, A14, A15 in Phase 0; A2 to A8, A10 in Phase 1; A9, A11, A12 in Phase 3; A13 in Phases 2 and 4; A16 closed by G5 and Phase 5.2.
- G3 is covered three ways: scripted proof (3.2), TJ's click-through (3.5), the real robot gate (4.3) with D1 when the CM4 is slow.
- Names used here match CONTRACT_CHANGE_P.md: `open_session`, `run_session`, `pick_mode`, `bench_reader.py`, `check_app_sim.py`, port 8042, `mode` and `head` events.
- Known gaps, stated and not hidden: the ssh user and venv path in R0 are unverified; the relay (D1b) has no spec; Phase 5.6 depends on how cleanly draft 3 ports and may hand items back to TJ.
