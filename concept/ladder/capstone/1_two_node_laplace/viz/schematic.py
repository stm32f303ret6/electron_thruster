#!/usr/bin/env python3
"""The two conductors of the vacuum check, drawn from config.yaml -> schematic_1_two_node_laplace.png."""
import sys
from pathlib import Path

import yaml

CASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CASE.parent))
from can_drawing import device_figure  # noqa: E402

cfg = yaml.safe_load((CASE / "config.yaml").read_text())
e = cfg["electrical"]
device_figure(CASE / "viz" / "schematic_1_two_node_laplace.png", {**cfg["geometry"], "emit_radius": 0.0},
              title="Two voltages in vacuum: no plasma, no beam",
              body=f"body, {e['phi_body']:+g} V", cathode=f"cathode, {e['phi_body'] + e['cathode_offset']:+g} V",
              figsize=(9.6, 4.8), fontsize=11)
