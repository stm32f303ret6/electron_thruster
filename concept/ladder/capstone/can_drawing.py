"""Drawing of the chipsat (slender can, gun on a pedestal), from a config's `geometry` block.

Used by the two capstone stages' viz/schematic.py and by the paper's geometry figure.
Red = spacecraft body, blue = cathode, in every figure.
"""
from __future__ import annotations

import numpy as np

BODY_EDGE, BODY_FILL = "#a93226", "#f5c6c0"
CATH_EDGE, CATH_FILL = "#1a5276", "#cfe3f5"
BEAM, AMBIENT = "#2471a3", "0.45"
S = 1e3                                       # m -> mm
C30, S30 = np.cos(np.radians(30)), np.sin(np.radians(30))
SIL_TOP, SIL_BOT = np.pi / 4, np.pi + np.pi / 4
GAP_CELLS = 2 * 0.15                          # [mm] cathode-to-floor clearance, two cells


def iso(x, y, z=0.0):
    x, y, z = (np.asarray(a, float) for a in (x, y, z))
    return C30 * (x - y), S30 * (x + y) + z


def ell(a, r, t0=0.0, t1=2 * np.pi, n=300):
    t = np.linspace(t0, t1, n)
    return iso(a, r * np.cos(t), r * np.sin(t))


def derive(geo: dict) -> dict:
    """The can's numbers in mm (mirrors helpers.Geometry)."""
    g = {k: v * S for k, v in geo.items()}
    zlidb = g["z_top"] - g["lid_thickness"]
    zfloort = zlidb - g["cathode_standoff"]
    return dict(rp=g["r_probe"], ri=g["r_probe"] - g["wall_thickness"], zb=g["z_bot"], zt=g["z_top"],
                zlidb=zlidb, zfloort=zfloort, zfloorb=zfloort - g["floor_thickness"],
                cap_top=g["z_bot"] + g["floor_thickness"], r_slit=g["r_slit"], r_cath=g["r_cathode"],
                r_cath_out=g["r_cathode"] + GAP_CELLS, r_emit=g.get("emit_radius"),
                gap=g["cathode_standoff"], L=g["z_top"] - g["z_bot"])


def dim_line(ax, p1, p2, label, offset, fontsize=9):
    p1, p2, n = np.array(p1, float), np.array(p2, float), np.array(offset, float)
    for p in (p1, p2):
        tip = p + n * 1.15
        ax.plot([p[0], tip[0]], [p[1], tip[1]], "k-", lw=0.35, clip_on=False, zorder=8)
    ax.annotate("", xy=p2 + n, xytext=p1 + n, zorder=8,
                arrowprops=dict(arrowstyle="<->", color="black", lw=0.6, shrinkA=0, shrinkB=0))
    ax.text(*((p1 + p2) / 2 + n), label, fontsize=fontsize, ha="center", va="center", zorder=20,
            bbox=dict(facecolor="white", edgecolor="none", pad=1))


def leader(ax, anchor, text, offset, fontsize=9, color="black", **kw):
    a = np.array(anchor, float)
    tip = a + np.array(offset, float)
    ax.plot([a[0], tip[0]], [a[1], tip[1]], color=color, lw=0.6, clip_on=False, zorder=19)
    ax.plot(*a, ".", color=color, ms=4, clip_on=False, zorder=19)
    right = offset[0] > 0
    ax.text(tip[0] + (0.02 if right else -0.02) * np.ptp(ax.get_xlim()) / 2, tip[1], text, zorder=20,
            fontsize=fontsize, ha="left" if right else "right", va="center", color=color, **kw)


def draw_can(ax, D: dict) -> None:
    """The whole can, isometric, cut along its axis."""
    from matplotlib.patches import Polygon

    def arc(a, r, front, **kw):
        ax.plot(*ell(a, r, *((SIL_BOT, SIL_TOP + 2 * np.pi) if front else (SIL_TOP, SIL_BOT))), **kw)

    def rect(z0, z1, r0, r1, fill, edge, **kw):
        ax.add_patch(Polygon([iso(z0, r0), iso(z0, r1), iso(z1, r1), iso(z1, r0)], closed=True,
                             facecolor=fill, edgecolor=edge, zorder=5, **kw))

    rp, ri, zb, zt = D["rp"], D["ri"], D["zb"], D["zt"]
    ax.plot(*iso(np.array([zb - 3, zt + 9]), 0), "k-.", lw=0.4, dashes=(8, 3, 2, 3), zorder=0)
    for z in (zb, zt):
        arc(z, rp, False, color=BODY_EDGE, lw=0.8)
    for angle in (SIL_TOP, SIL_BOT):
        for r, lw, al in ((rp, 0.8, 1.0), (ri, 0.5, 0.4)):
            ax.plot(*iso(np.array([zb, zt]), r * np.cos(angle), r * np.sin(angle)),
                    color=BODY_EDGE, lw=lw, alpha=al, zorder=4)
    for s in (1, -1):
        rect(zb, zt, s * ri, s * rp, BODY_FILL, BODY_EDGE, lw=1.0)
        rect(D["zlidb"], zt, s * D["r_slit"], s * ri, BODY_FILL, BODY_EDGE, lw=1.0)
        rect(D["zfloorb"], D["zfloort"], s * D["r_cath_out"], s * ri, BODY_FILL, BODY_EDGE, lw=0.8)
    rect(zb, D["cap_top"], -ri, ri, BODY_FILL, BODY_EDGE, lw=0.8)
    rect(D["zfloorb"], D["zfloort"], -D["r_cath"], D["r_cath"], CATH_FILL, CATH_EDGE, lw=1.0)
    for z in (zb, zt):
        arc(z, rp, True, color=BODY_EDGE, lw=1.1, zorder=6)
        arc(z, ri, True, color=BODY_EDGE, lw=0.7, zorder=6)
    arc(zt, D["r_slit"], True, color=BODY_EDGE, lw=0.8, zorder=6)
    if D["r_emit"]:
        ax.annotate("", xy=iso(zt + 8.0, 0), xytext=iso(zt + 0.8, 0), zorder=7,
                    arrowprops=dict(arrowstyle="-|>", color=BEAM, lw=2.0))


def draw_gun(ax, D: dict) -> None:
    """Close-up of the gun: flat cut through the axis, z across, r up and down."""
    from matplotlib.patches import Rectangle

    def both(z0, z1, r0, r1, fill, edge):
        for lo, hi in ((r0, r1), (-r1, -r0)):
            ax.add_patch(Rectangle((z0, lo), z1 - z0, hi - lo, facecolor=fill, edgecolor=edge, lw=1.0))

    z0 = D["zfloorb"] - 1.2
    both(z0, D["zt"], D["ri"], D["rp"], BODY_FILL, BODY_EDGE)
    both(D["zlidb"], D["zt"], D["r_slit"], D["ri"], BODY_FILL, BODY_EDGE)
    both(D["zfloorb"], D["zfloort"], D["r_cath_out"], D["ri"], BODY_FILL, BODY_EDGE)
    ax.add_patch(Rectangle((D["zfloorb"], -D["r_cath"]), D["zfloort"] - D["zfloorb"], 2 * D["r_cath"],
                           facecolor=CATH_FILL, edgecolor=CATH_EDGE, lw=1.0))
    e = D["r_emit"]
    if e:
        ax.fill_between([D["zfloort"], D["zt"] + 2.6], [-e, -1.25 * e], [e, 1.25 * e], color=BEAM, alpha=0.25, lw=0)
        ax.annotate("", xy=(D["zt"] + 2.6, 0), xytext=(D["zfloort"], 0),
                    arrowprops=dict(arrowstyle="-|>", color=BEAM, lw=1.6))
    dim_line(ax, (D["zfloort"], 3.2), (D["zlidb"], 3.2), "", (0, 0))
    ax.text((D["zfloort"] + D["zlidb"]) / 2, 3.55, f"{D['gap']:.1f}\nmm", fontsize=8, ha="center", va="bottom", zorder=20)
    dim_line(ax, (D["zt"], -D["r_slit"]), (D["zt"], D["r_slit"]), f"{2 * D['r_slit']:.0f} mm", (3.3, 0))
    dim_line(ax, (D["zfloorb"], -D["r_cath"]), (D["zfloorb"], D["r_cath"]), f"{2 * D['r_cath']:.0f} mm", (-0.9, 0))


def device_figure(out, geo, *, body, cathode, beam=None, title=None, figsize=(7.2, 3.3), fontsize=9, dpi=300):
    """(a) the whole can to scale, (b) the gun.  `body`, `cathode`, `beam` are the labels."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    D = derive(geo)
    fig, (a, b) = plt.subplots(1, 2, figsize=figsize, gridspec_kw=dict(width_ratios=[1.75, 1]), facecolor="white")
    fig.subplots_adjust(left=0.01, right=0.99, bottom=0.02, top=0.84 if title else 0.93, wspace=0.02)
    for ax in (a, b):
        ax.set_aspect("equal"); ax.axis("off")
    a.set_xlim(-33, 14); a.set_ylim(-22, 8.5)
    b.set_xlim(-5.2, 5.6); b.set_ylim(-7.0, 6.2)
    draw_can(a, D)
    perp = np.array([S30, -C30])
    dim_line(a, iso(D["zb"], -D["rp"]), iso(D["zt"], -D["rp"]), f"{D['L']:.1f} mm", perp * 2.2, fontsize)
    leader(a, iso((D["zb"] + D["zt"]) / 2 - 4, D["rp"]), body, (-3.5, 6.5), fontsize, BODY_EDGE)
    a.text(*(np.array(iso(D["zb"], 0)) + (-7.5, -5.0)), f"{2 * D['rp']:.0f} mm\ndiameter", fontsize=fontsize, ha="right", va="center")
    if beam:
        a.text(*(np.array(iso(D["zt"] + 8.4, 0)) + (0, 0.9)), beam, fontsize=fontsize, color=BEAM, ha="center", va="bottom")
    draw_gun(b, D)
    b.text(D["zfloort"] + 0.2, -6.0, cathode, fontsize=fontsize, color=CATH_EDGE, ha="center", va="top")
    b.plot([D["zfloorb"] + 0.2] * 2, [-1.2, -5.8], color=CATH_EDGE, lw=0.6, zorder=19)
    b.plot(D["zfloorb"] + 0.2, -1.2, ".", color=CATH_EDGE, ms=4, zorder=19)
    a.set_title("(a) the spacecraft", loc="left", fontsize=fontsize + 1)
    b.set_title("(b) its electron gun", loc="left", fontsize=fontsize + 1)
    if title:
        fig.suptitle(title, fontsize=fontsize + 4, fontweight="bold", y=0.98)
    fig.savefig(out, dpi=dpi, bbox_inches="tight", pad_inches=0.04, facecolor="white")
    plt.close(fig)
    print("wrote", out)
