# Robot checklist: Phase 2 session and Phase 4 gate (prepared 29 Nov, overnight)

What only TJ can do, in order, with what a pass looks like. The detail behind each step is in `docs/jigsaw/FRIDAY_RUNBOOK.md` (Phase 2) and `docs/jigsaw/DEPLOY_ROBOT.md` (Phase 4). Write each outcome in the runbook's "Outcome:" line or in DECISIONS as named.

**Stop rules, at every step.** (1) A wrong row, column or turn stops everything: the frame is saved in `results/findings/`, look at it with Claude, never change a threshold (docs/DESIGN_RULES.md rule 5). (2) A probe that crashes: paste the traceback to Claude before going on. (3) Paper first: if time runs out, Phase 2 step 7 (the capture) must have happened.

**Bring:** the 35 cut cardstock pieces, the reading mat (a strongly coloured, matte backdrop that fills the camera view: poster board about 55 x 70 cm in a deep colour, propped upright 35 to 40 cm in front of the robot; not pastel, white, grey or black), something plainly red, a tape measure, a phone.

**Shell (Git Bash, repo root):** `unset SSL_CERT_FILE`. The robot was at `10.0.0.100` on 28 Nov. At 00:35 on 29 Nov it answered ping but not ssh or port 8000: if step 0 fails, power-cycle it and wait two minutes.

**Status at 21:00 on 29 Nov.** Step 0 and the p1 part of step 1 are done (runbook step 1 Outcome). About ten minutes after p1 the robot stopped answering ping, port 8000 and ssh, the second time in a day. If nobody switched it off, that is a demo risk: keep the laptop and the robot on the same router, check step 0 again right before each step that needs it, and note any drop in the step's Outcome. Since then: the reader's "no grid" sentence says "over the coloured mat" instead of "over the green card" (the speech pack is rebuilt), and probe 7 checks the mat (step 1 below). Not done, because they need the robot: the deploy, the benchmark and D1.

**Status at 22:00 on 30 Nov.** Step 0, 1b (frames are BGR) and 1c (nod and shake) passed; see the runbook step 1 Outcome. 1d failed with a pale lime microfibre cloth that covered three quarters of the view, so the mat is poster board, bought 1 Dec. A first try of `jigsaw-demo --mode robot` with the cloth gave one refusal ("I cannot read that one") and no announcement, so no stop rule. TJ found 25 cm blurry: at 25 cm a 3.6 mm cell is about 10 px (fx 667), at 15 cm about 16 px. Step 4 (p6) measures 15, 20, 30 and 40 cm; run it right after 1d passes, before any demo try. Next, in order: 1d with the board, 4, then 6 (five pieces with the launcher); 2 and 3 need no board.

## Phase 2: the robot session (about 3 hours)

0. **Reach it.** `curl -s -m 5 http://10.0.0.100:8000/api/daemon/status`. Pass: JSON with `"state":"running"`.
1. **Status, colour order, nod** (runbook step 1). `uv run python scripts/probes/p1_status.py --host 10.0.0.100`, then `p2_camera.py --host 10.0.0.100 --seconds 10` holding the red object, then `p4_nod.py --host 10.0.0.100 --move`, then `p7_mat.py --host 10.0.0.100` with the mat filling the view. Pass: p1 matches 23 Nov (done 29 Nov, daemon now 1.15.1); the red channel mean is clearly highest; the head nods once and `results/probes/p4.txt` is not empty; p7 ends `PASS`.
2. **Live tests** (step 2). `JIGSAW_LIVE=1 JIGSAW_HOST=10.0.0.100 uv run pytest tests/robot_live -o addopts="" -s`. Pass: `4 passed`, and you saw the gestures and heard the tone.
3. **Settling time** (step 3). `uv run python scripts/probes/p5_motion_media.py --host 10.0.0.100 --move`. Pass: a number on the last line of `results/probes/motion_media.md`; Claude puts it into `SETTLE_S`.
4. **Focus distance** (step 4). `uv run python scripts/probes/p6_focus.py --host 10.0.0.100 --piece 4 2 --turn 0 --resolution 1280x720`, moving the piece as it asks. Pass: `focus_check.md` names a distance; measure it with the tape and keep to it.
5. **Turn sentences, A13** (step 5). `uv run jigsaw-demo --mode robot --host 10.0.0.100` (or the runbook's `run_demo.py` line if the launcher misbehaves). Follow the spoken turn for a turn-1 and a turn-3 piece. Pass: both pictures end upright. If not, tell Claude: the fix swaps the turn 1 and 3 wording together with `TURN_ROTATE_DEG`.
6. **Five-piece dry run** (step 6), same command. Pass: 5 of 5 announced correctly within about 3 s of holding still, 0 wrong. While it runs, also do the four checks that the code comments call "P4 step 6b":
    - **App slot.** Start the conversation app in the dashboard, then run `uv run jigsaw-demo --host 10.0.0.100`. See `stopping the running app: ...`, then the viewer with the LIVE ROBOT badge; note whether the head stays up or goes to rest when the app stops. Pass: frames arrive without touching the dashboard; then remove the two `UNVERIFIED` marks in `jigsaw/launch.py`. If the head goes to rest and reading suffers, record it and use `--keep-app` with the manual stop instead.
    - **Head in the 3D view.** The 3D head nods the same way as the robot. If it is mirrored, the fix (after the session, not during) is the sign in `headToScene` in `viewer-ui/src/scene.ts` plus its unit test and a rebuild (`cd viewer-ui && npm run build`); then remove the `UNVERIFIED` marks there and at `current_head_pose` in `jigsaw/robot/reachy.py`.
    - **Second thread.** Over five announcements: no stutter in the nod, no gap in the speech, no `head pose unavailable` warning in the terminal.
    - **Buttons while speaking.** "Say it again" during a sentence repeats after the sentence ends; "Reset board" after two pieces clears the board and the next piece is announced.
7. **Capture and decode** (step 7, about 70 minutes). Dry run first (`run_physical.py --out results/frames_dry --pieces 1,1 2,3 4,5 6,2 7,4`, then `decode_physical.py ... --allow-dirty`), then the full `uv run python scripts/run_physical.py --host 10.0.0.100` and `uv run python scripts/decode_physical.py`. Pass: 280 presentations, `results/physical.csv` has 1,400 rows, decode exits 0. **Exit code 2 means a wrong frame: stop rule 1.**
8. Tell Claude: it does runbook step 9 (evidence force-added, "Physical results" filled from the CSV only).

## Phase 4: the app on the robot, the gate

9. **Deploy** with `DEPLOY_ROBOT.md` steps 1 to 7 (copy, speech pack, `pip install -e '...[viewer]'`, the app with `--no-deps`, import check). Pass: step 7 prints `5.1.0 3...` and a list with `reachy_jigsaw`. If step 5 wants to install numpy or OpenCV, stop and run its step 10.
10. **Benchmark** (DEPLOY step 8), saved on the laptop: `$SSH "cd ~/reachy_jigsaw_src && $PY scripts/bench_reader.py --frames 20 --seed 0" | tee results/probes/bench_cm4.txt`. Pass: 20 of 20 correct and 1.5 or more reads per second (R0 on 28 Nov gave 1.5 to 1.6). Fewer than 20 correct is a finding: stop.
11. **If the robot reads under 1.5 per second: decision D1**. Choose one and tell Claude:
    - **D1a, 0.8 to 1.5:** the session reads every Nth frame so announcements stay under 2 s. Claude writes it (adapter level, no core change, about an hour with tests).
    - **D1b, under 0.8 and you insist the real robot starts from the app:** a relay to the laptop; needs a new spec, about half a day. Not recommended before 1 Dec.
    - **D1c, any speed:** Reachy Mini Control starts the app in simulation (on the laptop's simulated daemon) and the live robot part is started with `Start Jigsaw Demo.cmd`. Zero new code. The recommended choice if D1 opens.
12. **Start from Reachy Mini Control** connected to the robot: Applications, Reachy Jigsaw, Start. Pass: the page opens (or open `http://10.0.0.100:8042/`) with the LIVE ROBOT badge; the conversation app, if it was running, is gone.
13. **Five pieces** at five different turns over the mat. Record per piece: seconds from holding still to the first word, and correct or not.
14. **Both starters at once**: with the app running, `uv run jigsaw-demo --host 10.0.0.100 --keep-app`. Write down what it prints; stop it; stop the app in Reachy Mini Control and time the stop (should be under 10 s).
15. **The gate**, written as DECISIONS entry 39 (the benchmark line, the five timings, the choice):

    | Result | Main path on 1 Dec |
    |---|---|
    | 5 of 5 correct, each within 3 s of holding still | Reachy Mini Control, real robot |
    | Correct but slower, or D1a applied | Reachy Mini Control, real robot, pace rehearsed |
    | Install failure or D1c chosen | Reachy Mini Control in simulation, then `Start Jigsaw Demo.cmd` for the robot |
    | Any wrong announcement | Stop. Finding under rule 5. No live robot demo until it is explained |

16. **Two 60 s clips:** the robot demo by phone; the simulation screen with sound (`Start Jigsaw Demo.cmd --mode sim`, click the page, Win+Alt+R). Copy both to `results/clips/` and a USB stick.
17. **Demo checklist v2:** walk the v2 draft (in the git history: `git show 6e4f5e1:docs/jigsaw/DEMO_CHECKLIST_v2_draft.md`) once with the robot, fill `<main>`, `<other>` and the clip names from steps 15 and 16, tick or annotate every line. Claude then replaces `DEMO_CHECKLIST.md` with it.
18. **UNVERIFIED sweep and tag** (Claude, with you): `grep -rn UNVERIFIED jigsaw scripts viewer-ui/src apps`, remove what the session proved, full tests, then you create the tag `demo-2026-12-01` and push. Nothing is updated after the tag.

If the app has to come off the robot: `DEPLOY_ROBOT.md` "Remove everything".
