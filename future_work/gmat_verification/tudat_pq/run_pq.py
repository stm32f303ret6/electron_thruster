import sys
from pathlib import Path
sys.path.insert(0, "/home/rsc/Desktop/repos/warpequisd/electron_thruster_3/orbit_sims")
import run_station_keeping as r  # conda env tudat-sk; usage: python run_pq.py <case>
r.CASES_DIR = Path(__file__).resolve().parent
sys.exit(r.main([sys.argv[1]]))
