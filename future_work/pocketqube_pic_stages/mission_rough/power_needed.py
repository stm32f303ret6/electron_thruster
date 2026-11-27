#!/usr/bin/env python3
"""Orbit-average power the PocketQube-volume can needs to hold altitude (station
keeping), whole skin collecting (cells on deployable panels, not on the body),
drag x1.10 (DRAG_GSI_LITERATURE.md best estimate near solar max).
Usage: python power_needed.py <dir holding validation_cases/<case>/results/station_keeping.csv>"""
import sys
from pathlib import Path
import numpy as np
import rough_mission as rm

src = Path(sys.argv[1])
cal = rm.mm.Calibration()
print("case          P mean   P p90   P p99  (W)   float median/p90 (V)  V median  guns med/p99  rows float>40V")
for alt in (400, 500, 550, 600):
    for y in ("", "_2019"):
        n, Te, F = rm.read_case(src / f"validation_cases/{alt}km_station_keeping_slender{y}/results/station_keeping.csv", 4)
        op = rm.operating_point(cal, F * 1.10, rm.Law("pq", n, Te), None)
        ok = ~op["no_solution"]; P = op["P"][ok] / 1e3; phi = op["phi"][ok]
        print(f"{alt} km {'2019' if y else '2024'}   {P.mean():6.2f}  {np.percentile(P,90):6.2f}  {np.percentile(P,99):6.2f}"
              f"        {np.median(phi):5.0f} / {np.percentile(phi,90):5.0f}          {np.median(op['V'][ok]):5.0f}"
              f"     {np.median(op['guns'][ok]):3.0f} / {np.percentile(op['guns'][ok],99):3.0f}     {100*(phi>40).mean():4.0f} %"
              + (f"   ({100*op['no_solution'].mean():.1f} % unsolved)" if op['no_solution'].any() else ""), flush=True)
