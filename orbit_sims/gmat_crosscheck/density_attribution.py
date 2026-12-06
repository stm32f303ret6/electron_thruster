#!/usr/bin/env python3
r"""density_attribution.py — why GMAT and Tudat NRLMSISE-00 densities differ.

    conda activate tudat-sk
    python3 density_attribution.py slender_can/450km_station_keeping_2024 [--stride 12]

Evaluates Tudat's NRLMSISE-00 at the exact (time, geodetic lat, lon, altitude)
points GMAT reported, under each input option, and compares with GMAT's own
density at those points. Same positions, so any difference is the model inputs:

  tudat_default   gtd7d (anomalous O in the drag density), daily Ap   <- what orbit_sims uses
  tudat_gtd7      gtd7 (no anomalous O), daily Ap                     <- GMAT calls gtd7
  tudat_gtd7_3h   gtd7, 3-hourly Ap history (storm switch)
"""

import argparse
import datetime as _dt
import math
from pathlib import Path

import numpy as np
from tudatpy.astro import time_representation as tr
from tudatpy.dynamics import environment_setup
from tudatpy.interface import spice

HERE = Path(__file__).resolve().parent
GMAT_MJD0 = _dt.datetime(1941, 1, 5, 12, 0, 0)

VARIANTS = {
    "tudat_default": dict(use_storm_conditions=False, use_anomalous_oxygen=True),
    "tudat_gtd7": dict(use_storm_conditions=False, use_anomalous_oxygen=False),
    "tudat_gtd7_3h": dict(use_storm_conditions=True, use_anomalous_oxygen=False),
}


def atmosphere(**kw):
    bs = environment_setup.get_default_body_settings(["Earth"], "Earth", "J2000")
    bs.get("Earth").atmosphere_settings = environment_setup.atmosphere.nrlmsise00(**kw)
    return environment_setup.create_system_of_bodies(bs).get("Earth").atmosphere_model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("--stride", type=int, default=12, help="use every Nth GMAT row")
    a = ap.parse_args()
    spice.load_standard_kernels()
    g = np.loadtxt(HERE / "results" / a.case / "gmat.csv", delimiter=",", ndmin=2)[::a.stride]
    rho_g = g[:, 4] * 1e-9
    epochs = []
    for mjd in g[:, 0]:
        d = GMAT_MJD0 + _dt.timedelta(days=float(mjd))
        epochs.append(float(tr.epoch_from_date_time_components(
            d.year, d.month, d.day, d.hour, d.minute, d.second + d.microsecond * 1e-6)))
    print(f"{a.case}: {len(g)} points; ratio = Tudat-variant density / GMAT density")
    print(f"{'variant':15s} | mean ratio | median | p5 | p95")
    for name, kw in VARIANTS.items():
        atm = atmosphere(**kw)
        rho = np.array([atm.get_density(alt * 1e3, math.radians(lon), math.radians(lat), t)
                        for (alt, lat, lon, t) in zip(g[:, 1], g[:, 2], g[:, 3], epochs)])
        r = rho / rho_g
        print(f"{name:15s} | {rho.mean() / rho_g.mean():.4f}     | {np.median(r):.4f} | "
              f"{np.percentile(r, 5):.4f} | {np.percentile(r, 95):.4f}")


if __name__ == "__main__":
    main()
