#!/usr/bin/env python3
"""Mission figure: free fall vs station keeping, and the power to hold altitude.

(a) The slender can (10 g) on the near-equatorial (0.5 deg) orbit in 2024,
    thruster off: daily-mean altitude until re-entry, from the orbit_sims
    free-fall runs; dashed lines are the same orbits held by the thruster
    (model/simple_model.py, 500 V schedule), labelled with the
    year-mean beam power.
(b) Year-mean beam power to hold altitude across 400-550 km, solar maximum
    (2024) vs solar minimum (2019), near-equatorial (0.5 deg) orbit.

Reads model/results/summary.json (beam power, from simple_model.py) and the
free-fall runs under orbit_sims/validation_cases/slender_can/ (altitude,
lifetime, mass). The body-mounted solar line is the worked example of the
README: 30 % cells on a third of the 11.0 cm^2 skin at 25 % orbit-average
illumination. Writes missions.pdf (paper) and ../imgs/missions.png (README).
"""
import csv
import json
import re
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parents[2]
CASES = REPO / "orbit_sims" / "validation_cases" / "slender_can"
S = {s["mission"]: s for s in json.loads((REPO / "model/results/summary.json").read_text())}

# Body-mounted solar worked example: solar constant x cell efficiency x orbit-average
# illumination x (a third of the slender can's 11.0 cm^2 skin).
SOLAR_W_M2, CELL_EFF, ILLUM_DUTY, CELL_AREA_M2 = 1361.0, 0.30, 0.25, 11.0e-4 / 3.0
BUDGET_MW = SOLAR_W_M2 * CELL_EFF * ILLUM_DUTY * CELL_AREA_M2 * 1e3

INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
RAMP = {400: "#86b6ef", 450: "#4f9be8", 500: "#1c5cab", 550: "#0d366b"}
MAX_C, MIN_C = "#2a78d6", "#eb6834"
ALTS = (400, 450, 500, 550)

plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 0.6})


def cfg_value(case_name, key):
    text = (CASES / case_name / "results" / "config_used.yaml").read_text()
    return float(re.search(rf"^\s*{key}:\s*([0-9.eE+-]+)", text, re.MULTILINE).group(1))


def daily_altitude(case_name):
    """Daily-mean altitude [km] against years, and the run's length in days."""
    rows = list(csv.DictReader(open(CASES / case_name / "results" / "free_fall.csv")))
    t0 = datetime.fromisoformat(rows[0]["timestamp_utc"])
    t = np.array([(datetime.fromisoformat(r["timestamp_utc"]) - t0).total_seconds() for r in rows])
    h = np.array([float(r["altitude_km"]) for r in rows])
    day = (t // 86400).astype(int)
    n = np.bincount(day)
    keep = n > 0
    return (np.arange(len(n))[keep] + 0.5) / 365.25, (np.bincount(day, h)[keep] / n[keep]), t[-1] / 86400.0


fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.1, 2.75), gridspec_kw={"width_ratios": [1.15, 1]})

# (a) free fall vs held -------------------------------------------------------
FF = {a: daily_altitude(f"{a}km_free_fall_2024") for a in ALTS}
for a in ALTS:      # every 2024 run re-enters before its duration cap, so its length is the lifetime
    assert FF[a][2] < cfg_value(f"{a}km_free_fall_2024", "duration_days") - 1.0, a
m_g = cfg_value("400km_free_fall_2024", "mass_kg") * 1e3
max_yr = max(FF[a][2] / 365.25 for a in ALTS)
x_max = max(1.25, np.ceil((max_yr + 0.55) * 2) / 2)
for alt, c in RAMP.items():
    sk_id = f"slender_can/{alt}km_station_keeping_2024"
    yr, h, days = FF[alt]
    ax.plot(yr, h, color=c, lw=1.6, label=f"{alt} km")
    ax.plot(yr[-1], h[-1], "o", color=c, ms=4.5, mec="white", mew=0.8)
    s = S[sk_id]
    if s["orbits_short"] == 0:                 # every orbit delivers its impulse at <= 500 V
        ax.hlines(h[0], 0, x_max, colors=c, linestyles=(0, (4, 2)), lw=1.0)
        ax.text(x_max - 0.05, h[0] + 6, f"held, {s['P_mean_mW']:.0f} mW", ha="right", va="bottom",
                fontsize=6.5, color=INK2)
    lbl = f"{days:.0f} d" if days < 365.25 else f"{days / 365.25:.1f} yr"
    if alt == 400:
        ax.text(yr[-1], 136, lbl, fontsize=6.5, color=c, ha="center", fontweight="medium")
    elif alt == 450:
        ax.text(yr[-1] + 0.05, 112, lbl, fontsize=6.5, color=c, ha="center", fontweight="medium")
    elif alt == 500:
        ax.text(yr[-1] + 0.10, 158, lbl, fontsize=6.5, color=c, ha="left", fontweight="medium")
    else:
        ax.text(yr[-1] - 0.14, 134, lbl, fontsize=6.5, color=c, ha="right", fontweight="medium")
ax.set_xlim(0, x_max)
ax.set_ylim(100, 610)
ax.set_xlabel("years from 1 Jan 2024")
ax.set_ylabel("daily-mean altitude [km]")
ax.set_title(f"(a) {m_g:g} g slender can, near-equatorial (0.5°), 2024", fontsize=8, color=INK, loc="left")
ax.legend(title="start, thruster off", fontsize=6.5, title_fontsize=6.5, frameon=False,
          loc="center", bbox_to_anchor=(0.54, 0.34))

# (b) power to hold, solar max vs min -----------------------------------------
for ep, c, name in (("2024", MAX_C, "2024 (solar max)"), ("2019", MIN_C, "2019 (solar min)")):
    P = np.array([S[f"slender_can/{a}km_station_keeping_{ep}"]["P_mean_mW"] for a in ALTS])
    bx.plot(ALTS, P, "-o", color=c, lw=1.6, ms=4.5, mec="white", mew=0.8, label=name)
    for a, p in zip(ALTS, P):
        if S[f"slender_can/{a}km_station_keeping_{ep}"]["orbits_short"] > 0:
            bx.plot(a, p, "o", ms=7.5, mfc="none", mec=INK, mew=0.8)
            bx.text(a + 4, p * 1.45, "falls behind at 500 V", fontsize=6.5, color=INK, ha="left")

budget = BUDGET_MW
bx.axhline(budget, color=INK2, lw=0.8, ls=(0, (1, 2)))
bx.text(396, budget / 1.22, f"body-mounted solar, {budget:.0f} mW", ha="left", va="top",
        fontsize=6.5, color=INK2)
bx.set_yscale("log")
bx.set_xticks(ALTS)
bx.set_xlim(390, 560)
bx.set_ylim(0.3, 1000)
bx.set_xlabel("altitude [km]")
bx.set_ylabel("year-mean beam power [mW]")
bx.set_title("(b) power to hold altitude, near-equatorial (0.5°)", fontsize=8, color=INK, loc="left")
bx.legend(fontsize=6.5, frameon=False, loc="lower left")

for a in (ax, bx):
    a.grid(color=GRID, lw=0.5)
    a.set_axisbelow(True)
    for sp in ("top", "right"):
        a.spines[sp].set_visible(False)
fig.tight_layout(w_pad=1.5)
out = Path(__file__).parent
fig.savefig(out / "missions.pdf")
fig.savefig(out.parent / "imgs" / "missions.png", dpi=200)
print("wrote missions.pdf and ../imgs/missions.png")
