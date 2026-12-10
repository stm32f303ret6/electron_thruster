"""ionfly.py's flights (extra ion drag of the positive body) for any D x L can. Ion area scaled by sheath silhouette (s = 6 cm) from D20."""
import sys, math, numpy as np
import d30 as G
import can_10x90_life as L, can_20x120_life as B, simple_model as S
from multiprocessing import Pool
src = open("/home/rsc/Desktop/repos/warpequisd/electron_thruster_3/future_work/mission_analysis/results/can_20x120_w60/ionfly.py").read()
K0 = S.K_EMIT
def sil(b, s=6.0):
    p, a = G.hull(*b); return (a + p*s + math.pi*s*s) * 1.0
def run(job):
    b, guns, high, x = job
    S.K_EMIT = K0*guns; L.I_MA = np.geomspace(3e-3, 11.0*guns, 190)[:, None]
    law, sup, sr = G.law(b, "low"), G.supply(b), G.sref(b)
    B.collection = lambda: law; B.supply = lambda: sup; B.S_REF = sr
    s = src.replace("mass=.077 if big", f"mass={G.mass(b)} if big")
    s = s.replace("rule(d0+timedelta(days=int(o[0]*L.STEP/86400)))", f"({high} if rule(d0+timedelta(days=int(o[0]*L.STEP/86400)))==500. else 450.)")
    ns = {"__name__": "ion"}; exec(s, ns)
    r = ns["flight"]((20, 1986, 450., "brake", x*sil(b)/sil(G.D20), 1992))
    return job, round(sil(b)/sil(G.D20), 2), r[1], r[3]
if __name__ == "__main__":
    d20, d30a, d30b, d30c = (2., 6., 12.), (3., 8., 12.), (3., 10., 12.), (3., 12., 12.)
    jobs = [(d20, 1, 500., 0.), (d20, 1, 500., .5), (d20, 1, 500., 1.), (d20, 1, 550., 1.), (d30b, 2, 500., 1.), (d30c, 2, 500., .5),
            (d30c, 2, 500., 1.), (d30a, 2, 550., .5), (d30a, 2, 550., 1.), (d30b, 2, 550., 1.), (d30c, 2, 550., 1.)]
    with Pool(11) as p:
        for r in p.imap(run, jobs, chunksize=1): print(*r, sep="\n   ", flush=True)
