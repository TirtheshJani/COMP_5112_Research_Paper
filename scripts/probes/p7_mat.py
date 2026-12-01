"""Probe 7: is the reading mat coloured enough for the reader? Moves nothing.

    python scripts/probes/p7_mat.py [--host 10.0.0.100] [--frames 5]

Prop the mat upright 35 to 40 cm in front of the robot so it fills the camera view, nothing in front of it. The reader finds the piece as the
largest region of low saturation or low brightness (jigsaw/vision.py paper_mask, SAT_MAX and DARK_MAX), so the
mat's hue does not matter: it must simply not look like paper. For each frame this prints the median hue,
saturation and brightness of the centre half and the fraction of those pixels the reader would count as paper,
then runs the reader's own paper_mask on the whole frame. PASS: at most 5 percent of the centre counted as paper
in every frame, and paper_mask finds nothing anywhere in any frame. A pastel, grey or dark sheet fails; so does
a white wall or table visible at the edge of the view, because the reader would take it for a piece.
Output: results/probes/p7.txt. Exit code 0 on PASS, 1 on FAIL.
"""
import argparse
import sys
import time

import cv2
import numpy as np

from jigsaw.vision import DARK_MAX, SAT_MAX, paper_mask

MAX_PAPER = 0.05
TIMEOUT_S = 20.0


def centre(bgr: np.ndarray) -> np.ndarray:
    h, w = bgr.shape[:2]
    return bgr[h // 4: 3 * h // 4, w // 4: 3 * w // 4]


def paper_fraction(bgr: np.ndarray) -> float:
    """Fraction of the centre half that paper_mask would count as paper (low saturation or dark)."""
    hsv = cv2.cvtColor(centre(bgr), cv2.COLOR_BGR2HSV)
    return float(((hsv[..., 1] < SAT_MAX) | (hsv[..., 2] < DARK_MAX)).mean())


def reader_sees_paper(bgr: np.ndarray) -> bool:
    """True if the reader's paper_mask finds a piece-sized paper region anywhere in the frame."""
    return paper_mask(bgr) is not None


def verdict(fraction: float, sees_paper: bool) -> str:
    if fraction > MAX_PAPER:
        return f"FAIL: {fraction:.3f} of the mat looks like paper (limit {MAX_PAPER}); use a more strongly coloured, brighter mat"
    if sees_paper:
        return ("FAIL: the reader finds a paper-like region in the view (a white wall, table or sheet at the edge?); "
                "make the mat fill the view")
    return f"PASS: {fraction:.3f} of the mat looks like paper (limit {MAX_PAPER}) and the reader finds no piece"


def main() -> int:
    from _tee import tee
    tee("p7")
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="reachy-mini.local")
    ap.add_argument("--frames", type=int, default=5)
    a = ap.parse_args()
    from reachy_mini import ReachyMini

    worst, sees, n, seen = 0.0, False, 0, 0
    with ReachyMini(connection_mode="network", host=a.host) as mini:
        t0 = time.monotonic()
        while n < a.frames and time.monotonic() - t0 < TIMEOUT_S:
            f = mini.media.get_frame()
            if f is None:
                time.sleep(0.05)
                continue
            seen += 1
            if seen <= 3:
                continue                      # let the exposure settle
            n += 1
            hsv = cv2.cvtColor(centre(f), cv2.COLOR_BGR2HSV)
            frac, found = paper_fraction(f), reader_sees_paper(f)
            worst, sees = max(worst, frac), sees or found
            med = [int(np.median(hsv[..., i])) for i in range(3)]
            print(f"frame {n}: centre median H={med[0]} S={med[1]} V={med[2]}  paper fraction {frac:.3f}  "
                  f"reader finds paper: {found}")
            time.sleep(0.3)
    if n < a.frames:
        print(f"FAIL: {n} of {a.frames} frames in {TIMEOUT_S:.0f} s")
        return 1
    v = verdict(worst, sees)
    print(v)
    return 0 if v.startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
