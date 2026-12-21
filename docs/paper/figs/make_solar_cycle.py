#!/usr/bin/env python3
"""Altitude of the Ø20 x 120 mm winged can from solar minimum to solar maximum (2019-2024).

Thruster on: moving between 450 and 500 km with solar activity (the 1986-2025
flight, which is at 450 km on 1 January 2019) and held at 450 km.  Thruster off:
the same craft, and the can without wings.  Lower strip: the 81-day mean F10.7
that the altitude rule uses, with its two thresholds.

Reads spacecraft/flights/reference_results/can_20x120/ (written by
spacecraft/flights/scripts/can_20x120_life.py).  Writes solar_cycle.pdf (paper) and
../imgs/solar_cycle.png (READMEs).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "spacecraft/flights/reference_results/can_20x120"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
# file, color, line style, label, label position
LINES = (("1986_moves", "#1c5cab", "-", "thruster on, moves 450–500 km", (2022.15, 511)),
         ("2019_holds_450km", "#1baf7a", "-", "thruster on,\nheld at 450 km", (2024.56, 421)),
         ("2019_thruster_off_no_wings", "#8a5cd6", (0, (4, 1.5)), "thruster off,\nno wings", (2023.5, 285)),
         ("2019_thruster_off", "#eb6834", (0, (4, 1.5)), "thruster off,\nwith wings", (2020.72, 285)))

plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 0.6})


def track(name):
    t = np.loadtxt(DATA / f"{name}.csv", delimiter=",", skiprows=1)
    return t[(t[:, 0] >= 2019) & (t[:, 0] <= 2025)]


fig, (ax, bx) = plt.subplots(2, 1, figsize=(3.5, 2.8), sharex=True, gridspec_kw={"height_ratios": [3.6, 1]})
for name, color, style, label, (x, y) in LINES:
    t = track(name)
    ax.plot(*t.T, color=color, ls=style, lw=1.6, zorder=4 if "moves" in name else 3)
    if t[-1, 1] < 205:                                  # re-entry
        ax.plot(*t[-1], "o", color=color, ms=4.5, mec="white", mew=0.8, clip_on=False, zorder=5)
    ax.text(x, y, label, fontsize=6.5, color=INK2, ha="center" if "moves" in name else "right" if "holds" in name else "left",
            va="bottom" if "moves" in name else "center", linespacing=1.1)
ax.set_ylim(195, 535)
ax.set_ylabel("altitude [km]")

f = np.loadtxt(DATA / "f107_81day.csv", delimiter=",", skiprows=1)
f = f[(f[:, 0] >= 2019) & (f[:, 0] <= 2025)]
bx.fill_between(*f.T, 50, color="#d9d8d3", lw=0)
bx.plot(*f.T, color=INK2, lw=1.0)
bx.set_ylim(50, 250)
bx.set_yticks([100, 200])
bx.set_ylabel("F10.7 [sfu]")
bx.text(2019.1, 100, "solar minimum", fontsize=6.5, color=INK2)
bx.text(2024.45, 222, "solar maximum", fontsize=6.5, color=INK2, ha="right", va="center")
bx.set_xlim(2019, 2025)
bx.set_xticks(range(2019, 2026))
bx.set_xlabel("year")

for a in (ax, bx):
    a.grid(color=GRID, lw=0.5)
    a.set_axisbelow(True)
    for side in ("top", "right"):
        a.spines[side].set_visible(False)
fig.align_ylabels()
fig.tight_layout(h_pad=0.6)
out = Path(__file__).parent
fig.savefig(out / "solar_cycle.pdf")
fig.savefig(out.parent / "imgs" / "solar_cycle.png", dpi=300)
print("wrote solar_cycle.pdf and ../imgs/solar_cycle.png")
