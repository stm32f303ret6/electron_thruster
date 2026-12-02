#!/usr/bin/env python3
"""Compare candidate orbits for the winged cans at fixed altitude, 2024.

For each orbit: drag (NRLMSISE-00, the orbit sims' model, with air co-rotation),
plasma (IRI-2020 along the ground track), power needed (model/mission_model.py
operating_point, uncapped and with the tested 500 V cap) and solar supply
(year-mean sun factor of each edge-on panel layout, from sun_factor.py).

Sampling, not propagation: every 4 days, one circular orbit of 64 points.
Validation: the equatorial case reproduces the committed TudatPy station-keeping
results within ~2-3 % (drag and mean power) for can_10x30_winged and
can_15x90_winged at 450 and 500 km.

Supply = (1361 W/m^2 * 0.30 * sun_factor * wing area * 0.90 - P_hk) * 0.80,
the WINGED_CANS_SPEC.md formula with the sun factor in place of 0.25.

Needs the tudat-sk environment (tudatpy, iricore). From the repository root:
    conda activate tudat-sk
    python future_work/mission_analysis/scripts/orbit_compare.py [--alts 500 450] [--no-cap]
Runtime ~1.5 min per altitude.
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "orbit_sims"))
sys.path.insert(0, str(REPO / "model"))

from tudatpy.interface import spice  # noqa: E402
from tudatpy.dynamics import environment_setup  # noqa: E402

import environment as env  # noqa: E402  (orbit_sims/environment.py: IRI wrapper)
import mission_model as mm  # noqa: E402
import sun_factor as sf  # noqa: E402

J2000 = dt.datetime(2000, 1, 1, 12)
MU, RE, OM = 3.986004418e14, 6378.137e3, 7.2921159e-5
VC = REPO / "orbit_sims" / "validation_cases"

CRAFT = {  # S_ref at 500 km [m^2], wing area [m^2], housekeeping [W]
    "can_10x30_winged": dict(sref=2.93e-4, wing=24e-4, hk=0.015),
    "can_15x90_winged": dict(sref=5.24e-4, wing=32e-4, hk=0.025),
}
ORBITS = {  # inclination [deg], node local time [h] or "eq" / "iss" (drifting)
    "equatorial 0.5 deg": (0.5, "eq"),
    "ISS-like 51.6 deg": (51.6, "iss"),
    "SSO 10:30": (97.4, 10.5),
    "SSO dawn-dusk 06:00": (97.4, 6.0),
}
LAYOUTS = dict(htop="flat wing up", vfin="vertical fin", roll="sun-tracking roll", cross="'+' fixed")


def ltan(kind, day):
    if kind == "eq":
        return 0.0
    if kind == "iss":                       # RAAN -5 deg/day vs Sun +0.986 deg/day
        return (12.0 - 0.399 * day) % 24.0
    return kind


def beta_deg(inc, lt, day):
    dec = math.radians(23.44) * math.sin(2 * math.pi * (day - 80) / 365.25)
    i = math.radians(inc)
    d = math.radians((lt - 12.0) * 15.0)
    return math.degrees(math.asin(math.cos(dec) * math.sin(i) * math.sin(-d) + math.sin(dec) * math.cos(i)))


def sample(atm, inc, kind, alt_km, days=range(0, 366, 4), nu=64):
    a = RE + alt_km * 1e3
    v = math.sqrt(MU / a)
    T = 2 * math.pi * math.sqrt(a ** 3 / MU)
    ci, si = math.cos(math.radians(inc)), math.sin(math.radians(inc))
    rows = dict(t=[], lat=[], lon=[], rho=[], v2=[])
    betas = []
    for day in days:
        lt0 = ltan(kind, day)
        betas.append(abs(beta_deg(inc, lt0, day)))
        start = dt.datetime(2024, 1, 1) + dt.timedelta(days=day, hours=(day * 7.37) % 24)
        for k in range(nu):
            u = 2 * math.pi * k / nu
            t = start + dt.timedelta(seconds=T * k / nu)
            lat = math.asin(si * math.sin(u))
            dl = math.degrees(math.atan2(ci * math.sin(u), math.cos(u)))
            lst = (lt0 + dl / 15.0) % 24.0
            utc = t.hour + t.minute / 60 + t.second / 3600
            lon = math.radians(((lst - utc) * 15.0) % 360.0)
            rho = atm.get_density(alt_km * 1e3, lon, lat, (t - J2000).total_seconds())
            wr = OM * a
            v2 = v * v - 2 * v * wr * ci + (wr * math.cos(lat)) ** 2   # relative to co-rotating air
            rows["t"].append(t)
            rows["lat"].append(math.degrees(lat))
            rows["lon"].append(math.degrees(lon))
            rows["rho"].append(rho)
            rows["v2"].append(v2)
    ne, te, _ = env.evaluate_iri(rows["t"], rows["lat"], rows["lon"], [alt_km] * len(rows["t"]))
    return {k: np.array(x) for k, x in rows.items() if k != "t"}, ne, te, np.array(betas)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--alts", type=float, nargs="+", default=[500.0, 450.0])
    ap.add_argument("--no-cap", action="store_true", help="skip the 500 V capped pass")
    args = ap.parse_args()

    spice.load_standard_kernels()
    bs = environment_setup.get_default_body_settings(["Earth"], "Earth", "J2000")
    bs.get("Earth").atmosphere_settings = environment_setup.atmosphere.nrlmsise00()
    atm = environment_setup.create_system_of_bodies(bs).get("Earth").atmosphere_model
    cal = mm.Calibration()
    for name, c in CRAFT.items():
        c["body"] = mm.case_body(VC / name / "500km_station_keeping_2024" / "results" / "station_keeping.csv")

    for alt in args.alts:
        print(f"\n=== {alt:.0f} km, 2024 ===")
        for oname, (inc, kind) in ORBITS.items():
            r, ne, te, betas = sample(atm, inc, kind, alt)
            fac = {k: 0.0 for k in LAYOUTS}
            for b in betas:
                f = sf.factors(b, alt_km=alt, N=1500)
                for k in fac:
                    fac[k] += f[k] / len(betas)
            best_fixed = max(("htop", "vfin", "cross"), key=lambda k: fac[k])
            print(f"{oname:20s} |beta| {betas.min():3.0f}-{betas.max():3.0f} deg  ne mean {ne.mean():.2e} "
                  f"med {np.median(ne):.2e}  sun: " + "  ".join(f"{LAYOUTS[k]} {fac[k]:.2f}" for k in LAYOUTS))
            for cname, c in CRAFT.items():
                F = 0.5 * r["rho"] * r["v2"] * 2.2 * c["sref"] * 1e9
                op = mm.operating_point(cal, F, ne, te, body=c["body"])
                P = op["P_mW"]
                ok = np.isfinite(P)

                def supply(f):
                    return 1e3 * ((1361 * 0.30 * f * c["wing"] * 0.9 - c["hk"]) * 0.8)

                sup_b, sup_r = supply(fac[best_fixed]), supply(fac["roll"])
                print(f"   {cname:17s} drag {F.mean():6.1f} nN  phi med {np.nanmedian(op['phi_V']):5.1f} V  "
                      f"P need mean {np.nanmean(P):6.1f} mW  V>500 {100*np.mean(op['V'][ok] > 500):4.1f}%  "
                      f"supply {sup_b:5.0f} mW ({LAYOUTS[best_fixed]}) -> x{sup_b/np.nanmean(P):.2f}   "
                      f"[roll {sup_r:5.0f} -> x{sup_r/np.nanmean(P):.2f}]")
                if not args.no_cap:
                    op5 = mm.operating_point(cal, F, ne, te, vmax=500.0, body=c["body"])
                    ns = op5["flags"]["no_solution"]
                    P5 = np.where(ns, np.nan, op5["P_mW"])
                    print(f"      @500 V cap: rows beyond 1 gun {100*ns.mean():4.1f}%   mean P on feasible rows "
                          f"{np.nanmean(P5):6.1f} mW   rows outside PIC density band "
                          f"{100*op5['flags']['extrap_density'].mean():4.0f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
