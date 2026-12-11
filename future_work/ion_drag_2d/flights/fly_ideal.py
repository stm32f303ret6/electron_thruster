"""1986-2025 flights of the 20 x 120 mm winged can with an ideal converter (conv = 1.0), a current factor f
and ion drag x (x 4.45 cm2/V; the 2D estimate is 0.36, the 3D 14 V run 0.69).  As ion_cur.py / ion30.py,
but to 2025.  Job = (f, x).  Output: in orbit / FALLS <date>, lowest altitude overall, and per year."""
import re
from multiprocessing import Pool
import ion30 as X
G, S, L, B = X.G, X.S, X.L, X.B
import numpy as np
D20 = (2., 6., 12.)
def run(job):
    f, x = job
    S.K_EMIT = X.K0; L.I_MA = np.geomspace(3e-3, 11.0, 190)[:, None]
    law, sup, sr = G.law(D20, "low", f), G.supply(D20, 1.0), G.sref(D20)
    B.collection = lambda: law; B.supply = lambda: sup; B.S_REF = sr
    s = X.src.replace("mass=.077 if big", f"mass={G.mass(D20)} if big")
    s = s.replace("rule(d0+timedelta(days=int(o[0]*L.STEP/86400)))", "(500. if rule(d0+timedelta(days=int(o[0]*L.STEP/86400)))==500. else 450.)")
    ns = {"__name__": "ion"}; exec(s, ns)
    r = ns["flight"]((20, 1986, 450., "brake", x, 2025))
    yrs = re.findall(r'(\d{4}):(-?\d+)-(\d+)', r[3])
    return job, r[1], min(int(lo) for _, lo, _ in yrs), " ".join(f"{y}:{lo}" for y, lo, _ in yrs)
if __name__ == "__main__":
    jobs = [(1.73, 0.69), (1.73, 1.38), (1.73, 2.07), (1.0, 0.69), (1.0, 0.36)]
    with Pool(len(jobs)) as p:
        for r in p.imap(run, jobs, chunksize=1): print(*r, flush=True)
