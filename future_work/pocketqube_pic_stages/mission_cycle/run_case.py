#!/usr/bin/env python3
"""Run one mission_cycle case with orbit_sims (conda env tudat-sk):
    python run_case.py <case>          (cases/<case>/inputs/config.yaml -> cases/<case>/results/)"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "orbit_sims"))
import run_station_keeping as r  # noqa: E402

r.CASES_DIR = HERE / "cases"
sys.exit(r.main(sys.argv[1:]))
