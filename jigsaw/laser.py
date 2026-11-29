"""Laser-cut files (SVG, millimetres) for a wooden copy of the puzzle, seen from the picture side.

Blue is the blank: the puzzle's outer rectangle. Red is the inner edges, each written as the three cubic
Beziers that jigsaw.geometry samples, so the cuts follow the printed and modelled outlines exactly. An inner
edge that meets the border runs OVERCUT mm past it, so the edge pieces come free even when the blank sits a
little off centre in its hole. Laser apps (Glowforge included) make one step per stroke colour.
"""
import numpy as np

from jigsaw import geometry as geo
from jigsaw import types as T

MARGIN = 5.0          # mm of empty canvas around the blank
OVERCUT = 1.0         # mm
BLUE, RED = "#0000ff", "#ff0000"
_N = 20               # samples per Bezier in geometry._edge
_T = np.linspace(0, 1, _N)
_BERN = np.stack([(1 - _T) ** 3, 3 * (1 - _T) ** 2 * _T, 3 * (1 - _T) * _T ** 2, _T ** 3], axis=1)


def _f(p) -> str:
    return " ".join(f"{round(float(v), 4):g}" for v in p)


def _controls(pts: np.ndarray) -> list[np.ndarray]:
    """Recover the three cubic Beziers behind one sampled edge (exact: the samples lie on the curves)."""
    out = []
    for k in range(3):
        seg = pts[k * (_N - 1): k * (_N - 1) + _N]
        ctrl = np.linalg.lstsq(_BERN, seg, rcond=None)[0]
        assert np.abs(_BERN @ ctrl - seg).max() < 1e-6, "edge is not three cubic Beziers"
        out.append(ctrl)
    return out


def _on_border(p) -> bool:
    return bool(np.isclose(p[0], 0) or np.isclose(p[0], geo.W) or np.isclose(p[1], 0) or np.isclose(p[1], geo.H))


def _edge_path(pts: np.ndarray, overcut: bool) -> str:
    a, b = pts[0], pts[-1]
    u = (b - a) / np.linalg.norm(b - a)
    d = []
    if overcut and _on_border(a):
        d += [f"M{_f(a - OVERCUT * u)}", f"L{_f(a)}"]
    else:
        d.append(f"M{_f(a)}")
    d += [f"C{_f(c[1])} {_f(c[2])} {_f(c[3])}" for c in _controls(pts)]
    if overcut and _on_border(b):
        d.append(f"L{_f(b + OVERCUT * u)}")
    return " ".join(d)


def _svg(red: list[str], blue: list[str], view: tuple[float, float, float, float]) -> str:
    x, y, w, h = view
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}mm" height="{h:g}mm" viewBox="{x:g} {y:g} {w:g} {h:g}">',
             '<g fill="none" stroke-width="0.1">']
    lines += [f'<path d="{d}" stroke="{BLUE}"/>' for d in blue]
    lines += [f'<path d="{d}" stroke="{RED}"/>' for d in red]
    return "\n".join(lines + ["</g>", "</svg>", ""])


def cut_svg(seed: int = geo.SEED) -> str:
    """The whole puzzle: the blank in blue, the 58 inner edges in red."""
    _, _, vedge, hedge = geo.edges(seed)
    red = [_edge_path(e, True) for row in vedge for e in row] + [_edge_path(e, True) for row in hedge for e in row]
    W, H = geo.W, geo.H
    blank = f"M0 0 L{W:g} 0 L{W:g} {H:g} L0 {H:g} L0 0"
    return _svg(red, [blank], (-MARGIN, -MARGIN, W + 2 * MARGIN, H + 2 * MARGIN))


def sample_svg(seed: int = geo.SEED, r0: int = 3, c0: int = 1) -> str:
    """Pieces (r0..r0+1, c0..c0+1) with their own knobbed outline: a two-minute test of settings and fit."""
    _, _, vedge, hedge = geo.edges(seed)
    P = T.PIECE_MM
    red = [_edge_path(vedge[r][k], False) for r in (r0, r0 + 1) for k in (c0 - 1, c0, c0 + 1)]
    red += [_edge_path(hedge[k][c], False) for k in (r0 - 1, r0, r0 + 1) for c in (c0, c0 + 1)]
    pad = 12.0        # knobs reach about 9.7 mm past the lattice line
    return _svg(red, [], (c0 * P - pad, r0 * P - pad, 2 * P + 2 * pad, 2 * P + 2 * pad))
