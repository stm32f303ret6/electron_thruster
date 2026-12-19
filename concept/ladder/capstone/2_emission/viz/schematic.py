#!/usr/bin/env python3
"""The chipsat and its 1.5 mm gun, drawn from config.yaml -> schematic_2_emission.png."""
import sys
from pathlib import Path

import yaml

CASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CASE.parent))
from can_drawing import device_figure  # noqa: E402

cfg = yaml.safe_load((CASE / "config.yaml").read_text())
s = cfg["scenarios"][0]
device_figure(CASE / "viz" / "schematic_2_emission.png", cfg["geometry"],
              title="Chipsat thruster, 200 V",
              body=f"body held at {s['phi_body']:+g} V\n(collects the return current)",
              cathode=f"cathode, {s['phi_body'] + s['cathode_offset']:+g} V",
              beam=f"electron beam\n{s['i_beam'] * 1e3:.3f} mA", figsize=(9.6, 4.8), fontsize=11)
