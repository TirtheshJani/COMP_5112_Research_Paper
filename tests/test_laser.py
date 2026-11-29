import re

import cv2
import numpy as np

from jigsaw import geometry as geo
from jigsaw import laser
from jigsaw import types as T

R, C, P = T.PUZZLE_ROWS, T.PUZZLE_COLS, T.PIECE_MM


def _paths(svg, colour):
    return re.findall(rf'<path d="([^"]+)" stroke="{colour}"', svg)


def _segments(d):
    """Parse 'M x y', 'L x y' and 'C x1 y1 x2 y2 x y' into (kind, points) with the start point included."""
    out, cur = [], None
    for kind, nums in re.findall(r"([MLC])([^MLC]*)", d):
        v = np.array(nums.split(), float).reshape(-1, 2)
        if kind == "M":
            cur = v[0]
        else:
            out.append((kind, np.vstack([cur, v])))
            cur = v[-1]
    return out


def _bez(ctrl, t):
    t = np.asarray(t)[:, None]
    return ((1 - t) ** 3) * ctrl[0] + 3 * ((1 - t) ** 2) * t * ctrl[1] + 3 * (1 - t) * (t ** 2) * ctrl[2] + (t ** 3) * ctrl[3]


def _sample(d, n=60):
    pts = []
    for kind, seg in _segments(d):
        pts.append(seg if kind == "L" else _bez(seg, np.linspace(0, 1, n)))
    return np.vstack(pts)


def _count_regions(svg, view, px_per_mm=10):
    x0, y0, w, h = view
    img = np.zeros((int(h * px_per_mm) + 1, int(w * px_per_mm) + 1), np.uint8)
    for d in _paths(svg, laser.RED) + _paths(svg, laser.BLUE):
        pts = np.round((_sample(d) - (x0, y0)) * px_per_mm).astype(np.int32)
        cv2.polylines(img, [pts], False, 255, 1, lineType=8)
    n, _ = cv2.connectedComponents((img == 0).astype(np.uint8), connectivity=4)
    return n - 1


def test_canvas_is_in_millimetres_with_the_blank_at_the_origin():
    svg = laser.cut_svg()
    m = laser.MARGIN
    assert f'width="{geo.W + 2 * m:g}mm" height="{geo.H + 2 * m:g}mm"' in svg
    assert f'viewBox="{-m:g} {-m:g} {geo.W + 2 * m:g} {geo.H + 2 * m:g}"' in svg
    assert _paths(svg, laser.BLUE) == [f"M0 0 L{geo.W:g} 0 L{geo.W:g} {geo.H:g} L0 {geo.H:g} L0 0"]


def test_one_red_path_per_inner_edge_on_the_same_curves_as_the_geometry():
    _, _, vedge, hedge = geo.edges(geo.SEED)
    edges = [e for row in vedge for e in row] + [e for row in hedge for e in row]
    paths = _paths(laser.cut_svg(), laser.RED)
    assert len(paths) == len(edges) == R * (C - 1) + (R - 1) * C
    t = np.linspace(0, 1, 20)
    for d, pts in zip(paths, edges):
        curves = [seg for kind, seg in _segments(d) if kind == "C"]
        assert len(curves) == 3
        got = np.vstack([_bez(curves[0], t), _bez(curves[1], t)[1:], _bez(curves[2], t)[1:]])
        assert np.abs(got - pts).max() < 1e-3


def test_edges_that_meet_the_border_overcut_it():
    lines = [seg for d in _paths(laser.cut_svg(), laser.RED) for kind, seg in _segments(d) if kind == "L"]
    assert len(lines) == 2 * (C - 1) + 2 * (R - 1)
    for seg in lines:
        assert np.isclose(np.linalg.norm(seg[1] - seg[0]), laser.OVERCUT)
        outside = [p for p in seg if p[0] < 0 or p[0] > geo.W or p[1] < 0 or p[1] > geo.H]
        assert len(outside) == 1


def test_cut_file_makes_exactly_35_pieces():
    m = laser.MARGIN
    assert _count_regions(laser.cut_svg(), (-m, -m, geo.W + 2 * m, geo.H + 2 * m)) == R * C + 1   # + outside


def test_sample_cut_is_four_middle_pieces():
    svg = laser.sample_svg()
    assert not _paths(svg, laser.BLUE)
    assert len(_paths(svg, laser.RED)) == 12
    view = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    assert _count_regions(svg, view) == 4 + 1
