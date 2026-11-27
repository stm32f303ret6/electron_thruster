#!/usr/bin/env python3
r"""extend_space_weather.py — make a CSSI space-weather file usable over a whole solar cycle.

    python extend_space_weather.py sw19571001_celestrak_20261127.txt
        -> sw19571001_extended.txt (next to this script)

WHY: CelesTrak's sw19571001.txt has three sections: OBSERVED (daily, every
field), DAILY_PREDICTED (45 days, every field) and MONTHLY_PREDICTED (one line
per month, F10.7 and sunspot number only, the Kp/Ap fields left blank). Tudat's
NRLMSISE-00 (tested with tudatpy 1.0, 2026-11-27):
  * reads the blank Ap of the monthly lines as Ap = 0, an unusually quiet
    geomagnetic field. At 500 km that puts the density 26-37 % below the same
    day with Ap = 15 (2027-2030);
  * between the monthly points it takes the nearest month's values (a step
    every month; it warns once, "Julian day out of bounds").
So every run that flies past the end of the daily predictions has a too-thin
atmosphere from then on.

WHAT THIS DOES: the monthly predictions become daily lines appended to
DAILY_PREDICTED, and the MONTHLY_PREDICTED section is left empty.
  * F10.7 (observed and adjusted; daily, 81-day centred, 81-day last) and the
    sunspot number are interpolated linearly in time, from the last daily
    prediction through the monthly points.
  * Kp, Ap, Cp and C9 are copied from the observed day one solar cycle
    earlier (the same calendar date, --cycle-years before, 11 by default,
    stepping back again if that day is not observed yet). That keeps the
    phase of the cycle (quiet at minimum, recurrent storms in the declining
    phase) and real day-to-day variability, instead of one fixed Ap.
The OBSERVED and the original DAILY_PREDICTED lines are left as they are.
"""

import argparse
import datetime as dt
from pathlib import Path

HERE = Path(__file__).resolve().parent
BARTELS_0 = dt.date(1832, 2, 8)          # day 1 of Bartels solar rotation 1


def bartels(d):
    n = (d - BARTELS_0).days
    return n // 27 + 1, n % 27 + 1


def fdate(line):
    return dt.date(int(line[0:4]), int(line[4:7]), int(line[7:10]))


def tail7(line):
    """ISN and the six F10.7 columns, which close every data line."""
    f = line.split()
    return [float(x) for x in f[-7:]]


def back(d, years):
    try:
        return d.replace(year=d.year - years)
    except ValueError:                    # 29 February
        return d.replace(year=d.year - years, day=28)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path)
    ap.add_argument("--out", type=Path, default=HERE / "sw19571001_extended.txt")
    ap.add_argument("--cycle-years", type=int, default=11)
    a = ap.parse_args()

    raw = a.src.read_text().replace("\r\n", "\n").split("\n")
    sec, head, obs, daily, monthly = None, [], [], [], []
    for line in raw:
        if line.startswith("BEGIN "):
            sec = line.split()[1]
            continue
        if line.startswith("END "):
            sec = None
            continue
        if sec is None:
            if not line.startswith(("NUM_DAILY", "NUM_MONTHLY")) and line.strip():
                head.append(line)
            continue
        if line[:4].isdigit():
            {"OBSERVED": obs, "DAILY_PREDICTED": daily, "MONTHLY_PREDICTED": monthly}[sec].append(line)
    assert obs and daily and monthly, "expected OBSERVED, DAILY_PREDICTED and MONTHLY_PREDICTED data"

    for line in obs[-30:] + daily:                       # the Bartels numbering matches the file
        assert bartels(fdate(line)) == (int(line[10:15]), int(line[15:18])), line
    by_date = {fdate(l): l for l in obs}
    first_obs, last_obs = fdate(obs[0]), fdate(obs[-1])

    anchors = [(fdate(daily[-1]), tail7(daily[-1]))] + [(fdate(l), tail7(l)) for l in monthly]
    new, src_years = [], []
    d, end = anchors[0][0] + dt.timedelta(days=1), anchors[-1][0]
    k = 0
    while d <= end:
        while anchors[k + 1][0] < d:
            k += 1
        (d0, v0), (d1, v1) = anchors[k], anchors[k + 1]
        w = (d - d0).days / (d1 - d0).days
        isn, adj, adjc, adjl, ob, obc, obl = [x0 + w * (x1 - x0) for x0, x1 in zip(v0, v1)]
        src = back(d, a.cycle_years)
        while src > last_obs:
            src = back(src, a.cycle_years)
        assert src >= first_obs
        src_years.append(src.year)
        geo = by_date[src][18:88]                        # 8 Kp, sum, 8 Ap, Ap avg, Cp, C9
        b, nd = bartels(d)
        new.append(f"{d.year:4d} {d.month:02d} {d.day:02d}{b:5d}{nd:3d}{geo}{round(isn):4d}{adj:6.1f}  "
                   f"{adjc:6.1f}{adjl:6.1f}{ob:6.1f}{obc:6.1f}{obl:6.1f}")
        d += dt.timedelta(days=1)

    note = [f"# EXTENDED by orbit_sims/space_weather/extend_space_weather.py from {a.src.name}:",
            f"#   MONTHLY_PREDICTED -> daily lines in DAILY_PREDICTED ({daily and fdate(daily[-1]) + dt.timedelta(days=1)} "
            f"to {end}); F10.7 and ISN interpolated linearly,",
            f"#   Kp/Ap/Cp/C9 copied from the observed day {a.cycle_years} years earlier "
            f"(source years {min(src_years)}-{max(src_years)})."]
    i = next(j for j, l in enumerate(head) if l.startswith("UPDATED")) + 1
    head = head[:i] + note + head[i:]
    num_obs = next(j for j, l in enumerate(head) if l.startswith("NUM_OBSERVED_POINTS"))
    out = (head[:num_obs] + [f"NUM_OBSERVED_POINTS {len(obs)}", "BEGIN OBSERVED"] + obs + ["END OBSERVED", "",
           f"NUM_DAILY_PREDICTED_POINTS {len(daily) + len(new)}", "BEGIN DAILY_PREDICTED"] + daily + new +
           ["END DAILY_PREDICTED", "", "NUM_MONTHLY_PREDICTED_POINTS 0", "BEGIN MONTHLY_PREDICTED",
            "END MONTHLY_PREDICTED", ""])
    assert all(not l.startswith("NUM_OBSERVED") for l in head[num_obs + 1:])
    a.out.write_text("\r\n".join(out))
    print(f"{a.out}: {len(obs)} observed ({first_obs}..{last_obs}), {len(daily)} daily predicted, "
          f"{len(new)} daily lines from {len(monthly)} monthly points (to {end})")


if __name__ == "__main__":
    main()
