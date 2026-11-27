#!/usr/bin/env python3
"""Rough PocketQube mission estimate (plan step 8, preliminary; CPU only).

Question: can the PocketQube-volume can (Ø37.4 x 114 mm, same shape as the
slender can) hold altitude with its thruster on its body-mounted supply
(0.52 W orbit average, plan "Body" table), and how high does it float?

Everything except the collection law is the committed mission model
(model/mission_model.py): thrust law c_F, kappa, escape fraction vs V, the
100 V floor, V - phi >= 1 V, the minimum-power voltage search.  Changes:

* Demand: the slender station-keeping drag x 13.97 (same shape, S_ref scales
  exactly with skin; plan step 8 M2).
* Collection: I_esc = beta * A * j_the(n, Te) * (1 + chi)^alpha with alpha and
  beta from the SETTLED fixed-bias runs (stage 1_fixed_bias_can, "Big-can
  curve read").  Both cans have the same shape (L/r 6.1), so by similarity the
  normalized law depends on the body radius in Debye lengths, a/lambda_D:
      slender (a/lambda_D 2.54): alpha 0.704, beta 0.799
      big can (a/lambda_D 9.51): alpha 0.499, beta 0.774
  Per orbit row, a/lambda_D of the PocketQube follows n and Te; alpha and beta
  are interpolated linearly in ln(a/lambda_D) and held constant outside
  [2.54, 9.51] (those rows are counted as extrapolated).
* Guns: no emission ceiling by default (enough 4.7 mm guns at whatever V is
  optimal; the count needed is reported), or a fixed count N.

Variants (all with the same demand and supply):
  old    the committed slender law (800 ns, alpha 0.893) scaled by area: what
         the plan's predictions assumed
  sl     the SETTLED slender law scaled by area: settling, no size effect
  pq     the PocketQube's own law with the a/lambda_D similarity (main)
  pq23   pq with 2/3 of the skin collecting (cells on 1/3, plan step 8 M5)
  pq_n4  pq with 4 guns (emission ceiling 4 x 1.46 I_CL(V))

Not in this estimate: magnetic field (step 7), floats above 40 V and plasma
outside the measured a/lambda_D range are extrapolated, still plasma (no ram),
fixed bias instead of a working gun, ion mass 25 me (+-5 % at 40 V).

Usage: python rough_mission.py [--stride 4] [--out results]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "model"))
import mission_model as mm  # noqa: E402

EPS0, QE, KB = 8.8541878128e-12, 1.602176634e-19, 1.380649e-23
K_PER_EV = QE / KB
SCALE = 3.737                                  # linear scale slender -> PocketQube
AREA_RATIO = SCALE**2                          # skin and S_ref ratio, 13.97
A_PQ = 2 * math.pi * 18.69e-3 * 114.0e-3 + 2 * math.pi * 18.69e-3**2   # closed can [m^2]
A_SL_PIC = 2 * math.pi * 5.0e-3 * 30.5e-3 + 2 * math.pi * 5.0e-3**2
R_PQ = 18.69e-3
SUPPLY_MW = 520.0                              # plan "Body" table (altitude_hold.py supply assumptions)
# settled fixed-bias fits (README "Big-can curve read"): (a/lambda_D, alpha, beta)
LAW_SL = (2.545, 0.704, 0.7985)
LAW_PQ = (9.513, 0.499, 0.7743)
CHI_MEAS = (38.7, 352.0)                       # measured chi range (4.4-40 V)


def debye(n, Te_K):
    return np.sqrt(EPS0 * KB * Te_K / (n * QE**2))


class Law:
    """phi(I_esc) per row for one collection-law variant."""

    def __init__(self, kind: str, n, Te, area_frac: float = 1.0, cal=None):
        self.kind = kind
        x = np.log(R_PQ / debye(n, Te))
        x0, x1 = math.log(LAW_SL[0]), math.log(LAW_PQ[0])
        self.extrap_size = (x < x0) | (x > x1)
        w = np.clip((x - x0) / (x1 - x0), 0.0, 1.0)
        if kind == "old":
            self.alpha = np.full_like(n, cal.alpha)
            self.betaA = np.full_like(n, cal.betaA_body["slender"] * AREA_RATIO)
        elif kind == "sl":
            self.alpha = np.full_like(n, LAW_SL[1])
            self.betaA = np.full_like(n, LAW_SL[2] * A_SL_PIC * AREA_RATIO)
        else:
            self.alpha = LAW_SL[1] + w * (LAW_PQ[1] - LAW_SL[1])
            self.betaA = (LAW_SL[2] + w * (LAW_PQ[2] - LAW_SL[2])) * A_PQ * area_frac
        self.kTe = Te / K_PER_EV
        self.jth = mm.j_the(n, Te)

    def phi(self, Iesc_A):
        ratio = np.maximum(Iesc_A / (self.betaA * self.jth), 1e-12)
        chi = ratio**(1.0 / self.alpha) - 1.0
        return np.maximum(chi, 0.0) * self.kTe


def operating_point(cal, F, law: Law, n_guns: float | None):
    """Minimum P = V*I delivering F, phi self-consistent (as mm.operating_point,
    with this law and n_guns x the per-gun emission ceiling, None = no ceiling)."""
    R = len(F)
    grid = np.geomspace(mm.V_FLOOR_V, mm.V_GRID_MAX_V, mm.V_GRID_N)
    best = dict(P=np.full(R, np.inf), V=np.full(R, np.nan), phi=np.full(R, np.nan),
                I=np.full(R, np.nan))
    for V in grid:
        esc = float(cal.esc_of_V(V))
        phi = np.zeros(R); I = np.zeros(R)
        for _ in range(80):
            I = F / (cal.cF * np.sqrt(cal.kappa * np.maximum(V - phi, 1e-3)))
            new = np.minimum(law.phi(esc * I * 1e-3), 1e6)
            step = new - phi
            phi = phi + 0.5 * step
        ok = (np.abs(step) <= 1e-3 * np.maximum(1.0, np.abs(phi))) & ((V - phi) >= mm.KE_MIN_V)
        if n_guns is not None:
            ok &= I <= n_guns * mm.R_EMIT * float(mm.i_cl_mA(V))
        P = V * I
        upd = ok & (P < best["P"])
        for k, v in (("P", P), ("V", np.full(R, V)), ("phi", phi), ("I", I)):
            best[k][upd] = v[upd]
    best["no_solution"] = ~np.isfinite(best["P"])
    best["guns"] = np.ceil(best["I"] / (mm.R_EMIT * mm.i_cl_mA(best["V"])))
    return best


def read_case(path: Path, stride: int):
    n, Te, F = [], [], []
    with open(path) as f:
        for i, row in enumerate(csv.DictReader(f)):
            if i % stride:
                continue
            n.append(float(row["electron_density_m3"]))
            Te.append(float(row["electron_temperature_K"]))
            F.append(float(row["drag_N"]) * 1e9 * AREA_RATIO)
    return np.array(n), np.array(Te), np.array(F)


def pct(x, q):
    return float(np.percentile(x, q)) if x.size else float("nan")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stride", type=int, default=4, help="use every k-th 300 s row")
    ap.add_argument("--out", type=Path, default=HERE / "results")
    ap.add_argument("--cases", default="base",
                    help="base (equatorial, 2024 + 2019) or all (adds iss, sso)")
    a = ap.parse_args(argv)
    cal = mm.Calibration()
    vc = REPO / "orbit_sims" / "validation_cases"
    names = sorted(p.name for p in vc.glob("*km_station_keeping_slender*"))
    if a.cases == "base":
        names = [s for s in names if "_iss" not in s and "_sso" not in s]
    variants = [("old", 1.0, None), ("sl", 1.0, None), ("pq", 1.0, None),
                ("pq23", 2 / 3, None), ("pq_n4", 1.0, 4)]
    rows = []
    for name in names:
        n, Te, F = read_case(vc / name / "results" / "station_keeping.csv", a.stride)
        for tag, frac, guns in variants:
            law = Law("old" if tag == "old" else "sl" if tag == "sl" else "pq", n, Te,
                      area_frac=frac, cal=cal)
            op = operating_point(cal, F, law, guns)
            sol = ~op["no_solution"]
            P, phi, V, G = op["P"][sol], op["phi"][sol], op["V"][sol], op["guns"][sol]
            chi = (op["phi"] / law.kTe)[sol]
            r = dict(case=name.replace("_station_keeping_slender", ""), variant=tag,
                     rows=int(len(F)), drag_mean_nN=float(F.mean()),
                     no_solution_pct=100 * float(op["no_solution"].mean()),
                     P_mean_mW=float(P.mean()) if P.size else float("nan"),
                     P_p99_mW=pct(P, 99),
                     supply_over_demand=SUPPLY_MW / float(P.mean()) if P.size else 0.0,
                     phi_median_V=pct(phi, 50), phi_p90_V=pct(phi, 90), phi_max_V=float(phi.max()) if phi.size else float("nan"),
                     V_median_V=pct(V, 50), V_p99_V=pct(V, 99),
                     guns_median=pct(G, 50), guns_p99=pct(G, 99),
                     chi_over_meas_pct=100 * float((chi > CHI_MEAS[1]).mean()) if chi.size else float("nan"),
                     size_extrap_pct=100 * float(law.extrap_size.mean()),
                     a_over_lD_median=float(np.median(R_PQ / debye(n, Te))))
            rows.append(r)
            print(f"{r['case']:12s} {tag:6s} P {r['P_mean_mW']:8.1f} mW  supply/demand "
                  f"{r['supply_over_demand']:6.2f}  phi med/p90/max {r['phi_median_V']:6.1f} "
                  f"{r['phi_p90_V']:6.1f} {r['phi_max_V']:7.1f} V  V med {r['V_median_V']:6.0f}  "
                  f"guns med/p99 {r['guns_median']:4.0f}/{r['guns_p99']:4.0f}  "
                  f"no-sol {r['no_solution_pct']:4.1f} %  chi>meas {r['chi_over_meas_pct']:5.1f} %  "
                  f"a/lD med {r['a_over_lD_median']:.1f} (outside {r['size_extrap_pct']:.0f} %)",
                  flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "rough_mission.json").write_text(json.dumps(rows, indent=1))
    print(f"-> {a.out / 'rough_mission.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
