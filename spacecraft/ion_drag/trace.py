#!/usr/bin/env python3
"""The shortcut: cold O+ ram ions traced through a fixed RZ potential map.  Prints the ion drag area
(momentum lost / ram momentum flux n m v^2) and where in the stream it comes from.

    python trace.py noflow 40                     # saved map of concept/pic_sims/collection_model/can_20x120_curve
    python trace.py outputs/d20_40V_m400 16 24    # mean map of a flow run between two times [us]
"""
import json
import sys
from pathlib import Path

import numpy as np

E_RAM = 4.1794                                                 # eV, O+ at 7.1 km/s
CURVE = Path(__file__).resolve().parents[2] / "concept/pic_sims/collection_model/can_20x120_curve/outputs"


def noflow(bias):
    import h5py
    run = next(CURVE.glob(f"*_{bias}V_*"))
    files = sorted((run / "diags/fields_avg").glob("*.h5"))
    maps = []
    for f in files[-12:]:                                      # last 30 % of the run
        with h5py.File(f) as h:
            phi = h["data"][next(iter(h["data"]))]["fields/phi"]
            maps.append(np.squeeze(phi[...]).T)                # stored (z, r)
    half = np.mean(maps, axis=0)                               # (r, z >= 0)
    return np.concatenate([half[:, :0:-1], half], axis=1), -(half.shape[1] - 1) * 1e-3


def flow(run, t0, t1):
    meta = json.loads((run / "run.json").read_text())
    maps = [np.load(f)["phi"] for f in sorted(run.glob("phi_*.npz"))
            if t0 * 1e-6 < int(f.stem[4:]) * meta["dt"] <= t1 * 1e-6]
    return np.mean(maps, axis=0), float(meta["z_lo"])


def trace(phi, z_lo, cut=0.05, dr=0.5e-3, R=10e-3, H=60e-3, d=1e-3, E=E_RAM):
    """Units: metres and the ram speed, so acceleration = -grad(phi) / (2 E)."""
    phi = np.where(abs(phi) < cut, 0.0, phi)
    Er, Ez = (-g / (2 * E) for g in np.gradient(phi, d))
    r_max, z_hi = (phi.shape[0] - 1) * d, z_lo + (phi.shape[1] - 1) * d
    b = np.arange(dr / 2, r_max, dr)
    x, z = b.copy(), np.full(b.size, z_lo + 1e-6)
    vx, vz, out, live = np.zeros(b.size), np.ones(b.size), np.ones(b.size), np.ones(b.size, bool)
    dt, hit = 0.2e-3, np.zeros(b.size, bool)

    def acc(x, z):
        i, j = np.clip(abs(x) / d, 0, phi.shape[0] - 1.001), np.clip((z - z_lo) / d, 0, phi.shape[1] - 1.001)
        i0, j0 = i.astype(int), j.astype(int)
        u, v = i - i0, j - j0
        f = [(1 - u) * (1 - v) * F[i0, j0] + u * (1 - v) * F[i0 + 1, j0] + (1 - u) * v * F[i0, j0 + 1]
             + u * v * F[i0 + 1, j0 + 1] for F in (Er, Ez)]
        return f[0] * np.sign(x), f[1]
    for _ in range(40000):
        k = np.flatnonzero(live)
        if not k.size:
            break
        ax, az = acc(x[k], z[k])
        vx[k] += ax * dt
        vz[k] += az * dt
        x[k] += vx[k] * dt
        z[k] += vz[k] * dt
        h = (abs(x[k]) < R) & (abs(z[k]) < H)
        o = (abs(x[k]) > r_max) | (z[k] < z_lo) | (z[k] > z_hi)
        out[k[h]], hit[k[h]] = 0.0, True
        out[k[o & ~h]] = vz[k[o & ~h]]
        live[k[h | o]] = False
    ring = 2 * np.pi * b * dr * 1e4                            # cm2
    return b, ring, 1 - out, hit


def report(name, phi, z_lo):
    b, ring, lost, hit = trace(phi, z_lo)
    A = (ring * lost).sum()
    parts = [f"{r0}-{r1} cm: {(ring * lost)[(b >= r0 / 100) & (b < r1 / 100)].sum():.0f}" for r0, r1 in
             ((0, 4), (4, 8), (8, 12), (12, 18), (18, 24))]
    j = int(round(-z_lo / 1e-3))
    contour = [np.argmax(phi[:, j][10:] < v) + 10 for v in (E_RAM, 1.0, 0.1)]
    print(f"{name}: ion drag area {A:.1f} cm2 (hits the can {ring[hit].sum():.1f}), no cut "
          f"{(ring * trace(phi, z_lo, cut=0.0)[2]).sum():.1f}; by distance from the axis: " + ", ".join(parts)
          + f"; at mid-can phi = 4.2 / 1 / 0.1 V at r = {contour} mm, lowest phi {phi.min():.2f} V")
    return A


if __name__ == "__main__":
    if sys.argv[1] == "noflow":
        report(f"no flow, {sys.argv[2]} V", *noflow(sys.argv[2]))
    else:
        report(sys.argv[1], *flow(Path(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])))
