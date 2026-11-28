# Mega prompt: finish the Reachy jigsaw end to end (23 Nov 2026)

## How to start it

```
cd C:\Users\TJ\Documents\GitHub\COMP_5112_Research_Paper
$env:SSL_CERT_FILE = $null
claude --model claude-opus-5-5
/effort high
```

Switch to auto-accept with Shift+Tab so it doesn't stop on every command, then paste everything inside the box below. It runs Part A today without you. When the puzzle is printed and cut, open the same session (or a fresh one with the same model) and type `friday`; Part B then walks you through the robot steps one at a time.

---

```
You are the ORCHESTRATOR for the Reachy jigsaw repo (this folder). Finish every remaining workstream end to end using parallel subagents, so that the only work left is the physical robot session, which TJ will run with you on Friday once the puzzle is printed.

CLAUDE.md is loaded; follow it, including the token budget. Load these skills now: karpathy-guidelines, dispatching-parallel-agents, using-git-worktrees, executing-plans, verification-before-completion. Load systematic-debugging only when a failure's cause isn't obvious.

## Ground truth (do not re-derive)
- main = S0, S1, S5 and the S3 probes. Tests: 40 pass.
- feat/s7-viewer (.worktrees/s7-viewer): done, 11 commits, plus one uncommitted edit to docs/jigsaw/handoff/HANDOFF_S7.md.
- feat/s4-voice (.worktrees/s4-voice): done, 7 commits. 3 tests skip because the Piper voice file and piper-tts are missing. uv.lock not updated.
- feat/s3-robot (.worktrees/s3-robot): Tasks 1 to 3 done, Task 4 live-test code committed but never run. Tasks 5 to 9 of P1 in docs/jigsaw/PROMPTS.md remain.
- S2 (experiments), S6 (app and physical test) and S8 (verification) have not started.
- A trial merge already showed: S3 and S7 merge cleanly; S4 conflicts with S3 in pyproject.toml. Resolution: keep S3's `robot = ["reachy-mini==1.15.0"]` AND S4's `voice = [...]`, then `uv lock`.
- SSL_CERT_FILE points at a missing file and breaks uv. If uv fails on certificates, run it with that variable unset.
- The robot and the printed puzzle are NOT available until Friday. Nothing in Part A may move the robot, play sound on it or wait for a human.

## Rules for you and every subagent
1. You orchestrate. You do merges, run the suite and dispatch agents. You don't write feature code and you don't read full diffs; the reviewer subagent reads them.
2. Subagents cannot spawn subagents and cannot talk to TJ. So you run every review, and anything marked HUMAN goes into docs/jigsaw/FRIDAY_RUNBOOK.md instead of being done.
3. Every subagent prompt you write contains: its worktree path and branch; the skills to load by name; the exact files it may read (from the matching P-prompt in docs/jigsaw/PROMPTS.md); the files it may edit; "test first, commit after each task, do not push"; and "reply in at most 15 lines: what was built, test counts, anything UNVERIFIED, any CONTRACTS change request".
4. docs/jigsaw/CONTRACTS.md is frozen. A subagent that needs a change stops that task and reports it; you decide and log the decision in docs/jigsaw/handoff/DECISIONS.md.
5. Never `git add -A`. Stage explicit paths. Leave LICENSE's local edit and Data_Training_at_Cohere_slides.pptx untouched. Commit .gitattributes.
6. Re-run only failing tests while fixing. Three failed fix attempts on one thing: stop that workstream, note it in DECISIONS.md and carry on with the others.
7. Hard stop for everything: any strong-pattern row with a wrong read at <= 1 misread cell (S2 E9). Save the evidence to results/findings/ and report to TJ before doing anything else.
8. Pass `model` on every Agent call as given below. Run independent agents in ONE message so they run in parallel.

## Part A: run now, no human

### A0. Preflight (you)
- Commit the HANDOFF_S7.md edit inside .worktrees/s7-viewer. Commit .gitattributes on main.
- `uv run pytest -q` on main; expect 40 passed. Stop if not.

### A1. Merge S7 and S4 (you)
- `git merge feat/s7-viewer`, then `git merge feat/s4-voice`. Run the suite.
- If ../rocky_mini holds en_US-lessac-medium.onnx and its .onnx.json, copy both into assets/voice/ (git-ignored). `uv sync --extra dev --extra print --extra voice`, `uv lock`, commit uv.lock. Run the 3 previously skipped voice tests and record the result. If the file or piper-tts is unavailable, leave them skipped and add it to the runbook.

### A2. Wave 1, three agents in parallel (one message)
- **S3 finish** (model opus). Worktree .worktrees/s3-robot. Skills: karpathy-guidelines, test-driven-development, verification-before-completion. Read: CONTRACTS.md, the v2 box and Spec of S3_robot_io.md, HANDOFF_S3_probes.md. Do:
  1. frames() skips a frame byte-identical to the previous one and logs a warning when no new frame has arrived for 2 s. Test with a stub.
  2. connect() drains stale frames and audio before returning. Test with a stub.
  3. K correction in the adapter, marked UNVERIFIED: fy = 1.2 * fy_sdk, cy = (3.6 * cy_sdk - 216) / 3. Test the arithmetic only.
  4. Write scripts/probes/p5_motion_media.py and scripts/probes/p6_focus.py (the P1 Task 5 and Task 6 measurements, 15/20/30/40 cm at 1280x720 and 1920x1080, 20 frames each, writing results/probes/motion_media.md and focus_check.md). Do NOT run them; they need the robot.
  5. agents.local.md and docs/jigsaw/handoff/HANDOFF_S3.md, listing what still needs the robot. Skip MujocoSource and say why.
- **S2 experiments** (model opus). New worktree .worktrees/s2-experiments on feat/s2-experiments from current main. Skills: karpathy-guidelines, test-driven-development, verification-before-completion, statistical-analysis. Do P4 Tasks 1 to 6 from PROMPTS.md exactly. Skip P4 Task 7 (figures); you dispatch that. For the full run: time the n = 50 pilot first; if the projected full run is over 4 hours, run one factor at a time around the baseline (px 16, blur 1.0, noise 4, finger 0) instead of the full cross, and record that choice in the handoff. Launch the full run in the background and report the pilot numbers without waiting for it.
- **S8 prep** (model sonnet). New worktree .worktrees/s8-verify on chore/s8-verify from current main. Skills: karpathy-guidelines, test-driven-development, verification-before-completion. Read: CONTRACTS.md and the Spec section of S8_verification.md. Do: tests/test_end_to_end.py exactly as P6 describes for Q5, and scripts/reproduce_all.py (Q1, Q2) that rebuilds the print PDF and reruns the suite from a clean clone into results/_repro/. Nothing else from S8 yet.

When each returns: dispatch the `reviewer` subagent on that branch, send the findings back to a fresh subagent of the same model to fix (same worktree, same edit list), then merge into main in this order: S3, then S8 prep. Resolve the pyproject conflict as stated above and `uv lock` again. Run the full suite after each merge.

### A3. Wave 2, after S3 is merged (parallel, one message)
- **S6 app** (model opus). New worktree .worktrees/s6-app on feat/s6-app from current main. Skills: karpathy-guidelines, test-driven-development, verification-before-completion. Read the files P5 lists, except focus_check.md and motion_media.md, which don't exist yet: use a settling time of 0.5 s as a named constant marked UNVERIFIED. Do P5 Tasks 1, 2, 3, 5 and 6 as code with tests:
  - stable.py, app.py and run_demo.py, which must run end to end with `--source render` and `--source replay`.
  - Count the test for "the right piece announced" over 200 rendered presentations (A3) as the gate.
  - protocol.py, run_physical.py and decode_physical.py: test them on a synthetic capture folder made with RenderSource (35 pieces x 2 angles x 5 frames), including resume and the label check. Do not run the real protocol.
  - HANDOFF_S6.md listing the HUMAN steps left (A13 turn check, the real capture, the clip).
- **Figures** (model sonnet), only once the S2 full run has finished. Same worktree as S2. Skills: scientific-visualization, verification-before-completion. Give it only the CSV paths, the column names and P4 Task 7's spec. It writes results/fig_puzzle.pdf, results/fig_dense.pdf and results/sim_summary.md.

Then: reviewer on S2, fixes, merge S2. Reviewer on S6, fixes, merge S6. Full suite.

### A4. Wave 3: S8 review and the Friday runbook
- Dispatch the `reviewer` subagent in parallel, once per group, each with only its file list: core (types, patch, geometry, decode, vision, render, reader, pose); robot and voice; app and protocol; experiment; viewer. Collect findings, send the real ones to one fixer subagent per group (model sonnet), merge, run the full suite.
- One subagent (model opus), skills scientific-critical-thinking, avoid-ai-writing, verification-before-completion: write docs/jigsaw/VERIFICATION_REPORT.md for everything simulated (Q1 to Q8 and the simulated half of Q9; claims only as the CSVs support them, with exact counts and Wilson intervals). Leave a clearly marked "Physical results: pending Friday" section. Also write docs/jigsaw/DEMO_CHECKLIST.md (Q10).
- You write docs/jigsaw/FRIDAY_RUNBOOK.md: every remaining HUMAN step from HANDOFF_S3, S4, S6 and S8, in order, each with the exact command, what TJ should see or hear, the pass condition and the time it takes. Use the order in Part B.
- Push main once the full suite is green. Leave the feature branches in place.

### A5. Report to TJ, then stop
At most 20 lines: tests on main, what each workstream finished, the S2 headline numbers (with intervals), every UNVERIFIED item still open, every entry in DECISIONS.md, and the time Part B needs. Then wait for "friday".

## Part B: when TJ types "friday"
TJ has the printed, cut puzzle and the green card, the robot is on and the conversation app is stopped. Do one step at a time. Before each step, say in one or two sentences what TJ should do and what to watch for. After it, record the outcome in the runbook. Don't move to the next step until TJ answers.
1. `p1_status.py`, then the red-object p2 (settles BGR or RGB).
2. Live robot tests (JIGSAW_LIVE=1, tests/robot_live): 50 frames; nod and shake (TJ watches); 1 kHz tone (TJ listens); 3 s recording (TJ speaks).
3. p5 motion and media, then put its measured settling time into app.py in place of the 0.5 s constant, removing the UNVERIFIED mark.
4. p6 focus check with printed pieces. Write the chosen distance and resolution into agents.local.md.
5. Turn sentence check (A13) on two pieces at turn 1 and turn 3. If wrong, fix phrases.py and rerun the voice tests.
6. Five-piece dry run with `run_demo.py --source robot --viewer`.
7. Full physical capture with run_physical.py (35 pieces x 8 angles x 5 frames, about 45 minutes, resumable), then decode_physical.py.
8. TJ records the 60 s demo clip.
9. One opus subagent fills in the "Physical results" section of VERIFICATION_REPORT.md from results/physical.csv and physical_summary.md, with the same rules as Q9. Dispatch the reviewer on it. Commit, push, and give TJ a 10-line summary of the final numbers and anything that contradicts the paper's predictions.

Start with A0 now.
```

---

## Why it's set up this way

- **One terminal instead of six.** The orchestrator (Opus 5.5, high) dispatches the agents itself and runs independent ones in parallel: S3 finish, S2 and S8 prep together, then S6 and the figures together, then five reviewers at once.
- **Models per agent.** Opus for the robot adapter, the experiments, the app and the claims report, where a mistake would change the paper. Sonnet for the end-to-end test, figures, reviews and fixes. Haiku stays as `sdk-scout` for lookups.
- **Skills per agent.** Each agent loads only the skills its job uses, named in the prompt, so context stays small.
- **Nothing waits on you until Friday.** All robot motion, sound and printed-piece steps are pulled into Part B, in the order the specs need them.
- **Cost.** Running parallel agents uses more tokens per hour than the one-terminal-at-a-time plan in PROMPTS.md, because each agent starts with its own context. The S2 full sweep is the longest part, and it's capped at about 4 hours by the one-factor fallback.
