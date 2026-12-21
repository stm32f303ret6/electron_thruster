#!/usr/bin/env python3
"""Figure: the RZ ladder, the transverse-field study and the collection model.

Schematic (not data-encoded). Nine RZ steps climb from the vacuum electron gun to
the whole thruster. Separate groups show the independent 3D study and selected
settled closed-cylinder collection runs.

    python3 docs/paper/figs/make_ladder.py
    -> docs/paper/imgs/ladder.png
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "imgs" / "ladder.png"

# group colours
BLUE = "#1F4FD8"     # electron gun (ladder)
RED = "#C8281E"      # current collection (ladder)
AMBER = "#E07B00"    # capstone (ladder)
PURPLE = "#6D28D9"   # transverse-field study (magnetized_3d)
TEAL = "#0F766E"     # settled current-collection calibration (collection_model)
INK, MUTED = "#1A1C20", "#6A6F78"

# (label, headline result, group colour) -- bottom to top
LADDER = [
    ("negative cathode",       "35 µV error on 100 V",                 BLUE),
    ("electron gun",           "κ = 0.97 / 0.90 / 1.00 as predicted",  BLUE),
    ("short gap",              "thruster's gun, 30–500 V, no losses",   BLUE),
    ("thermal current",        "within 1 % of theory",                 RED),
    ("spacecraft biased 3 V",  "0.85 of OML ceiling",                  RED),
    ("spacecraft biased 10 V", "0.81 of ceiling, sheath 4.1→6.9 mm",   RED),
    ("spacecraft floating",    "−0.251 V, inside two-model bracket",   RED),
    ("two-node Laplace",       "exact Laplace, 0.0 V violation",       AMBER),
]
ANCHOR = ("thrust equation, chipsat (RZ capstone)", "200 V  ·  15.7 nN, 0.6 % below ideal")

# Independent transverse-field study (concept/magnetized_3d/)
MAGNETIZED_3D = [
    ("1_boris_numerics",      "3D gyro & E×B vs theory (ω to 3×10⁻⁴)"),
    ("2_transverse_thruster", "5.5 mm body, −0.75 % thrust at 30 µT vs zero field"),
]

# Settled current-collection calibration (concept/collection_model/)
COLLECTION_MODEL = [
    ("fixed_bias_can",        "closed Ø10×30.5 mm cylinder, +14 V, 23 µs (0.385 mA)"),
    ("ion_mass_equivalence",  "param-only: 25 / 100 / 400 mₑ agree to 0.48 % (PASS)"),
    ("slender_curve",         "param-only: 4.4 / 14 / 40 V → α = 0.70, βA = 8.9 cm²"),
]

fig, ax = plt.subplots(figsize=(15.0, 6.6))
ax.set_xlim(-0.8, 19.8)
ax.set_ylim(-0.4, 8.3)
ax.axis("off")

# ---------------------------------------------------------------- staircase
STEP_W, STEP_H = 1.00, 0.72
x0, y0 = 1.5, 0.0
xs, ys = [x0], [y0]
for i in range(len(LADDER) + 1):
    xs += [x0 + (i + 1) * STEP_W, x0 + (i + 1) * STEP_W]
    ys += [y0 + i * STEP_H, y0 + (i + 1) * STEP_H]
xs.append(xs[-1] + 0.5)
ys.append(ys[-1])
ax.plot(xs, ys, color=INK, lw=2.0, solid_joinstyle="miter", zorder=2)

for i, (label, result, colour) in enumerate(LADDER):
    tx = x0 + (i + 1) * STEP_W - 0.08
    ty = y0 + i * STEP_H
    ax.text(tx, ty + 0.34, label, ha="right", va="center", fontsize=12.5, color=colour,
            fontweight="bold")

# anchor box on the top tread
n = len(LADDER)
ax_x = x0 + (n + 1) * STEP_W + 0.45
ax_y = y0 + n * STEP_H
box_w, box_h = 5.5, 1.05
box = FancyBboxPatch((ax_x - box_w / 2, ax_y + 0.10), box_w, box_h,
                     boxstyle="round,pad=0.04,rounding_size=0.14",
                     fc="#FFF4E5", ec=AMBER, lw=2.0, zorder=3)
ax.add_patch(box)
ax.text(ax_x, ax_y + 0.10 + box_h * 0.68, ANCHOR[0], ha="center", va="center", fontsize=12.2,
        color=AMBER, fontweight="bold", zorder=4)
ax.text(ax_x, ax_y + 0.10 + box_h * 0.27, ANCHOR[1], ha="center", va="center", fontsize=11,
        color=INK, zorder=4)

# ---------------------------------------------------------------- independent 3D study
b3_x = ax_x + box_w / 2 + 0.75
b3_w = 5.15
b3_y1, b3_y2 = 6.05, 4.70
ax.text(b3_x, b3_y1 + 1.20, "magnetized_3d  ·  transverse field",
        fontsize=12, color=PURPLE, fontweight="bold", va="center")
ax.plot([b3_x + b3_w / 2, b3_x + b3_w / 2], [b3_y1, b3_y2 + 0.86], color=PURPLE, lw=1.8, zorder=2)

for idx, (name, desc) in enumerate(MAGNETIZED_3D):
    by = b3_y1 if idx == 0 else b3_y2
    b3 = FancyBboxPatch((b3_x, by), b3_w, 0.86,
                        boxstyle="round,pad=0.04,rounding_size=0.12",
                        fc="#F5F3FF", ec=PURPLE, lw=1.6, zorder=3)
    ax.add_patch(b3)
    ax.text(b3_x + 0.16, by + 0.57, name, ha="left", va="center", fontsize=10.8,
            color=PURPLE, fontweight="bold", family="monospace", zorder=4)
    ax.text(b3_x + 0.16, by + 0.23, desc, ha="left", va="center", fontsize=8.8,
            color=INK, zorder=4)

# ---------------------------------------------------------------- collection_model block (lower right)
cm_ys = (2.45, 1.38, 0.31)
cm_h = 0.80
ax.text(b3_x, cm_ys[0] + cm_h + 0.34, "collection_model  ·  selected stages",
        fontsize=12, color=TEAL, fontweight="bold", va="center")
for y_top, y_bot in zip(cm_ys[:-1], cm_ys[1:]):
    ax.plot([b3_x + b3_w / 2, b3_x + b3_w / 2], [y_top, y_bot + cm_h],
            color=TEAL, lw=1.6, zorder=2)

for (name, desc), cy in zip(COLLECTION_MODEL, cm_ys):
    cb = FancyBboxPatch((b3_x, cy), b3_w, cm_h,
                        boxstyle="round,pad=0.04,rounding_size=0.12",
                        fc="#F0FDFA", ec=TEAL, lw=1.5, zorder=3)
    ax.add_patch(cb)
    ax.text(b3_x + 0.16, cy + 0.53, name, ha="left", va="center", fontsize=10.5,
            color=TEAL, fontweight="bold", family="monospace", zorder=4)
    ax.text(b3_x + 0.16, cy + 0.21, desc, ha="left", va="center", fontsize=8.4,
            color=INK, zorder=4)

# ---------------------------------------------------------------- legend / key
kx, ky = -0.65, 7.25
ax.text(kx, ky, "ladder  ·  RZ verification", fontsize=12, color=INK, fontweight="bold", va="center")
ky -= 0.48
for label, colour in [("capstone (2 stages)", AMBER),
                      ("current collection (4 stages)", RED),
                      ("electron gun (3 stages)", BLUE)]:
    ax.text(kx, ky, label, fontsize=11.4, color=colour, va="center")
    ky -= 0.48

fig.tight_layout()
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=170, facecolor="white")
print(f"wrote {OUT}")
