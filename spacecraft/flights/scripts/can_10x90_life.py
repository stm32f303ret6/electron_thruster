#!/usr/bin/env python3
"""How long can_10x90_winged lives from 450 km when its solar supply limits the thrust.

One step per orbit on the semi-major axis: each orbit spends the orbit-average
supply on the rows where thrust is cheapest, never thrusting more than drag plus
the climb back to `top` (450 km by default).  Drag, density and temperature come from the 450 km
runs, moved in altitude with the 400 and 500 km runs; below 400 km drag grows
by the multipliers of scripts/low_altitude_drag.py.  Thruster off, it reaches
200 km on day 186 of 2024; TudatPy free fall re-enters on day 194.

Years other than 2019 and 2024 need the runs of scripts/solar_cycle_runs.py.  Saving
the 400 and 500 km runs every 1500 s moves 2024 altitudes by < 0.1 km; 150 s steps stay
within 6 m and 0.2 % drag of 60 s steps over 60 days of 1989.
Solar data after 2025-07-02 is forecast.

  python spacecraft/flights/scripts/can_10x90_life.py ["bare" ...]    # ~2 min per law
  python spacecraft/flights/scripts/can_10x90_life.py cycle [500]       # bare backs, 2019 to 2025, climbing to 500 km
  python spacecraft/flights/scripts/can_10x90_life.py history 1986 500|coast|brake|off   # several solar cycles
"""
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

import can_10x90_power as C
import simple_model as S

BARE, WINGED = C.REPO / "orbit_sims/validation_cases", C.REPO / "orbit_sims/validation_cases"
EXTRA = C.REPO / "spacecraft/flights/results"
SPACE_WEATHER = Path.home() / ".tudat/resource/space_weather/sw19571001.txt"
_F107 = None
STEP = 300.0                                                 # s, row spacing
H_LOW = np.array([200.0, 250.0, 300.0, 350.0, 400.0])        # km
DRAG_LOW = {2019: (170, 30, 6.9, 2.6, 1.0), 2024: (72, 21, 6.9, 2.5, 1.0)}    # drag / drag at 400 km
I_MA = np.geomspace(3e-3, 11.0, 170)[:, None]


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


def read(craft, alt, year):
    base = (WINGED if craft.endswith("_winged") else BARE) / craft if year in (2019, 2024) else EXTRA / f"y{year}"
    path = base / f"{alt}km_station_keeping_{year}/results/station_keeping.csv"
    d = np.genfromtxt(path, delimiter=",", names=True, usecols=(2, 3, 4, 5, 7))
    with open(path) as f:
        t0, t1 = (datetime.fromisoformat(row.split(",")[0]) for row in [next(f) for _ in range(3)][1:])
    t = np.arange(len(d)) * (t1 - t0).total_seconds() + 43200.0
    return dict(F=d["drag_N"] * 1e9, n=d["electron_density_m3"], Te=d["electron_temperature_K"],
                lat=d["latitude_deg"], hour=((t / 3600 + d["longitude_deg"] / 15) % 24).astype(int),
                day=(t // 86400).astype(int), month=np.minimum((t / 86400 / 30.5).astype(int), 11))


class Env:
    """Drag, plasma density and temperature along the 450 km run, moved to another altitude."""

    def __init__(self, year, drag_factor=1.0):
        self.d = read("can_10x90_winged", 450, year)
        self.d["F"] = self.d["F"] * drag_factor
        ref = {a: read("slender_can", a, year) for a in (400, 450, 500)}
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


def fly(env, law, supply_mW, mass=0.039, h=450.0, top=450.0, brake=False):
    """(day, altitude km) after each orbit, until 200 km or the end of the data.

    `top` is the altitude to hold, or a function of the day.  Above it the craft
    coasts down, or with `brake` turns around and thrusts against its motion.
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
            phi = S._phi(I_MA, *S._row_law(law, n, Te, C.R))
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


def cycle(top=450.0):
    """Bare-back craft from 450 km on 2019-01-01, year after year, holding `top` (500 km at most)."""
    law, h = C.laws()["bare"], {}
    for year in range(2019, 2026):
        env = Env(year)
        line = f"{year}: drag at 450 km {env.d['F'].mean():5.1f} nN"
        for cells in (0.30, 0.27):
            for wings, f_sun in C.SUN.items():
                key = f"{wings} {cells:.0%}"
                if h.get(key, 450.0) >= 200:
                    t = fly(env, law, C.supply(cells, f_sun), h=h.get(key, 450.0), top=top)
                    h[key] = t[-1, 1]
                    line += f" | {key}: lowest {t[:, 1].min():.0f}, last {h[key]:.0f} km (day {t[-1, 0]:.0f})"
        print(line, flush=True)


def f107_81(date):
    """Mean F10.7 of the 81 days before `date`; call f107() first."""
    return np.mean([_F107[date - timedelta(days=k)] for k in range(1, 82)])


def solar_rule(up=80.0, down=75.0):
    """Altitude goal from the last 81 days of F10.7 only: 500 km above `up`, 450 km below `down`."""
    state = [450.0]

    def goal(date):
        f = f107_81(date)
        state[0] = 500.0 if f > up else 450.0 if f < down else state[0]
        return state[0]
    return goal


def history(start, mode, cells="0.30", wings="flat", law="bare", out=None):
    """From 450 km on 1 January `start` to 2025.  mode: off, 500 (altitude to hold, km), coast or brake (solar_rule).

    law "no wings" is the 30 g can alone; it has no cells, so use it with mode off.
    """
    drag, mass = (0.293, 0.030) if law == "no wings" else (1.0, 0.039)
    h, rule, tracks, law = 450.0, solar_rule(), [], C.laws()[law]
    supply = 0.0 if mode == "off" else C.supply(float(cells), C.SUN[wings])
    for year in range(int(start), 2026):
        f, day0 = f107(year), datetime(year, 1, 1)
        top = float(mode) if mode.isdigit() else lambda day: rule(day0 + timedelta(days=int(day)))
        t = fly(Env(year, drag), law, supply, mass, h, top=top, brake=mode == "brake")
        h = t[-1, 1]
        tracks.append(np.column_stack([year + t[:, 0] / 365.25, t[:, 1]]))
        print(f"{year}: F10.7 {f:3.0f}, lowest {t[:, 1].min():.0f}, highest {t[:, 1].max():.0f}, "
              f"last {h:.0f} km (day {t[-1, 0]:.0f})", flush=True)
        if h < 200:
            break
    if out:
        t = np.vstack(tracks)
        np.savetxt(out, t[np.r_[0:len(t) - 1:45, len(t) - 1]], fmt=("%.3f", "%.1f"), delimiter=",",
                   header="year,altitude_km", comments="")


def write_f107(out):
    """The 81-day mean the rule sees, every 5 days from 1986 to August 2025."""
    f107(1986)
    days = [datetime(1986, 1, 1) + timedelta(days=k) for k in range(0, 14469, 5)]
    np.savetxt(out, [(d.year + (d.timetuple().tm_yday - 1) / 365.25, f107_81(d)) for d in days],
               fmt=("%.3f", "%.1f"), delimiter=",", header="year,f107_81day", comments="")


def main():
    if sys.argv[1:2] == ["f107"]:
        return write_f107(sys.argv[2])
    if sys.argv[1:2] == ["history"]:
        return history(*sys.argv[2:])
    if sys.argv[1:2] == ["cycle"]:
        return cycle(*map(float, sys.argv[2:]))
    laws, env = C.laws(), {y: Env(y) for y in (2024, 2025, 2019)}
    print(f"thruster off: 200 km on day {fly(env[2024], None, 0)[-1, 0]:.0f}", flush=True)
    for name in sys.argv[1:] or laws:
        print(name)
        for cells in (0.30, 0.27):
            for wings, f_sun in C.SUN.items():
                p = C.supply(cells, f_sun)
                t = fly(env[2024], laws[name], p)
                if t[-1, 1] >= 200:
                    u = fly(env[2025], laws[name], p, h=t[-1, 1])
                    t = np.vstack([t, u + [365.0, 0.0]])
                below = t[t[:, 1] < 400, 0]
                print(f"  {wings} {cells:.0%}: below 400 km {'never' if not below.size else f'day {below[0]:.0f}'}, "
                      f"end of 2024 {t[t[:, 0] <= 365.5][-1, 1]:.0f} km, "
                      f"last {t[-1, 1]:.0f} km on day {t[-1, 0]:.0f}", flush=True)
        for h0 in (400, 350):
            t = fly(env[2019], laws[name], C.supply(0.27, C.SUN["flat"]), h=h0)
            up = t[t[:, 1] >= 449.5, 0]
            print(f"  2019 from {h0} km, flat 27%: " + (f"450 km on day {up[0]:.0f}" if up.size else
                                                        f"not in a year, {t[-1, 1]:.0f} km"), flush=True)


if __name__ == "__main__":
    main()
