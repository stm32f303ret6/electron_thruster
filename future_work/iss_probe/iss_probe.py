#!/usr/bin/env python3
"""Arguments for the ISS FPMU wide-sweep probe (WLP) runs, for ion_drag_rz.py (2D) and the 3D deck.

Probe: gold sphere, radius 5.08 cm (Barjatya et al. 2009, Rev. Sci. Instrum. 80, 041301; Fig. 4 has the sweeps).
Plasma: NASA CDAWeb ISS_SP_FPMU v02, file iss_sp_fpmu_20060805_v02.cdf (SHA1 9409714f...), mean of +-10 s.
Velocity relative to the co-rotating plasma and the IGRF field: from the same file's positions.

The box, cell and run length copy the Ø20 can run (d20_40V_m400) in Debye lengths, and the weak e-e
collisions keep its nu_ee / omega_pe (ln Lambda scaled by Te^1.5 / sqrt(n)).

    python iss_probe.py s1 40          # prints the ion_drag_rz.py arguments
"""
import math
import sys

from scipy import constants as scc

SWEEPS = {  # UTC on 2006-08-05; n [m^-3], Te [K], ISS skin vs plasma [V], B [T], angle v-B [deg]
    "s1": dict(utc="06:58:26", n=5.667e10, te=1268.0, vsc=-8.58, B=49.43e-6, angle=75.1, alt_km=360.8),
    "s2": dict(utc="12:20:45", n=9.022e10, te=1731.0, vsc=-14.17, B=45.02e-6, angle=106.2, alt_km=340.3),
}
TI, RADIUS, MASS = 1000.0, 50.8e-3, 400.0       # Ti not measured; ion mass in me (shortcut checked at 1836)
V_REL = 7375.0                                   # m/s, both sweeps (7371 and 7379)
E_RAM = 0.5 * 15.999 * scc.atomic_mass * V_REL**2 / scc.e
CAN = dict(n=1.627e12, te=1318.8, lam=1.9650e-3, cell=1e-3, r_max=0.240, z_lo=-0.208, z_hi=0.304, ee_log=8090)


def args(sweep, bias, flow=True):
    s = SWEEPS[sweep]
    lam = math.sqrt(scc.epsilon_0 * scc.k * s["te"] / (s["n"] * scc.e**2))
    k = lam / CAN["lam"]
    cell = round(CAN["cell"] * k, 5)
    snap = lambda x: round(x * k / cell) * cell  # noqa: E731
    ee = CAN["ee_log"] * math.sqrt(CAN["n"] / s["n"]) * (s["te"] / CAN["te"]) ** 1.5
    v0 = math.sqrt(2 * E_RAM * scc.e / (MASS * scc.m_e))
    length = snap(CAN["z_hi"]) - snap(CAN["z_lo"])
    t_end = 2 * length / v0
    return (f"--sphere --radius {RADIUS} --bias {bias} --mass {MASS:g} --ram-eV {E_RAM if flow else 0:.4f} "
            f"--n0 {s['n']:.4e} --te-K {s['te']} --ti-K {TI} --ee-log {ee:.0f} --cell {cell} "
            f"--r-max {snap(CAN['r_max']):.4f} --z-lo {snap(CAN['z_lo']):.4f} --z-hi {snap(CAN['z_hi']):.4f} "
            f"--t-end {t_end:.3e}")


if __name__ == "__main__":
    print(args(sys.argv[1], float(sys.argv[2]), flow=len(sys.argv) < 4 or sys.argv[3] != "noflow"))
