#!/usr/bin/env python3
"""Orbit-averaged sun factor for edge-on panel layouts, as a function of beta.

Sun factor = mean W per m^2 of cell over one orbit (eclipse included), as a
fraction of a panel held square to the Sun all the time (1361 W/m^2).

Geometry: circular orbit, cylindrical Earth shadow, craft axis along the
velocity (the edge-on constraint). LVLH axes: r (zenith), v (velocity),
n (orbit normal). The Sun direction in LVLH is
    s_r = cos(beta) cos(u),  s_v = cos(beta) sin(u),  s_n = sin(beta)
with beta the Sun's elevation above the orbit plane and u the orbit angle
from the subsolar point. An edge-on panel must contain v, so the only
sunlight it can never catch is the along-track component s_v.

Layouts (per unit cell area):
  cube   cells on all 6 faces of a cube (reference: attitude-independent)
  cyl    cells wrapped on the whole barrel (same as roll-tracking / pi)
  htop   flat wing facing zenith, cells on top (the current winged-can pose)
  hbi    flat wing, cells on both faces, per total two-sided cell area
  vfin   vertical fin, normal along the orbit normal, cells on the Sun side
  roll   wing rolled about v to face the Sun (best possible edge-on panel)
  cross  fixed '+' wings: half horizontal (top cells), half vertical
plus `strip()`: the 120-deg zenith strip of body cells on slender_can.

No eclipse when beta > acos(sqrt(1 - (R/a)^2)), i.e. ~68 deg at 500 km.

    python future_work/mission_analysis/scripts/sun_factor.py [--alt 500]
"""
from __future__ import annotations

import argparse
import math

RE_KM = 6378.0


def _k(alt_km: float) -> float:
    return RE_KM / (RE_KM + alt_km)


def eclipse_free_beta_deg(alt_km: float = 500.0) -> float:
    k = _k(alt_km)
    return math.degrees(math.acos(math.sqrt(1.0 - k * k)))


def factors(beta_deg: float, alt_km: float = 500.0, N: int = 20000) -> dict:
    k = _k(alt_km)
    b = math.radians(beta_deg)
    acc = dict(cube=0.0, cyl=0.0, htop=0.0, hbi=0.0, vfin=0.0, roll=0.0, cross=0.0, lit=0.0)
    for i in range(N):
        u = 2 * math.pi * i / N
        sr, sv, sn = math.cos(b) * math.cos(u), math.cos(b) * math.sin(u), math.sin(b)
        if sr < 0 and 1 - sr * sr < k * k:          # cylindrical Earth shadow
            continue
        acc["lit"] += 1
        sinpsi = math.sqrt(max(0.0, 1 - sv * sv))
        acc["cube"] += (abs(sr) + abs(sv) + abs(sn)) / 6
        acc["cyl"] += sinpsi / math.pi
        acc["htop"] += max(0.0, sr)
        acc["hbi"] += abs(sr) / 2
        acc["vfin"] += max(0.0, sn)
        acc["roll"] += sinpsi
        acc["cross"] += (max(0.0, sr) + abs(sn)) / 2
    return {key: v / N for key, v in acc.items()}


def strip(beta_deg: float, alt_km: float = 500.0, arc_deg: float = 120.0,
          N: int = 4000, M: int = 240) -> float:
    """Body cells on a zenith-centred strip of the barrel (barrel axis = v)."""
    k = _k(alt_km)
    b = math.radians(beta_deg)
    half = math.radians(arc_deg) / 2
    tot = 0.0
    for i in range(N):
        u = 2 * math.pi * i / N
        sr, sn = math.cos(b) * math.cos(u), math.sin(b)
        if sr < 0 and 1 - sr * sr < k * k:
            continue
        acc = 0.0
        for j in range(M):
            th = -half + (j + 0.5) * 2 * half / M      # facet normal angle from zenith
            acc += max(0.0, sr * math.cos(th) + sn * math.sin(th))
        tot += acc / M
    return tot / N


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--alt", type=float, default=500.0, help="altitude [km]")
    a = ap.parse_args()
    print(f"h = {a.alt:.0f} km; eclipse-free when beta > {eclipse_free_beta_deg(a.alt):.0f} deg")
    print(" beta | sunlit | cube6 | barrel-wrap | horiz top | horiz 2-face | vert fin | roll-track | '+' fixed | 120-deg strip")
    for bd in (0, 24, 45, 60, 75, 90):
        f = factors(bd, a.alt)
        print(f" {bd:4d} | {f['lit']:5.0%}  | {f['cube']:.3f} | {f['cyl']:.3f}       | {f['htop']:.3f}     "
              f"| {f['hbi']:.3f}        | {f['vfin']:.3f}    | {f['roll']:.3f}      | {f['cross']:.3f}     "
              f"| {strip(bd, a.alt):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
