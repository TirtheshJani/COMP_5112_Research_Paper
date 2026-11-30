"""Pure helpers of probe 7 (reading mat check). No robot."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from jigsaw import vision

PROBE = Path(__file__).resolve().parents[1] / "scripts" / "probes" / "p7_mat.py"
spec = importlib.util.spec_from_file_location("p7_mat", PROBE)
p7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p7)


def frame(bgr) -> np.ndarray:
    return np.full((90, 160, 3), bgr, np.uint8)


@pytest.mark.parametrize("bgr", [(0, 200, 0), (200, 0, 200), (0, 120, 255), (255, 80, 0)])
def test_a_saturated_bright_mat_of_any_hue_is_not_paper(bgr):
    assert p7.paper_fraction(frame(bgr)) == 0.0


@pytest.mark.parametrize("bgr", [(200, 200, 200), (190, 205, 215), (30, 30, 30)])
def test_grey_pastel_and_dark_sheets_count_as_paper(bgr):
    assert p7.paper_fraction(frame(bgr)) == 1.0


def test_paper_fraction_uses_the_reader_thresholds():
    # saturation exactly at the reader's limit is mat, one below is paper (jigsaw/vision.py paper_mask)
    hsv_at = np.full((10, 10, 3), (60, vision.SAT_MAX, 200), np.uint8)
    hsv_below = np.full((10, 10, 3), (60, vision.SAT_MAX - 1, 200), np.uint8)
    import cv2
    assert p7.paper_fraction(cv2.cvtColor(hsv_at, cv2.COLOR_HSV2BGR)) == 0.0
    assert p7.paper_fraction(cv2.cvtColor(hsv_below, cv2.COLOR_HSV2BGR)) == 1.0


def test_paper_fraction_reads_exactly_the_centre_half():
    f = frame((200, 200, 200))                     # grey border, 90 x 160
    f[22:67, 40:120] = (0, 200, 0)                 # exactly [h//4:3h//4, w//4:3w//4] is mat
    assert p7.paper_fraction(f) == 0.0
    f[22, 40] = (200, 200, 200)                    # one grey pixel inside the centre is seen
    assert p7.paper_fraction(f) > 0.0


def test_the_reader_finds_no_piece_on_a_plain_mat_but_finds_a_white_wall_at_the_edge():
    mat = np.full((720, 1280, 3), (0, 200, 0), np.uint8)
    assert p7.reader_sees_paper(mat) is False
    mat[:, :200] = (230, 230, 230)                 # a white wall along the left edge, outside the centre half
    assert p7.paper_fraction(mat) == 0.0
    assert p7.reader_sees_paper(mat) is True


def test_verdict_needs_a_clean_centre_and_nothing_the_reader_takes_for_a_piece():
    assert p7.verdict(0.05, False).startswith("PASS")
    assert p7.verdict(0.051, False).startswith("FAIL")
    assert p7.verdict(0.0, True).startswith("FAIL")


def test_main_exits_1_when_there_are_too_few_frames(monkeypatch):
    import sys
    import types
    class Media:
        def get_frame(self):
            return None
    class Mini:
        media = Media()
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
    monkeypatch.setitem(sys.modules, "reachy_mini", types.SimpleNamespace(ReachyMini=lambda **k: Mini()))
    monkeypatch.setitem(sys.modules, "_tee", types.SimpleNamespace(tee=lambda name: None))
    monkeypatch.setattr(p7, "TIMEOUT_S", 0.01)
    monkeypatch.setattr(sys, "argv", ["p7_mat.py", "--host", "x"])
    assert p7.main() == 1
