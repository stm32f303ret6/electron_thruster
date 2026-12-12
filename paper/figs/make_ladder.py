#!/usr/bin/env python3
"""Figure: the PIC validation ladder, parameter-only characterization spokes,
and the settled current-collection calibration tree.

Schematic (not data-encoded). Nine RZ ladder stages climb a staircase from the
vacuum electron gun to the full floating thruster (the 200 V anchor), plus the
3D magnetized branch inside ladder/ (boris numerics -> transverse B thruster).
Eight parameter-only RZ characterization spokes fan out from the capstone
anchor, executing the exact capstone code with only config parameters changed.
Alongside, collection_model/ holds the settled closed-cylinder deck and its
two parameter-only studies (ion-mass equivalence and the 3-point slender curve).

    python3 paper/figs/make_ladder.py
    -> paper/imgs/ladder_characterization.png
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "imgs" / "ladder_characterization.png"

# group colours
BLUE = "#1F4FD8"     # electron gun (ladder)
RED = "#C8281E"      # current collection (ladder)
AMBER = "#E07B00"    # capstone (ladder)
PURPLE = "#6D28D9"   # 3D transverse-B branch (ladder/magnetized_3d)
GREEN = "#1E8A2E"    # parameter-only characterization spokes
TEAL = "#0F766E"     # settled current-collection calibration (collection_model)
INK, MUTED = "#1A1C20", "#6A6F78"

# (label, headline result, group colour) -- bottom to top
LADDER = [
    ("negative cathode",       "35 µV error on 100 V",                 BLUE),
    ("electron gun",           "κ = 0.97 / 0.90 / 1.00 as predicted",  BLUE),
    ("voltage bracket",        "0.006 pp spread, 200–300 V",           BLUE),
    ("thermal current",        "within 1 % of theory",                 RED),
    ("spacecraft biased 3 V",  "0.85 of OML ceiling",                  RED),
    ("spacecraft biased 10 V", "0.81 of ceiling, sheath 4.1→6.9 mm",   RED),
    ("spacecraft floating",    "−0.251 V, inside two-model bracket",   RED),
    ("two-node Laplace",       "exact Laplace, 0.0 V violation",       AMBER),
]
ANCHOR = ("full thruster chipsat (RZ capstone)", "200 V  ·  13.65 nN")

# 3D transverse-B branch (lives inside ladder/magnetized_3d/)
LADDER_3D = [
    ("1_boris_numerics",      "3D gyro & E×B vs theory (ω to 3×10⁻⁴)"),
    ("2_transverse_thruster", "3D B = 0 / 30 / 300 µT ⊥ (null at 1×, choke at 10×)"),
]

# Settled current-collection calibration (concept/pic_sims/collection_model/)
COLLECTION_MODEL = [
    ("fixed_bias_can",        "closed Ø10×30.5 mm cylinder, +14 V, 23 µs (0.385 mA)"),
    ("ion_mass_equivalence",  "param-only: 25 / 100 / 400 mₑ agree to 0.48 % (PASS)"),
    ("slender_curve",         "param-only: 4.4 / 14 / 40 V → α = 0.70, βA = 8.9 cm²"),
]

# Eight parameter-only RZ spokes (characterization/, zero new physics)
SPOKES = [
    ("low_power",          "100 V",            "3.42 nN, φ = 5.4 V"),
    ("high_thrust",        "300 V",            "30.13 nN, φ = 36.3 V"),
    ("350V_400km",         "350 V",            "40.48 nN, φ = 48.3 V"),
    ("350V_400km_slender", "350 V, slender",   "43.33 nN, φ = 14.0 V"),
    ("slender_body",       "slender (L/r=6)",  "14.22 nN, φ = 4.4 V"),
    ("thin_plasma",        "n₀ / 3",           "12.39 nN, φ = 42.5 V"),
    ("magnetized_1x",      "B = 30 µT ∥",      "13.64 nN (null)"),
    ("magnetized_10x",     "B = 300 µT ∥",     "−11 % thrust, φ +33 V"),
]
N_LEFT = 4

fig, ax = plt.subplots(figsize=(15.0, 9.4))
ax.set_xlim(-0.8, 19.8)
ax.set_ylim(-0.4, 12.2)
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

# ---------------------------------------------------------------- 3D ladder branch (right of capstone)
b3_x = ax_x + box_w / 2 + 0.75
b3_w = 5.15
b3_y1 = ax_y - 0.55
b3_y2 = ax_y - 1.90
ax.plot([ax_x + box_w / 2, b3_x], [ax_y + 0.45, b3_y1 + 0.42], color=PURPLE, lw=1.8, zorder=2)
ax.plot([b3_x + b3_w / 2, b3_x + b3_w / 2], [b3_y1, b3_y2 + 0.86], color=PURPLE, lw=1.8, zorder=2)

for idx, (name, desc) in enumerate(LADDER_3D):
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

# ---------------------------------------------------------------- spokes (two columns above anchor)
hub = (ax_x, ax_y + 0.10 + box_h + 0.05)
ROW_DY, Y_BASE = 1.05, hub[1] + 0.65
COL_DX = 2.8
for k, (name, axis, result) in enumerate(SPOKES):
    side = -1 if k < N_LEFT else 1
    row = k if k < N_LEFT else k - N_LEFT
    dx, dy = side * COL_DX, Y_BASE + row * ROW_DY
    ax.plot([hub[0], hub[0] + dx], [hub[1], dy], color=GREEN, lw=1.6, zorder=1)
    ax.plot(hub[0] + dx, dy, "o", ms=4.5, color=GREEN, zorder=2)
    tx = hub[0] + dx + side * 0.18
    ha = "right" if side < 0 else "left"
    ax.text(tx, dy + 0.06, name, ha=ha, va="bottom", fontsize=12, color=GREEN,
            fontweight="bold", family="monospace")
    ax.text(tx, dy - 0.08, f"{axis}  ·  {result}", ha=ha, va="top", fontsize=9.8, color=INK)

# ---------------------------------------------------------------- legend / key
kx, ky = -0.65, 11.95
for label, colour in [("characterization (8 RZ param-only spokes)", GREEN),
                      ("collection_model (1 deck + 2 param-only)", TEAL),
                      ("ladder — 3D transverse-B (2 stages)", PURPLE),
                      ("ladder — capstone (2 stages)", AMBER),
                      ("ladder — current collection (4 stages)", RED),
                      ("ladder — electron gun (3 stages)", BLUE)]:
    ax.text(kx, ky, label, fontsize=11.4, color=colour, va="center")
    ky -= 0.48

fig.tight_layout()
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=170, facecolor="white")
print(f"wrote {OUT}")
