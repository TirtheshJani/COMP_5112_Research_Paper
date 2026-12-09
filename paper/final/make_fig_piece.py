"""Figure fig_piece.pdf for the paper: the printed back grid and one piece. Run from the repository root."""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams.update({"pdf.fonttype": 42, "font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "DejaVu Sans"]})
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

z = np.load("data/patterns/strong_u5_256.npz")
r, c = (int(v) for v in z["shape"])
T = np.unpackbits(z["bits"], bitorder="big")[: r * c].reshape(r, c)
G = T[:72, :52]
fig, ax = plt.subplots(1, 2, figsize=(6.4, 4.3), gridspec_kw={"width_ratios": [52 * 4.3 / 72, 4.3 * 0.62]})
a = ax[0]
a.imshow(1 - G, cmap="gray", vmin=0, vmax=1, interpolation="nearest", extent=(0, 52, 72, 0))
for k in range(8):
    a.plot([1, 51], [1 + 10 * k] * 2, color="#d62728", lw=0.6)
for k in range(6):
    a.plot([1 + 10 * k] * 2, [1, 71], color="#d62728", lw=0.6)
a.add_patch(Rectangle((31, 21), 10, 10, fill=False, ec="#1f77b4", lw=2.0))
a.set_xticks([]); a.set_yticks([]); a.set_title("(a)", fontsize=9)
b = ax[1]
blk = G[21:31, 31:41]
b.imshow(1 - blk, cmap="gray", vmin=0, vmax=1, interpolation="nearest", extent=(31, 41, 31, 21))
for k in range(11):
    b.plot([31, 41], [21 + k] * 2, color="0.6", lw=0.4)
    b.plot([31 + k] * 2, [21, 31], color="0.6", lw=0.4)
b.add_patch(Rectangle((31, 21), 10, 10, fill=False, ec="#1f77b4", lw=2.0))
b.add_patch(Rectangle((34, 24), 5, 5, fill=False, ec="#ff7f0e", lw=2.2))
b.set_xticks([31.5, 34.5, 40.5]); b.set_xticklabels(["31", "34", "40"], fontsize=7)
b.set_yticks([21.5, 24.5, 30.5]); b.set_yticklabels(["21", "24", "30"], fontsize=7)
b.set_title("(b)", fontsize=9)
fig.tight_layout()
fig.savefig(sys.argv[1], bbox_inches="tight")
