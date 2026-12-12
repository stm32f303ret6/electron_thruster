#!/usr/bin/env python3
"""GPU-hour estimate for a settled collection curve at thin plasma (no WarpX).

Uses the fixed_bias_can stage's own rules (concept/pic_sims/collection_model/
fixed_bias_can/helpers.py): dt from the collector CFL rule, run length
max(t_min, 2 ion crossings), cost at the measured 1.04 us per cell-step on the
RTX 3060 (size_domains.py). Domains start from the committed ones (slender
48/80/128 mm at 4.4/14/40 V; 15x90 208 mm at 40 V, R ~ bias^0.25 above) and
bracket two cases:
  supply-limited  the domain is set by electron supply S, which is
                  density-independent at fixed bias -> same R as committed
  sheath-limited  the sheath sets the domain and grows with lambda_D
                  (x sqrt(n_committed / n))
t_min stays 23 us: e-e collisions are held at nu_ee ~ 1e6 s^-1 through the
Coulomb log, as in the committed runs. Scaling nu_ee physically with density
would lengthen every run by n_committed / n.

Check against committed runs is printed first (model vs measured hours).

    python spacecraft/flights/scripts/thin_plasma_sizing.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "concept/pic_sims" / "collection_model" / "fixed_bias_can"))
from helpers import cfl_time_step, ion_sound_speed  # noqa: E402

TE, RATE = 1318.8, 1.04e-6
N_COMMITTED = 1.627e12
CS = ion_sound_speed(TE, 25.0)


def cost(R, cell, bias, t_min=23e-6):
    n = math.ceil(R / cell / 8) * 8                    # mirror domain: n x n cells
    dt = cfl_time_step(0.32, cell, bias, TE)
    steps = max(t_min, 2 * R / CS) / dt
    return n * n * steps * RATE / 3600, steps


def curve(points, n0, cell, sheath):
    k = math.sqrt(N_COMMITTED / n0) if sheath else 1.0
    return [cost(R * k, cell, b)[0] for b, R in points]


def main() -> int:
    slender = ((4.4, 0.048), (14.0, 0.080), (40.0, 0.128))
    print("check, committed slender curve (0.5 mm):",
          [round(cost(R, 5e-4, b)[0], 1) for b, R in slender], "measured [1.76, 3.60, 8.12] h")
    print("check, committed 15x90 curve (1 mm):",
          [round(cost(R, 1e-3, b)[0], 1) for b, R in ((4.4, .120), (14, .160), (40, .208))],
          "measured [1.30, 1.65, 3.68] h")

    print("\nA. Paper: slender body, biases 4.4/14/40 V (extends the paper's collection law in density)")
    for n0 in (4.0e11, 7.7e11):
        for cell in (5e-4, 1e-3):
            for sheath in (False, True):
                hs = curve(slender, n0, cell, sheath)
                print(f"  n0 {n0:.1e}  cell {cell*1e3:.1f} mm  {'sheath' if sheath else 'supply'}-limited: "
                      + ", ".join(f"{h:.1f}" for h in hs) + f" h -> curve {sum(hs):.0f} GPU-h")

    print("\nB. Mission analysis: can_15x90, n0 2.5e11, biases 40/100/250 V (dawn-dusk floats ~200 V)")
    pts = tuple((b, 0.208 * (b / 40.0) ** 0.25) for b in (40.0, 100.0, 250.0))
    for cell in (1e-3, 2e-3):
        for sheath in (False, True):
            hs = curve(pts, 2.5e11, cell, sheath)
            print(f"  cell {cell*1e3:.0f} mm  {'sheath' if sheath else 'supply'}-limited: "
                  + ", ".join(f"{h:.1f}" for h in hs) + f" h -> curve {sum(hs):.0f} GPU-h")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
