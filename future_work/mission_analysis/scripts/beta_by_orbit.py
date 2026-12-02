#!/usr/bin/env python3
"""Yearly beta range and year-mean sun factor per orbit and panel layout.

beta (Sun elevation above the orbit plane) from the solar declination and the
orbit's inclination and node local time:
    sin(beta) = cos(dec) sin(i) sin(-(LTAN-12h)*15deg) + sin(dec) cos(i)
Sun-synchronous orbits keep the node local time fixed; the near-equatorial
orbit has beta ~ declination (|beta| <= ~24 deg). Also prints the dawn-dusk
vertical-fin seasonal range against the equatorial flat wing.

    python future_work/mission_analysis/scripts/beta_by_orbit.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sun_factor as sf  # noqa: E402


def declination_deg(day: float) -> float:
    return 23.44 * math.sin(2 * math.pi * (day - 80) / 365.25)


def beta_deg(day: float, inc_deg: float, ltan_h: float | None) -> float:
    dec = math.radians(declination_deg(day))
    if ltan_h is None:                       # near-equatorial: node local time irrelevant
        return abs(math.degrees(dec)) * math.cos(math.radians(inc_deg))
    i = math.radians(inc_deg)
    d = math.radians((ltan_h - 12.0) * 15.0)
    sb = math.cos(dec) * math.sin(i) * math.sin(-d) + math.sin(dec) * math.cos(i)
    return abs(math.degrees(math.asin(sb)))


ORBITS = {
    "equatorial 0.5 deg": (0.5, None),
    "SSO 10:30": (97.4, 10.5),
    "SSO dawn-dusk 06:00": (97.4, 6.0),
}


def main() -> int:
    for name, (inc, lt) in ORBITS.items():
        bs, acc = [], dict(htop=0.0, vfin=0.0, roll=0.0)
        days = range(0, 365, 5)
        for day in days:
            b = beta_deg(day, inc, lt)
            f = sf.factors(b, N=4000)
            bs.append(b)
            for key in acc:
                acc[key] += f[key] / len(days)
        print(f"{name:22s} |beta| {min(bs):4.0f}-{max(bs):3.0f} deg | year-mean: flat-up wing {acc['htop']:.3f}  "
              f"vertical fin {acc['vfin']:.3f}  sun-tracking {acc['roll']:.3f}")

    fin, ecl_days = [], 0
    for day in range(365):
        f = sf.factors(beta_deg(day, 97.4, 6.0), N=1500)
        fin.append(f["vfin"])
        ecl_days += f["lit"] < 0.999
    months = [sum(fin[m * 30:(m + 1) * 30]) / 30 for m in range(12)]
    ref = 0.305                                  # equatorial flat wing, year mean
    print(f"\ndawn-dusk vertical fin: year mean {sum(fin)/365:.3f}, worst month {min(months):.3f}, "
          f"best month {max(months):.3f}, days with eclipses {ecl_days}")
    print(f"vs equatorial flat wing {ref}: year x{sum(fin)/365/ref:.2f}, worst month x{min(months)/ref:.2f}, "
          f"best month x{max(months)/ref:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
