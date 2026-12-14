# Orientable binary tori with single-error detection, and a self-locating jigsaw puzzle

Code, data and paper for a COMP 5112 (Research Methodology) project, Lakehead University, Fall 2026, by Tirthesh (TJ) Jani.

A binary torus is 4-orientable when all of its square windows and their quarter turns are distinct (Burns and Mitchell, 1993). This project studies *strong-form* tori, in which the windows and their quarter turns pairwise differ in at least two cells, so that one misread cell is detected instead of giving a wrong position. A 256-by-256 strong-form torus for 5-by-5 windows is printed on the back of a 35-piece jigsaw puzzle, and a Reachy Mini robot reads the back of a piece with its camera and says the piece's row, column and turn.

## The paper

- Source: `paper/final/12outline.tex` (LIPIcs class); PDF: `paper/final/12outline.pdf`.
- Build (the appendix listing uses minted, so Pygments and `-shell-escape` are needed):

  ```
  cd paper/final
  pdflatex -shell-escape 12outline && bibtex 12outline
  pdflatex -shell-escape 12outline && pdflatex -shell-escape 12outline
  ```

- `docs/jigsaw/VERIFICATION_REPORT.md` traces every number in `results/sim_summary.md`, which the paper's simulated results quote, to the committed CSVs (section Q3). It was written on 23 Nov against the outline.

## Reproduce the results

Python 3.12 and [uv](https://docs.astral.sh/uv/).

```
uv sync --extra dev --extra print --extra experiment --extra viewer
uv run pytest
uv run python scripts/reproduce_all.py
```

`reproduce_all.py` clones the current commit, rebuilds the print PDF, runs the tests, reruns both simulations with the seed and sample size stored in the committed CSVs, and compares every regenerated CSV with the one in `results/`. It writes `results/_repro/report.md`. `--skip-sims` gives a quick partial run.

The simulations alone: `scripts/run_sim_puzzle.py` (rendered puzzle) and `scripts/run_sim_dense.py` (dense tori) write `results/sim_puzzle.csv` and `results/sim_dense.csv`, and `scripts/make_figures.py` writes the figures and `results/sim_summary.md`. Both simulation scripts require `--seed` and refuse to run on a tree with uncommitted changes unless `--allow-dirty` is passed.

Robot tests: a recorded live session with the Glowforge laser-cut pieces over a vibrant red matte mat (`results/robot_live_2026-12-13/`) logged 405 processed frames, 140 grid-extracted frames, 40 accepted reads, and 12 spoken announcements across 11 unique pieces (3 orientations) with 0 wrong reads. The scripted 1,400-frame capture (`scripts/run_physical.py` and `scripts/decode_physical.py`) follows the protocol in `docs/jigsaw/FRIDAY_RUNBOOK.md`.

## Run the demo

- `Start Jigsaw Demo.cmd` (or `uv run jigsaw-demo`) starts the robot demo if a Reachy Mini daemon answers at `reachy-mini.local` or `$JIGSAW_HOST`, and the simulation otherwise. `--mode sim` forces the simulation and `--host <address>` names the robot.
- `Start Jigsaw Robot.cmd` and `Start Jigsaw Simulation.cmd` start one mode directly.
- The page opens at `http://127.0.0.1:8765`. The robot needs `uv sync --extra robot --extra voice` as well.
- Hardware: Reachy Mini Wireless; the SDK is pinned to 1.15.0. What is known about the robot is in `docs/jigsaw/ROBOT_NOTES.md`.

## Layout

| Path | What it is |
|---|---|
| `jigsaw/` | The Python package: decoders, camera reader, renderer, pose, print builder, robot and voice adapters, viewer |
| `scripts/` | Experiment scripts, figures, reproduction, robot probes (`scripts/probes/`) |
| `tests/` | The test suite (`tests/robot_live/` needs the robot and is skipped by default) |
| `results/` | The committed CSVs, summaries, figures and probe logs behind the paper (everything else in `results/` is ignored) |
| `data/patterns/` | The strong-form torus and the control tori, with checksums |
| `print/` | The printable puzzle: picture, grid, answer key, how-to |
| `assets/voice/` | Where the Piper voice files go (not committed; see its `README.md`) |
| `paper/` | The final paper in `paper/final/`, and the outline assignment of 23 Nov in `paper/outline-2026-11-23/` |
| `presentation/` | The build files for the slide animation, and the walkthrough animation (HTML and MP4) |
| `docs/DESIGN_RULES.md` | The rules the code follows (comments cite them by number) |
| `docs/jigsaw/` | Interfaces, verification report, runbooks, robot notes and the decision log (see its `README.md`) |
| `apps/reachy_jigsaw/` | The Reachy Mini Control app |
| `viewer-ui/` | Source of the 3D viewer; the built copy is in `jigsaw/viewer/static/` |

## Use of AI tools

This is the statement in the paper (Section 9):

> Anthropic's Claude models (Claude Opus 5.5 and Claude Sonnet 5.5) were used to write and test the programs behind the computational results and the jigsaw reading system, to write the scripts that draw the figures, to check the references, and to help draft and revise the text of this paper. No figure in this paper is a generated image: every figure is drawn by a program from the data or the patterns that it shows. The author is responsible for the content of the paper, including any errors.

## Licence

The code is under the MIT licence (`LICENSE`).
