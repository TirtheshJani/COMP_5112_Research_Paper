"""How fast PieceReader reads on this machine (master plan Phase 0, run as step R0 on the robot).

    uv run python scripts/bench_reader.py [--frames 20] [--seed 0]

Frames are rendered with the frozen core renderer before the clock starts: each piece back at its turn,
as a still frame (no slide, no thumb, no wobble), 1280 x 720, tilt 0.03, 16 px per cell. That is what
jigsaw.sim.render_scene gives for a still beat. Only PieceReader.read is timed. The pieces follow the
demo opening and then a seeded order (the same rule as jigsaw.sim.script in the P1 spec, S2). This file
imports only jigsaw core so it runs in the robot's app environment before the rest of the demo is there.
"""
import argparse
import time

import numpy as np

from jigsaw.reader import PieceReader
from jigsaw.render import photograph, piece_back
from jigsaw.types import PUZZLE_COLS, PUZZLE_ROWS, Read

PX_PER_CELL = 16.0
TILT = 0.03
SIZE = (1280, 720)
DEMO = ((0, 0, 0, 1), (1, 2, 1, 2), (3, 4, 2, 3), (5, 1, 0, 4), (6, 3, 3, 5))   # (row, col, turn, seed)


def beats(seed: int) -> list[tuple[int, int, int, int]]:
    """35 (row, col, turn, render seed): the five demo pieces, then the other 30 in a seeded order."""
    rng = np.random.default_rng(seed)
    opening = {(r, c) for r, c, _, _ in DEMO}
    rest = [(r, c) for r in range(PUZZLE_ROWS) for c in range(PUZZLE_COLS) if (r, c) not in opening]
    out = list(DEMO)
    for i in rng.permutation(len(rest)):
        r, c = rest[i]
        out.append((r, c, int(rng.integers(4)), int(rng.integers(1, 2**31))))
    return out


def frame(row: int, col: int, turn: int, seed: int) -> np.ndarray:
    gray, alpha = piece_back(row, col, PX_PER_CELL)
    return photograph(gray, alpha, np.random.default_rng(seed), 90.0 * turn, tilt=TILT, size=SIZE)


def bench(frames: int = 20, seed: int = 0) -> dict:
    todo = beats(seed)[:frames]
    images = [frame(*b) for b in todo]
    reader = PieceReader()
    correct = 0
    t0 = time.perf_counter()
    for (row, col, turn, _), image in zip(todo, images):
        correct += reader.read(image) == Read(row, col, turn)
    seconds = time.perf_counter() - t0
    return {"frames": len(todo), "correct": correct, "seconds": seconds, "reads_per_s": len(todo) / seconds}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--frames", type=int, default=20)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args(argv)
    out = bench(a.frames, a.seed)
    print(f"{out['frames']} frames, {out['correct']} correct, {out['seconds']:.1f} s, {out['reads_per_s']:.1f} reads per second")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
