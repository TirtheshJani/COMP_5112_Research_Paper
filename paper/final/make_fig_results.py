"""Figure of the simulated experiments. Run from the repository root:
    python paper/final/make_fig_results.py results paper/final/graphics/fig_results.pdf
"""
import csv
import sys
from collections import defaultdict
from math import sqrt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams.update({"pdf.fonttype": 42, "font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "DejaVu Sans"]})
import matplotlib.pyplot as plt

res, out = Path(sys.argv[1]), sys.argv[2]


def wilson(k, n, z=1.959964):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def rows(name):
    with open(res / name, newline="") as f:
        return list(csv.DictReader(f))


STYLE = {("strong", "single"): ("#0072B2", "-", "o", "strong-form, single-window"),
         ("strong", "grid"): ("#0072B2", "--", "s", "strong-form, multi-window"),
         ("orient", "single"): ("#D55E00", "-", "o", "control, single-window"),
         ("orient", "grid"): ("#D55E00", "--", "s", "control, multi-window")}

plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.5), constrained_layout=True)

pooled = defaultdict(lambda: [0, 0])
for r in rows("sim_puzzle.csv"):
    key = (r["finger"], r["pattern"], r["decoder"], int(r["px_per_cell"]))
    pooled[key][0] += int(r["correct"])
    pooled[key][1] += int(r["n"])
scales = sorted({k[3] for k in pooled})
for a, finger, title in ((ax[0], "0", "(a) puzzle, no finger"), (ax[1], "1", "(b) puzzle, with finger")):
    for i, ((pat, dec), (col, ls, mk, lab)) in enumerate(STYLE.items()):
        ks = [pooled[(finger, pat, dec, s)] for s in scales]
        ps = [k / n for k, n in ks]
        ci = [wilson(k, n) for k, n in ks]
        xs = [j + (i - 1.5) * 0.08 for j in range(len(scales))]
        a.errorbar(xs, ps, yerr=[[max(0.0, p - lo) for p, (lo, hi) in zip(ps, ci)], [max(0.0, hi - p) for p, (lo, hi) in zip(ps, ci)]],
                   color=col, ls=ls, marker=mk, ms=3, lw=1, capsize=1.5, label=lab)
    a.set_xticks(range(len(scales)), [str(s) for s in scales])
    a.set_xlabel("pixels per cell")
    a.set_ylim(0, 1.03)
    a.set_title(title, fontsize=8, loc="left")
ax[0].set_ylabel("proportion of correct reads")
ax[1].legend(fontsize=6, frameon=False, loc="lower right")

dense = rows("sim_dense.csv")
labels = ["1 cell"] + sorted({r["noise"] for r in dense if r["arm"] == "noise"}, key=float)
for i, (pat, col, lab) in enumerate((("strong", "#0072B2", "strong-form"), ("orient", "#D55E00", "control"))):
    pts = {}
    for r in dense:
        if r["pattern"] == pat:
            pts["1 cell" if r["arm"] == "forced1" else r["noise"]] = (int(r["wrong"]), int(r["n"]))
    ps = [pts[l][0] / pts[l][1] for l in labels]
    ci = [wilson(*pts[l]) for l in labels]
    xs = [j + (i - 0.5) * 0.12 for j in range(len(labels))]
    ax[2].errorbar(xs, ps, yerr=[[max(0.0, p - lo) for p, (lo, hi) in zip(ps, ci)], [max(0.0, hi - p) for p, (lo, hi) in zip(ps, ci)]],
                   color=col, ls="none", marker="o", ms=3, lw=1, capsize=1.5, label=lab)
ax[2].axvline(0.5, color="0.7", lw=0.6)
ax[2].set_xticks(range(len(labels)), labels)
ax[2].set_xlabel("changed cells (1 cell, or probability q)")
ax[2].set_ylabel("proportion of wrong reads")
ax[2].set_ylim(-0.005, 0.3)
ax[2].set_title("(c) dense tori, single-window", fontsize=8, loc="left")
ax[2].legend(fontsize=6, frameon=False, loc="upper left", bbox_to_anchor=(0.12, 1.0))
fig.savefig(out)
