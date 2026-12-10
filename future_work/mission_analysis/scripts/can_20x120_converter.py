#!/usr/bin/env python3
"""Does the Ø20 x 120 mm can survive the 1989-92 maximum on a real HV converter?

Flies can_20x120_life.py's craft with the 450-500 km rule, but the solar limit is applied
to the converter input, not to the beam.  Converters:

  80, 68, ...  a flat efficiency in %
  lt8304       LT8304-1 from one Li-ion cell: 4 V curve of the datasheet's 400 V circuit (p. 24),
               read off the plot, applied at equal output power; 2.4 W maximum
  lt8304-12v   the same circuit at 12 V behind a 93 % boost (assumed)
  a05n         two XP Power A05N-12 at their datasheet maximum input current

A flat 80 % gives the 495 km low point of CAN_20x120.md; a flat 68 % gives 488 km (there: 482).

  python future_work/mission_analysis/scripts/can_20x120_converter.py lt8304 [--power 1.0] [--current 1.0]
      # tudat-sk environment, needs the runs of solar_cycle_runs.py; ~3 min
"""
import argparse
import math
from datetime import datetime, timedelta

import numpy as np

import can_10x90_life as L
import can_10x90_power as C
import can_20x120_life as B
import simple_model as S

# Load at 400 V [mA], efficiency: LT8304-1 datasheet, p. 24
VIN_4V = ((0.4, 0.8, 1.2, 1.6, 2, 3, 4, 5, 6), (.42, .53, .62, .66, .685, .71, .715, .705, .685))
VIN_12V = ((0.4, 1, 1.5, 2, 2.6, 3.5, 5, 7, 10, 15, 20), (.43, .50, .58, .65, .70, .74, .79, .825, .842, .85, .84))


def curve(P, table, boost=1.0):
    """Input power [mW] for output P; below the minimum load it stays at the minimum-load value."""
    out = np.array(table[0]) * 400.0
    return np.where(P <= out[-1], np.interp(P, out, out / np.array(table[1])) / boost, np.inf)


def input_power(name, V, I):
    P = V * I
    if name == "lt8304":
        return curve(P, VIN_4V)
    if name == "lt8304-12v":
        return curve(P, VIN_12V, 0.93)
    if name == "a05n":       # each: 2 mA x V/500, 770 V open circuit, 135 kohm, 1.2 W idle and 2.22 W full load at 12 V
        return np.where(I <= 2 * 0.004 * V, 2 * 1200.0 * ((V + 135.0 * I / 2) / 770.0) ** 2 + 1.02 * P, np.inf)
    return P / (float(name) / 100.0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("converter")
    p.add_argument("--power", type=float, default=1.0, help="fraction of the solar supply left")
    p.add_argument("--current", type=float, default=1.0, help="fraction of the collected current left")
    p.add_argument("--last", type=int, default=1992)
    a = p.parse_args()

    V, I = (x.ravel() for x in np.meshgrid(np.geomspace(30, 500, 36), np.geomspace(0.1, 10.8, 60)))
    Pin = input_power(a.converter, V, I)
    ok = (I <= S.K_EMIT * V**1.5) & np.isfinite(Pin)
    V, I, Pin = V[ok, None], I[ok], Pin[ok]
    levels, index = np.unique(I, return_inverse=True)
    law, supply = B.collection(a.current), a.power * B.supply() / 0.80        # mW into the converter
    h, rule = 450.0, L.solar_rule()
    L.f107(1986)
    for year in range(1986, a.last + 1):
        env, day0, low, used = L.Env(year, B.S_REF / B.S_REF_10X90), datetime(year, 1, 1), h, []
        for orbit in env.orbits:
            F, n, Te = env.at(orbit, h)
            sma = S.R_EARTH + h * 1e3
            km = 2 * sma / (B.MASS * math.sqrt(S.MU_EARTH / sma)) * 1e-9 * L.STEP / 1e3
            date = day0 + timedelta(days=orbit[0] * L.STEP / 86400.0)
            want = F.sum() + (rule(day0 + timedelta(days=(date - day0).days)) - h) / km
            phi = S._phi(levels[:, None], *S._row_law(law, n, Te, C.R))[index]
            thrust = S.C_THRUST * I[:, None] * np.sqrt(np.maximum(V - phi, 0.0))
            row = np.arange(thrust.shape[1])

            def best(price):
                gain = price * thrust - Pin[:, None]
                j = gain.argmax(0)
                on = gain[j, row] > 0
                return np.where(on, thrust[j, row], 0.0).sum(), np.where(on, Pin[j], 0.0).mean()

            lo, hi = 0.05, 300.0
            (T0, P0), (T1, P1) = best(lo), best(hi)
            for _ in range(18):
                mid = math.sqrt(lo * hi)
                T, P = best(mid)
                if P <= supply and T <= abs(want):
                    lo, T0, P0 = mid, T, P
                else:
                    hi, T1, P1 = mid, T, P
            # share time between the two neighbouring grid points until a limit binds
            w = min([1.0] + [max(0.0, (top - x0) / (x1 - x0))
                             for top, x0, x1 in ((abs(want), T0, T1), (supply, P0, P1)) if x1 > x0])
            used.append(P0 + w * (P1 - P0))
            h += km * (math.copysign(T0 + w * (T1 - T0), want) - F.sum())
            low = min(low, h)
            if h < 200:
                break
        print(f"{year}: lowest {low:.0f}, last {h:.0f} km, converter input {np.mean(used):.0f} of {supply:.0f} mW"
              + (f", falls {date:%Y-%m-%d}" if h < 200 else ""), flush=True)
        if h < 200:
            break


if __name__ == "__main__":
    main()
