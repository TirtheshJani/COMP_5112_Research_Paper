# P4 Robot Session and Rehearsal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to work through this plan with TJ step by step. Steps use checkbox (`- [ ]`) syntax for tracking. This plan needs the robot, the printed puzzle and TJ in the room; Claude says what to do and what to watch, TJ does it, and the outcome is written down before the next step.

**Goal:** Clear what only the robot can settle, decide by measurement whether Reachy Mini Control starts the real demo, and leave a rehearsed checklist with a one-action fallback at every level.

**Architecture:** The existing `docs/jigsaw/FRIDAY_RUNBOOK.md` stays the backbone and runs first. This plan adds two short steps to it, replaces the demo checklist, and freezes the result with a tag.

**Tech Stack:** The robot, `jigsaw-demo`, Reachy Mini Control, ssh, a phone camera, a screen recorder.

**Spec:** `docs/jigsaw/polish/specs/P4_robot_rehearsal.md`

## Global Constraints

- The stop rules of `FRIDAY_RUNBOOK.md` apply to every step here: a wrong row, column or turn stops everything, the frame is saved under `results/findings/`, and no threshold is changed (CLAUDE.md rule 5).
- Paper first: runbook steps 1 to 7 are done before step 8b of this plan starts.
- Nothing is installed on the robot before step 8b, and `DEPLOY_ROBOT.md`'s last command can undo it.
- An `UNVERIFIED` mark is removed only in the commit that adds the evidence file under `results/probes/` (rule 8).
- Branch `polish/p4-rehearsal` for the document edits; evidence is force-added by exact path (`results/` is git-ignored).
- No em dashes.

## Review Focus

1. Room network differs from home. Pinned by Task 4, the "evening before" line that runs `jigsaw-demo --host <IP>` on that network.
2. Laptop sound goes to the wrong output. Pinned by Task 4, the sound check line.
3. Browser sound needs a click. Pinned by Task 4, "click the page once".
4. Both starters running at once. Pinned by Task 2 step 4, which tries it on purpose and records what the second one says.
5. A stray key press in the browser. Pinned by Task 4, the note on W, A, N, R.

---

### Task 1: Runbook edits before the session (no robot)

**Files:**
- Modify: `docs/jigsaw/FRIDAY_RUNBOOK.md`

- [ ] **Step 1:** Under steps 5, 6 and 8, after each `scripts/run_demo.py --source robot ...` command, add: "Same loop with the new viewer and buttons: `uv run jigsaw-demo --mode robot --host 10.0.0.100` (add `--voice-in` to test spoken commands). Use `run_demo.py` if anything about the launcher misbehaves; the paper's capture in step 7 does not depend on either."
- [ ] **Step 2:** Insert "Step 6b: what the polish needs (15 minutes)" after step 6, with these four checks, each with a "See", a "Pass" and an "Outcome:" line:
  1. **App slot.** Start the conversation app in the dashboard, then run `uv run jigsaw-demo --host 10.0.0.100`. See: `stopping the running app: ...`, then the viewer with the LIVE ROBOT badge. Also note what the head does when the app is stopped (stays up, or goes to rest). Pass: frames arrive without touching the dashboard. Then remove the two `UNVERIFIED` marks in `jigsaw/launch.py`. If the head goes to rest and reading suffers, record it and use `--keep-app` with the manual stop instead.
  2. **Head in the 3D view.** Present a piece. See: the 3D head nods when the robot nods, down when it goes down. Pass: same direction. If mirrored, the fix is the sign in `viewer-ui/src/scene.ts headToScene` plus its unit test and a rebuild; do it after the session, not during. Then remove the `UNVERIFIED` mark there and on `current_head_pose` in `jigsaw/robot/reachy.py`.
  3. **Second thread.** During five announcements watch and listen. Pass: no stutter in the nod, no gap in the speech, no `head pose unavailable` warning in the terminal.
  4. **Buttons while speaking.** Click "Say it again" during a sentence, and "Reset board" after two pieces. Pass: the repeat comes after the sentence ends; the board clears and the next piece is announced.
- [ ] **Step 3:** Insert "Step 8b: the on-robot app (30 minutes)" after step 8, pointing to Task 2 of this plan and to `docs/jigsaw/polish/DEPLOY_ROBOT.md`.
- [ ] **Step 4:** `git add docs/jigsaw/FRIDAY_RUNBOOK.md && git commit -m "docs(P4): runbook steps 6b and 8b"`

### Task 2: The on-robot gate (with the robot, after runbook step 8)

- [ ] **Step 1: Deploy.** Run the first four commands of `DEPLOY_ROBOT.md`. Expected: the import check prints an OpenCV version. Record the install time and any workaround used.
- [ ] **Step 2: Benchmark.** Run the benchmark command. Expected output shape: `20 frames, 20 correct, <s> s, <x> reads per second`. Save it: `... | tee results/probes/bench_cm4.txt`. A count below 20 correct is a finding: stop (rule 5).
- [ ] **Step 3: Start from Reachy Mini Control.** Close the laptop launcher. In Reachy Mini Control: Applications, Reachy Jigsaw, Start. See: the viewer page opens in the app (or open `http://<IP>:8042`), badge LIVE ROBOT. Present the five checklist pieces. Record per piece: seconds from holding it still to the first word, and whether the sentence was correct.
- [ ] **Step 4: Both at once.** With the app running, run `uv run jigsaw-demo --host <IP> --keep-app` on the laptop. Record what it prints and whether the app on the robot is disturbed. Stop the laptop one. Then stop the app from Reachy Mini Control and time how long the stop takes.
- [ ] **Step 5: Decide** with the table in spec R3, and write a new entry in `docs/jigsaw/handoff/DECISIONS.md`: the benchmark line, the five timings, the decision, who made it. If the decision is "laptop launcher only", run the removal command from `DEPLOY_ROBOT.md` now.
- [ ] **Step 6:** `git add -f results/probes/bench_cm4.txt && git add docs/jigsaw/handoff/DECISIONS.md docs/jigsaw/FRIDAY_RUNBOOK.md && git commit -m "docs(P4): on-robot gate result and decision"`

### Task 3: Recordings

- [ ] **Step 1:** Robot clip: runbook step 8 as written (60 s, phone, a person presenting pieces, the viewer on screen), using the main path chosen in Task 2.
- [ ] **Step 2:** Simulation clip: run `Start Jigsaw Demo.cmd --mode sim`, click the page once for sound, record 60 s of the screen with system audio (Windows: Win+Alt+R in the Xbox Game Bar), covering at least the first four beats including the thumb. Play both clips back once with sound.
- [ ] **Step 3:** Copy both to `C:\Users\TJ\Documents\GitHub\COMP_5112_Research_Paper\results\clips\` (git-ignored) and to a USB stick. Note the two file names in the checklist (Task 4).

### Task 4: Demo checklist v2

**Files:**
- Modify: `docs/jigsaw/DEMO_CHECKLIST.md` (rewrite; keep the five-piece table and the "After" section)

- [ ] **Step 1:** Rewrite with these sections and exactly these lines, filling `<main>` and `<other>` from Task 2's decision (`Reachy Mini Control: Applications, Reachy Jigsaw, Start` or `double-click Start Jigsaw Demo.cmd`):
  - **The evening before:** charge the robot; join the room's network or the travel router and write down `<IP>`; run `uv run jigsaw-demo --host <IP>` there once and see LIVE ROBOT; update nothing after the tag `demo-2026-11-30`; play both clips once with sound through the room's speakers or the laptop's; run `Start Jigsaw Demo.cmd --mode sim`, click the page, and confirm the sentence is heard from where the audience sits; pack the five pieces, the spare, the green card, the USB stick.
  - **Thirty minutes before:** robot on; `<main>`; projector shows the page; click the page once; hold the spare piece: sentence, nod, green outline; press "Reset board" so the talk starts empty. (No dashboard step, no restart: the launcher frees the app slot and reset reaches the app.)
  - **During:** the five-piece table, unchanged. One line on keys: W, A, N, R work in the page; R clears the board.
  - **If something fails, in this order, one action each:** (1) `<other>`; (2) `Start Jigsaw Demo.cmd --mode sim` and say "this is the simulation of the same reader", the badge says SIMULATION; (3) play the robot clip `<file>`; (4) play the simulation clip `<file>`.
  - **If only the sound fails:** the sentence is on screen in large type; read it aloud.
  - **After:** unchanged, plus "stop the app in Reachy Mini Control" if that was the main path.
- [ ] **Step 2: Rehearse.** Walk through the whole checklist once with the robot, including each of the four fallbacks, ticking or annotating every line. Time the talk's demo section. Expected: every line ticked or annotated, no wrong announcement.
- [ ] **Step 3:** `git add docs/jigsaw/DEMO_CHECKLIST.md && git commit -m "docs(P4): demo checklist v2, rehearsed"`

### Task 5: UNVERIFIED sweep, report, tag

**Files:**
- Modify: files that hold cleared marks; `docs/jigsaw/VERIFICATION_REPORT.md` ("Physical results" and Q8); `agents.local.md`
- Create: `docs/jigsaw/handoff/HANDOFF_P4.md`

- [ ] **Step 1:** Runbook step 9 as written (commit the evidence, fill in "Physical results").
- [ ] **Step 2:** Run `grep -rn "UNVERIFIED" jigsaw scripts viewer-ui/src apps`. For each line: if this session produced its evidence, delete the mark in the commit that adds the evidence; otherwise list it in the handoff with what would clear it. Expected remaining after a full session: the 720p K correction (`reachy.py`, no probe exists) and anything a failed step left.
- [ ] **Step 3:** Run `uv run pytest`, `uv run ruff check .`, and the frozen-core diff against the commit before P1: `git diff --stat ebb4dfd -- jigsaw/types.py jigsaw/patch.py jigsaw/geometry.py jigsaw/decode.py jigsaw/vision.py jigsaw/render.py jigsaw/reader.py jigsaw/pose.py jigsaw/stable.py jigsaw/experiment results/sim_puzzle.csv results/sim_dense.csv results/sim_summary.md`. Expected: all tests pass, ruff clean, and the diff prints nothing. If runbook step 5 required swapping the turn sentences, `jigsaw/voice/phrases.py` changed in one commit with `TURN_ROTATE_DEG`, and `tests/test_voice_phrases.py` still passes; that file is not in the frozen list.
- [ ] **Step 4:** Write the handoff: outcomes of 6b and 8b, the decision, clip names, remaining marks, the rehearsal's timing. Merge `polish/p4-rehearsal` into `main`, then `git tag -a demo-2026-11-30 -m "Rehearsed demo state" && git push origin main demo-2026-11-30`.
- [ ] **Step 5:** Give TJ a ten-line summary: physical numbers, the gate decision, the main path, the fallback ladder, what remains unverified, and anything that contradicts the paper's predictions.
