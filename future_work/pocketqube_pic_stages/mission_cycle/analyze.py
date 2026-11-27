#!/usr/bin/env python3
"""Summarise the mission_cycle runs.

Per case: how the run ended (re-entered / survived the whole span / stopped
early, from logs/<case>.log), the date of the end and the altitude there, the
lowest 30-day mean altitude, the first date the 30-day mean falls 10 km below
the target ("hold lost"), and per year the mean altitude, thrust duty and mean
thrust. Writes results.json and prints a table.  Usage: python analyze.py
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOW_H = 30 * 24            # rows are hourly
HOLD_MARGIN_KM = 10.0


def status(case):
    log = HERE / "logs" / f"{case}.log"
    t = log.read_text() if log.exists() else ""
    if "RE-ENTERED" in t:
        return "re-entered"
    if "SURVIVED" in t:
        return "survived"
    return "stopped"


def target(case):
    cfg = (HERE / "cases" / case / "inputs" / "config.yaml").read_text()
    m = re.search(r"^\s*target_altitude_km:\s*([\d.]+)", cfg, re.M) or \
        re.search(r"^\s*initial_altitude_km:\s*([\d.]+)", cfg, re.M)
    return float(m.group(1))


def main():
    out = []
    for case in sorted((HERE / "cases").iterdir()):
        res = case / "results"
        f = res / "capped.csv" if (res / "capped.csv").exists() else res / "free_fall.csv"
        if not f.exists():
            continue
        tgt = target(case.name)
        alt, on, thrust, rows = defaultdict(list), defaultdict(list), defaultdict(list), []
        for row in csv.DictReader(open(f)):
            y = int(row["timestamp_utc"][:4])
            h = float(row["altitude_km"])
            alt[y].append(h)
            rows.append((row["timestamp_utc"][:10], h))
            if "thrust_N" in row:
                T = float(row["thrust_N"])
                on[y].append(T > 0.0)
                thrust[y].append(T)
        if not rows:
            continue
        # 30-day running means (stepped by one day)
        means, lost = [], None
        for i in range(0, max(len(rows) - WINDOW_H, 0) + 1, 24):
            w = rows[i:i + WINDOW_H]
            m = sum(h for _, h in w) / len(w)
            means.append((w[-1][0], m))
            if lost is None and m < tgt - HOLD_MARGIN_KM:
                lost = w[-1][0]
        ymean = {y: sum(v) / len(v) for y, v in alt.items()}
        st = status(case.name)
        rec = dict(case=case.name, status=st, target_km=tgt, end_date=rows[-1][0],
                   end_alt_km=round(rows[-1][1], 1),
                   min_30d_mean_km=round(min(m for _, m in means), 1) if means else None,
                   hold_lost=lost,
                   yearly_mean_km={y: round(v, 1) for y, v in sorted(ymean.items())},
                   yearly_duty={y: round(sum(v) / len(v), 2) for y, v in sorted(on.items())},
                   yearly_thrust_nN={y: round(1e9 * sum(v) / len(v), 1) for y, v in sorted(thrust.items())})
        out.append(rec)
        ends = {"re-entered": f"RE-ENTERED {rows[-1][0]}",
                "survived": f"survived to {rows[-1][0]} at {rows[-1][1]:.0f} km",
                "stopped": f"stopped {rows[-1][0]} at {rows[-1][1]:.0f} km"}[st]
        print(f"{case.name:22s} {ends:36s} min 30-d mean {rec['min_30d_mean_km']} km; "
              f"hold lost {lost or '-'}")
    (HERE / "results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
