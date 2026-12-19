r"""held.py — one held orbit per altitude and year, shared by every craft.

While the thruster cancels drag exactly, the orbit does not depend on the craft:
runs of four cans at the same altitude and year stay within 82 m of each other and
their drags keep a constant ratio (within 0.2 %), the ratio of their drag areas.
So validation_cases/held/ has each orbit once, and drag is scaled to the craft.

Free fall does depend on the craft (mass and drag area), so those runs are kept
per craft in validation_cases/<craft>/.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))     # flat sibling imports, from any cwd

import config  # noqa: E402
import spacecraft  # noqa: E402

CASES = Path(__file__).resolve().parent / "validation_cases"


def run_csv(alt_km, year):
    return CASES / "held" / f"{alt_km}km_station_keeping_{year}/results/station_keeping.csv"


def drag_ratio(alt_km, year, craft):
    """Drag of `craft` (a folder of validation_cases/) over the drag_N saved in that held run."""
    run = config.load(run_csv(alt_km, year).parents[1] / "inputs/config.yaml")
    other = config.load(next((CASES / craft).glob("*/inputs/config.yaml")))
    other.orbit.initial_altitude_km = run.orbit.initial_altitude_km
    a, b = spacecraft.build(other), spacecraft.build(run)
    return a.cd * a.reference_area_m2 / (b.cd * b.reference_area_m2)
