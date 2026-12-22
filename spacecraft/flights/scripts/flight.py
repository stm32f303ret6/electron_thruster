#!/usr/bin/env python3
"""Flight method of the winged can: orbits, plasma, collection law and one step per orbit.

Used by can_20x120_life.py, can_20x120_attitude.py, can_20x120_converter.py and can_20x120_ion.py.

  Env       drag, plasma density and temperature along the held 450 km run of a year
            (orbit_sims/held.py, drag scaled to the craft), moved to another altitude with the 400 and
            500 km runs; below 400 km drag grows by the multipliers of low_altitude_drag.py
  fly       one step per orbit on the semi-major axis: each orbit spends the orbit-average supply on
            the rows where thrust is cheapest, never thrusting more than drag plus the climb back to
            `top`
  Measured  a settled RZ collection curve of concept/collection_model/, times a gain at 14 V and with
            its own exponent at the curve's plasma

The held runs of 1986-2025 are committed; solar_cycle_runs.py makes those other than 2019 and 2024.  Saving the 400 and 500 km runs
every 1500 s moves 2024 altitudes by < 0.1 km; 150 s steps stay within 6 m and 0.2 % drag of 60 s
steps over 60 days of 1989.  Solar data after 2025-07-02 is forecast.

Supply: 136.1 mW/cm2 x cell efficiency x sun factor x 90 % packing, minus 20 mW housekeeping
(assumed), ideal HV converter (CONV = 1; converter losses are out of scope), orbit average (ideal
battery).
"""
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(REPO / "model"), str(REPO / "orbit_sims")]
import held  # noqa: E402
import simple_model as S  # noqa: E402

SPACE_WEATHER = Path.home() / ".tudat/resource/space_weather/sw19571001.txt"
_F107 = None
STEP = 300.0                                                 # s, row spacing
H_LOW = np.array([200.0, 250.0, 300.0, 350.0, 400.0])        # km
DRAG_LOW = {2019: (170, 30, 6.9, 2.6, 1.0), 2024: (72, 21, 6.9, 2.5, 1.0)}    # drag / drag at 400 km
I_MA = np.geomspace(3e-3, 11.0, 170)[:, None]

FLUX, PACKING, P_HK = 136.1, 0.90, 20.0                      # mW/cm2, -, mW
CONV = 1.0                    # HV converter efficiency: ideal (out of scope, decided 2026-12-10; was 0.80)
SUN = {"flat": 0.305, "rolling": 0.39}                       # orbit-average sun factor, sun_factor.py
TE_ANCHOR = 1318.8                                           # K, plasma of the settled curves and 3D runs


def supply(cell_cm2, cells=0.30, sun="flat"):
    """Orbit-average beam power [mW] from `cell_cm2` of cells of efficiency `cells`."""
    return (FLUX * cells * SUN[sun] * PACKING * cell_cm2 - P_HK) * CONV


def chi(volts):
    """e phi / k Te at the plasma of the settled curves."""
    return volts * S.QE / (S.KB * TE_ANCHOR)


class Measured(S.Collection):
    """I = betaA j (1 + chi)^alpha with the fit of a settled curve, times `gain` at 14 V.

    `alpha_anchor` replaces the curve's exponent at the curve's plasma (r / lambda_D of the curve's
    body); off that plasma alpha keeps the shape of the slender law of model/simple_model.py, so
    the same factor scales it everywhere.  `r` is the curve's body radius.
    """

    def __init__(self, curve, gain=1.0, alpha_anchor=None):
        base = S.Collection()
        self.__dict__.update(base.__dict__)
        pts = S.load_curve(curve)
        if len({(p["n"], p["Te_K"], p["r"]) for p in pts}) != 1:
            raise ValueError(f"{curve}: the runs differ in plasma or radius")
        alpha, ln_bA = np.polyfit(np.log1p([p["chi"] for p in pts]),
                                  np.log([p["I_A"] / p["j"] for p in pts]), 1)
        a = alpha if alpha_anchor is None else alpha_anchor
        chi14 = 14.0 * S.QE / (S.KB * pts[0]["Te_K"])
        self.r, self.x_anchor, self.alpha_curve, self.betaA_curve = pts[0]["r"], pts[0]["x"], alpha, math.exp(ln_bA)
        self.betaA = self.betaA_curve * gain * (1.0 + chi14) ** (alpha - a)
        self.f = a / float(base.alpha(self.x_anchor))

    def alpha(self, x):
        return self.f * super().alpha(x)


def f107(year):
    """Mean F10.7 of a year (forecast after 2025-07-02); fills _F107 with the daily values."""
    global _F107
    if _F107 is None:
        _F107 = {}
        with open(SPACE_WEATHER) as f:
            for row in f:
                if row.startswith("END DAILY_PREDICTED"):
                    break
                if row[:4].isdigit():
                    _F107[datetime(int(row[:4]), int(row[5:7]), int(row[8:10]))] = float(row[112:118])
        _F107[datetime(2005, 9, 9)], _F107[datetime(2011, 3, 7)] = 105.0, 154.6      # flare readings
    return np.mean([v for k, v in _F107.items() if k.year == year])


def read(alt, year, craft):
    """A held orbit, with the drag of `craft` (a folder of orbit_sims/validation_cases/)."""
    path = held.run_csv(alt, year)
    if not path.is_file():
        cmd = (f"orbit_sims/run_station_keeping.py held/{path.parents[1].name}" if year in (2019, 2024)
               else f"spacecraft/flights/scripts/solar_cycle_runs.py {year}")
        raise SystemExit(f"missing orbit run {path.relative_to(REPO)}.\n"
                         f"Restore it from git, or make it again in the tudat-sk environment: python3 {cmd}")
    d = np.genfromtxt(path, delimiter=",", names=True, usecols=(2, 3, 4, 5, 7))
    with open(path) as f:
        t0, t1 = (datetime.fromisoformat(row.split(",")[0]) for row in [next(f) for _ in range(3)][1:])
    t = np.arange(len(d)) * (t1 - t0).total_seconds() + 43200.0
    return dict(F=d["drag_N"] * 1e9 * held.drag_ratio(alt, year, craft), n=d["electron_density_m3"],
                Te=d["electron_temperature_K"], lat=d["latitude_deg"],
                hour=((t / 3600 + d["longitude_deg"] / 15) % 24).astype(int),
                day=(t // 86400).astype(int), month=np.minimum((t / 86400 / 30.5).astype(int), 11))


class Env:
    """Drag of `craft` x `drag_factor`, plasma density and temperature along the 450 km run, moved to another altitude."""

    def __init__(self, year, craft, drag_factor=1.0):
        ref = {a: read(a, year, craft) for a in (400, 450, 500)}
        self.d = dict(ref[450], F=ref[450]["F"] * drag_factor)
        days = range(max(r["day"].max() for r in ref.values()) + 1)
        drag = {a: np.array([r["F"][r["day"] == k].mean() for k in days]) for a, r in ref.items()}

        def table(a, key):
            r, out = ref[a], np.zeros((12, 24))
            for m in range(r["month"].max() + 1):
                for h in range(24):
                    out[m, h] = np.log(r[key][(r["month"] == m) & (r["hour"] == h)]).mean()
            return out

        # log ratios to 450 km: drag by day, plasma by month and local hour
        self.ratio = {a: (np.log(drag[a] / drag[450]), table(a, "n") - table(450, "n"),
                          table(a, "Te") - table(450, "Te")) for a in (400, 500)}
        self.low = np.log(DRAG_LOW[2024 if f107(year) > 100 else 2019])
        self.orbits = S.orbit_segments(self.d["lat"])

    def at(self, orbit, h):
        a, b = orbit
        d, day, m, hour = self.d, self.d["day"][a], self.d["month"][a], self.d["hour"][a:b]
        drag, n, Te = self.ratio[500 if h >= 450 else 400]
        w = abs(max(h, 400.0) - 450.0) / 50.0
        g = drag[day] * w + (np.interp(h, H_LOW, self.low) if h < 400 else 0.0)
        return (d["F"][a:b] * math.exp(g), d["n"][a:b] * np.exp(n[m, hour] * w),
                d["Te"][a:b] * np.exp(Te[m, hour] * w))


def thrust(phi, price):
    """Each row's best (thrust nN, power mW) when one nN is worth `price` mW."""
    F = price * S.C_THRUST**2 * I_MA / 2.0
    V = np.clip(phi + (F / (S.C_THRUST * I_MA)) ** 2, S.V_FLOOR, S.V_TESTED)
    ok = (V > phi) & (I_MA <= S.K_EMIT * V**1.5)
    F = np.where(ok, S.C_THRUST * I_MA * np.sqrt(np.maximum(V - phi, 0.0)), 0.0)
    P = np.where(ok, V * I_MA, 0.0)
    j, row = np.argmax(price * F - P, axis=0), np.arange(phi.shape[1])
    good = (price * F - P)[j, row] > 0
    return np.where(good, F[j, row], 0.0), np.where(good, P[j, row], 0.0)


def fly(env, law, supply_mW, mass, h=450.0, top=450.0, brake=False):
    """(day, altitude km) after each orbit, until 200 km or the end of the data.

    `law` is a Measured collection law (None with the thruster off).  `top` is the altitude to
    hold, or a function of the day.  Above it the craft coasts down, or with `brake` turns around
    and thrusts against its motion.
    """
    track = []
    for orbit in env.orbits:
        F, n, Te = env.at(orbit, h)
        a = S.R_EARTH + h * 1e3
        km = 2 * a / (mass * math.sqrt(S.MU_EARTH / a)) * 1e-9 * STEP / 1e3      # per nN held one row
        T = np.zeros_like(F)
        if supply_mW > 0:
            goal = top(orbit[0] * STEP / 86400.0) if callable(top) else top
            want = F.sum() + (goal - h) / km
            need = abs(want) if brake else max(0.0, want)
            phi = S._phi(I_MA, *S._row_law(law, n, Te, law.r))
            lo, hi = 0.05, 200.0
            for _ in range(22):
                mid = math.sqrt(lo * hi)
                T, P = thrust(phi, mid)
                lo, hi = (mid, hi) if P.mean() <= supply_mW and T.sum() <= need else (lo, mid)
            T = thrust(phi, lo)[0] * (1.0 if want >= 0 else -1.0)
        h += km * (T - F).sum()
        track.append((orbit[1] * STEP / 86400.0, h))
        if h < 200:
            break
    return np.array(track)


def f107_81(date):
    """Mean F10.7 of the 81 days before `date`; call f107() first."""
    return np.mean([_F107[date - timedelta(days=k)] for k in range(1, 82)])


def write_f107(out):
    """The 81-day mean the altitude rule sees, every 5 days from 1986 to August 2025 (the paper's figure)."""
    f107(1986)
    days = [datetime(1986, 1, 1) + timedelta(days=k) for k in range(0, 14469, 5)]
    np.savetxt(out, [(d.year + (d.timetuple().tm_yday - 1) / 365.25, f107_81(d)) for d in days],
               fmt=("%.3f", "%.1f"), delimiter=",", header="year,f107_81day", comments="")


def solar_rule(up=80.0, down=75.0):
    """Altitude goal from the last 81 days of F10.7 only: 500 km above `up`, 450 km below `down`."""
    state = [450.0]

    def goal(date):
        f = f107_81(date)
        state[0] = 500.0 if f > up else 450.0 if f < down else state[0]
        return state[0]
    return goal
