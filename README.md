# A jigsaw puzzle that knows where each piece goes

Every piece of this puzzle carries a small patch of black and white cells on its back. The patch appears only once in the whole pattern, whichever way the piece is turned, so a camera can read one loose piece and say which row, column and turn it belongs to. A Reachy Mini robot does exactly that, and tells you out loud.

Write-up: https://tirtheshjani.com/projects/self-locating-jigsaw-debruijn-tori

**Status:** finished course project for COMP 5112 (Research Methodology), Lakehead University, Fall 2026, by Tirthesh (TJ) Jani.

![Left: the black and white pattern on the back of the whole puzzle, with the cuts between the 35 pieces in red and one piece outlined in blue. Right: that piece enlarged to 10 by 10 cells, with one 5-by-5 window outlined in orange](paper/final/slides_png/fig_piece.png)

*The back of the puzzle and one piece from it. Any 5-by-5 window on a piece is enough to place it.*

## What came out

- **On the real robot:** in a recorded session of 13 December 2026 (about 137 seconds), the robot read 11 different pieces of a 35-piece laser-cut puzzle, held at three orientations, with no wrong read. The other 24 pieces were not read in that session. Log: [`results/robot_live_2026-12-13/`](results/robot_live_2026-12-13/).
- **In simulation:** when one cell was forced to be misread on the dense test patterns, an ordinary pattern gave a wrong position in 67 of 300 trials and the error-detecting pattern in 0 of 300. On the simulated puzzle, both patterns gave 0 wrong reads in 21,600 trials. Numbers: [`results/sim_summary.md`](results/sim_summary.md).
- **In theory:** for 3-by-3 windows, the largest error-detecting pattern has exactly 36 cells, found by exhaustive search. For 5-by-5 windows the search reached a 256-by-256 pattern. Tables: [`theory/results/`](theory/results/).

## The idea in technical terms

A binary torus is 4-orientable when all of its square windows and their quarter turns are distinct (Burns and Mitchell, 1993). This project studies *strong-form* tori, in which all windows and their quarter turns pairwise differ in at least two cells, so a single misread cell is detected instead of returning a wrong position. The repository holds both parts of the project:

1. **Theory and search (`theory/otorus/`, `theory/results/`):** upper bounds, SAT encoding, independent exhaustive search for 3-by-3 windows, the XOR family, local search up to 256 by 256 for 5-by-5 windows, and a checker for every stored pattern.
2. **Jigsaw and robot (`jigsaw/`, `apps/reachy_jigsaw/`, `viewer-ui/`, `scripts/`):** decoders, vision pipeline, synthetic renderer, simulation experiments, a 3D viewer in the browser, and the Reachy Mini Wireless solver.

## The paper

- Source: `paper/final/12outline.tex` (LIPIcs class) and `paper/final/refs.bib`; compiled PDF: `paper/final/12outline.pdf`.
- Build (Appendix A uses `minted`, so Pygments and `-shell-escape` are required):

  ```bash
  cd paper/final
  pdflatex -shell-escape 12outline && bibtex 12outline
  pdflatex -shell-escape 12outline && pdflatex -shell-escape 12outline
  ```

- `docs/jigsaw/VERIFICATION_REPORT.md` traces every simulation number in `results/sim_summary.md` to the committed CSVs and records the logged live robot session (`results/robot_live_2026-12-13/`).

## Reproduce the theory results (`otorus`)

```bash
cd theory/otorus
python scripts/verify_witnesses.py
```

`verify_witnesses.py` independently checks every stored witness torus in `theory/results/witnesses/` (SAT, local search, interleaving, and XOR families) against its claimed window size, orientability, and minimum Hamming distance. To run the `otorus` test suite (requires `numpy` and `pytest`, plus `python-sat` and `numba` for the SAT and search tests):

```bash
cd theory/otorus
pytest
```

## Reproduce the jigsaw simulations and tests (`jigsaw`)

Python 3.12 and [uv](https://docs.astral.sh/uv/):

```bash
uv sync --extra dev --extra print --extra experiment --extra viewer
uv run pytest
uv run ruff check .
uv run python scripts/reproduce_all.py
```

`reproduce_all.py` clones the current commit, rebuilds the print PDF, runs the tests, reruns both simulations with the seed and sample size stored in the committed CSVs, and compares every regenerated CSV against `results/`. Pass `--skip-sims` for a quick partial run. A full run from a fresh clone has not been completed: the dense simulation matched, and the puzzle simulation stopped when the laptop ran low on memory. In a clean working copy the puzzle simulation gave the same results three times (`docs/jigsaw/VERIFICATION_REPORT.md`, Q1 and Q2).

To run the simulations directly: `scripts/run_sim_puzzle.py` (rendered puzzle) and `scripts/run_sim_dense.py` (dense 6-by-6 tori) write `results/sim_puzzle.csv` and `results/sim_dense.csv`, and `scripts/make_figures.py` generates the figures and `results/sim_summary.md`. Both scripts require `--seed` and refuse a dirty tree unless `--allow-dirty` is passed.

## Robot session and live demo

- **Recorded live session, in detail:** `results/robot_live_2026-12-13/` logs a live session on the Reachy Mini Wireless (daemon 1.16.0) with the 35-piece Glowforge laser-cut puzzle held over a bright red matte backdrop: 405 processed frames, 140 grid-extracted frames, 40 accepted reads, and 12 spoken announcements across 11 distinct pieces (three orientations, advancing the placed board from 17 to 27 of 35 pieces) with 0 wrong reads. The scripted 1,400-frame capture scripts (`scripts/run_physical.py` and `scripts/decode_physical.py`) follow `docs/jigsaw/FRIDAY_RUNBOOK.md`.
- **Run the demo:** `Start Jigsaw Demo.cmd` (or `uv run jigsaw-demo`) connects to a Reachy Mini daemon at `reachy-mini.local` or `$JIGSAW_HOST`, and falls back to simulation otherwise. Use `--mode sim` for simulation or `--host <address>` for a specific robot IP. `Start Jigsaw Robot.cmd` and `Start Jigsaw Simulation.cmd` launch each mode directly.
- The viewer opens at `http://127.0.0.1:8765`. Hardware mode also requires `uv sync --extra robot --extra voice`. Details on the Reachy Mini Wireless setup and SDK (pinned to 1.15.0) are in `docs/jigsaw/ROBOT_NOTES.md`.

## Repository layout

| Path | Contents |
|---|---|
| `theory/otorus/` | Python package, scripts, and tests for Sections 4 to 6 (bounds, SAT solver, exhaustive search, XOR family, local search, witness verifier) |
| `theory/results/` | Theory CSV tables, search logs, and stored witness tori (`theory/results/witnesses/`) |
| `jigsaw/` | Python package for Sections 7 and 8: decoders, camera vision stage, renderer, pose, print builder, robot and voice adapters, viewer server |
| `apps/reachy_jigsaw/` | Reachy Mini Control application wrapper |
| `viewer-ui/` | Source for the 3D browser viewer (built bundle committed in `jigsaw/viewer/static/`) |
| `scripts/` | Jigsaw simulation scripts, figure generator, reproduction runner, and robot probes (`scripts/probes/`) |
| `tests/` | Test suite for `jigsaw` (`tests/robot_live/` requires the robot and is skipped by default) |
| `data/patterns/` | Strong-form and control tori used by the puzzle and simulations, with `SHA256SUMS` |
| `print/` | Front picture, print PDF, preview, and answer key |
| `results/` | Committed simulation CSVs, summaries, figures, probe logs, and live robot session logs (`results/robot_live_2026-12-13/`) |
| `paper/` | Final paper (`paper/final/`) and archived outline assignment (`paper/outline-2026-11-23/`) |
| `presentation/` | Slide animation build scripts and walkthrough animation (HTML and MP4) |
| `docs/` | Code design rules (`docs/DESIGN_RULES.md`) and jigsaw engineering documentation (`docs/jigsaw/`) |
| `assets/voice/` | Piper voice files (git-ignored; see `assets/voice/README.md`) |

## Use of AI tools

This is the disclosure statement in the paper (Section 9):

> Anthropic's Claude models (Claude Opus 5.5 and Claude Sonnet 5.5) with the Claude Code Harness were used to write and test the programs behind the computational results and the jigsaw reading system with the robot. No figure in this paper is a generated image: every figure is drawn by a program from the data or the patterns that it shows. The author is responsible for the content of the paper, including any errors.

## Licence

The code is released under the MIT licence (`LICENSE`).
