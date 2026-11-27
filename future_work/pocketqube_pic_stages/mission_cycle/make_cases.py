#!/usr/bin/env python3
"""Write the PocketQube solar-cycle cases for orbit_sims (mission.thruster "capped").

Body: the PocketQube-volume can (r 18.69 mm, h 112.1 mm = 3.737 x the orbit
sims' 30 mm, 250 g), flying end-first, drag_model dria_shape (per-step DRIA
shape factor, gsi.py).  Equatorial circular orbit, 2024-01-01T12:00 to
2036-01-01 or re-entry (120 km): through the cycle-25 maximum, the minimum,
and the rise of the next cycle (observed space weather to mid-2025, then
CelesTrak's predictions).

Thruster: orbit-average power P, as many guns as needed, altitude feedback
(orbit_sims/thruster.py), capability from the F10.7 table
(future_work/gmat_verification/thruster/capability_table.json); "pq" = the
bare skin collects (cells on deployable panels), "pq23" = cells on 1/3 of the
skin (the plan's 0.52 W baseline).

Matrix (default):
  targets 400 / 450 / 500 / 550 km  x  P = 1 / 2 / 5 / 10 / 20 W  (pq, drag_scale 1)
  500 km, 0.52 W, pq23 (the plan's baseline)
  free fall at each target (drag_scale 1)
  drag band at 450 and 500 km, 2 and 5 W: drag_scale 0.77 / 1.14
    (= x0.85 / x1.25 overall: dria_shape already carries the central ~x1.10,
     DRAG_GSI_LITERATURE.md Q7)

Usage: python make_cases.py [--out cases]
"""
import argparse
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
TEMPLATE = REPO / "orbit_sims/validation_cases/500km_free_fall_slender/inputs/config.yaml"
DAYS = 4383.5          # 2024-01-01T12:00 -> 2036-01-01T00:00


def config_text(alt, thruster, power=None, collecting="pq", drag_scale=1.0):
    t = TEMPLATE.read_text()
    t = re.sub(r"^#.*\n", "", t, flags=re.M)                     # drop the slender header comments
    subs = {"duration_days": f"{DAYS}", "initial_altitude_km": f"{alt:.1f}",
            "mass_kg": "0.25", "cylinder_radius_m": "0.01869", "cylinder_height_m": "0.1121",
            "thruster": "capped" if thruster else "'off'"}
    for k, v in subs.items():
        t, n = re.subn(rf"^(\s*{k}:).*$", rf"\g<1> {v}", t, flags=re.M)
        assert n == 1, k
    t = re.sub(r"^(\s*sigma_t:.*)$", rf"\1\n  drag_model: dria_shape\n  drag_scale: {drag_scale}", t,
               count=1, flags=re.M)
    head = (f"# PocketQube-volume can (r 18.69 mm, h 112.1 mm, 250 g), axial, {alt} km equatorial,\n"
            f"# 2024-01-01 -> 2036-01-01; "
            + (f"power-capped thruster {power:g} W ({collecting})" if thruster else "free fall")
            + f", drag_model dria_shape x{drag_scale:g}.\n"
            f"# Written by future_work/pocketqube_pic_stages/mission_cycle/make_cases.py.\n")
    if thruster:
        t += (f"thruster:\n  power_W: {power:g}\n  collecting: {collecting}\n  capability: table\n"
              f"  target_altitude_km: {alt:.1f}\n")
    return head + t


def cases():
    out = []
    for alt in (400, 450, 500, 550):
        for P in (1, 2, 5, 10, 20):
            out.append((f"{alt}km_{P}W", dict(alt=alt, thruster=True, power=P)))
        out.append((f"{alt}km_freefall", dict(alt=alt, thruster=False)))
    out.append(("500km_0.52W_cells", dict(alt=500, thruster=True, power=0.52, collecting="pq23")))
    for alt in (450, 500):
        for P in (2, 5):
            for k in (0.77, 1.14):
                out.append((f"{alt}km_{P}W_drag{k:g}", dict(alt=alt, thruster=True, power=P, drag_scale=k)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "cases")
    a = ap.parse_args()
    for name, kw in cases():
        d = a.out / name / "inputs"
        d.mkdir(parents=True, exist_ok=True)
        (d / "config.yaml").write_text(config_text(**kw))
    print(f"{len(cases())} cases -> {a.out}")


if __name__ == "__main__":
    main()
