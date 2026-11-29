# Morning report, 29 Nov

## Done, and what you need to do

Phases 1 and 3 of the master plan are finished, verified, merged and pushed. The session, the simulation, the new viewer, the `jigsaw-demo` launcher and the Reachy Mini app `reachy_jigsaw` are all on `main`. The app was started end to end through a simulated daemon exactly as Reachy Mini Control starts it, and it passed.

Nothing was installed on the robot, no app was started or stopped there, and it did not move. The robot answered ping at 10.0.0.100 but not ssh or port 8000 from 00:35 onward, so power-cycle it before you start.

What you need to do, in order:

1. **Optional, 5 minutes, no robot:** try the app in Reachy Mini Control against the simulated daemon (master plan step 3.5). The app is already installed in the repo's venv. Run `uv run reachy-mini-daemon --mockup-sim --no-media`, connect Reachy Mini Control to it, then Applications, Reachy Jigsaw, Start. Write the outcome under "Try it in Reachy Mini Control" in `docs/jigsaw/handoff/HANDOFF_P3.md`.
2. **The robot:** follow `docs/jigsaw/polish/ROBOT_CHECKLIST.md`, steps 0 to 18. Phase 2 (the runbook, about 3 hours) comes first, then the Phase 4 gate. Deployment commands are in `docs/jigsaw/polish/DEPLOY_ROBOT.md`. The short version of the robot steps is at the end of this report.
3. **Before committing `paper/final/`:** it has 11 ruff errors (in `make_fig_piece.py` and `make_fig_results.py`), and CI runs `ruff check .`. Either fix them or add `paper` to `extend-exclude` in `pyproject.toml`. I touched nothing under `paper/`.
4. **Any time, no robot:** the clean-clone reproduction (R9, below), with other programs closed.

## Where main is

- `main` is at **c651b28** plus the commit that adds this report, all pushed to origin (`b9780f5..c651b28 main -> main`, then the report commit). The merges are ad8e223 (P1 and P2) and b9780f5 (P3).
- CI for ad8e223 passed on both windows and ubuntu. CI for b9780f5 and c651b28: see "CI" at the end.
- Local branches `polish/p1-session-sim`, `polish/p2-viewer` and `polish/p3-launch-app` were deleted after merging, and their worktrees removed. `.worktrees/a4-print-verify` and `.worktrees/s8-verify` are kept: they hold the `_repro` clones you said you would delete.

## Phase 1 Verify on main at ad8e223 (rerun under the memory rules)

Pytest ran one file per process, one heavy run at a time. Free memory never fell below 2,889 MB, and no run was killed tonight. Summed over the files: **467 passed, 0 failed, 0 skipped**.

Ruff:
```
$ uv run ruff check .
Found 11 errors.
[*] 2 fixable with `--fix`.
$ uv run ruff check . --extend-exclude paper/final   (paper/final is untracked, not in ad8e223)
All checks passed!
$ git ls-files paper/final | wc -l
0
```
The first ruff run on `.` failed only on your untracked `paper/final/`. On the committed tree, which excludes that folder, it passes.

vitest:
```
failed to load config from C:\Users\TJ\Documents\GitHub\COMP_5112_Research_Paper\viewer-ui\vite.config.ts
=== vitest at ad8e223
 Test Files  4 passed (4)
      Tests  29 passed (29)
```
Playwright, one worker:
```
=== playwright --workers=1 at ad8e223
[3/23] e2e\polish.spec.ts:59:1 › a failed command shows a note for 2 s
  2 skipped
  21 passed (2.0m)
```
The 2 skipped tests are the screenshot tests, which run only with `SCREENS=1`.

Sim session: the Verify command, then the whole story once with no frame cap.
```
=== sim session at ad8e223 2026-11-29 00:10:25
$ uv run python -c "from jigsaw.session import open_session, run_session; s = open_session('sim', loop=False); print(run_session(s, max_frames=400)); s.close()"
{'frames': 400, 'dropped': 45, 'announced': [Read(row=0, col=0, turn=0), Read(row=1, col=2, turn=1), Read(row=3, col=4, turn=2), Read(row=5, col=1, turn=0), Read(row=6, col=3, turn=3), Read(row=0, col=3, turn=2), Read(row=2, col=3, turn=1), Read(row=6, col=0, turn=3), Read(row=4, col=4, turn=1), Read(row=2, col=2, turn=3), Read(row=1, col=0, turn=1), Read(row=6, col=2, turn=3), Read(row=3, col=3, turn=3), Read(row=5, col=2, turn=2)], 'gave_up': 1}
=== full story, loop=False, no max_frames, at ad8e223 2026-11-29 00:13:13
{'frames': 1295, 'dropped': 141, 'announced': 35, 'gave_up': 1}
announced == script(0) in order: True
missing: [] extra: []
=== end 2026-11-29 00:18:51
```
At 400 frames, beats 0 to 13 of `script(0)` were announced in order, all correct. The one give-up is beat 3, the finger beat. With no cap, all 35 pieces were announced in order, with none missing and none extra.

Frozen core:
```
=== frozen-core diff at ad8e223
$ git diff --stat ebb4dfd -- jigsaw/types.py jigsaw/patch.py jigsaw/geometry.py jigsaw/decode.py jigsaw/vision.py jigsaw/render.py jigsaw/reader.py jigsaw/pose.py jigsaw/stable.py jigsaw/experiment results/sim_puzzle.csv results/sim_dense.csv results/sim_summary.md
(exit 0, end of diff)
$ git log --oneline ebb4dfd..HEAD -- jigsaw/stable.py | wc -l
0
```

Because all of this was green, `main` was pushed (`94f7279..ad8e223`).

## Phase 3 Verify on the P3 branch at 7864f37

The P3 branch tree is the same as merged `main` b9780f5, apart from the handoff text.
```
=== Phase 3 verify at 7864f37 2026-11-29 00:35:31, free 6983 MB
$ uv run python scripts/check_app_sim.py
daemon running, mockup_sim_enabled True
POST /api/apps/start-app/reachy_jigsaw
first event {'type': 'mode', 'source': 'sim'}; announce R1 C1 turn 0: 'Row 1, column 1. It is the right way up.'; 5 non-identity head events
head pitch sign: daemon +1 (pose[8] -0.1425), SimHead +1 MATCH
app stopped, slot free 0.3 s after POST stop-current-app
PASS
exit 0
=== pytest in parts at 7864f37 2026-11-29 00:35:48
tests/test_app.py | free 6994MB | 27 passed in 96.11s (0:01:36)
tests/test_bench_reader.py | free 6971MB | 2 passed in 0.77s
tests/test_decode.py | free 6962MB | 15 passed in 6.83s
tests/test_end_to_end.py | free 6971MB | 1 passed in 6.94s
tests/test_experiment_contrast.py | free 6999MB | 8 passed in 0.84s
tests/test_experiment_figures.py | free 6982MB | 1 passed in 4.70s
tests/test_experiment_runner.py | free 6991MB | 29 passed in 1.71s
tests/test_experiment_scripts.py | free 6984MB | 7 passed in 1.71s
tests/test_experiment_stats.py | free 6991MB | 54 passed in 12.50s
tests/test_experiment_sweep.py | free 6978MB | 14 passed in 28.39s
tests/test_launch.py | free 7001MB | 18 passed in 5.16s
tests/test_patch.py | free 7002MB | 7 passed in 0.42s
tests/test_pose.py | free 6997MB | 3 passed in 0.28s
tests/test_printing.py | free 6987MB | 4 passed in 1.92s
tests/test_protocol.py | free 7020MB | 29 passed in 40.35s
tests/test_reachy_app.py | free 6962MB | 5 passed in 1.69s
tests/test_reader.py | free 6968MB | 3 passed in 1.02s
tests/test_render.py | free 6970MB | 4 passed in 0.39s
tests/test_reproduce_all.py | free 6966MB | 26 passed in 0.68s
tests/test_robot_probes.py | free 6967MB | 27 passed in 0.35s
tests/test_robot_reachy.py | free 6974MB | 44 passed in 1.30s
tests/test_robot_sources.py | free 6971MB | 7 passed in 1.37s
tests/test_session.py | free 6990MB | 10 passed in 13.76s
tests/test_sim.py | free 6987MB | 15 passed in 40.97s
tests/test_stable.py | free 6984MB | 17 passed in 0.27s
tests/test_types.py | free 6972MB | 3 passed in 0.26s
tests/test_viewer_audio.py | free 6979MB | 4 passed in 0.27s
tests/test_viewer_commands.py | free 6985MB | 3 passed in 0.17s
tests/test_viewer_events.py | free 6994MB | 11 passed in 0.29s
tests/test_viewer_head.py | free 6985MB | 3 passed in 0.40s
tests/test_viewer_outlines.py | free 6982MB | 3 passed in 0.35s
tests/test_viewer_replay.py | free 6989MB | 3 passed in 1.75s
tests/test_viewer_server.py | free 6988MB | 21 passed in 1.72s
tests/test_vision.py | free 6978MB | 7 passed in 38.27s
tests/test_voice_commands.py | free 6981MB | 19 passed in 0.38s
tests/test_voice_pack.py | free 6966MB | 5 passed in 0.35s
tests/test_voice_phrases.py | free 6965MB | 15 passed in 0.27s
tests/test_voice_stt.py | free 6968MB | 9 passed, 1 skipped in 0.27s
tests/test_voice_tts.py | free 6962MB | 4 passed, 2 skipped in 0.27s
=== done 2026-11-29 00:41:27
$ uv run ruff check . --extend-exclude paper/final
All checks passed!
$ git diff --stat ebb4dfd -- <frozen core>
(end of frozen diff, exit 0)
```
Summed: **487 passed, 3 skipped, 0 failed**. The 3 skipped are voice tests: that worktree's venv had no voice extra.

The first `check_app_sim.py` run, whose output is committed as `results/probes/check_app_sim.txt`:
```
=== check_app_sim at 2ba4682 (uncommitted script) 2026-11-29 00:28:49
$ uv run python scripts/check_app_sim.py
daemon running, mockup_sim_enabled True
POST /api/apps/start-app/reachy_jigsaw
first event {'type': 'mode', 'source': 'sim'}; announce R1 C1 turn 0: 'Row 1, column 1. It is the right way up.'; 5 non-identity head events
head pitch sign: daemon +1 (pose[8] -0.1547), SimHead +1 MATCH
app stopped, slot free 0.4 s after POST stop-current-app
PASS
exit 0
```

## What failed tonight and how it was fixed

1. **`ruff check .` reported 11 errors**, all in `paper/final/`, which is untracked and not mine to touch. I ran it as `--extend-exclude paper/final` and left the config unchanged.
2. **vitest could not load its config** (`Cannot find package '@vitejs/plugin-react'`). The main checkout had no `viewer-ui/node_modules`. `npm ci` (66 packages) fixed it; the result is above.
3. **`reachy-mini-app-assistant create` crashed**: `ImportError: DLL load failed while importing pyexpat`. The P3 worktree's venv had been created on miniconda's Python 3.13. I rebuilt it with `uv venv --python 3.12`, the project's Python, and all P3 output is from 3.12.13.
4. **`reachy-mini-app-assistant check` crashed**: `UnicodeEncodeError` writing a spinner to the cp1252 console. I reran it with `PYTHONIOENCODING=utf-8` and all checks passed.
5. **Review finding F1 (confirmed)**: `jigsaw-demo --mode robot --host <unreachable>` printed a traceback instead of exiting with code 2.
   - The fix comes with a test that failed first (1 failed, 17 passed) and then passed (18 passed).
   - The reviewer's exact repro now prints `cannot reach the daemon at ...` and exits 2.
   - The unconfirmed findings F2 to F7 are listed in `HANDOFF_P3.md`.
6. **Found while testing: PyPI has an unrelated package called `Jigsaw` (3.2.1).**
   - Installing the app with its dependencies would pull that package in.
   - So the app is always installed with `--no-deps`, after the repo's `jigsaw`.
   - This is in `DEPLOY_ROBOT.md`, the app README and its `pyproject.toml`.

No test was skipped, disabled or loosened to get green. The frozen core is untouched: the diff against ebb4dfd prints nothing and `stable.py` has no commits.

## Skipped, and why

- **R9 clean-clone reproduction.** `reproduce_all.py` runs the full suite in one pytest process and the puzzle sweep in parallel workers. That breaks the memory rules, and it is the run that was killed on 26 to 27 Nov. It needs no robot. Run `uv run python scripts/reproduce_all.py --workers 2` in the daytime with other programs closed.
- **Further read-only robot checks after 00:35.** The robot did not answer ssh or port 8000. `DEPLOY_ROBOT.md` therefore uses the facts checked on 28 Nov.
- **Editing the slides.** "Expected" only becomes "measured" after the robot session. The exact strings and their sources are in `docs/jigsaw/polish/SLIDES_INPUTS.md`. The simulation numbers on slide 3 were checked against `results/sim_summary.md` and match.
- **Simulation clip, demo checklist rename, Google Slides, demo tag.** These need you, the screen recorder or the robot. You also said not to create the tag. The checklist v2 is drafted in `docs/jigsaw/DEMO_CHECKLIST_v2_draft.md`.
- **Anything under `paper/`**, as you asked.
- **The P4 runbook edits (P4 Task 1).** The master plan says they are replaced by its own Phase 4. The robot steps are in `ROBOT_CHECKLIST.md` instead, and the runbook is unchanged.

## New files tonight

- `jigsaw/launch.py`, `Start Jigsaw Demo.cmd`, `apps/reachy_jigsaw/`, `scripts/check_app_sim.py`, `tests/test_launch.py`, `tests/test_reachy_app.py`
- `docs/jigsaw/polish/DEPLOY_ROBOT.md`, `docs/jigsaw/polish/ROBOT_CHECKLIST.md`, `docs/jigsaw/polish/SLIDES_INPUTS.md`, `docs/jigsaw/DEMO_CHECKLIST_v2_draft.md`
- `docs/jigsaw/handoff/HANDOFF_P3.md`, DECISIONS entry 40 (entry 39 is kept for your gate)
- `START_HERE.md` now opens with "Run the demo".

## Robot steps for you

Detail and pass criteria are in `docs/jigsaw/polish/ROBOT_CHECKLIST.md`. Stop at any wrong row, column or turn (rule 5).

1. Power-cycle the robot. `curl -s -m 5 http://10.0.0.100:8000/api/daemon/status` shows `"state":"running"`.
2. Runbook step 1: `p1_status.py`, `p2_camera.py` with the red object, `p4_nod.py --move`.
3. Runbook step 2: the live tests (`4 passed`).
4. Runbook step 3: `p5_motion_media.py --move`; the settling time goes into `SETTLE_S`.
5. Runbook step 4: `p6_focus.py`; measure and keep the distance.
6. Runbook step 5: turn sentences on a turn-1 and a turn-3 piece, with `uv run jigsaw-demo --mode robot --host 10.0.0.100`.
7. Runbook step 6: five-piece dry run, 5 of 5 correct. Also check that the 3D head nods the same way, and that "Say it again" and "Reset board" work.
8. Runbook step 7: dry capture, then the full capture (280 presentations) and the decode (exit 0; exit 2 means stop).
9. Tell Claude: it does runbook step 9 (the evidence and "Physical results").
10. Deploy with `DEPLOY_ROBOT.md` steps 1 to 7.
11. Benchmark on the robot (DEPLOY step 8), saved to `results/probes/bench_cm4.txt`. A pass is 20 of 20 correct and at least 1.5 reads per second.
12. If it reads under 1.5 per second, choose D1:
    - D1a (0.8 to 1.5): Claude makes the session read every Nth frame.
    - D1b (under 0.8): a relay; not recommended before 1 Dec.
    - D1c (any speed): Reachy Mini Control in simulation, and `Start Jigsaw Demo.cmd` for the robot. Zero code; the recommended choice if D1 opens.
13. Start Reachy Jigsaw from Reachy Mini Control on the robot. Present five pieces and time each one.
14. With the app running, run `jigsaw-demo --keep-app` once, to see both starters at once. Time the app's stop.
15. Write the gate as DECISIONS entry 39.
16. Record two 60 s clips (robot and simulation) and copy them to `results/clips/` and a USB stick.
17. Walk `DEMO_CHECKLIST_v2_draft.md` once and fill in its placeholders.
18. UNVERIFIED sweep with Claude, full tests, then you create and push the tag `demo-2026-12-01`.

## CI

GitHub Actions (`ruff check .` and `pytest -q` with extras dev, print, experiment, viewer), as `gh run view` printed:

- ad8e223 (P1 and P2 merge), run 46228619044: success.
- b9780f5 (P3 merge), run 46230260392: `completed success`, `test (windows-latest) success`, `test (ubuntu-latest) success`.
- c651b28 (robot checklist and docs), run 46230300182: `success`, `test (windows-latest) success`, `test (ubuntu-latest) success`.

This report is committed on top of c651b28; that commit changes only this file.
