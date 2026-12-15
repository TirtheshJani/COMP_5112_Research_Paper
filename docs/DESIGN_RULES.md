# Design rules for the Reachy jigsaw code

The numbers this code produces are reported in a paper, so correctness and reproducibility matter more than features. These rules held while the code was written, and comments in the code refer to them by number ("docs/DESIGN_RULES.md rule 5").

## Rules

1. The function signatures, dataclasses and CSV columns listed in `docs/jigsaw/CONTRACTS.md` are frozen. One of them changes only together with an entry in `docs/jigsaw/DECISIONS.md` that says what changed and why.
2. The core modules (`types`, `patch`, `geometry`, `decode`, `vision`, `render`, `reader`, `pose`, `stable`) never import `reachy_mini`, an audio library, Flask, or anything that needs hardware. Tests for them run on a machine with no robot.
3. Imports of `reachy_mini`, `piper`, `faster_whisper` and `onnxruntime` are inside functions or inside the adapter modules named in the contracts, so that `import jigsaw` works without them.
4. Every experiment script takes a `--seed`, writes a CSV whose last columns are `seed` and `commit`, and refuses to run with uncommitted changes unless `--allow-dirty` is passed.
5. Never tune a threshold to remove a wrong read. A wrong read on a strong-form pattern with at most one misread cell contradicts a proposition in the paper. Save the frame to `results/findings/`, stop, and report.
6. One owner for robot motion and one owner for robot audio output: only `jigsaw/robot/reachy.py` calls `goto_target`, and only `jigsaw/robot/reachy.py` calls `push_audio_sample`. The probe `scripts/probes/p4_nod.py` is the one exception, and it moves nothing without `--move`.
7. Do not call `wake_up()`, `goto_sleep()`, `play_move()`, `play_sound()`, `start_head_tracking()` or `enable_wobbling()`. They start daemon-side motion or audio that conflicts with ours.
8. Anything learned from documentation and not yet run on the robot is marked `# UNVERIFIED:` with the source file. Remove the mark only after a probe in `scripts/probes/` has run and its output is saved in `results/probes/`.
9. No paid or cloud services. Speech synthesis and recognition run locally.
10. No em dashes anywhere.

## Conventions

- Python 3.12, `uv` for the environment, `pytest` for tests, `ruff` for lint. Type hints on public functions.
- Keep it simple: no plugin systems, no configuration files, and no abstract base classes beyond the Protocols in `jigsaw/types.py`. A function with arguments is the default.
- Images inside this code are BGR `uint8` (OpenCV order). Adapters convert at the boundary.
- A quarter turn is counter-clockwise as seen in the image. `turn = k` means the camera sees the piece back rotated by `k` quarter turns counter-clockwise from its upright printed orientation.
- Rows and columns are zero-based in code and one-based in anything spoken or displayed.
- The back of the puzzle is a mirror of the front: front lattice cell `(i, j)` carries `G[i + 1, 49 - j + 1]` (`patch.front_to_g`). A `Read` is already in front coordinates (row 0 is the top row of the picture), so nothing downstream mirrors again.
- The camera reads pieces over a strongly coloured reading mat (green in the tests). Without it `read_grid` rejects; it never guesses.
- pytest is already quiet (`-q` in `pyproject.toml`); adding another `-q` hides the summary line.
