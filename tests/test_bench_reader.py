import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("bench_reader", ROOT / "scripts" / "bench_reader.py")
br = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(br)


def test_bench_reads_every_rendered_frame_correctly():
    out = br.bench(frames=3, seed=0)
    assert out["frames"] == 3 and out["correct"] == 3 and out["reads_per_s"] > 0
    source = (ROOT / "scripts" / "bench_reader.py").read_text()
    assert "flask" not in source and "reachy_mini" not in source           # it must run in the robot's bare app environment


def test_beats_open_with_the_demo_pieces_then_cover_the_rest_once():
    beats = br.beats(0)
    assert [(b[0], b[1], b[2]) for b in beats[:5]] == [(0, 0, 0), (1, 2, 1), (3, 4, 2), (5, 1, 0), (6, 3, 3)]
    assert sorted((b[0], b[1]) for b in beats) == [(r, c) for r in range(7) for c in range(5)]
    assert br.beats(0) == br.beats(0) and br.beats(0)[5:] != br.beats(1)[5:]
