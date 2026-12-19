#!/usr/bin/env python3
"""Cross-section of the 1.5 mm gun test, to scale -> schematic_3_short_gap.png."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

CASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CASE), str(CASE.parents[2])]
from helpers import load_config  # noqa: E402

BODY, BODY_FILL = "#a93226", "#f5c6c0"
CATH, CATH_FILL = "#1a5276", "#cfe3f5"
BEAM = "#2471a3"
S = 1e3  # m -> mm


def dim(ax, p, q, text, at, **kw):
    ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="<->", color="black", lw=1.1, shrinkA=0, shrinkB=0))
    ax.text(*at, text, fontsize=13, **kw)


def main():
    cfg = load_config(CASE / "config.yaml", scenario="A_30v_floor")
    z0, z1, R = cfg.z_min * S, cfg.z_max * S, cfg.r_max * S
    za, t = cfg.anode_z_front * S, cfg.anode_thickness * S
    re, rh, w = cfg.emit_radius * S, cfg.hole_radius * S, 0.18

    fig, ax = plt.subplots(figsize=(9.5, 8.6), facecolor="white")
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((z0 - w, -R), w, 2 * R, fc=CATH_FILL, ec=CATH, lw=1.6))
    ax.add_patch(Rectangle((z1, -R), w, 2 * R, fc="0.9", ec="0.25", lw=1.6))
    for y in (rh, -R):
        ax.add_patch(Rectangle((za, y), t, R - rh, fc=BODY_FILL, ec=BODY, lw=1.6))
    ax.add_patch(Polygon([(z0, -re), (z0, re), (z1, 1.7 * re), (z1, -1.7 * re)], fc=BEAM, alpha=0.22, lw=0))
    ax.annotate("", xy=(z1 - 0.05, 0), xytext=(z0 + 0.05, 0), arrowprops=dict(arrowstyle="-|>", color=BEAM, lw=2.6))
    ax.plot([z0 - 0.5, z1 + 0.5], [0, 0], "k-.", lw=0.6, zorder=0)

    top = dict(ha="center", va="bottom", fontsize=14, fontweight="bold")
    ax.text(z0 - w / 2, R + 0.2, "cathode\n−30 or −500 V", color=CATH, **top)
    ax.text(za + t / 2, R + 0.2, "lid\n0 V", color=BODY, **top)
    ax.text(z1 + w / 2, R + 0.2, "collector\n0 V", color="0.25", **top)
    ax.text((za + t + 0.3 + z1) / 2, 1.15, "beam", color=BEAM, fontsize=13, ha="center")

    dim(ax, (z0, 3.0), (za, 3.0), "1.5 mm", ((z0 + za) / 2, 3.12), ha="center", va="bottom")
    dim(ax, (za + t + 0.3, -rh), (za + t + 0.3, rh), "4 mm hole", (za + t + 0.42, -1.55), ha="left", va="center")
    dim(ax, (z0 - w - 0.25, -re), (z0 - w - 0.25, re), "1 mm\nemitting\nspot", (z0 - w - 0.4, 0), ha="right", va="center")
    ax.set_xlim(z0 - 1.9, z1 + 1.1)
    ax.set_ylim(-R - 0.2, R + 1.4)
    out = CASE / "viz" / "schematic_3_short_gap.png"
    fig.savefig(out, dpi=170, bbox_inches="tight", facecolor="white", pad_inches=0.2)
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    main()
