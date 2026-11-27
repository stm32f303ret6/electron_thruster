#!/usr/bin/env python3
"""Size fixed-bias RZ domains for electron supply (no WarpX).

For each body and bias it finds the smallest square domain r_max = z_half =
R (rounded up to a multiple of 8 cells) whose open faces inject enough
electrons that the 800 ns law current is at most S_target of the injection:

    S = I_law * f / (e * Gamma_th * A_inj(R)) <= S_target

(f = 1/2 and A_inj halved with the midplane mirror, so S is mirror-invariant)
and prints the cells, time step, ion crossing time, run length and GPU-hours
at the measured cost per cell-step.  The 800 ns law is only a sizing
estimate: a run whose measured S exceeds 0.5 fails the supply gate anyway.

    python size_domains.py [--s-target 0.5] [--rate-us 1.04]
"""

from __future__ import annotations

import argparse
import math

from helpers import (cfl_time_step, cylinder_area, injecting_area,
                     ion_sound_speed, law_current, thermal_flux)
from scipy import constants as scc

N0, TE, TI = 1.627e12, 1318.8, 936.2
BODIES = {   # name: (radius, half_length, cell)
    "slender": (5.0e-3, 15.25e-3, 0.5e-3),
    "pocketqube": (18.69e-3, 57.0e-3, 1.0e-3),
}
BIASES = (4.4, 14.0, 25.0, 40.0)


def size(body: str, bias: float, s_target: float, mirror: bool = True):
    a, h, cell = BODIES[body]
    I_law = law_current(N0, TE, cylinder_area(a, h), bias)
    f = 0.5 if mirror else 1.0
    gamma = scc.e * thermal_flux(N0, TE, scc.m_e)
    n = 8
    while True:
        R = n * cell
        if R > h + 4 * cell and R > a + 4 * cell:
            S = I_law * f / (gamma * injecting_area(R, R, mirror))
            if S <= s_target:
                break
        n += 8
    cells = n * (n if mirror else 2 * n)
    return dict(R=R, n=n, cells=cells, S=S, I_law=I_law, cell=cell,
                dt=cfl_time_step(0.32, cell, bias, TE))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--s-target", type=float, default=0.5)
    ap.add_argument("--rate-us", type=float, default=1.04,
                    help="GPU cost per cell-step [us] (2026-11-21 RTX 3060: 1.04)")
    ap.add_argument("--crossings", type=float, default=2.0)
    ap.add_argument("--t-min-us", type=float, default=6.0)
    args = ap.parse_args()
    print(f"S_target={args.s_target}, {args.crossings:g} ion crossings (min "
          f"{args.t_min_us:g} us), {args.rate_us:g} us per cell-step, mirror domains\n")
    print(f"{'body':11s} {'V':>5s} {'I_law mA':>9s} {'R mm':>6s} {'cells':>8s} {'dt ps':>6s} "
          + " ".join(f"{'GPU-h @' + str(m) + 'me':>12s}" for m in (400, 100, 25)))
    for body in BODIES:
        for V in BIASES:
            d = size(body, V, args.s_target)
            hours = []
            for m in (400, 100, 25):
                t = max(args.t_min_us * 1e-6, args.crossings * d["R"] / ion_sound_speed(TE, m))
                hours.append(d["cells"] * t / d["dt"] * args.rate_us * 1e-6 / 3600)
            print(f"{body:11s} {V:5.1f} {d['I_law']*1e3:9.3f} {d['R']*1e3:6.0f} "
                  f"{d['cells']/1e3:7.1f}k {d['dt']*1e12:6.1f} "
                  + " ".join(f"{h:12.1f}" for h in hours))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
