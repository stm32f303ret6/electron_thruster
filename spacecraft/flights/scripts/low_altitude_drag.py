#!/usr/bin/env python3
"""Drag below 400 km, read from the committed slender_can free-fall runs.

The 400 km free-fall runs fall through the whole 150-400 km band. Binning their
hourly drag by altitude (+-10 km) and dividing by the 400 km bin gives the drag
multiplier; multiplying by the 400 km station-keeping year mean gives a
year-mean estimate. The multipliers are ratios, so they hold for any craft; the
Ø20 x 120 mm can has 13.8 times the drag of slender_can at 400 km (orbit_sims/held.py).
Caveat: each bin is sampled on the date the free fall crossed it (2024 run:
Mar-Apr 2024; 2019 run: 2020), so the multiplier mixes altitude with season.

    python spacecraft/flights/scripts/low_altitude_drag.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
VC = REPO / "orbit_sims" / "validation_cases"


def main() -> int:
    for yr in ("2024", "2019"):
        ff = pd.read_csv(VC / "slender_can" / f"400km_free_fall_{yr}" / "results" / "free_fall.csv",
                         parse_dates=["timestamp_utc"])
        sk = pd.read_csv(VC / "held" / f"400km_station_keeping_{yr}" / "results" / "station_keeping.csv")
        sk_mean = sk.drag_N.mean() * 1e9
        t_end = ff.timestamp_utc.iloc[-1]
        print(f"== {yr}: free fall {ff.timestamp_utc.iloc[0].date()} -> {t_end.date()}, "
              f"400 km station-keeping year-mean drag {sk_mean:.2f} nN")
        ref = ff[ff.altitude_km > 390].drag_N.mean()
        for h in (400, 350, 300, 250, 200, 150):
            sel = ff[(ff.altitude_km > h - 10) & (ff.altitude_km <= h + 10)]
            if len(sel) == 0:
                continue
            r = sel.drag_N.mean() / ref
            tcross = ff[ff.altitude_km <= h].timestamp_utc.iloc[0]
            left = (t_end - tcross).total_seconds() / 86400
            print(f"  {h} km: n={len(sel):5d}  drag x{r:7.1f} vs 400 km  -> year-mean est {sk_mean*r:9.1f} nN"
                  f"  | free fall left {left:7.1f} d  (crossed {tcross.date()})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
