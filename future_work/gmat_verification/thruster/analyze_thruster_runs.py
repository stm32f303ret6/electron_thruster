#!/usr/bin/env python3
"""Summarise the GMAT solar-cycle runs (run_thruster_cases.py).

Per case: re-entry date (120 km) or the altitude at the end (2036-01-01), the
lowest yearly-mean altitude and its year, the yearly mean altitude, and the
yearly thruster duty (fraction of time firing at the power cap) with the mean
capability and F10.7.  Writes results_thruster.json and prints a table.
"""
import csv
import datetime as dt
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"


def mjd_to_date(m):
    return dt.datetime(2000, 1, 1, 12) + dt.timedelta(days=m + 2430000.0 - 2451545.0)


def main():
    out = []
    for rep in sorted((RUNS / "reports").glob("*__nrl.txt")):
        name = rep.name.replace("__nrl.txt", "")
        rows = [l.split() for l in rep.read_text().splitlines() if len(l.split()) == 3]
        t = [mjd_to_date(float(r[0])) for r in rows]
        h = [float(r[1]) for r in rows]
        by_year = defaultdict(list)
        for ti, hi in zip(t, h):
            by_year[ti.year].append(hi)
        ymean = {y: sum(v) / len(v) for y, v in sorted(by_year.items())}
        duty = defaultdict(list); fcap = defaultdict(list); f107 = defaultdict(list)
        dl = RUNS / "logs" / f"{name}_daily.csv"
        if dl.exists():
            for r in csv.DictReader(open(dl)):
                y = int(r["date"][:4])
                duty[y].append(float(r["duty"])); fcap[y].append(float(r["F_cap_nN"])); f107[y].append(float(r["f107_81"]))
        reentered = h[-1] <= 120.5
        rec = dict(case=name, end=str(t[-1].date()), end_alt_km=round(h[-1], 1), reentered=reentered,
                   min_year=min(ymean, key=ymean.get), min_year_mean_km=round(min(ymean.values()), 1),
                   yearly_mean_km={y: round(v, 1) for y, v in ymean.items()},
                   yearly_duty={y: round(sum(v) / len(v), 2) for y, v in sorted(duty.items())},
                   yearly_fcap_nN={y: round(sum(v) / len(v), 1) for y, v in sorted(fcap.items())},
                   yearly_f107={y: round(sum(v) / len(v)) for y, v in sorted(f107.items())})
        out.append(rec)
        status = f"RE-ENTERED {rec['end']}" if reentered else f"alive 2036, {rec['end_alt_km']} km"
        print(f"{name:32s} {status:28s} lowest yearly mean {rec['min_year_mean_km']} km ({rec['min_year']})")
        print("   mean alt: " + " ".join(f"{y}:{v:.0f}" for y, v in rec["yearly_mean_km"].items()))
        if rec["yearly_duty"]:
            print("   duty:     " + " ".join(f"{y}:{v:.2f}" for y, v in rec["yearly_duty"].items()))
    (HERE / "results_thruster.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
