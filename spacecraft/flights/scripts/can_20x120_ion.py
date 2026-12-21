#!/usr/bin/env python3
"""The Ø20 x 120 mm can from 1986 to 2025 with the extra ion drag of its positive body.

Ion drag: the positive craft deflects the ram O+ ions (7.1 km/s).  Drag area x * 4.45 cm2 per volt of float,
times (n / 1.627e12)^-0.65; momentum flux n m v^2.  4.45 cm2/V is the winged can's drag area from a ray trace
through no-flow 3D potential maps, which are not in the repository.  x = 0.69 is the 3D run at 14 V
(spacecraft/wings_flow_field), where the 4.45 cancels; x = 0.36 the 2D estimate (spacecraft/ion_drag).
Current factor f multiplies the collected current of can_20x120_life.py: 1.73 is the 3D flow-and-field value.

Each orbit spends at most the solar supply (ideal converter) on beam thrust net of ion drag; braking is helped
by the ion drag.  Altitude rule of can_20x120_life.py: 500 km when the 81-day F10.7 is above 80, 450 km below 75.

  python spacecraft/flights/scripts/can_20x120_ion.py                  # the five jobs below, ~1 h on 5 cores
  python spacecraft/flights/scripts/can_20x120_ion.py 1.73 0.69 [...]  # pairs of f and x

Output per job: "in orbit" or "FALLS <date>", the impulse, then per year the altitude range, mean air and ion
drag, mean beam power and median float.
"""
import math
import sys
from datetime import datetime, timedelta
from multiprocessing import Pool

import numpy as np

import can_20x120_life as B
import flight as L
import simple_model as S

I = np.geomspace(3e-3, 11.0, 190)[:, None]                   # mA
JOBS = [(1.73, 0.69), (1.73, 1.38), (1.73, 2.07), (1.0, 0.69), (1.0, 0.36)]


def thrust(phi, kn, price):
    """Each row's best (net thrust, power, beam thrust, float) when one nN is worth `price` mW; ion drag kn * phi."""
    F = price * S.C_THRUST**2 * I / 2
    V = np.clip(phi + (F / (S.C_THRUST * I)) ** 2, S.V_FLOOR, S.V_TESTED)
    ok = (V > phi) & (I <= S.K_EMIT * V**1.5)
    F = np.where(ok, S.C_THRUST * I * np.sqrt(np.maximum(V - phi, 0)), 0)
    P = np.where(ok, V * I, 0)
    D = np.where(ok, kn * phi, 0)
    g = price * (F - D) - P
    j, r = g.argmax(0), np.arange(phi.shape[1])
    good = g[j, r] > 0
    return (np.where(good, (F - D)[j, r], 0), np.where(good, P[j, r], 0), np.where(good, F[j, r], 0),
            np.where(good, phi[j, r], 0))


def flight(job, start=1986, h=450.0, last=2025):
    f, x = job
    law, supply, area, rule, out, impulse = B.collection(f), B.supply(), x * 4.45, L.solar_rule(), [], 0.0
    L.f107(start)
    for year in range(start, last + 1):
        env, day0, low, high, rec = L.Env(year, B.CRAFT), datetime(year, 1, 1), 1e9, 0.0, []
        for o in env.orbits:
            F, n, Te = env.at(o, h)
            a = S.R_EARTH + h * 1e3
            km = 2 * a / (B.MASS * math.sqrt(S.MU_EARTH / a)) * 1e-9 * L.STEP / 1e3
            want = F.sum() + (rule(day0 + timedelta(days=int(o[0] * L.STEP / 86400))) - h) / km
            s = 1.0 if want >= 0 else -1.0
            kn = s * 1.339e-6 * (n / 1e12) * area * 1e-4 * (n / 1.627e12) ** -0.65 * 1e9      # nN per V
            phi = S._phi(I, *S._row_law(law, n, Te, law.r))
            lo, hi = 0.05, 200.0
            for _ in range(20):
                mid = math.sqrt(lo * hi)
                T, P, G, p = thrust(phi, kn, mid)
                lo, hi = (mid, hi) if P.mean() <= supply and T.sum() <= abs(want) else (lo, mid)
            T, P, G, p = thrust(phi, kn, lo)
            h += km * (s * T - F).sum()
            impulse += G.sum() * 1e-9 * L.STEP
            rec.append((F.mean(), (G - T).mean(), P.mean(), np.median(p)))
            low, high = min(low, h), max(high, h)
            if h < 200:
                break
        r = np.mean(rec, 0)
        out.append(f"{year}:{low:.0f}-{high:.0f} (air {r[0]:.0f} ion {r[1]:.0f} nN, P {r[2]:.0f} mW, {r[3]:.0f} V)")
        if h < 200:
            return job, f"FALLS {day0 + timedelta(days=o[1] * L.STEP / 86400):%Y-%m-%d}", f"impulse {impulse:.1f} Ns", " ".join(out)
    return job, f"in orbit {h:.0f} km", f"impulse {impulse:.1f} Ns", " ".join(out)


if __name__ == "__main__":
    args = [float(v) for v in sys.argv[1:]]
    jobs = list(zip(args[::2], args[1::2])) or JOBS
    with Pool(len(jobs)) as pool:
        for r in pool.imap(flight, jobs, chunksize=1):
            print(*r, sep="\n   ", flush=True)
