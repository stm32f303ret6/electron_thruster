#!/usr/bin/env python3
"""GMAT runs of the PocketQube over a solar cycle with the power-capped thruster
(thruster_force.py), from 2024-01-01 to 2036-01-01 or re-entry (120 km).

Spacecraft and environment as the GMAT free-fall check (../gmat_check.py): the
PocketQube-volume can (r 18.69 mm, h 112.1 mm, 250 g), axial pose, Cd 2.2 on
the legacy folded area times a drag factor (DRAG_GSI_LITERATURE.md: x1.10 best
estimate near solar max, band x0.85-1.25), 8x8 EGM96, Sun/Moon, SRP,
NRLMSISE-00 with CelesTrak space weather (observed to 2025-03-20, then NASA's
Marshall mean cycle).  Thruster at P = 0.52 W (cells on 1/3 of the skin:
variant pq23; pq = whole skin collecting, for comparison).

Usage: python run_thruster_cases.py [--jobs 6] [--only NAME ...]
"""
import argparse
import datetime as dt
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import gmat_check as g  # noqa: E402

GMAT_BIN = g.GMAT_BIN
STARTUP = "gmat_startup_ext.txt"          # default startup + libExternalForceModel_py312 + this folder
TUDAT_ENV = Path.home() / "miniforge3/envs/tudat-sk"   # Python 3.12 with numpy, for the plugin
END = dt.datetime(2036, 1, 1)
DAYS = None                               # --days: short test runs
MODE = "pwm"                              # --mode pwm (hourly command) | force (external force, leaks)
CASES = []
# power sweep (orbit-average W), bare skin collecting (cells on deployable panels), drag x1.10
for tgt in (400, 450, 500):
    for P in (1, 2, 5, 10, 20):
        CASES.append(dict(name=f"pq_{tgt}km_{P}W_drag1.10", alt=tgt, var=f"pq_{P}W", k=1.10, off=False))
# the plan's baseline: 0.52 W from cells on 1/3 of the skin (that third does not collect)
CASES.append(dict(name="pq_500km_0.52W_cells_drag1.10", alt=500, var="pq23_0.52W", k=1.10, off=False))
for tgt in (400, 450, 500):
    CASES.append(dict(name=f"pq_{tgt}km_freefall_drag1.10", alt=tgt, var="pq_1W", k=1.10, off=True))
ACCURACY = 1e-11                          # RK89 tolerance, as in the validated free-fall check (1e-9 drifted 0.12 km in 30 d)


def write(case):
    base = f"{case['alt']}km_free_fall_slender" if case["alt"] != 450 else "500km_free_fall_slender"
    c = g.case_setup(base)          # floor, gravity degree/order, Cd, Cr from the committed case
    # PocketQube body at the case altitude (same construction as gmat_check.case_setup(pq=True))
    import math
    import spacecraft
    craft = spacecraft.from_dims(radius_m=g.PQ["cylinder_radius_m"], height_m=g.PQ["cylinder_height_m"],
                                 mass_kg=g.PQ["mass_kg"], cd=2.2, cr=1.2, rotation="axial",
                                 altitude_km=case["alt"], sigma_t=0.9)
    r = g.WGS84_A + case["alt"] * 1e3
    v = math.sqrt(g.MU / r) * math.sqrt(1.0 + 1.5 * g.EARTH_J2 * (g.WGS84_A / r) ** 2)
    inc = math.radians(0.5)
    c.update(name=case["name"], mass=g.PQ["mass_kg"], area=craft.reference_area_m2 * case["k"],
             state=(r / 1e3, 0.0, 0.0, 0.0, v * math.cos(inc) / 1e3, v * math.sin(inc) / 1e3),
             t0=dt.datetime(2024, 1, 1, 12),
             days=DAYS or (END - dt.datetime(2024, 1, 1, 12)).total_seconds() / 86400)
    script, report = g.write_script(c, "nrl", HERE / "runs")
    txt = script.read_text().replace("Prop.Accuracy = 1e-11;", f"Prop.Accuracy = {ACCURACY:g};")
    if MODE == "force":            # external force (leaks memory in GMAT R2026a: short runs only)
        txt = txt.replace(
            "FM.Drag.CSSISpaceWeatherFile = 'SpaceWeather-All-v1.2.txt';",
            "FM.Drag.CSSISpaceWeatherFile = 'SpaceWeather-All-v1.2.txt';\n"
            "FM.External = 'thruster_force';\nFM.DerivativesFunction = 'GetDerivatives';\n"
            "FM.External.ExcludeOtherForces = false;")
    else:                          # hourly pulse-width command (thruster_cmd.py), one Python call per hour
        floor = c["floor_km"]
        hw = "\n".join([
            "Create ChemicalTank Tank1;", "Tank1.FuelMass = 1e-06;",
            "Create ChemicalThruster Thr1;", "Thr1.CoordinateSystem = Local;", "Thr1.Origin = Earth;",
            "Thr1.Axes = VNB;", "Thr1.ThrustDirection1 = 1;", "Thr1.ThrustDirection2 = 0;",
            "Thr1.ThrustDirection3 = 0;", "Thr1.DutyCycle = 1;", "Thr1.ThrustScaleFactor = 1;",
            "Thr1.DecrementMass = false;", "Thr1.Tank = {Tank1};",
            f"Thr1.C1 = {fref_N(case):.9e};", "Thr1.K1 = 3000;",
            "Sat.Tanks = {Tank1};", "Sat.Thrusters = {Thr1};",
            "Create FiniteBurn FB;", "FB.Thrusters = {Thr1};",
            "Create Variable BurnSecs CoastSecs;", "BeginMissionSequence;"])
        txt = txt.replace("BeginMissionSequence;", hw, 1)
        old = f"   Propagate Prop(Sat) {{Sat.ElapsedSecs = 3600, Sat.Earth.Altitude = {floor}}};"
        new = "\n".join([
            "   [BurnSecs] = Python.thruster_cmd.command(Sat.UTCModJulian, Sat.Earth.Altitude);",
            "   If BurnSecs > 1",
            "      BeginFiniteBurn FB(Sat);",
            f"      Propagate Prop(Sat) {{Sat.ElapsedSecs = BurnSecs, Sat.Earth.Altitude = {floor}}};",
            "      EndFiniteBurn FB(Sat);",
            "   EndIf;",
            "   CoastSecs = 3600 - BurnSecs;",
            "   If CoastSecs > 1",
            f"      Propagate Prop(Sat) {{Sat.ElapsedSecs = CoastSecs, Sat.Earth.Altitude = {floor}}};",
            "   EndIf;"])
        assert txt.count(old) == 1
        txt = txt.replace(old, new)
    script.write_text(txt)
    return script, report


def fref_N(case):
    """Constant burn thrust: 5 % above the case's largest table capability (F10.7 = 260)."""
    import json, math
    fits = json.load(open(HERE / "capability_table.json"))["variants"][case["var"]]["fits"]
    return 1.05 * max(math.exp(f["a"] + f["b"] * math.log(260.0)) for f in fits) * 1e-9


def run(case):
    script, report = write(case)
    env = dict(os.environ, PQT_TABLE=str(HERE / "capability_table.json"), PQT_VARIANT=case["var"],
               PQT_TARGET_KM=str(case["alt"]), PQT_MASS=str(g.PQ["mass_kg"]),
               PQT_LOG=str(HERE / "runs" / "logs" / f"{case['name']}_daily.csv"),
               PQT_FORCE_LOG=str(HERE / "runs" / "logs" / f"{case['name']}_daily.csv") if MODE == "force" else "",
               PQT_FREF_N=f"{fref_N(case):.9e}",
               PQT_OFF="1" if case["off"] else "0",
               LD_LIBRARY_PATH=f"{TUDAT_ENV / 'lib'}:{os.environ.get('LD_LIBRARY_PATH', '')}",
               PYTHONHOME=str(TUDAT_ENV), PATH=f"{TUDAT_ENV / 'bin'}:{os.environ.get('PATH', '')}",
               # the plugin dlopens libpython privately; C extensions (math) need its symbols global
               LD_PRELOAD=str(TUDAT_ENV / "lib" / "libpython3.12.so.1.0"))
    env.pop("PYTHONPATH", None)
    (HERE / "runs" / "logs").mkdir(parents=True, exist_ok=True)
    t = dt.datetime.now()
    with open(HERE / "runs" / "logs" / f"{case['name']}_gmat.log", "w") as fh:
        p = subprocess.run([str(GMAT_BIN / "GmatConsole"), "--startup_file", STARTUP, "--run", str(script),
                            "--exit", "--verbose", "off"], cwd=GMAT_BIN, env=env, stdout=fh, stderr=subprocess.STDOUT)
    print(f"{case['name']}: rc {p.returncode}, {(dt.datetime.now() - t).total_seconds() / 60:.1f} min", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--days", type=float, default=None)
    ap.add_argument("--mode", choices=("pwm", "force"), default="pwm")
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args()
    global DAYS, MODE
    DAYS, MODE = a.days, a.mode
    cases = [c for c in CASES if not a.only or c["name"] in a.only]
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(run, cases))


if __name__ == "__main__":
    main()
