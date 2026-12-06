#!/usr/bin/env python3
r"""make_gmat_scripts.py — write one GMAT script per Tudat validation case.

    conda activate tudat-sk
    python3 make_gmat_scripts.py slender_can/450km_station_keeping_2024 [--days 1]
    python3 make_gmat_scripts.py --all

THE QUESTION: does an independent propagator (NASA GMAT) with its own
NRLMSISE-00, gravity, integrator and Earth model reproduce the Tudat drag
demand and decay times?

What is shared on purpose (inputs, not physics under test):
  - the initial Cartesian state (taken from orbit_sims.propagate.initial_state)
  - the epoch, read as TDB exactly as Tudat does
  - Cd and the effective drag area S_ref from orbit_sims.spacecraft (GMAT's
    drag model takes one Cd*A product; it has no free-molecular wall model)
  - the CSSI space-weather file (Tudat's own copy, so F10.7/Ap are identical)

What is independent: GMAT's NRLMSISE-00 implementation and how it feeds F10.7
and Ap to it, EGM96 8x8 gravity, Sun/Moon ephemerides (DE405), SRP, Earth
orientation, the integrator (Prince-Dormand 7(8), variable step).

Station-keeping cases: Tudat cancels drag exactly, so the orbit never decays.
GMAT emulates that with a 1e9 kg vehicle (drag still evaluated, but it cannot
move the orbit) and reports density and Earth-relative speed every 300 s; the
drag on the real vehicle is then F = 0.5 rho v_rel^2 Cd S_ref.

Free-fall cases: the real 10 g vehicle, hourly output, stops at the decay
floor or the mission end.

Output: results/<geometry>/<case>/{case.script, gmat.csv}
"""

import argparse
import datetime as _dt
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORBIT_ROOT = HERE.parent
sys.path.insert(0, str(ORBIT_ROOT))

import config as config_mod  # noqa: E402
import propagate as prop_mod  # noqa: E402
import spacecraft as sc_mod  # noqa: E402

CASES_DIR = ORBIT_ROOT / "validation_cases"
OUT_ROOT = HERE / "results"
SPACE_WEATHER = Path.home() / ".tudat" / "resource" / "space_weather" / "sw19571001.txt"
GM_DE431 = 3.98600435436e14     # Earth GM in Tudat's standard SPICE kernels [m^3/s^2]
HEAVY_KG = 1.0e9                # station-keeping emulation: drag cannot move the orbit

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def gmat_epoch(dt):
    return f"{dt.day:02d} {MONTHS[dt.month - 1]} {dt.year} {dt:%H:%M:%S}.000"


TEMPLATE = """%% GMAT cross-check of orbit_sims case {case} (generated; do not edit)
%% {mode_note}

Create Spacecraft Sat;
Sat.DateFormat = TDBGregorian;
Sat.Epoch = '{epoch}';
Sat.CoordinateSystem = EarthMJ2000Eq;
Sat.DisplayStateType = Cartesian;
Sat.X = {x:.12f};
Sat.Y = {y:.12f};
Sat.Z = {z:.12f};
Sat.VX = {vx:.15f};
Sat.VY = {vy:.15f};
Sat.VZ = {vz:.15f};
Sat.DryMass = {mass:.6e};
Sat.Cd = {cd:.6f};
Sat.Cr = {cr:.6f};
Sat.DragArea = {area:.9e};
Sat.SRPArea = {area:.9e};

Create ForceModel FM;
FM.CentralBody = Earth;
FM.PrimaryBodies = {{Earth}};
FM.GravityField.Earth.Degree = {deg};
FM.GravityField.Earth.Order = {order};
FM.GravityField.Earth.PotentialFile = 'EGM96.cof';
FM.GravityField.Earth.TideModel = 'None';
FM.PointMasses = {{Sun, Luna}};
FM.SRP = On;
FM.RelativisticCorrection = Off;
FM.ErrorControl = RSSStep;
FM.Drag.AtmosphereModel = NRLMSISE00;
FM.Drag.HistoricWeatherSource = 'CSSISpaceWeatherFile';
FM.Drag.PredictedWeatherSource = 'CSSISpaceWeatherFile';
FM.Drag.CSSISpaceWeatherFile = '{sw}';

Create Propagator Prop;
Prop.FM = FM;
Prop.Type = PrinceDormand78;
Prop.InitialStepSize = 60;
Prop.Accuracy = 1e-11;
Prop.MinStep = 1e-3;
Prop.MaxStep = {max_step};
Prop.MaxStepAttempts = 50;
Prop.StopIfAccuracyIsViolated = true;

Create ReportFile RF;
RF.Filename = '{report}';
RF.Precision = 16;
RF.WriteHeaders = false;
RF.LeftJustify = On;
RF.ZeroFill = Off;
RF.FixedWidth = false;
RF.Delimiter = ',';
RF.ColumnWidth = 23;
RF.WriteReport = true;

Create Variable tEnd;

BeginMissionSequence;
tEnd = Sat.TDBModJulian + {days:.6f} - 1e-6;
Report RF Sat.TDBModJulian Sat.Earth.Altitude Sat.Earth.Latitude Sat.Earth.Longitude Sat.FM.AtmosDensity Sat.EarthFixed.VMAG;
While Sat.TDBModJulian < tEnd & Sat.Earth.Altitude > {while_floor_km:.3f}
   Propagate Prop(Sat) {{Sat.ElapsedSecs = {step:.1f}, Sat.Earth.Altitude = {floor_km:.3f}}};
   Report RF Sat.TDBModJulian Sat.Earth.Altitude Sat.Earth.Latitude Sat.Earth.Longitude Sat.FM.AtmosDensity Sat.EarthFixed.VMAG;
EndWhile
"""


def all_cases():
    return sorted(f"{p.parent.name}/{p.name}" for p in CASES_DIR.glob("*/*")
                  if (p / "inputs" / "config.yaml").is_file())


def write_case(case, days=None, space_weather=SPACE_WEATHER, tag=None):
    cfg = config_mod.load(CASES_DIR / case / "inputs" / "config.yaml")
    craft = sc_mod.build(cfg)
    free_fall = cfg.mission.thruster == "off"
    state = prop_mod.initial_state(cfg, GM_DE431)          # [m, m/s], J2000 frame
    start = _dt.datetime.fromisoformat(cfg.mission.start_utc)
    geom, name = case.split("/")
    out_dir = OUT_ROOT / (f"{geom}__{tag}" if tag else geom) / name
    out_dir.mkdir(parents=True, exist_ok=True)
    script = out_dir / "case.script"
    script.write_text(TEMPLATE.format(
        case=case,
        mode_note=("free fall: real vehicle, hourly output" if free_fall else
                   "station keeping: 1e9 kg vehicle, drag = 0.5 rho v_rel^2 Cd S_ref"),
        epoch=gmat_epoch(start),
        x=state[0] / 1e3, y=state[1] / 1e3, z=state[2] / 1e3,
        vx=state[3] / 1e3, vy=state[4] / 1e3, vz=state[5] / 1e3,
        mass=craft.mass_kg if free_fall else HEAVY_KG,
        cd=craft.cd, cr=craft.cr, area=craft.reference_area_m2,
        deg=cfg.gravity.sh_degree, order=cfg.gravity.sh_order,
        sw=space_weather,
        max_step=120 if free_fall else 60,
        report=out_dir / "gmat.csv",
        days=cfg.mission.duration_days if days is None else days,
        floor_km=cfg.orbit.decay_floor_km,
        while_floor_km=cfg.orbit.decay_floor_km + 0.5,   # stop cleanly once the floor is hit
        step=cfg.mission.output_step_s,
    ))
    (out_dir / "meta.txt").write_text(
        f"case {case}\nmode {'free_fall' if free_fall else 'station_keeping'}\n"
        f"space_weather {space_weather}\n"
        f"cd {craft.cd}\ns_ref_m2 {craft.reference_area_m2!r}\nmass_kg {craft.mass_kg}\n")
    return script


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--days", type=float, default=None)
    ap.add_argument("--space-weather", type=Path, default=SPACE_WEATHER,
                    help="CSSI file to feed GMAT (default: Tudat's own copy)")
    ap.add_argument("--tag", default=None,
                    help="write to results/<geometry>__<tag>/ (for input variants)")
    a = ap.parse_args(argv)
    if not a.space_weather.is_file():
        raise SystemExit(f"space-weather file not found: {a.space_weather}")
    for case in (all_cases() if a.all else a.cases):
        print(write_case(case, a.days, a.space_weather.resolve(), a.tag))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
