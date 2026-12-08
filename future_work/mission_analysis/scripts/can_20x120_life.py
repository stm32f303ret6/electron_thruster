#!/usr/bin/env python3
"""The Ø20 x 120 mm can with two 60 mm wings: power it needs, and how long it lives.

Flies the craft with the method of can_10x90_life.py.  Same orbits, so the same runs are
needed (scripts/solar_cycle_runs.py for years other than 2019 and 2024); drag is scaled by S_ref.
TudatPy with this body gives 135.8 nN at 500 km in 2024, this script 135.

Collection: 3D runs with bare-metal wing backs at 14, 40 and 80 V (future_work/winged_can_3d),
divided by the 3D / RZ ratio of the same can without wings.

  python future_work/mission_analysis/scripts/can_20x120_life.py power 2024 500
  python future_work/mission_analysis/scripts/can_20x120_life.py fly <start> <brake|off|altitude to hold>
      [--from 450] [--cells 0.30] [--power 1.0] [--current 1.0] [--no-wings] [--out track.csv]
      # --power, --current: fraction of the solar supply / of the collected current left
      # 1986 to 2025: ~15 min
"""
import argparse
import math
from datetime import datetime, timedelta

import numpy as np

import can_10x90_life as L
import can_10x90_power as C
import simple_model as S

WING_CM2, MASS, MASS_CAN = 144.0, 0.077, 0.055                # 2 x 60 x 120 mm; 55 g body + 22 g wings
FRICTION = 0.0675 / 2.2                                       # grazing / broadside drag coefficient
SIDE = math.pi * 2.0 * 12.0                                   # can side, cm2
S_CAN = math.pi + FRICTION * SIDE                             # drag area, cm2
S_REF = math.pi + 12.0 * 0.045 + FRICTION * (SIDE + 2 * WING_CM2)
S_REF_10X90 = 5.64
I3D = {14: 2.172, 40: 3.764, 80: 5.57}                        # mA; 80 V before its oscillation grew
CAN_3D, CAN_RZ = 1.441, 1.401                                 # mA, no wings, 14 V
CHI_80V = 80.0 / 0.11365
ALPHA = math.log(I3D[80] / I3D[14]) / math.log((1 + CHI_80V) / (1 + C.CHI_14V))      # 0.542


def collection(current=1.0):
    gain = current * I3D[14] * CAN_RZ / CAN_3D / 0.6542       # over the RZ Ø10 x 90 can at 14 V
    return C.Measured(S.Collection(), gain, ALPHA)


def supply(cells=0.30):
    return (136.1 * cells * C.SUN["flat"] * 0.90 * WING_CM2 - C.P_HK) * 0.80         # mW, beam


def power(year, h):
    """Beam power to cancel all the drag of a year at altitude h (450 or 500 km)."""
    env, law = L.Env(year, S_REF / S_REF_10X90), collection()
    F, n, Te = (np.concatenate(x) for x in zip(*(env.at(o, h) for o in env.orbits)))
    first = env.orbits[0][0]
    F_lim, I_lim = S.capability(law, n, Te, C.R)
    T, _ = S.schedule(F, F_lim, [(a - first, b - first) for a, b in env.orbits])
    op = S.fly(law, T, I_lim, n, Te, C.R)
    P = op["P_mW"]
    print(f"{year}, {h:.0f} km: drag {F.mean():.0f} nN, power mean {P.mean():.0f} / worst month "
          f"{max(p.mean() for p in np.array_split(P, 12)):.0f} mW, supply {supply():.0f} mW, impulse "
          f"{100 * T.sum() / F.sum():.1f} %, peak thrust {T.max():.0f} nN, median current "
          f"{np.median(op['I_mA']):.2f} mA, float {np.median(op['phi_V']):.0f} V, beam {np.median(op['V']):.0f} V")


def fly(a):
    """Year after year to August 2025; `brake` moves between 450 and 500 km with L.solar_rule."""
    h, rule, tracks, law = a.start_km, L.solar_rule(), [], collection(a.current)
    area, mass = (S_CAN, MASS_CAN) if a.no_wings else (S_REF, MASS)
    P = 0.0 if a.mode == "off" else a.power * supply(a.cells)
    L.f107(a.year)
    for year in range(a.year, 2026):
        day0 = datetime(year, 1, 1)
        top = float(a.mode) if a.mode.isdigit() else lambda day: rule(day0 + timedelta(days=int(day)))
        t = L.fly(L.Env(year, area / S_REF_10X90), law, P, mass, h, top=top, brake=a.mode == "brake")
        h = t[-1, 1]
        tracks.append(np.column_stack([year + t[:, 0] / 365.25, t[:, 1]]))
        print(f"{year}: lowest {t[:, 1].min():.0f}, highest {t[:, 1].max():.0f}, last {h:.0f} km "
              f"({day0 + timedelta(days=float(t[-1, 0])):%Y-%m-%d})", flush=True)
        if h < 200:
            break
    if a.out:
        t = np.vstack(tracks)
        np.savetxt(a.out, t[np.r_[0:len(t) - 1:45, len(t) - 1]], fmt=("%.3f", "%.1f"), delimiter=",",
                   header="year,altitude_km", comments="")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("power")
    q.add_argument("year", type=int)
    q.add_argument("altitude", type=float)
    q = sub.add_parser("fly")
    q.add_argument("year", type=int)
    q.add_argument("mode", help="brake, off, or the altitude to hold [km]")
    q.add_argument("--from", dest="start_km", type=float, default=450.0)
    q.add_argument("--cells", type=float, default=0.30)
    q.add_argument("--power", type=float, default=1.0)
    q.add_argument("--current", type=float, default=1.0)
    q.add_argument("--no-wings", action="store_true")
    q.add_argument("--out")
    a = p.parse_args()
    power(a.year, a.altitude) if a.cmd == "power" else fly(a)


if __name__ == "__main__":
    main()
