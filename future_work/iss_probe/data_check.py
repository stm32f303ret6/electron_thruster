#!/usr/bin/env python3
"""Rebuild the plasma inputs of iss_probe.SWEEPS from NASA's file (independent check).

    curl -O https://spdf.gsfc.nasa.gov/pub/data/international_space_station_iss/sp_fpmu/2006/iss_sp_fpmu_20060805_v02.cdf
    sha1sum iss_sp_fpmu_20060805_v02.cdf     # 9409714f33e58fdcaf00b1587b139f1e4d3f0b70 (as in NASA's SHA1SUM)
    pip install cdflib ppigrf
    python data_check.py iss_sp_fpmu_20060805_v02.cdf

Prints, for each sweep time: n, Te and ISS potential averaged over +-5/10/30 s, the velocity relative
to the co-rotating plasma (from the file's positions, WGS84, over +-10 s), the IGRF field, the angle
between them, and the O+ ram energy.
"""
import datetime as dt
import sys

import cdflib
import numpy as np
import ppigrf

TIMES = ("2006-08-05T06:58:26", "2006-08-05T12:20:45")
AMU, E = 1.66053907e-27, 1.602176634e-19


def ecef(lat, lon, h):
    a, e2 = 6378137.0, 6.69437999014e-3
    la, lo = np.radians(lat), np.radians(lon)
    n = a / np.sqrt(1 - e2 * np.sin(la) ** 2)
    return np.array([(n + h) * np.cos(la) * np.cos(lo), (n + h) * np.cos(la) * np.sin(lo), (n * (1 - e2) + h) * np.sin(la)])


def main(path):
    f = cdflib.CDF(path)
    t = np.array(cdflib.cdfepoch.to_datetime(f.varget("Epoch")), dtype="datetime64[ms]")
    v = {k: f.varget(k).astype(float) for k in ("Latitude", "Longitude", "Altitude", "T_e", "N_i",
                                                 "Spacecraft_Potential", "Sunlight", "Oxygen_Ion_Percent")}
    for k in v:
        v[k][v[k] < -1e30] = np.nan
    for s in TIMES:
        d = (t - np.datetime64(s)) / np.timedelta64(1, "s")
        print(f"== {s} UTC")
        for w in (5, 10, 30):
            m = np.abs(d) <= w
            print(f"  +-{w:2d} s ({m.sum():2d} rows): n {np.nanmean(v['N_i'][m]):.4g} m^-3 (sd {np.nanstd(v['N_i'][m]):.2g}), "
                  f"Te {np.nanmean(v['T_e'][m]):.0f} K (sd {np.nanstd(v['T_e'][m]):.0f}), "
                  f"ISS {np.nanmean(v['Spacecraft_Potential'][m]):.2f} V, O+ {np.nanmean(v['Oxygen_Ion_Percent'][m]):.0f} %, "
                  f"sunlight {np.nanmean(v['Sunlight'][m]):.0f} %")
        i = np.where(np.abs(d) <= 10)[0]
        i0, i1, k = i[0], i[-1], np.argmin(np.abs(d))
        p0 = ecef(v["Latitude"][i0], v["Longitude"][i0], v["Altitude"][i0] * 1e3)
        p1 = ecef(v["Latitude"][i1], v["Longitude"][i1], v["Altitude"][i1] * 1e3)
        vel = (p1 - p0) / (d[i1] - d[i0])                  # Earth-fixed = relative to the co-rotating plasma
        la, lo, h = v["Latitude"][k], v["Longitude"][k], v["Altitude"][k]
        L, O = np.radians(la), np.radians(lo)
        east = np.array([-np.sin(O), np.cos(O), 0.0])
        north = np.array([-np.sin(L) * np.cos(O), -np.sin(L) * np.sin(O), np.cos(L)])
        up = np.cross(east, north)
        venu = np.array([vel @ east, vel @ north, vel @ up])
        b = np.array([float(np.squeeze(c)) for c in ppigrf.igrf(lo, la, h, dt.datetime.fromisoformat(s))])  # nT, ENU
        speed, bmag = np.linalg.norm(venu), np.linalg.norm(b)
        print(f"  at {la:.2f} deg, {lo:.2f} deg, {h:.1f} km: v {speed:.0f} m/s (ENU {venu.round(0)}), "
              f"B {bmag:.0f} nT (ENU {b.round(0)}), angle {np.degrees(np.arccos(venu @ b / speed / bmag)):.1f} deg, "
              f"O+ ram {0.5 * 15.999 * AMU * speed**2 / E:.3f} eV")


if __name__ == "__main__":
    main(sys.argv[1])
