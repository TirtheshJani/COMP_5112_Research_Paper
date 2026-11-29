# HANDOFF P0: green baseline (28 Nov 2026)

Plan: `docs/jigsaw/polish/plans/2026-11-25-p0-baseline.md`, run as master plan Phase 0 (`plans/2026-11-28-master-finish.md`), which overrides it on LICENSE, `print/contrado/` and the benchmark.

## What was done

| Commit | What |
|---|---|
| 564399b | `jigsaw/voice/stt.py:40` comment wrapped (no code change); polish package committed; ruff skips `presentation/` |
| 2a05399 | `presentation/`, `docs/jigsaw/MEGA_PROMPT.md`, `print/contrado/` and the LICENSE line committed (master plan 0.2) |
| 84adc7c | `scripts/bench_reader.py` and `tests/test_bench_reader.py` (master plan 0.4) |
| 0a56c32 | `START_HERE.md` and `docs/jigsaw/README.md` status tables |
| 8f30b72 | DECISIONS entry 37 (G1 to G6 and the two choices below) |

Choices TJ made in this session (DECISIONS 37):

1. Committing `presentation/` brought 187 ruff errors (164 F405 from `import *` in `slides.py`). Ruff now excludes `presentation/` (`extend-exclude` in `pyproject.toml`); the slide code is untouched for Phase 6.
2. P3 Task 5's benchmark builds frames with `jigsaw.sim`, which only P1 creates. `bench_reader.py` instead renders with the frozen core (`render.piece_back` at 16 px per cell, `render.photograph` with tilt 0.03 at 1280 x 720) and the beat order of the P1 spec (S2) inlined, so step R0 can run on the robot before P1 is deployed. It imports `jigsaw.reader`, `jigsaw.render`, `jigsaw.types` and numpy only.

## Worktrees and branches

- Removed (clean, merged): a4-app, a4-core, a4-experiment, a4-robot-voice, a4-viewer, s2-experiments, s3-robot, s4-voice, s6-app, s7-viewer, and their branches.
- Kept: `.worktrees/a4-print-verify` (`fix/a4-print-verify`) and `.worktrees/s8-verify` (`chore/s8-verify`). Both are clean and merged, but they hold the reproduction clones below; TJ chose "list only", so nothing under a `_repro` folder was deleted and these two worktrees stay until TJ deletes the clones.
- The 12 worktrees were not marked prunable as P0 expected (their folders existed); each was checked with `git status --short` first and printed nothing.

## Reproduction clones (not deleted)

```
79M  .worktrees/a4-print-verify/results/_repro/clone_cd2d5b65c5
4.0K .worktrees/a4-print-verify/results/_repro/report.md
78M  .worktrees/s8-verify/results/_repro/clone_5cdb0368c6
45M  .worktrees/s8-verify/results/_repro/clone_9f5fde4bc3
37M  .worktrees/s8-verify/results/_repro/clone_c3be23b1b7
4.0K .worktrees/s8-verify/results/_repro/report.md
```

`results/_repro/` in the main checkout does not exist.

## Untracked work

`origin/feat/contrado-edition` exists and holds `print/contrado/`; the three local files are byte-identical to it (same blob hashes), so committing them on `main` does not fork the content. The branch was fetched and stays unmerged (G4). A second remote branch, `origin/chore/canva-letter-pages`, also exists; it was not touched.

## Baseline (Task 5 step 1, all extras, laptop)

```
uv sync --inexact --extra dev --extra print --extra voice --extra viewer --extra experiment --extra robot
uv run pytest  ->  406 passed, 1 warning in 599.15s (0:09:59)      (before the benchmark test)
```

## Phase 0 Verify (run at 8f30b72)

```
$ uv run ruff check . && uv run pytest
All checks passed!
408 passed, 1 warning in 521.79s (0:08:41)
$ uv run python scripts/bench_reader.py --frames 20 --seed 0
20 frames, 20 correct, 3.5 s, 5.7 reads per second
$ git status --short
(nothing)
```

The plan expected about 3.7 reads per second; the laptop gives 5.2 to 5.7 (the 3.7 was an estimate from 0.27 s per read; these frames have no thumb and no slide). 20 of 20 are correct.

## CI

CI on `main` was already failing before P0 (run for ebb4dfd: failure). It installed only `.[dev,print]`, while `tests/test_experiment_stats.py` imports statsmodels on purpose (no skip) and `tests/test_app.py::test_run_demo_viewer_publishes_to_an_event_bus` needs Flask. Fixed by installing the extras, never by skipping a test: 345b941 adds `experiment` (run 46203421714 then failed on Flask only), c4c7dbd adds `viewer`.

- ac743d7: https://github.com/TirtheshJani/COMP_5112_Research_Paper/actions/runs/46203268635 (ubuntu failure on statsmodels, windows cancelled)
- c4c7dbd: https://github.com/TirtheshJani/COMP_5112_Research_Paper/actions/runs/46203874672 (test (windows-latest): success, test (ubuntu-latest): success)

## R0 (robot benchmark, done the same evening)

DECISIONS 38 and `results/probes/r0_bench_robot.txt`: 1.5 to 1.6 reads per second on the CM4, 20 of 20 correct, no change to the robot's app environment.
