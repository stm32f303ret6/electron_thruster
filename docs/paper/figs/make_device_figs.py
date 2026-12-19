#!/usr/bin/env python3
"""The paper's operating-sequence cartoon -> ../imgs/concept_steps_mpl.pdf.

    conda activate warpx-cpu-mpich-dev
    python make_device_figs.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

IMGS = Path(__file__).resolve().parent.parent / "imgs"

BODY = "#a93226"
BODY_FILL = "#f5c6c0"
BODY_DARK = "0.15"
CATH = "#1a5276"
CATH_FILL = "#cfe3f5"
BEAM = "#2471a3"
AMB = "0.35"

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "font.family": "serif", "mathtext.fontset": "cm",
})


def concept_steps(out: Path):
    """Six-panel operating sequence (matplotlib redraw of imgs/concept_steps.png)."""
    steps = [
        ("1. initial state", dict(sw=False, beam=False, body=BODY_DARK, ambient=False)),
        ("2. supply switched on", dict(sw=True, beam=False, body=BODY_DARK, ambient=False)),
        ("3. cathode emits, beam accelerated out", dict(sw=True, beam=True, body=BODY_DARK, ambient=False)),
        ("4. body charges positive", dict(sw=True, beam=True, body=BODY, ambient=False)),
        ("5. positive body collects ambient e$^-$", dict(sw=True, beam=True, body=BODY, ambient=True)),
        ("6. steady state: collection = emission", dict(sw=True, beam=True, body=BODY, ambient=True)),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(7.0, 4.0))
    for ax, (title, o) in zip(axes.flat, steps):
        ax.set_aspect("equal"); ax.axis("off")
        ax.set_xlim(-2.7, 3.4); ax.set_ylim(-2.2, 2.2)
        # body: rectangle with a gap (aperture) on the right wall
        c = o["body"]; lw = 2.2
        ax.plot([-2, -2, 2, 2], [-1.5, 1.5, 1.5, 0.35], c=c, lw=lw, solid_capstyle="round")
        ax.plot([2, 2, -2], [-0.35, -1.5, -1.5], c=c, lw=lw, solid_capstyle="round")
        # circuit: left wall -> supply -> switch -> cathode
        ax.plot([-2, -1.3], [0, 0], c="k", lw=0.9)
        ax.plot([-1.3, -1.3], [-0.35, 0.35], c="k", lw=1.8)      # long plate (+)
        ax.plot([-1.1, -1.1], [-0.18, 0.18], c="k", lw=1.8)      # short plate (-)
        ax.text(-1.2, 0.45, "HV supply $V$", fontsize=6.5, ha="center", va="bottom")
        ax.plot([-1.1, -0.3], [0, 0], c="k", lw=0.9)
        if o["sw"]:
            ax.plot([-0.3, 0.3], [0, 0], c="k", lw=0.9)
        else:
            ax.plot([-0.3, 0.25], [0, 0.32], c="k", lw=0.9)
        ax.plot([-0.3, 0.3], [0, 0], "k.", ms=3)
        ax.plot([0.3, 1.2], [0, 0], c="k", lw=0.9)
        ax.plot([1.2, 1.2], [-0.5, 0.5], c=CATH, lw=2.4)           # cathode
        ax.text(1.2, 0.58, "cathode", fontsize=6.5, ha="center", va="bottom", color=CATH)
        if o["beam"]:
            ax.annotate("", xy=(3.2, 0), xytext=(1.3, 0),
                        arrowprops=dict(arrowstyle="-|>", color=BEAM, lw=2.0, mutation_scale=12))
            ax.text(2.6, -0.2, "e$^-$ beam", fontsize=6.5, ha="center", va="top", color=BEAM)
        if o["body"] == BODY:
            ax.text(0.0, 1.38, "+   +   +   +", fontsize=7, ha="center", va="top", color=BODY)
            ax.text(0.0, -1.38, "+   +   +   +", fontsize=7, ha="center", va="bottom", color=BODY)
        if o["ambient"]:
            for (x0, y0, dx, dy) in [(-2.6, 0.9, 0.55, 0), (-2.6, -0.9, 0.55, 0),
                                     (-1.0, 2.1, 0, -0.55), (1.0, 2.1, 0, -0.55),
                                     (-1.0, -2.1, 0, 0.55), (1.0, -2.1, 0, 0.55)]:
                ax.annotate("", xy=(x0 + dx, y0 + dy), xytext=(x0, y0),
                            arrowprops=dict(arrowstyle="-|>", color=AMB, lw=1.0, mutation_scale=8))
            ax.text(-2.65, 1.75, "ambient e$^-$", fontsize=6, ha="left", va="bottom", color=AMB)
        if title.startswith("6."):
            ax.text(0.0, -0.75, "body floats at $+\\varphi$\n$I_{\\rm collected} = I_{\\rm beam}$",
                    fontsize=6.5, ha="center", va="center", color=BODY)
        ax.set_title(title, fontsize=7.5, loc="left", pad=8)
    fig.tight_layout(pad=0.3)
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    concept_steps(IMGS / "concept_steps_mpl.pdf")
