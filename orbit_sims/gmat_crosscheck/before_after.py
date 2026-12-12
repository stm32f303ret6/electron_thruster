#!/usr/bin/env python3
r"""before_after.py — Tudat results before vs after the 2026-12 atmosphere fix.

    python3 before_after.py OLD_RESULTS_DIR [geometry]

OLD_RESULTS_DIR holds <geometry>/<case>/{station_keeping,free_fall}.csv copied
from validation_cases/ before the re-run.
"""

import sys
from pathlib import Path

import numpy as np

import compare as C


def main(argv):
    old_root = Path(argv[1])
    geom = argv[2] if len(argv) > 2 else "slender_can"
    print("| case | drag mean old → new (nN) | Δ | drag p99 old → new | drag max old → new |")
    print("|---|---|---|---|---|")
    for d in sorted(C.cases.geometry_dir(geom).iterdir()):
        if "station_keeping" not in d.name:
            continue
        o = C.read_tudat(old_root / geom / d.name / "station_keeping.csv")["drag"] * 1e9
        n = C.read_tudat(d / "results" / "station_keeping.csv")["drag"] * 1e9
        print(f"| {d.name} | {o.mean():.3f} → {n.mean():.3f} | {100 * (n.mean() / o.mean() - 1):+.1f} % | "
              f"{np.percentile(o, 99):.2f} → {np.percentile(n, 99):.2f} | {o.max():.1f} → {n.max():.1f} |")
    print("\n| case | time to 150 km old → new |")
    print("|---|---|")
    for d in sorted(C.cases.geometry_dir(geom).iterdir()):
        if "free_fall" not in d.name:
            continue
        o = C.read_tudat(old_root / geom / d.name / "free_fall.csv")
        n = C.read_tudat(d / "results" / "free_fall.csv")
        to, tn = (C.crossing_days(x["t"], x["alt"], 150.0) for x in (o, n))
        tail = "" if tn is not None else f" (alt after run: {o['alt'][-1]:.1f} → {n['alt'][-1]:.1f} km)"
        print(f"| {d.name} | {C.fmt_days(to)} → {C.fmt_days(tn)}{tail} |")


if __name__ == "__main__":
    main(sys.argv)
