"""0 V drift check: mean E x B drift over the upstream check region, from the run's mean potential on z = 0 (B along z).

    python drift_check.py reference_results/s1_0V_B

Compare with the particle drift printed in the run log ("electrons upstream"). The particle value is a
snapshot at the last step; phi_mean is averaged over the last 20 % of the run."""
import json, sys
import numpy as np
run = sys.argv[1]
z = np.load(f"{run}/phi_mean.npz"); r = json.load(open(f"{run}/run.json"))
phi, lo, hi, d = z["xy"].astype(float), z["lo"], z["hi"], float(z["d"])
B, E = r.get("Bz_T", r["B_T"]), r["E_mot_Vm"]
L = hi - lo
x = lo[0] + d * np.arange(phi.shape[0]); y = lo[1] + d * np.arange(phi.shape[1])
dpx, dpy = np.gradient(phi, d, d)
mx = (x > lo[0] + 0.1 * L[0]) & (x < lo[0] + 0.35 * L[0]); my = (y > lo[1] + 0.15 * L[1]) & (y < hi[1] - 0.15 * L[1])
sub = np.ix_(mx, my)
vx = (E - dpy[sub]) / B; vy = dpx[sub] / B
print(f"{run}: region x {x[mx][0]:.3f}..{x[mx][-1]:.3f} m, y {y[my][0]:.3f}..{y[my][-1]:.3f} m")
print(f"  mean phi {phi[sub].mean():.3f} V (min {phi[sub].min():.3f}, max {phi[sub].max():.3f})")
print(f"  E x B drift from mean phi: vx {vx.mean():.0f} m/s (V = {r['v_rel']:.0f}), vy {vy.mean():.0f} m/s")
# split by |y| to see where the slowdown sits
for lab, sel in (("|y| < 0.15 m", np.abs(y[my]) < 0.15), ("|y| > 0.15 m", np.abs(y[my]) >= 0.15)):
    print(f"  {lab}: vx {vx[:, sel].mean():.0f}, vy {vy[:, sel].mean():.0f}")
