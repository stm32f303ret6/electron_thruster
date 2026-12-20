#!/usr/bin/env python3
"""The paper's two figures of the thruster simulation, and the README animation.

    python docs/paper/figs/make_submission_figs.py                  # needs the run's local field dumps
    python docs/paper/figs/make_submission_figs.py --geometry-only  # from committed files alone

Drawing code: concept/ladder/capstone/can_drawing.py and 2_emission/viz/dashboard.py.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
IMGS = ROOT / "docs" / "paper" / "imgs"
CAPSTONE = ROOT / "concept" / "ladder" / "capstone"
STAGE = CAPSTONE / "2_emission"
RUN = "20261218T232420Z_chipsat_da2812da"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--geometry-only", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, str(CAPSTONE))
    from can_drawing import device_figure
    cfg = yaml.safe_load((STAGE / "reference_results" / RUN / "config_used.yaml").read_text())
    device_figure(IMGS / "device_geometry.pdf", cfg["geometry"], body="spacecraft body\n(collects electrons)",
                  cathode="cathode", beam="electron beam")
    if not a.geometry_only:
        subprocess.run([sys.executable, STAGE / "viz" / "dashboard.py", "--run", STAGE / "outputs" / RUN,
                        "--png", IMGS / "dashboard_chipsat_200v.png", "--gif", IMGS / "dashboard_200v.gif"], check=True)
