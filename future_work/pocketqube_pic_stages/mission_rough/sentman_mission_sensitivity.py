#!/usr/bin/env python3
"""Decisive PocketQube cases with the drag scaled by the Sentman/code ratios of
sentman_check.py (solar max: x1.057 at complete accommodation, x1.154 at
alpha_E 0.90).  Run: python sentman_mission_sensitivity.py"""
import rough_mission as rm

cal = rm.mm.Calibration()
vc = rm.REPO / "orbit_sims" / "validation_cases"
for case in ("500km_station_keeping_slender", "550km_station_keeping_slender"):
    n, Te, F = rm.read_case(vc / case / "results" / "station_keeping.csv", 4)
    for tag, frac in (("pq", 1.0), ("pq23", 2 / 3)):
        out = []
        for k in (1.0, 1.057, 1.154):
            op = rm.operating_point(cal, F * k, rm.Law("pq", n, Te, area_frac=frac), None)
            P = op["P"][~op["no_solution"]]
            out.append(f"drag x{k:.3f}: {rm.SUPPLY_MW / P.mean():.2f}")
        print(f"{case.replace('_station_keeping_slender', ''):6s} {tag:5s} supply/demand  " + " | ".join(out), flush=True)
