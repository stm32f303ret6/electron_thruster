#!/usr/bin/env python3
"""Build static 1920x1080 architecture slides (PNGs + combined PDF).

Phase 1:
  01  Architecture of Simulations (Title)
  02  Electron Thruster Concept Validation (Ladder overview)
  03  Rung 1 — Negative Cathode (electron_gun/1_negative_cathode)
  04  Rung 2 — Electron Gun / Holed Anode (electron_gun/2_electron_gun)
  05  Rung 3 — Voltage Bracket (electron_gun/3_voltage_bracket)
  06  Rung 4 — Thermal Current (current_collection/1_thermal)
  07  Rung 5 — Biased +3 V (current_collection/2_biased_3v)
  08  Rung 6 — Biased +10 V (current_collection/3_biased_10v)
  09  Rung 7 — Floating Sphere (current_collection/4_floating)
  10  Rung 8 — Two-Node Laplace (capstone/1_two_node_laplace)
  11  Rung 9 — Chipsat Thruster / RZ Capstone (capstone/2_chipsat_thruster)

Uses each stage's actual README isometric schematic PNG on a clean light-paper
layout (zero drop shadows, zero synthetic plots). Original files under pic_sims/
are never modified.

Usage:
    PYTHONNOUSERSITE=1 /home/rsc/miniforge3/envs/warpx-cpu-mpich-dev/bin/python \
        assets/slides/build_slides.py
"""
from __future__ import annotations

import base64
import html
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
LADDER = REPO / "pic_sims" / "ladder"
COLLECTION = REPO / "pic_sims" / "collection_model"
OUT_DIR = Path(__file__).resolve().parent

# Exact group palette from paper/figs/make_ladder.py
BLUE = "#1F4FD8"     # electron gun (rungs 1-3)
RED = "#C8281E"      # current collection (rungs 4-7)
AMBER = "#D97706"    # capstone (rungs 8-9)
TEAL = "#0F766E"     # collection_model (3 stages)
INK = "#14161A"
MUTED = "#4B5563"
LIGHT = "#9CA3AF"
RULE = "#E5E7EB"


# ------------------------------------------------------------------ Image Helpers
def trim_white_to_data_uri(img_path: Path, pad: int = 36, max_dim: int = 2000) -> str:
    """Tight-crop excess outer white margin from a README schematic and return PNG data URI."""
    with Image.open(img_path) as im:
        rgb = im.convert("RGB")
        arr = np.asarray(rgb)
        # Non-white mask
        mask = np.any(arr < 245, axis=2)
        if mask.any():
            ys, xs = np.where(mask)
            y0 = max(0, int(ys.min()) - pad)
            y1 = min(arr.shape[0], int(ys.max()) + pad + 1)
            x0 = max(0, int(xs.min()) - pad)
            x1 = min(arr.shape[1], int(xs.max()) + pad + 1)
            rgb = rgb.crop((x0, y0, x1, y1))
        if max(rgb.size) > max_dim:
            rgb.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def render_voltage_bracket_schematic(tmp_dir: Path) -> Path:
    """Render an isometric CAD schematic for 3_voltage_bracket using its own viz/schematic.py
    geometry primitives, with accurate 200 V / 300 V / 92.4 V labels (never modifies pic_sims/)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon

    vb_dir = LADDER / "electron_gun" / "3_voltage_bracket"
    sys.path.insert(0, str(vb_dir))
    spec = importlib.util.spec_from_file_location("vb_schem", vb_dir / "viz" / "schematic.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    cfg = mod.load_config(vb_dir / "config.yaml", scenario="A_200v_anchor_drive")
    S = mod.S
    z0, z1 = cfg.z_min * S, cfg.z_max * S
    rm, re, rh = cfg.r_max * S, cfg.emit_radius * S, cfg.hole_radius * S
    az_front, az_thick = cfg.anode_z_front * S, cfg.anode_thickness * S
    az_mid = az_front + az_thick / 2
    thick = 0.25

    fig, ax = plt.subplots(figsize=(14, 9.5), facecolor="white")
    ax.set_facecolor("white")
    ax.set_aspect("equal")
    ax.axis("off")

    u0, v0 = mod.iso(z0 - 1.5, 0, 0)
    u1, v1 = mod.iso(z1 + 1.5, 0, 0)
    ax.plot([u0, u1], [v0, v1], "k-.", lw=0.35, dashes=(8, 3, 2, 3), zorder=0)

    mod.draw_cylinder(ax, z0, z1, rm)
    mod.draw_plate(ax, z0 + thick / 2, rm, thick)

    eu, ev = mod.ell(z0 + thick + 0.01, re)
    ax.add_patch(Polygon(list(zip(eu, ev)), closed=True, facecolor="white",
                         edgecolor="black", lw=1.2, hatch="....", zorder=4))

    mod.draw_annular_plate(ax, az_mid, rm, rh, az_thick)
    mod.draw_plate(ax, z1 - thick / 2, rm, thick)

    beam_start, beam_end, spread = z0 + thick, z1 - thick, re * 1.2
    for angle in (mod.SIL_TOP, mod.SIL_BOT):
        us, vs = mod.sil(beam_start, re, angle)
        ue, ve = mod.sil(beam_end, spread, angle)
        ax.plot([us, ue], [vs, ve], "k--", lw=0.7, dashes=(6, 4), zorder=1)

    d = mod.iso_dir()
    for frac in (0.15, 0.45, 0.78):
        xa = beam_start + (beam_end - beam_start) * frac
        ua, va = mod.iso(xa, 0, 0)
        ax.annotate("", xy=(ua + d[0] * 0.4, va + d[1] * 0.4), xytext=(ua, va),
                    arrowprops=dict(arrowstyle="->", color="black", lw=0.8), zorder=1)

    uc, vc = mod.iso(z0, 0, -rm)
    mod.leader(ax, (uc, vc), "CATHODE (swept)\nV = −200 / −300 / −92.4 V",
               (-1.4, -1.5), fontsize=13, fontweight="bold")
    ue, ve = mod.iso(z0 + thick, -re * 0.6, re * 0.6)
    mod.leader(ax, (ue, ve), "Emission spot\n342 / 630 / 601 µA",
               (-2.4, 1.5), fontsize=11.5)
    ua, va = mod.iso(az_mid, 0, rm)
    mod.leader(ax, (ua, va), "ANODE (holed)\nV = 0 V", (-1.0, 1.5),
               fontsize=13, fontweight="bold")
    uc, vc = mod.iso(z1, 0, -rm)
    mod.leader(ax, (uc, vc), "COLLECTOR\nV = 0 V", (1.5, -1.5),
               fontsize=13, fontweight="bold")
    ub, vb = mod.iso((z0 + az_front) / 2, 0, re * 0.8)
    mod.leader(ax, (ub, vb), "e⁻ beam", (0.5, 1.0), fontsize=11, fontstyle="italic")

    ua, va = mod.iso(z1 + 1.0, 0, 0)
    ax.text(ua + 0.2, va, "axis of\nsymmetry", fontsize=9.5, ha="left",
            va="center", color="black", alpha=0.5, clip_on=False)

    p1 = np.array(mod.iso(z0, -rm, 0))
    p2 = np.array(mod.iso(z1, -rm, 0))
    perp = np.array([mod.S30, -mod.C30])
    mod.dim_line(ax, p1, p2, f"{(cfg.z_max - cfg.z_min) * S:.1f} mm", perp * 1.2, fontsize=12)

    p1, p2 = np.array(mod.iso(z1, 0, 0)), np.array(mod.iso(z1, 0, rm))
    mod.dim_line(ax, p1, p2, f"r = {rm:.1f} mm", np.array([1.0, 0.0]), fontsize=10.5)

    p1 = np.array(mod.iso(az_mid + az_thick / 2, 0, 0))
    p2 = np.array(mod.iso(az_mid + az_thick / 2, 0, rh))
    mod.dim_line(ax, p1, p2, f"r_hole = {rh:.1f} mm", np.array([0.8, 0.3]), fontsize=10.5)

    p1 = np.array(mod.iso(z0 + thick, 0, 0))
    p2 = np.array(mod.iso(z0 + thick, 0, re))
    mod.dim_line(ax, p1, p2, f"r_emit = {re:.1f} mm", np.array([-0.8, 0.0]), fontsize=10.5)

    fig.text(0.5, 0.96, "Voltage Bracket — Same Holed-Anode Gun Across 92.4–300 V",
             fontsize=17, fontweight="bold", ha="center", va="top", color="black")

    ax.autoscale()
    out = tmp_dir / "schematic_voltage_bracket.png"
    fig.savefig(str(out), dpi=260, bbox_inches="tight", facecolor="white", pad_inches=0.35)
    plt.close(fig)
    return out


def render_slender_curve_plot(tmp_dir: Path) -> Path:
    """Render clean light-paper log-log fit from committed slender_curve reference_results."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sys.path.insert(0, str(REPO / "model"))
    from mission_model import Calibration, j_the

    cal = Calibration()
    j0 = float(j_the(cal.n0, cal.Te0_K))
    a_s = cal.alpha_body["slender"]
    bA_s = cal.betaA_body["slender"]

    def load_I_mA(rel: str) -> float:
        d = json.loads((COLLECTION / "slender_curve/reference_results" / rel / "metrics.json").read_text())
        vals = {m["id"]: m["value"] for m in d["metrics"]}
        return float(vals["electron_current_A"]) * 1e3

    Vs = np.array([4.4, 14.0, 40.0])
    chis = Vs / cal.kTe0_eV
    Is = np.array([
        load_I_mA("20261125T080206Z_curve_4p4V_m25_mirror_nu1e6_c6268458"),
        load_I_mA("20261122T220908Z_coll_14V_m25_mirror_empty_8x_nu1e6_ec_6002e179"),
        load_I_mA("20261123T084848Z_cmass_40V_m25_mirror_nu1e6_50f06b75"),
    ])

    chi_g = np.geomspace(28.0, 460.0, 200)
    I_fit = bA_s * j0 * (1.0 + chi_g) ** a_s * 1e3

    fig, ax = plt.subplots(figsize=(6.2, 4.3), facecolor="white")
    ax.set_facecolor("white")
    ax.plot(chi_g, I_fit, "-", color=TEAL, lw=2.2,
            label=rf"fit: $I_e = \beta A\,j_{{\rm th}}(1+\chi)^\alpha$ ($\alpha={a_s:.4f}$)")
    ax.scatter(chis, Is, s=68, color="#FFFFFF", edgecolor=TEAL, linewidth=2.2, zorder=5,
               label=r"23 $\mu$s WarpX PIC (25 $m_e$)")
    for xv, yv, lbl in zip(chis, Is, ["4.4 V\n0.176 mA", "14 V\n0.385 mA", "40 V\n0.819 mA"]):
        ax.annotate(lbl, (xv, yv), xytext=(0, 12), textcoords="offset points",
                    ha="center", va="bottom", fontsize=8.8, color=INK, fontweight="bold")

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(28, 480)
    ax.set_ylim(0.11, 1.35)
    ax.set_xlabel(r"normalized bias $\chi = e\varphi / kT_e$", fontsize=10, color=INK)
    ax.set_ylabel("settled electron current $I_e$ [mA]", fontsize=10, color=INK)
    ax.set_title("Slender Can (Ø10×30.5 mm): Settled $I_e(\\varphi)$ Calibration",
                 loc="left", fontsize=10.5, fontweight="bold", color=INK)
    ax.grid(True, which="major", color="#E5E7EB", lw=0.7)
    ax.grid(True, which="minor", color="#F3F4F6", lw=0.5)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#9CA3AF")
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    ax.text(33, 0.92, rf"$\beta A = {bA_s*1e4:.2f}\ \mathrm{{cm}}^2$" + "\nmax residual 1.2 %",
            fontsize=9.2, color=TEAL, fontweight="bold")
    fig.tight_layout(pad=0.5)
    out = tmp_dir / "slender_curve_fit.png"
    fig.savefig(str(out), dpi=240, facecolor="white")
    plt.close(fig)
    return out


# ------------------------------------------------------------------ SVG Graphics
RUNG_SHORT = [
    ("1. negative cathode", BLUE),
    ("2. electron gun", BLUE),
    ("3. voltage bracket", BLUE),
    ("4. thermal current", RED),
    ("5. biased +3 V", RED),
    ("6. biased +10 V", RED),
    ("7. floating sphere", RED),
    ("8. two-node Laplace", AMBER),
    ("9. chipsat thruster", AMBER),
]


def overview_staircase_svg() -> str:
    """Crisp 9-step staircase overview for Slide 2 (clean paper aesthetic)."""
    w, h = 1120, 620
    x0, y0 = 245, 565
    sw, sh = 66, 54
    parts = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg">']

    # Draw 8 risers/treads + final Capstone tread
    for i in range(8):
        xl = x0 + i * sw
        xr = xl + sw
        yb = y0 - i * sh
        yt = yb - sh
        lbl, col = RUNG_SHORT[i]
        parts.append(
            f'<polyline points="{xl},{yb} {xr},{yb} {xr},{yt}" '
            f'fill="none" stroke="{col}" stroke-width="3.2" stroke-linejoin="miter"/>'
        )
        parts.append(f'<circle cx="{xr}" cy="{yt}" r="4.5" fill="{col}"/>')
        parts.append(
            f'<text x="{xr - 14}" y="{yb - sh * 0.48}" text-anchor="end" '
            f'font-family="DejaVu Sans, Arial, sans-serif" font-size="20" '
            f'font-weight="600" fill="{col}">{html.escape(lbl)}</text>'
        )

    # Top tread into Capstone highlight box
    xl = x0 + 8 * sw
    xr = xl + 52
    yt = y0 - 8 * sh
    parts.append(f'<line x1="{xl}" y1="{yt}" x2="{xr}" y2="{yt}" stroke="{AMBER}" stroke-width="3.2"/>')
    bw, bh = 446, 94
    bx, by = xr - 205, yt - 106
    parts.append(
        f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" '
        f'fill="#FFFBEB" stroke="{AMBER}" stroke-width="2.5"/>'
    )
    parts.append(
        f'<text x="{bx + bw/2}" y="{by + 40}" text-anchor="middle" '
        f'font-family="DejaVu Sans, Arial, sans-serif" font-size="21" '
        f'font-weight="700" fill="{AMBER}">9. RZ Capstone (Chipsat Thruster)</text>'
    )
    parts.append(
        f'<text x="{bx + bw/2}" y="{by + 71}" text-anchor="middle" '
        f'font-family="DejaVu Sans Mono, monospace" font-size="16" '
        f'fill="{INK}">200 V  ·  13.65 nN  ·  φ = +17.0 V</text>'
    )

    parts.append("</svg>")
    return "".join(parts)


def growing_staircase_svg(active_idx: int) -> str:
    """Growing staircase on the left column of Rung slides (shows steps 1 .. active_idx+1)."""
    w, h = 650, 820
    x0, y0 = 228, 760
    sw, sh = 45, 68
    n_show = active_idx + 1  # 1..9
    parts = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg">']

    # Subtle group legend at top-left (lights up as groups are reached)
    legend = [
        ("Electron Gun (1–3)", BLUE, True),
        ("Current Collection (4–7)", RED, n_show >= 4),
        ("RZ Capstone (8–9)", AMBER, n_show >= 8),
    ]
    ly = 34
    for ltxt, lcol, reached in legend:
        op = "1.0" if reached else "0.25"
        parts.append(f'<rect x="10" y="{ly - 11}" width="12" height="12" rx="2" fill="{lcol}" opacity="{op}"/>')
        parts.append(
            f'<text x="30" y="{ly}" font-family="DejaVu Sans, Arial, sans-serif" '
            f'font-size="16" font-weight="600" fill="{lcol}" opacity="{op}">{html.escape(ltxt)}</text>'
        )
        ly += 28

    # Draw staircase steps 1 .. min(n_show, 8)
    n_stair = min(n_show, 8)
    for i in range(n_stair):
        xl = x0 + i * sw
        xr = xl + sw
        yb = y0 - i * sh
        yt = yb - sh
        lbl, col = RUNG_SHORT[i]
        is_act = (i == active_idx)
        stroke = col if is_act else "#9CA3AF"
        sw_px = "3.6" if is_act else "2.2"
        txt_col = col if is_act else "#6B7280"
        txt_wt = "700" if is_act else "500"
        txt_sz = "19" if is_act else "17"

        parts.append(
            f'<polyline points="{xl},{yb} {xr},{yb} {xr},{yt}" '
            f'fill="none" stroke="{stroke}" stroke-width="{sw_px}" stroke-linejoin="miter"/>'
        )
        if is_act:
            parts.append(f'<circle cx="{xr}" cy="{yt}" r="5.5" fill="{col}"/>')
        else:
            parts.append(f'<circle cx="{xr}" cy="{yt}" r="3.2" fill="#9CA3AF"/>')
        parts.append(
            f'<text x="{xr - 12}" y="{yb - sh * 0.45}" text-anchor="end" '
            f'font-family="DejaVu Sans, Arial, sans-serif" font-size="{txt_sz}" '
            f'font-weight="{txt_wt}" fill="{txt_col}">{html.escape(lbl)}</text>'
        )

    # Step 9: Capstone box at the top of the stairs
    if n_show == 9:
        xl = x0 + 8 * sw
        xr = xl + 42
        yt = y0 - 8 * sh
        parts.append(f'<line x1="{xl}" y1="{yt}" x2="{xr}" y2="{yt}" stroke="{AMBER}" stroke-width="3.6"/>')
        parts.append(f'<circle cx="{xl}" cy="{yt}" r="5.0" fill="{AMBER}"/>')
        bw, bh = 376, 92
        bx, by = w - bw - 14, yt - bh - 16
        parts.append(
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" '
            f'fill="#FFFBEB" stroke="{AMBER}" stroke-width="2.8"/>'
        )
        parts.append(
            f'<text x="{bx + bw/2}" y="{by + 38}" text-anchor="middle" '
            f'font-family="DejaVu Sans, Arial, sans-serif" font-size="20" '
            f'font-weight="700" fill="{AMBER}">9. RZ Capstone (Chipsat)</text>'
        )
        parts.append(
            f'<text x="{bx + bw/2}" y="{by + 68}" text-anchor="middle" '
            f'font-family="DejaVu Sans Mono, monospace" font-size="15" '
            f'fill="{INK}">200 V  ·  13.65 nN  ·  φ = +17.0 V</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


COLL_SHORT = [
    ("1. fixed_bias_can", "own RZ deck · +14 V, 23 µs"),
    ("2. ion_mass_equivalence", "param-only · 25 / 100 / 400 m_e"),
    ("3. slender_curve", "param-only · 4.4 / 14 / 40 V"),
]


def collection_overview_svg() -> str:
    """Overview diagram for Slide 12: muted completed Ladder -> 3-stage TEAL collection_model."""
    w, h = 1040, 600
    parts = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg">']

    # Left: compact completed 9-step ladder (muted context)
    lx0, ly0, sw, sh = 45, 480, 34, 34
    for i in range(8):
        xl, xr = lx0 + i * sw, lx0 + (i + 1) * sw
        yb, yt = ly0 - i * sh, ly0 - (i + 1) * sh
        parts.append(
            f'<polyline points="{xl},{yb} {xr},{yb} {xr},{yt}" '
            f'fill="none" stroke="#9CA3AF" stroke-width="2.2" stroke-linejoin="miter"/>'
        )
    tx, ty = lx0 + 8 * sw, ly0 - 8 * sh
    parts.append(f'<line x1="{tx}" y1="{ty}" x2="{tx + 28}" y2="{ty}" stroke="#9CA3AF" stroke-width="2.2"/>')
    parts.append(
        f'<rect x="{tx - 90}" y="{ty - 64}" width="218" height="54" rx="5" '
        f'fill="#F9FAFB" stroke="#D1D5DB" stroke-width="1.8"/>'
    )
    parts.append(
        f'<text x="{tx + 19}" y="{ty - 32}" text-anchor="middle" '
        f'font-family="DejaVu Sans, Arial, sans-serif" font-size="15" font-weight="700" '
        f'fill="#6B7280">RZ Capstone (200 V)</text>'
    )
    parts.append(
        f'<text x="155" y="520" text-anchor="middle" '
        f'font-family="DejaVu Sans Mono, monospace" font-size="14" fill="#9CA3AF">Part I · Ladder (1–9)</text>'
    )

    # Connector arrow from Ladder/Capstone to collection_model branch
    bx, bw, bh = 510, 485, 108
    ys = [66, 224, 382]
    parts.append(
        f'<path d="M {tx + 128} {ty - 37} L 474 {ty - 37} L 474 {ys[0] + bh/2} L {bx - 12} {ys[0] + bh/2}" '
        f'fill="none" stroke="{TEAL}" stroke-width="2.6" stroke-dasharray="6,4"/>'
    )
    parts.append(f'<polygon points="{bx - 2},{ys[0] + bh/2} {bx - 14},{ys[0] + bh/2 - 6} {bx - 14},{ys[0] + bh/2 + 6}" fill="{TEAL}"/>')

    # Vertical connectors between the 3 stages
    cx = bx + bw / 2
    for ya, yb in zip(ys[:-1], ys[1:]):
        parts.append(f'<line x1="{cx}" y1="{ya + bh}" x2="{cx}" y2="{yb - 10}" stroke="{TEAL}" stroke-width="2.6"/>')
        parts.append(f'<polygon points="{cx},{yb - 2} {cx - 6},{yb - 12} {cx + 6},{yb - 12}" fill="{TEAL}"/>')

    # 3 TEAL boxes
    for i, (name, sub) in enumerate(COLL_SHORT):
        y = ys[i]
        fc = "#F0FDFA" if i == 0 else "#FFFFFF"
        parts.append(
            f'<rect x="{bx}" y="{y}" width="{bw}" height="{bh}" rx="6" '
            f'fill="{fc}" stroke="{TEAL}" stroke-width="2.4"/>'
        )
        parts.append(
            f'<text x="{bx + 22}" y="{y + 42}" font-family="DejaVu Sans Mono, monospace" '
            f'font-size="20" font-weight="700" fill="{TEAL}">{html.escape(name)}</text>'
        )
        parts.append(
            f'<text x="{bx + 22}" y="{y + 76}" font-family="DejaVu Sans, Arial, sans-serif" '
            f'font-size="16" fill="{INK}">{html.escape(sub)}</text>'
        )

    # Bottom arrow out to model/
    y_end = ys[2] + bh
    parts.append(f'<line x1="{cx}" y1="{y_end}" x2="{cx}" y2="{y_end + 42}" stroke="{TEAL}" stroke-width="2.4"/>')
    parts.append(f'<polygon points="{cx},{y_end + 50} {cx - 6},{y_end + 40} {cx + 6},{y_end + 40}" fill="{TEAL}"/>')
    parts.append(
        f'<text x="{cx}" y="{y_end + 74}" text-anchor="middle" '
        f'font-family="DejaVu Sans Mono, monospace" font-size="15" font-weight="700" '
        f'fill="{INK}">→ model/mission_model.py  (α = 0.7039, βA = 8.91 cm²)</text>'
    )

    parts.append("</svg>")
    return "".join(parts)


def growing_collection_svg(active_idx: int) -> str:
    """Growing 3-stage vertical chain on the left column of Slides 13–15."""
    w, h = 650, 820
    n_show = active_idx + 1  # 1..3
    parts = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg">']

    # Compact completed ladder badge at top for visual continuity
    parts.append(
        f'<rect x="52" y="28" width="546" height="64" rx="6" '
        f'fill="#F9FAFB" stroke="#D1D5DB" stroke-width="1.8"/>'
    )
    parts.append(
        f'<text x="74" y="56" font-family="DejaVu Sans Mono, monospace" '
        f'font-size="14" font-weight="700" fill="#6B7280">PART I · COMPLETED</text>'
    )
    parts.append(
        f'<text x="74" y="79" font-family="DejaVu Sans, Arial, sans-serif" '
        f'font-size="16" fill="#4B5563">9-step PIC Ladder → RZ Capstone (200 V, 13.65 nN)</text>'
    )

    cx = w / 2
    bx, bw, bh = 52, 546, 132
    ys = [156, 356, 556]

    # Dashed connector from Part I into Step 1
    parts.append(
        f'<line x1="{cx}" y1="92" x2="{cx}" y2="{ys[0] - 10}" '
        f'stroke="{TEAL}" stroke-width="2.6" stroke-dasharray="6,4"/>'
    )
    parts.append(f'<polygon points="{cx},{ys[0] - 2} {cx - 6},{ys[0] - 12} {cx + 6},{ys[0] - 12}" fill="{TEAL}"/>')

    # Draw stages 1 .. n_show
    for i in range(n_show):
        y = ys[i]
        is_act = (i == active_idx)
        name, sub = COLL_SHORT[i]
        if i > 0:
            prev_y = ys[i - 1] + bh
            lcol = TEAL if is_act else "#9CA3AF"
            parts.append(f'<line x1="{cx}" y1="{prev_y}" x2="{cx}" y2="{y - 10}" stroke="{lcol}" stroke-width="2.8"/>')
            parts.append(f'<polygon points="{cx},{y - 2} {cx - 6},{y - 12} {cx + 6},{y - 12}" fill="{lcol}"/>')

        ec = TEAL if is_act else "#9CA3AF"
        fc = "#F0FDFA" if is_act else "#FFFFFF"
        sw_px = "3.0" if is_act else "1.8"
        tcol = TEAL if is_act else "#6B7280"
        scol = INK if is_act else "#6B7280"
        tag = "OWN RZ CODE" if i == 0 else "PARAM-ONLY (ZERO PRIVATE .PY)"

        parts.append(
            f'<rect x="{bx}" y="{y}" width="{bw}" height="{bh}" rx="6" '
            f'fill="{fc}" stroke="{ec}" stroke-width="{sw_px}"/>'
        )
        parts.append(
            f'<text x="{bx + 22}" y="{y + 32}" font-family="DejaVu Sans Mono, monospace" '
            f'font-size="13" font-weight="700" fill="{tcol}" opacity="{"1.0" if is_act else "0.75"}">{tag}</text>'
        )
        parts.append(
            f'<text x="{bx + 22}" y="{y + 68}" font-family="DejaVu Sans Mono, monospace" '
            f'font-size="22" font-weight="700" fill="{tcol}">{html.escape(name)}</text>'
        )
        parts.append(
            f'<text x="{bx + 22}" y="{y + 102}" font-family="DejaVu Sans, Arial, sans-serif" '
            f'font-size="17" fill="{scol}">{html.escape(sub)}</text>'
        )

    # On Step 3, show output arrow into model/mission_model.py
    if n_show == 3:
        y_end = ys[2] + bh
        parts.append(f'<line x1="{cx}" y1="{y_end}" x2="{cx}" y2="{y_end + 42}" stroke="{TEAL}" stroke-width="2.8"/>')
        parts.append(f'<polygon points="{cx},{y_end + 50} {cx - 6},{y_end + 40} {cx + 6},{y_end + 40}" fill="{TEAL}"/>')
        parts.append(
            f'<rect x="{bx}" y="{y_end + 54}" width="{bw}" height="62" rx="6" '
            f'fill="#FFFFFF" stroke="{TEAL}" stroke-width="2.0" stroke-dasharray="5,3"/>'
        )
        parts.append(
            f'<text x="{cx}" y="{y_end + 91}" text-anchor="middle" '
            f'font-family="DejaVu Sans Mono, monospace" font-size="16" font-weight="700" '
            f'fill="{TEAL}">→ model/mission_model.py (α = 0.7039, βA = 8.91 cm²)</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


# ------------------------------------------------------------------ Slide Definitions
RUNG_SLIDES = [
    {
        "slug": "03_rung1_negative_cathode",
        "num": 1,
        "group": "ELECTRON GUN",
        "color": BLUE,
        "title": "1. Negative Cathode",
        "stage_id": "emitter.negative_cathode",
        "path": "pic_sims/ladder/electron_gun/1_negative_cathode",
        "what": "Core idea: a negative cathode emits and accelerates electrons toward a grounded plate.",
        "validates": [
            "Setup: −100 V cathode, 10 µA beam, 4.0 mm vacuum gap, no EB",
            "Vacuum Laplace ramp: 35 µV max error on 100 V",
            "Transmission: I_coll / I_emit = 1.0002; energy error 0.028 eV on 100 eV",
            "Particle budget closure: 0.0008 %",
        ],
        "result": "Laplace error 35 µV  ·  I_coll / I_emit = 1.0002  ·  PASS",
        "img_mode": "single",
        "img": LADDER / "electron_gun/1_negative_cathode/viz/schematic_negative_cathode.png",
    },
    {
        "slug": "04_rung2_electron_gun",
        "num": 2,
        "group": "ELECTRON GUN",
        "color": BLUE,
        "title": "2. Electron Gun (Holed Anode)",
        "stage_id": "emitter.holed_anode",
        "path": "pic_sims/ladder/electron_gun/2_electron_gun",
        "what": "Core idea: aperture size controls beam transmission under space charge.",
        "validates": [
            "Adds grounded holed-anode plate (EB, V = 0 V)",
            "Test A (10 µA, r_hole = 0.7 mm): 97.3 % collected (low current passes)",
            "Test B (400 µA, r_hole = 0.7 mm): 90.0 % collected (space charge clips lip)",
            "Test C (400 µA, r_hole = 1.4 mm): 100.0 % collected (wider hole restores beam)",
        ],
        "result": "Transmission A / B / C = 0.973 / 0.900 / 1.000  ·  PASS",
        "img_mode": "triple",
        "imgs": [
            ("A · 10 µA, small hole → 97.3 %", LADDER / "electron_gun/2_electron_gun/viz/schematic_A_low_current_small_hole.png"),
            ("B · 400 µA, small hole → 90.0 %", LADDER / "electron_gun/2_electron_gun/viz/schematic_B_high_current_small_hole.png"),
            ("C · 400 µA, big hole → 100.0 %", LADDER / "electron_gun/2_electron_gun/viz/schematic_C_high_current_big_hole.png"),
        ],
        "table": [
            ("A (low I, small hole)", "10 µA", "0.7 mm", "97.3 %"),
            ("B (high I, small hole)", "400 µA", "0.7 mm", "90.0 %"),
            ("C (high I, big hole)", "400 µA", "1.4 mm", "100.0 %"),
        ],
    },
    {
        "slug": "05_rung3_voltage_bracket",
        "num": 3,
        "group": "ELECTRON GUN",
        "color": BLUE,
        "title": "3. Voltage Bracket",
        "stage_id": "emitter.voltage_bracket",
        "path": "pic_sims/ladder/electron_gun/3_voltage_bracket",
        "what": "Core idea: gun transmission is voltage-independent.",
        "validates": [
            "Same holed-anode gun (r_hole = 1.4 mm), voltage swept 92.4–300 V",
            "Test A (200 V, 342 µA) vs Test B (300 V, 630 µA): 0.006 pp spread",
            "Test C (92.4 V, 601 µA, 133.5 % planar I_CL): 99.988 % collected",
            "Energy conservation ≤ 0.04 eV across all three drives",
        ],
        "result": "200–300 V spread 0.006 pp  ·  ΔE ≤ 0.04 eV  ·  PASS",
        "img_mode": "voltage_bracket",
        "table": [
            ("A — anchor drive", "200 V", "342 µA", "99.999 %"),
            ("B — ceiling drive", "300 V", "630 µA", "100.005 %"),
            ("C — over-perveance", "92.4 V", "601 µA", "99.988 %"),
        ],
    },
    {
        "slug": "06_rung4_thermal_current",
        "num": 4,
        "group": "CURRENT COLLECTION",
        "color": RED,
        "title": "4. Thermal Current",
        "stage_id": "collector.thermal",
        "path": "pic_sims/ladder/current_collection/1_thermal",
        "what": "Core idea: PIC thermal current vs exact kinetic theory.",
        "validates": [
            "0 V sphere (a = 0.75 mm) in plasma (n₀ = 1.63×10¹² m⁻³, kT_e = 113.6 meV)",
            "Zero electric field: exact one-sided thermal flux I_th (no free parameters)",
            "Electrons: 0.9921 × I_th (−0.8 %); ions: 1.0096 × I_th (+1.0 %)",
            "Far-shell density 0.997 n₀; quasineutrality within 0.5 %",
        ],
        "result": "I_e = 0.992 I_th  ·  I_i = 1.010 I_th  ·  PASS",
        "img_mode": "single",
        "img": LADDER / "current_collection/1_thermal/viz/schematic_1_thermal.png",
    },
    {
        "slug": "07_rung5_biased_3v",
        "num": 5,
        "group": "CURRENT COLLECTION",
        "color": RED,
        "title": "5. Biased Sphere (+3 V)",
        "stage_id": "collector.biased_3v",
        "path": "pic_sims/ladder/current_collection/2_biased_3v",
        "what": "Core idea: OML electron collection at +3 V bias.",
        "validates": [
            "Same sphere at +3 V (χ = eV / kT_e = 26.4) in 28.8 mm open box",
            "OML ceiling: I_OML = I_th (1 + χ) = 2.847 µA",
            "Measured: 0.852 × I_OML (finite-probe barrier, Laframboise 1966)",
            "Positive sheath radius: 4.12 mm",
        ],
        "result": "I_e / I_OML = 0.852  ·  sheath radius 4.12 mm  ·  PASS",
        "img_mode": "single",
        "img": LADDER / "current_collection/2_biased_3v/viz/schematic_2_biased_3v.png",
    },
    {
        "slug": "08_rung6_biased_10v",
        "num": 6,
        "group": "CURRENT COLLECTION",
        "color": RED,
        "title": "6. Biased Sphere (+10 V)",
        "stage_id": "collector.biased_10v",
        "path": "pic_sims/ladder/current_collection/3_biased_10v",
        "what": "Core idea: larger sheath collects more current.",
        "validates": [
            "Bias raised to +10 V (χ = 88, I_OML = 9.249 µA) in 43.2 mm box",
            "Sheath radius grows: 4.12 mm (+3 V) → 6.89 mm (+10 V)",
            "Measured: 0.809 × I_OML (higher current, deeper finite-probe barrier)",
            "Domain containment: edge |φ| = 0.003 V (≤ 0.2 V gate)",
        ],
        "result": "I_e / I_OML = 0.809  ·  sheath 4.12 → 6.89 mm  ·  PASS",
        "img_mode": "single",
        "img": LADDER / "current_collection/3_biased_10v/viz/schematic_3_biased_10v.png",
    },
    {
        "slug": "09_rung7_floating_sphere",
        "num": 7,
        "group": "CURRENT COLLECTION",
        "color": RED,
        "title": "7. Floating Sphere",
        "stage_id": "collector.floating",
        "path": "pic_sims/ladder/current_collection/4_floating",
        "what": "Core idea: unbiased body floats to theory.",
        "validates": [
            "Unbiased sphere updated every step by charge pump (Gauss-law C, scraped charge)",
            "Measured φ_f = −0.251 V (inside [−0.36, −0.21] V thermal/OML bracket)",
            "Current balance |I_e − I_i| / I_i = 0.9 % (16.16 vs 16.01 nA)",
            "Capacitance C / 4πε₀a = 1.068; ledger vs particle dumps: 5×10⁻⁹",
        ],
        "result": "φ_float = −0.251 V  ·  current balance 0.9 %  ·  PASS",
        "img_mode": "single",
        "img": LADDER / "current_collection/4_floating/viz/schematic_4_floating.png",
    },
    {
        "slug": "10_rung8_two_node_laplace",
        "num": 8,
        "group": "CAPSTONE",
        "color": AMBER,
        "title": "8. Two-Node Laplace",
        "stage_id": "capstone.two_node_laplace",
        "path": "pic_sims/ladder/capstone/1_two_node_laplace",
        "what": "Core idea: two potentials on one conductor (vacuum Laplace).",
        "validates": [
            "Chipsat can (Ø10 × 5.5 mm) in vacuum: body +16 V, cathode −184 V",
            "Maximum principle violation: 0.0 V",
            "Surface error: 0.0 V (cathode), 0.22 V (cut-cell body)",
            "Matches independent sparse-direct solver (1.86 V max vs 4 V gate)",
        ],
        "result": "Max-principle violation 0.0 V  ·  independent solve PASS",
        "img_mode": "single",
        "img": LADDER / "capstone/1_two_node_laplace/viz/schematic_1_two_node_laplace.png",
    },
    {
        "slug": "11_rung9_capstone",
        "num": 9,
        "group": "RZ CAPSTONE",
        "color": AMBER,
        "title": "9. Chipsat Thruster (RZ Capstone)",
        "stage_id": "capstone.floating_body",
        "path": "pic_sims/ladder/capstone/2_chipsat_thruster",
        "what": "Core idea: full device (emitter + floating body + return collection).",
        "validates": [
            "Floating Ø10 × 5.5 mm can, 200 V internal supply, 0.342 mA beam in plasma",
            "Beam escape: 98.44 %; exhaust energy 147.5 eV",
            "Body floats to φ = +17.0 V; steady current balance 3.2 %",
            "Thrust: F_beam = 13.65 nN (baseline anchor for scaling sweeps)",
        ],
        "result": "F = 13.65 nN  ·  φ = +17.0 V  ·  98.4 % escape  ·  PASS",
        "img_mode": "single",
        "img": LADDER / "capstone/2_chipsat_thruster/viz/schematic_2_chipsat_thruster.png",
    },
]

COLLECTION_SLIDES = [
    {
        "slug": "13_coll1_fixed_bias_can",
        "num": 1,
        "group": "COLLECTION MODEL · OWN CODE",
        "color": TEAL,
        "title": "1. Fixed-Bias Can (+14 V)",
        "stage_id": "collection.fixed_bias_can",
        "path": "pic_sims/collection_model/fixed_bias_can",
        "what": "Core idea: isolate the closed slender cylinder at +14 V to settle collection on the 23 µs ion clock.",
        "validates": [
            "Body: closed Ø10 × 30.5 mm cylinder (L/r = 6.1, A = 11.15 cm²), no gun",
            "80 mm open mirror box, empty start, no reservoir (supply S = 0.217 ≤ 0.50)",
            "Weak e–e collisions (ν_ee ≈ 10⁶ s⁻¹, energy-corrected) saturate trapped orbits",
            "Settled I_e = 0.3852 ± 0.0006 mA; drift 0.0014 / crossing; Boltzmann dev 0.061",
        ],
        "result": "I_e = 0.3852 mA  ·  S = 0.217  ·  drift 0.14 %  ·  PASS",
        "img_mode": "coll_fields",
        "img": COLLECTION / "fixed_bias_can/reference_results/20261122T220908Z_coll_14V_m25_mirror_empty_8x_nu1e6_ec_6002e179/figures/fields.png",
        "table": [
            ("Settled electron current I_e", "0.3852 ± 0.0006 mA", "0.189 × OML (≤ 1.05)"),
            ("Supply margin S = I_body / I_inj", "0.217", "≤ 0.50"),
            ("Late drift per ion crossing", "0.0014 (0.14 %)", "≤ 0.03"),
            ("Repelled-ion Boltzmann max dev", "0.061", "≤ 0.15"),
        ],
    },
    {
        "slug": "14_coll2_ion_mass_equiv",
        "num": 2,
        "group": "COLLECTION MODEL · PARAM-ONLY",
        "color": TEAL,
        "title": "2. Ion-Mass Equivalence",
        "stage_id": "collection.ion_mass_equivalence",
        "path": "pic_sims/collection_model/ion_mass_equivalence",
        "what": "Core idea: repelled ions are mass-independent Boltzmann, authorizing fast 25 m_e runs.",
        "validates": [
            "Parameter-only on fixed_bias_can (zero private .py); +14 V, 80 mm box",
            "Sweeps ion mass m_i / m_e = 25, 100, 400 (m_i sets only settling time ∝ √m_i)",
            "Settled I_e: 0.3852 (25 m_e), 0.3854 (100 m_e), 0.3870 mA (400 m_e)",
            "Max spread 0.48 % (≤ 3 % gate); Boltzmann & trapped-fraction gates PASS",
        ],
        "result": "25 / 100 / 400 m_e spread 0.48 %  ·  joint_d0306b04  ·  PASS",
        "img_mode": "coll_mass",
        "img": COLLECTION / "ion_mass_equivalence/reference_results/joint_d0306b04/figures/mass_collapse.png",
        "table": [
            ("m25", "25 m_e", "0.3852 mA", "−0.48 %"),
            ("m100", "100 m_e", "0.3854 mA", "−0.43 %"),
            ("m400", "400 m_e", "0.3870 mA", "ref"),
        ],
    },
    {
        "slug": "15_coll3_slender_curve",
        "num": 3,
        "group": "COLLECTION MODEL · PARAM-ONLY",
        "color": TEAL,
        "title": "3. Slender Collection Curve",
        "stage_id": "collection.slender_curve",
        "path": "pic_sims/collection_model/slender_curve",
        "what": "Core idea: bias sweep at 25 m_e fits I_e(φ) = βA j_th (1 + χ)^α for model/.",
        "validates": [
            "Parameter-only sweep at +4.4, +14.0, +40.0 V (χ = 38.7–352.0), 48–128 mm boxes",
            "Settled I_e: 0.1758, 0.3852, 0.8186 mA (all S ≤ 0.275, all gates PASS)",
            "Fit: α = 0.7039 (between 0.5 cylinder and 1.0 sphere OML), βA = 8.91 cm²",
            "Fit residuals within ±1.2 %; directly calibrates model/mission_model.py",
        ],
        "result": "α = 0.7039  ·  βA = 8.91 cm²  ·  residuals ≤ 1.2 %  ·  PASS",
        "img_mode": "coll_curve",
        "table": [
            ("4p4V", "4.4 V", "38.7", "48 mm", "0.1758 mA", "−0.58 %"),
            ("14V", "14.0 V", "123.2", "80 mm", "0.3852 mA", "+1.23 %"),
            ("40V", "40.0 V", "352.0", "128 mm", "0.8186 mA", "−0.64 %"),
        ],
    },
]


# ------------------------------------------------------------------ HTML Renderer
CSS = """
@page {
  size: 1920px 1080px;
  margin: 0;
}
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}
html, body {
  width: 1920px;
  background: #FFFFFF;
  color: #14161A;
  font-family: "DejaVu Sans", "Liberation Sans", Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
}
.slide {
  width: 1920px;
  height: 1080px;
  background: #FFFFFF;
  position: relative;
  overflow: hidden;
  page-break-after: always;
  break-after: page;
  padding: 58px 82px 52px 82px;
  display: flex;
  flex-direction: column;
}
.slide:last-child {
  page-break-after: auto;
  break-after: auto;
}

/* ---- Slide 1: Cover ---- */
.cover {
  justify-content: center;
  padding: 90px 130px;
}
.cover-bar {
  display: flex;
  gap: 8px;
  margin-bottom: 36px;
}
.cover-bar span {
  height: 5px;
  display: block;
}
.cover h1 {
  font-size: 74px;
  font-weight: 700;
  letter-spacing: -1.5px;
  line-height: 1.08;
  color: #111318;
  margin-bottom: 28px;
}
.cover-sub {
  font-size: 28px;
  line-height: 1.45;
  color: #4B5563;
  max-width: 1180px;
  margin-bottom: 64px;
}
.cover-rule {
  width: 100%;
  height: 1px;
  background: #E5E7EB;
  margin-bottom: 28px;
}
.cover-meta {
  display: flex;
  justify-content: space-between;
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 18px;
  color: #6B7280;
}

/* ---- Shared Top Bar ---- */
.topbar {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding-bottom: 16px;
  border-bottom: 1px solid #E5E7EB;
  margin-bottom: 34px;
  flex-shrink: 0;
}
.topbar-left {
  font-size: 19px;
  font-weight: 600;
  color: #4B5563;
  letter-spacing: 0.2px;
}
.topbar-right {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 17px;
  color: #6B7280;
}

/* ---- Slide 2: Overview ---- */
.ov-title {
  font-size: 52px;
  font-weight: 700;
  letter-spacing: -0.8px;
  color: #111318;
  margin-bottom: 16px;
}
.ov-sub {
  font-size: 24px;
  line-height: 1.48;
  color: #4B5563;
  max-width: 1520px;
  margin-bottom: 34px;
}
.ov-body {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex: 1;
  gap: 56px;
}
.ov-svg {
  flex: 0 0 1100px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ov-groups {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 34px;
}
.ov-group {
  border-left: 4px solid var(--c);
  padding-left: 22px;
}
.ov-group-kicker {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 15px;
  font-weight: 700;
  color: var(--c);
  letter-spacing: 0.8px;
  margin-bottom: 6px;
}
.ov-group-title {
  font-size: 24px;
  font-weight: 700;
  color: #111318;
  margin-bottom: 6px;
}
.ov-group-desc {
  font-size: 18px;
  line-height: 1.45;
  color: #4B5563;
}

/* ---- Slides 3–11: Growing Left Ladder + Right Content ---- */
.rung-body {
  display: flex;
  flex: 1;
  gap: 44px;
  min-height: 0;
}
.ladder-col {
  flex: 0 0 650px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding-right: 28px;
  border-right: 1px solid #ECEEF2;
}
.ladder-svg-wrap {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ladder-footer {
  display: flex;
  justify-content: space-between;
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 14px;
  color: #9CA3AF;
  padding-top: 8px;
}
.content-col {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}
.content-top {
  flex-shrink: 0;
  padding-bottom: 18px;
  border-bottom: 1px solid #F1F3F5;
  margin-bottom: 18px;
}
.content-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 16px;
  margin-bottom: 6px;
}
.rung-kicker {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.9px;
}
.rung-path {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 14px;
  color: #6B7280;
}
.rung-title {
  font-size: 36px;
  font-weight: 700;
  letter-spacing: -0.5px;
  line-height: 1.15;
  color: #111318;
  margin-bottom: 12px;
}
.rung-what {
  font-size: 19px;
  font-weight: 600;
  line-height: 1.38;
  color: #111318;
  margin-bottom: 12px;
}
.rung-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 14px;
}
.rung-list li {
  font-size: 16.5px;
  line-height: 1.38;
  color: #374151;
  padding-left: 18px;
  position: relative;
}
.rung-list li::before {
  content: "–";
  position: absolute;
  left: 0;
  color: var(--c);
  font-weight: 700;
}
.rung-result {
  border-left: 4px solid var(--c);
  padding: 5px 0 5px 14px;
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 15.5px;
  font-weight: 700;
  color: #111318;
}

/* ---- Right Lower Schematic Pane ---- */
.content-visual {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-width: 0;
  min-height: 0;
}
.content-visual img.single {
  max-width: 100%;
  max-height: 550px;
  width: auto;
  height: auto;
  object-fit: contain;
}
.vb-row {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
}
.vb-row img {
  max-width: 56%;
  max-height: 540px;
  width: auto;
  height: auto;
  object-fit: contain;
}
.triple-stack {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
}
.triple-row {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 16px;
  align-items: center;
  min-height: 0;
}
.triple-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 0;
}
.triple-cell img {
  max-width: 100%;
  max-height: 365px;
  width: auto;
  height: auto;
  object-fit: contain;
}
.triple-cap {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 13.5px;
  color: #4B5563;
  margin-top: 6px;
  text-align: center;
}
.mini-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14.5px;
}
.mini-table th {
  text-align: left;
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 12px;
  color: #6B7280;
  border-bottom: 1.5px solid #D1D5DB;
  padding: 6px 8px;
}
.mini-table td {
  border-bottom: 1px solid #F1F3F5;
  padding: 7px 8px;
  color: #1F2937;
}
.mini-table td.mono {
  font-family: "DejaVu Sans Mono", monospace;
  font-weight: 600;
  white-space: nowrap;
}
.table-wrap {
  width: 100%;
  flex-shrink: 0;
}
.fields-stack {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}
.fields-stack img {
  max-width: 100%;
  max-height: 335px;
  width: auto;
  height: auto;
  object-fit: contain;
}
.table-title {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--c, #1F4FD8);
  margin-bottom: 6px;
  letter-spacing: 0.6px;
}
"""


def build_html(tmp_dir: Path) -> str:
    slides_html: list[str] = []
    total_slides = 2 + len(RUNG_SLIDES) + 1 + len(COLLECTION_SLIDES)

    # ---- Slide 1: Cover ----
    slides_html.append(f"""
    <section class="slide cover">
      <div class="cover-bar">
        <span style="width:90px;background:{BLUE};"></span>
        <span style="width:120px;background:{RED};"></span>
        <span style="width:60px;background:{AMBER};"></span>
        <span style="width:90px;background:{TEAL};"></span>
      </div>
      <h1>Architecture of Simulations</h1>
      <p class="cover-sub">
        Propellantless electron thruster: WarpX PIC ladder · collection model · scaling sweeps · TudatPy orbits · mission model.
      </p>
      <div class="cover-rule"></div>
      <div class="cover-meta">
        <span>electron_thruster_3</span>
        <span>Part I · PIC Ladder (1–9)  ·  Part II · Collection Model (1–3)</span>
      </div>
    </section>
    """)

    # ---- Slide 2: Ladder Overview ----
    slides_html.append(f"""
    <section class="slide">
      <div class="topbar">
        <span class="topbar-left">Architecture of Simulations</span>
        <span class="topbar-right">Slide 2 / {total_slides}  ·  pic_sims/ladder/</span>
      </div>
      <h2 class="ov-title">Electron Thruster Concept Validation</h2>
      <p class="ov-sub">
        With a ladder of PIC simulations, each step validates a concept and its parameters against theory.
      </p>
      <div class="ov-body">
        <div class="ov-svg">{overview_staircase_svg()}</div>
        <div class="ov-groups">
          <div class="ov-group" style="--c:{BLUE};">
            <div class="ov-group-kicker">RUNGS 1–3 · VACUUM EMITTER</div>
            <div class="ov-group-title">Electron Gun</div>
            <div class="ov-group-desc">
              – Negative cathode acceleration<br/>
              – Aperture control of transmission<br/>
              – Voltage independence (92–300 V)
            </div>
          </div>
          <div class="ov-group" style="--c:{RED};">
            <div class="ov-group-kicker">RUNGS 4–7 · AMBIENT PLASMA</div>
            <div class="ov-group-title">Current Collection</div>
            <div class="ov-group-desc">
              – Thermal flux vs exact theory<br/>
              – OML collection &amp; sheath growth (+3 V, +10 V)<br/>
              – Unbiased floating potential
            </div>
          </div>
          <div class="ov-group" style="--c:{AMBER};">
            <div class="ov-group-kicker">RUNGS 8–9 · FULL DEVICE</div>
            <div class="ov-group-title">RZ Capstone</div>
            <div class="ov-group-desc">
              – Two potentials on one conductor (Laplace)<br/>
              – Full floating thruster (200 V → 13.65 nN)
            </div>
          </div>
        </div>
      </div>
    </section>
    """)

    # ---- Slides 3–11: Individual Ladder Rungs ----
    vb_png = render_voltage_bracket_schematic(tmp_dir)
    curve_png = render_slender_curve_plot(tmp_dir)

    for idx, r in enumerate(RUNG_SLIDES):
        slide_no = idx + 3
        col = r["color"]
        bullets_html = "".join(f"<li>{html.escape(b)}</li>" for b in r["validates"])

        if r["img_mode"] == "single":
            uri = trim_white_to_data_uri(r["img"])
            visual_html = f'<img class="single" src="{uri}" alt="{html.escape(r["title"])}"/>'

        elif r["img_mode"] == "triple":
            cells = []
            for cap, p in r["imgs"]:
                uri = trim_white_to_data_uri(p, pad=20, max_dim=1100)
                cells.append(
                    f'<div class="triple-cell">'
                    f'<img src="{uri}" alt="{html.escape(cap)}"/>'
                    f'<div class="triple-cap">{html.escape(cap)}</div>'
                    f'</div>'
                )
            rows_html = "".join(
                f'<tr><td>{html.escape(a)}</td><td class="mono">{html.escape(b)}</td>'
                f'<td class="mono">{html.escape(c)}</td><td class="mono" style="color:{BLUE};">{html.escape(d)}</td></tr>'
                for a, b, c, d in r["table"]
            )
            visual_html = (
                f'<div class="triple-stack">'
                f'<div class="triple-row">{"".join(cells)}</div>'
                f'<div class="table-wrap">'
                f'<table class="mini-table">'
                f'<thead><tr><th>SCENARIO</th><th>CURRENT</th><th>r_hole</th><th>TRANSMITTED</th></tr></thead>'
                f'<tbody>{rows_html}</tbody></table>'
                f'</div></div>'
            )

        elif r["img_mode"] == "voltage_bracket":
            uri = trim_white_to_data_uri(vb_png, pad=24, max_dim=1600)
            rows_html = "".join(
                f'<tr><td>{html.escape(a)}</td><td class="mono">{html.escape(b)}</td>'
                f'<td class="mono">{html.escape(c)}</td><td class="mono" style="color:{BLUE};">{html.escape(d)}</td></tr>'
                for a, b, c, d in r["table"]
            )
            visual_html = (
                f'<div class="vb-row">'
                f'<img src="{uri}" alt="Voltage bracket schematic"/>'
                f'<div class="table-wrap" style="flex:1;">'
                f'<div class="table-title">VOLTAGE BRACKET COHORT</div>'
                f'<table class="mini-table">'
                f'<thead><tr><th>SCENARIO</th><th>V</th><th>I</th><th>FRACTION</th></tr></thead>'
                f'<tbody>{rows_html}</tbody></table>'
                f'</div></div>'
            )
        else:
            raise ValueError(r["img_mode"])

        slides_html.append(f"""
        <section class="slide" style="--c:{col};">
          <div class="topbar">
            <span class="topbar-left">Electron Thruster Concept Validation</span>
            <span class="topbar-right">Slide {slide_no} / {total_slides}  ·  {html.escape(r["stage_id"])}</span>
          </div>
          <div class="rung-body">
            <div class="ladder-col">
              <div class="ladder-svg-wrap">{growing_staircase_svg(idx)}</div>
              <div class="ladder-footer">
                <span>PIC Validation Ladder</span>
                <span>step {r["num"]} / 9</span>
              </div>
            </div>
            <div class="content-col">
              <div class="content-top">
                <div class="content-head">
                  <span class="rung-kicker" style="color:{col};">{html.escape(r["group"])}  ·  STEP {r["num"]} OF 9</span>
                  <span class="rung-path">{html.escape(r["path"])}</span>
                </div>
                <h2 class="rung-title">{html.escape(r["title"])}</h2>
                <p class="rung-what">{html.escape(r["what"])}</p>
                <ul class="rung-list">{bullets_html}</ul>
                <div class="rung-result">{html.escape(r["result"])}</div>
              </div>
              <div class="content-visual">
                {visual_html}
              </div>
            </div>
          </div>
        </section>
        """)

    # ---- Slide 12: Collection Model Overview ----
    ov2_no = 2 + len(RUNG_SLIDES) + 1
    slides_html.append(f"""
    <section class="slide">
      <div class="topbar">
        <span class="topbar-left">Architecture of Simulations</span>
        <span class="topbar-right">Slide {ov2_no} / {total_slides}  ·  pic_sims/collection_model/</span>
      </div>
      <h2 class="ov-title">Current Collection Model</h2>
      <p class="ov-sub">
        A 3-stage closed-cylinder PIC campaign: settles the slender return-current law I(φ) on the 23 µs ion clock.
      </p>
      <div class="ov-body">
        <div class="ov-svg" style="flex:0 0 1040px;">{collection_overview_svg()}</div>
        <div class="ov-groups">
          <div class="ov-group" style="--c:{TEAL};">
            <div class="ov-group-kicker">WHY SEPARATE FROM THRUSTER</div>
            <div class="ov-group-title">Two Time Scales</div>
            <div class="ov-group-desc">
              – Gun thrust settles in ~150 ns (electron clock)<br/>
              – Ion sheath settles in ~23 µs (ion clock)<br/>
              – Closed Ø10×30.5 mm cylinder isolates I(φ)
            </div>
          </div>
          <div class="ov-group" style="--c:{TEAL};">
            <div class="ov-group-kicker">CODE ARCHITECTURE</div>
            <div class="ov-group-title">1 Deck + 2 Param-Only</div>
            <div class="ov-group-desc">
              – fixed_bias_can owns the RZ PIC code<br/>
              – ion_mass_equivalence &amp; slender_curve: zero private .py<br/>
              – Same fail-closed gates via run_ladder.py
            </div>
          </div>
          <div class="ov-group" style="--c:{TEAL};">
            <div class="ov-group-kicker">OUTPUT TO MISSION MODEL</div>
            <div class="ov-group-title">Calibrated Law</div>
            <div class="ov-group-desc">
              – I_e = βA · j_th · (1 + χ)^α  (χ = 39–352)<br/>
              – α = 0.7039, βA = 8.91 cm² (resid. ≤ 1.2 %)
            </div>
          </div>
        </div>
      </div>
    </section>
    """)

    # ---- Slides 13–15: Collection Model Stages ----
    for idx, r in enumerate(COLLECTION_SLIDES):
        slide_no = ov2_no + 1 + idx
        col = r["color"]
        bullets_html = "".join(f"<li>{html.escape(b)}</li>" for b in r["validates"])

        if r["img_mode"] == "coll_fields":
            uri = trim_white_to_data_uri(r["img"], pad=16, max_dim=1800)
            rows_html = "".join(
                f'<tr><td>{html.escape(a)}</td><td class="mono" style="color:{TEAL};">{html.escape(b)}</td>'
                f'<td class="mono">{html.escape(c)}</td></tr>'
                for a, b, c in r["table"]
            )
            visual_html = (
                f'<div class="fields-stack">'
                f'<img src="{uri}" alt="Fixed-bias can fields and Boltzmann ions"/>'
                f'<div class="table-wrap">'
                f'<table class="mini-table">'
                f'<thead><tr><th>ANCHOR METRIC (+14 V, 25 m_e)</th><th>MEASURED</th><th>GATE</th></tr></thead>'
                f'<tbody>{rows_html}</tbody></table>'
                f'</div></div>'
            )

        elif r["img_mode"] == "coll_mass":
            uri = trim_white_to_data_uri(r["img"], pad=16, max_dim=1600)
            rows_html = "".join(
                f'<tr><td class="mono">{html.escape(a)}</td><td class="mono">{html.escape(b)}</td>'
                f'<td class="mono">{html.escape(c)}</td><td class="mono" style="color:{TEAL};">{html.escape(d)}</td></tr>'
                for a, b, c, d in r["table"]
            )
            visual_html = (
                f'<div class="vb-row">'
                f'<img src="{uri}" style="max-width:60%;max-height:530px;" alt="Ion mass collapse"/>'
                f'<div class="table-wrap" style="flex:1;">'
                f'<div class="table-title">MASS COHORT (+14 V, 80 mm)</div>'
                f'<table class="mini-table">'
                f'<thead><tr><th>CASE</th><th>m_i</th><th>I_e</th><th>DIFF</th></tr></thead>'
                f'<tbody>{rows_html}</tbody></table>'
                f'</div></div>'
            )

        elif r["img_mode"] == "coll_curve":
            uri = trim_white_to_data_uri(curve_png, pad=16, max_dim=1600)
            rows_html = "".join(
                f'<tr><td class="mono">{html.escape(a)}</td><td class="mono">{html.escape(b)}</td>'
                f'<td class="mono">{html.escape(c)}</td><td class="mono">{html.escape(d)}</td>'
                f'<td class="mono">{html.escape(e)}</td><td class="mono" style="color:{TEAL};">{html.escape(f)}</td></tr>'
                for a, b, c, d, e, f in r["table"]
            )
            visual_html = (
                f'<div class="vb-row">'
                f'<img src="{uri}" style="max-width:54%;max-height:520px;" alt="Slender curve fit"/>'
                f'<div class="table-wrap" style="flex:1;">'
                f'<div class="table-title">COMMITTED CURVE POINTS (25 m_e)</div>'
                f'<table class="mini-table" style="font-size:13.5px;">'
                f'<thead><tr><th>CASE</th><th>φ</th><th>χ</th><th>BOX</th><th>I_e</th><th>RES</th></tr></thead>'
                f'<tbody>{rows_html}</tbody></table>'
                f'</div></div>'
            )
        else:
            raise ValueError(r["img_mode"])

        slides_html.append(f"""
        <section class="slide" style="--c:{col};">
          <div class="topbar">
            <span class="topbar-left">Current Collection Model</span>
            <span class="topbar-right">Slide {slide_no} / {total_slides}  ·  {html.escape(r["stage_id"])}</span>
          </div>
          <div class="rung-body">
            <div class="ladder-col">
              <div class="ladder-svg-wrap">{growing_collection_svg(idx)}</div>
              <div class="ladder-footer">
                <span>Settled Collection Model</span>
                <span>step {r["num"]} / 3</span>
              </div>
            </div>
            <div class="content-col">
              <div class="content-top">
                <div class="content-head">
                  <span class="rung-kicker" style="color:{col};">{html.escape(r["group"])}  ·  STEP {r["num"]} OF 3</span>
                  <span class="rung-path">{html.escape(r["path"])}</span>
                </div>
                <h2 class="rung-title">{html.escape(r["title"])}</h2>
                <p class="rung-what">{html.escape(r["what"])}</p>
                <ul class="rung-list">{bullets_html}</ul>
                <div class="rung-result">{html.escape(r["result"])}</div>
              </div>
              <div class="content-visual">
                {visual_html}
              </div>
            </div>
          </div>
        </section>
        """)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Architecture of Simulations</title>
<style>{CSS}</style>
</head>
<body>
{"".join(slides_html)}
</body>
</html>
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    slugs = (
        ["01_title", "02_ladder_overview"]
        + [r["slug"] for r in RUNG_SLIDES]
        + ["12_collection_overview"]
        + [r["slug"] for r in COLLECTION_SLIDES]
    )

    with tempfile.TemporaryDirectory(prefix="slides_build_") as tmp:
        tmp_dir = Path(tmp)
        html_str = build_html(tmp_dir)
        deck_html = OUT_DIR / "deck.html"
        deck_html.write_text(html_str, encoding="utf-8")

        pdf_out = OUT_DIR / "architecture_slides.pdf"
        subprocess.run(
            [
                "/usr/bin/google-chrome",
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_out}",
                f"file://{deck_html}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # Rasterize exact 1920x1080 PNG per slide from the vector PDF
        ppm_prefix = tmp_dir / "page"
        subprocess.run(
            [
                "pdftoppm",
                "-png",
                "-scale-to-x", "1920",
                "-scale-to-y", "1080",
                str(pdf_out),
                str(ppm_prefix),
            ],
            check=True,
        )
        pages = sorted(tmp_dir.glob("page-*.png"))
        if len(pages) != len(slugs):
            raise RuntimeError(f"Expected {len(slugs)} PDF pages, got {len(pages)}")

        # Clean old numbered PNGs in OUT_DIR before writing
        for old in OUT_DIR.glob("[0-9][0-9]_*.png"):
            old.unlink()

        for pg, slug in zip(pages, slugs):
            dst = OUT_DIR / f"{slug}.png"
            dst.write_bytes(pg.read_bytes())
            with Image.open(dst) as im:
                if im.size != (1920, 1080):
                    raise RuntimeError(f"{dst.name} has size {im.size}, expected (1920, 1080)")
            print(f"  wrote {dst.relative_to(REPO)} ({im.size[0]}x{im.size[1]})")

    print(f"  wrote {pdf_out.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
