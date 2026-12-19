#!/usr/bin/env python3
"""TudatPy held orbits for the years other than 2019 and 2024.

Writes orbit_sims/validation_cases/held/<alt>km_station_keeping_<year>/ (git-ignored, ~14 MB
a year) at 400, 450 and 500 km, from the committed 450 km 2024 config.  Any craft can use
them: orbit_sims/held.py scales the drag (the local runs flew can_10x90_winged).  The 450 km
run is saved every 300 s, the others every 1500 s; 150 s integration steps.

Space weather: a copy of Tudat's file without the two F10.7 readings that solar radio bursts
spoiled and NRLMSISE-00 cannot digest (2005-09-09: 708, 2011-03-07: 939).  Each becomes the
mean of its neighbours, and the 81-day averages follow.  Smaller bursts (2001, 2003, 2006,
2024) are left in: they add about a day of extra drag.

The committed tracks used 60 s steps for 2020-2023, 2025 and part of 1986-1991, and the
original space-weather file outside 2005 and 2011.

  python spacecraft/flights/scripts/solar_cycle_runs.py 1986 1987 ... 2018 2020 ... 2025
      [--jobs 14] [--days N]      # tudat-sk env; ~80 min for 1986-2018 on 8 cores
"""
import argparse
import functools
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "orbit_sims/validation_cases/held"
CONFIG = OUT / "450km_station_keeping_2024/inputs/config.yaml"
WEATHER = Path.home() / ".tudat/resource/space_weather/sw19571001.txt"
BURSTS = ("2005 09 09", "2011 03 07")


def clean_weather(path):
    """Fixed-width CSSI columns: (daily, centred 81-day, last 81-day) adjusted, then observed."""
    rows = WEATHER.read_bytes().decode().split("\n")          # keeps the line endings

    def get(i, col):
        return float(rows[i][col:col + 6])

    def put(i, col, value):
        rows[i] = f"{rows[i][:col]}{value:6.1f}{rows[i][col + 6:]}"

    for i in [k for k, row in enumerate(rows) if row.startswith(BURSTS)]:
        for day, centred, last in ((92, 100, 106), (112, 118, 124)):
            new = (get(i - 1, day) + get(i + 1, day)) / 2
            shift = (get(i, day) - new) / 81
            put(i, day, new)
            for j in range(i - 40, i + 41):
                put(j, centred, get(j, centred) - shift)
            for j in range(i, i + 81):
                put(j, last, get(j, last) - shift)
    path.write_bytes("\n".join(rows).encode())


def write_config(year, alt):
    start, days = (f"{year}-01-01", 365) if year != 2025 else ("2024-12-31", 224)
    text = CONFIG.read_text()
    text = text[text.index("mission:"):]
    for old, new in (("2024-01-01T12:00:00", f"{start}T12:00:00"),
                     ("initial_altitude_km: 450.0", f"initial_altitude_km: {alt}.0"),
                     ("duration_days: 365.0", f"duration_days: {days}.0\n  integration_step_s: 150.0\n"
                                              f"  output_step_s: {300 if alt == 450 else 1500}.0")):
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    case = f"{alt}km_station_keeping_{year}"
    (OUT / case / "inputs").mkdir(parents=True, exist_ok=True)
    (OUT / case / "inputs/config.yaml").write_text(text)
    return case


def run_one(case, extra):
    sys.path.insert(0, str(REPO / "orbit_sims"))
    import run_station_keeping as runner
    from tudatpy.dynamics import environment_setup
    atmosphere = environment_setup.atmosphere
    atmosphere.nrlmsise00 = functools.partial(atmosphere.nrlmsise00, str(OUT / "sw_bursts_removed.txt"))
    return runner.main([f"held/{case}", *extra])


def main():
    if sys.argv[1:2] == ["--case"]:
        return run_one(sys.argv[2], sys.argv[3:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("years", nargs="+", type=int)
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--days", help="shorter runs, for a test")
    a = ap.parse_args()
    if {2019, 2024} & set(a.years):
        ap.error("2019 and 2024 are the 60 s runs of orbit_sims/run_station_keeping.py; not overwritten here")
    clean_weather(OUT / "sw_bursts_removed.txt")
    cases = [write_config(y, alt) for y in a.years for alt in (450, 500, 400)]
    extra = ["--days", a.days] if a.days else []

    def job(case):
        log = OUT / case / "run.log"
        with open(log, "w") as f:
            code = subprocess.call([sys.executable, __file__, "--case", case, *extra], stdout=f, stderr=f)
        # a crash inside Tudat ends the run early but still exits with 0
        ok = code == 0 and "terminated early" not in log.read_text()
        print(case, "ok" if ok else f"FAILED, see {log}", flush=True)
        return ok

    with ThreadPoolExecutor(a.jobs) as pool:
        return 0 if all(list(pool.map(job, cases))) else 1


if __name__ == "__main__":
    sys.exit(main())
