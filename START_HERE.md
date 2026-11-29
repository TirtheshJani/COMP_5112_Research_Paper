# COMP 5112 Reachy de Bruijn jigsaw: project folder (23 Nov 2026)

## Run the demo

1. Double-click `Start Jigsaw Demo.cmd` in the repo folder (or run `uv run jigsaw-demo`).
2. It looks for the robot's daemon (`$JIGSAW_HOST`, else `reachy-mini.local`) and starts the robot demo if one answers, else the simulation; the first line it prints says which and why.
3. `uv run jigsaw-demo --mode sim` forces the simulation; `--host <IP>` names the robot (10.0.0.100 on 28 Nov), because `reachy-mini.local` does not always resolve on this laptop.
4. The page is at `http://127.0.0.1:8765` and opens by itself; click it once for sound. Ctrl+C stops.
5. Reachy Mini Control lists the same demo as Reachy Jigsaw once it is installed: on the robot with `docs/jigsaw/polish/DEPLOY_ROBOT.md`, on a simulated daemon with "Try it in Reachy Mini Control" in `docs/jigsaw/handoff/HANDOFF_P3.md`.
6. The robot steps that need hands are in `docs/jigsaw/polish/ROBOT_CHECKLIST.md`.

This folder is the whole project so far: the print file, the paper outline, the specs and plans, and the first working code. It is laid out as the repository, so copy everything in it into `C:\Users\TJ\Documents\GitHub\COMP_5112_Research_Paper` (the repo currently holds only a licence and a few zips, so nothing is overwritten).

## What is in it

| Folder or file | What it is |
|---|---|
| `print/reachy_debruijn_jigsaw.pdf` | The puzzle to print: page 1 picture with jigsaw cut lines, page 2 the de Bruijn grid, page 3 answer key, page 4 how-to |
| `print/reachy_debruijn_jigsaw_preview.png`, `print/picture_portrait.png` | Preview of the four pages; the front picture |
| `paper/` | The outline assignment: `12outline.tex`, `12outline.pdf`, the Overleaf upload zip, and the BibTeX correction notes |
| `docs/jigsaw/` | Specs and plans v2: `README.md` (status, order, which model for which spec), `CLAUDE.md`, `CONTRACTS.md`, `S0` to `S8`, risks, handoff notes |
| `jigsaw/` | The Python package: decoder, camera reader, renderer, pose, print builder |
| `tests/` | 406 tests (decoder, reader, print, experiments, robot, voice, app, viewer) |
| `scripts/probes/` | Four robot probes: daemon status, camera, live reading of pieces, a small nod |
| `data/patterns/` | The strong-form torus the grid is cut from, the control tori, checksums |

## Status

S0 to S8 are built, reviewed and merged: decoder and camera reader, simulated experiments, robot I/O, voice, printing, app loop, viewer and verification (406 tests pass on the laptop with every extra, 28 Nov). The simulated results are reproduced and checked in `docs/jigsaw/VERIFICATION_REPORT.md`; the decisions behind them are in `docs/jigsaw/handoff/DECISIONS.md`. The physical session with the robot is still ahead (`docs/jigsaw/FRIDAY_RUNBOOK.md`). The presentation polish and the finish to 1 Dec are planned in `docs/jigsaw/polish/README.md` and `docs/jigsaw/polish/plans/2026-11-28-master-finish.md`.

## What to do next, in order

1. In a terminal in the repo: `uv sync --inexact --extra dev --extra print --extra voice --extra viewer --extra experiment --extra robot`, then `uv run pytest`. Expect 406 passed (403 passed, 3 skipped without the Piper voice file).
2. Robot session: master plan Phase 2 (step R0, the reader benchmark on the robot, then `FRIDAY_RUNBOOK.md` steps 1 to 7) with the 35 cut cardstock pieces and the green card.
3. Build lane: master plan Phases 1 and 3 (session, simulation, viewer, launcher, Reachy Mini app) in worktrees under `.worktrees/`.
4. After the robot session: Phase 4 (the app on the robot, rehearsal, tag), Phase 5 (paper), Phase 6 (slides).

## Which model for which spec

The prompts to paste into each Claude Code terminal, with the model, effort and skills for each and the rules that keep token use down, are in `docs/jigsaw/PROMPTS.md`.

| Spec | Model | Effort |
|---|---|---|
| S0 rerun, S5 printing, probes p1 to p4 | none (you run them) | |
| S3 robot I/O | Opus 5.5 | high |
| S4 voice | Sonnet 5.5 | medium |
| S7 viewer | Sonnet 5.5 | high |
| S2 experiments | Opus 5.5 | high |
| S6 app and physical test | Opus 5.5 | high |
| S8 verification | Opus 5.5 (Fable 5.2 optional for the claims check) | high |
| S1 without a mat (optional) | Opus 5.5 | high |

Ultracode stays off everywhere.
