#!/usr/bin/env python3
"""Thrust capability of the PocketQube-volume can at a fixed power, vs altitude
and solar activity: the table the GMAT thruster force (thruster_force.py) reads.

For every row of the slender station-keeping cases (2019 and 2024, equatorial,
400-550 km; their n_e and Te columns are spacecraft-independent IRI values
along the orbit), the deliverable thrust at P = 520 mW is

    F_cap = max over V >= 100 V of  c_F (P/V) sqrt(kappa (V - phi)),
    phi   = the PocketQube collection law inverted for I_esc = esc(V) P / V,

with the committed thrust law and escape fraction (model/mission_model.py) and
the PocketQube's own settled collection law with the a/lambda_D similarity
(future_work/pocketqube_pic_stages/mission_rough/rough_mission.py, variants
"pq": whole skin collects, and "pq23": cells on 1/3 of the skin), with no
emission ceiling (enough guns).  Rows are averaged per calendar month (the
orbit-average capability that sets the secular decay), and per altitude
ln F_cap = a + b ln F10.7_81 is fitted against the month's mean observed
81-day centred F10.7 from GMAT's space-weather file.

Usage: python build_capability_table.py <dir with validation_cases/...> [--out capability_table.json]
"""
import argparse
import csv
import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "future_work/pocketqube_pic_stages/mission_rough"))
import rough_mission as rm  # noqa: E402

CSSI = Path.home() / ".local/share/gmat/GMAT/R2026a/data/atmosphere/earth/SpaceWeather-All-v1.2.txt"
P_MW = 520.0
ALTS = (400, 500, 550)


def f107_ctr81_daily(path=CSSI):
    """{date: observed 81-day centred F10.7} from the CSSI file (all sections;
    monthly predictions are interpolated to days)."""
    pts = {}
    for line in path.read_text().splitlines():
        f = line.split()
        if len(f) >= 30 and f[0].isdigit() and len(f[0]) == 4:
            try:
                pts[dt.date(int(f[0]), int(f[1]), int(f[2]))] = float(f[-2])
            except ValueError:
                pass
    days = sorted(pts)
    out = {}
    for a, b in zip(days[:-1], days[1:]):
        n = (b - a).days
        for k in range(n):
            out[a + dt.timedelta(days=k)] = pts[a] + (pts[b] - pts[a]) * k / n
    out[days[-1]] = pts[days[-1]]
    return out


def capability_mN(cal, law, n_rows, P_mW=P_MW):
    grid = np.geomspace(100.0, 6000.0, 72)
    best = np.zeros(n_rows)
    for V in grid:
        I_mA = P_mW / V
        phi = law.phi(np.full(n_rows, float(cal.esc_of_V(V)) * I_mA * 1e-3))
        dV = V - phi
        F = np.where(dV >= 1.0, cal.cF * I_mA * np.sqrt(cal.kappa * np.maximum(dV, 1e-9)), 0.0)
        best = np.maximum(best, F)
    return best           # nN


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("--out", type=Path, default=HERE / "capability_table.json")
    ap.add_argument("--powers-w", type=float, nargs="*", default=[0.52, 1, 2, 5, 10, 20],
                    help="orbit-average power levels [W]; the variant key gets a _<P>W suffix")
    a = ap.parse_args()
    cal = rm.mm.Calibration()
    f107 = f107_ctr81_daily()
    table = {"alts_km": list(ALTS), "variants": {}}
    data = {}
    for alt in ALTS:
        for y in ("", "_2019"):
            p = a.src / f"validation_cases/{alt}km_station_keeping_slender{y}/results/station_keeping.csv"
            t, n, Te = [], [], []
            with open(p) as fh:
                for row in csv.DictReader(fh):
                    t.append(row["timestamp_utc"][:7]); n.append(float(row["electron_density_m3"]))
                    Te.append(float(row["electron_temperature_K"]))
            data[(alt, y)] = (t, np.array(n), np.array(Te))
    for P_w in a.powers_w:
      for tag0, frac in (("pq", 1.0), ("pq23", 2 / 3)):
        tag = f"{tag0}_{P_w:g}W"
        fits, months = [], {}
        for alt in ALTS:
            xs, ys = [], []
            for y in ("", "_2019"):
                t, n, Te = data[(alt, y)]
                F = capability_mN(cal, rm.Law("pq", n, Te, area_frac=frac), len(n), P_mW=1e3 * P_w)
                for m in sorted(set(t)):
                    sel = np.array([ti == m for ti in t])
                    yy, mm = int(m[:4]), int(m[5:7])
                    d0 = dt.date(yy, mm, 1)
                    fx = np.mean([f107[d0 + dt.timedelta(days=k)] for k in range(28)])
                    xs.append(fx); ys.append(float(F[sel].mean()))
            b, a0 = np.polyfit(np.log(xs), np.log(ys), 1)
            res = np.array(ys) / np.exp(a0 + b * np.log(xs)) - 1
            fits.append(dict(alt_km=alt, a=float(a0), b=float(b), rms_resid=float(np.sqrt(np.mean(res**2)))))
            months[str(alt)] = [[float(x), float(y)] for x, y in zip(xs, ys)]
            print(f"{tag} {alt} km: F_cap = exp({a0:.3f}) F107^{b:.3f} nN; at F107 70/150/200: "
                  + " / ".join(f"{math.exp(a0 + b*math.log(v)):.1f}" for v in (70, 150, 200))
                  + f" nN; rms resid {100*fits[-1]['rms_resid']:.0f} %", flush=True)
        table["variants"][tag] = dict(area_frac=frac, P_W=P_w, fits=fits, monthly=months)
    a.out.write_text(json.dumps(table, indent=1))
    print("->", a.out)


if __name__ == "__main__":
    main()
