#!/usr/bin/env python3
r"""fmf_plate_check.py — Monte Carlo check of the free-molecular drag coefficients.

    python3 fmf_plate_check.py

GMAT (like Tudat) takes the drag area as an input, so it cannot test the
grazing-friction term that orbit_sims/spacecraft.py folds into S_ref. This
script tests it by brute force, without using that formula: it samples gas
molecules from a drifting Maxwellian (the atmosphere seen from the spacecraft)
and adds up the momentum they hand to a flat plate.

  - Plate PARALLEL to the flow (can side wall, wing faces): incident molecules
    give up a fraction sigma_t of their along-flow momentum (diffuse
    re-emission carries none back on average); the normal momentum is
    perpendicular to the drag and does not count.
  - Plate FACING the flow (end cap, wing leading edge): incident momentum is
    absorbed, and molecules are re-emitted diffusely at the wall temperature
    (full accommodation), which pushes back a little more.

Outputs Cd for both, next to the closed form used by spacecraft.py and the
Cd = 2.2 used for the ram face.
"""

import math

import numpy as np

KB = 1.380649e-23
AMU = 1.66053906892e-27
MU = 3.986004418e14
RE = 6378137.0


def mc_coefficients(V, T_gas=1000.0, m_amu=16.0, T_wall=300.0, sigma_t=0.9,
                    n=4_000_000, seed=1):
    """Return (Cd_parallel, Cd_ram) for a flow of speed V along -x."""
    rng = np.random.default_rng(seed)
    m = m_amu * AMU
    s_th = math.sqrt(KB * T_gas / m)                       # 1-D thermal std dev
    c = rng.normal(0.0, s_th, size=(n, 3))
    c[:, 0] -= V                                           # gas drifts toward -x
    q = 0.5 * V * V                                        # dynamic pressure / rho

    # parallel plate, outward normal +y: molecules with c_y < 0 hit it
    w = np.clip(-c[:, 1], 0.0, None)                       # flux weight |c.n|
    px_in = np.mean(c[:, 0] * w)                           # x-momentum flux / (rho)
    cd_par = sigma_t * (-px_in) / q

    # ram plate, outward normal +x: molecules with c_x < 0 hit it
    w = np.clip(-c[:, 0], 0.0, None)
    p_in = np.mean(c[:, 0] * w)                            # incident normal momentum flux / rho
    flux = np.mean(w)                                      # number flux / n_gas
    v_re = math.sqrt(math.pi * KB * T_wall / (2.0 * m))    # mean normal speed, diffuse re-emission
    cd_ram = (-p_in + flux * v_re) / q
    return cd_par, cd_ram


def closed_form_parallel(V, T_gas=1000.0, m_amu=16.0, sigma_t=0.9):
    v_mp = math.sqrt(2.0 * KB * T_gas / (m_amu * AMU))
    return sigma_t * (v_mp / V) / math.sqrt(math.pi)


def main():
    print("alt  | V [m/s] | Cd_parallel MC | closed form (spacecraft.py) | diff   | Cd_ram MC (Tw=300 K)")
    for alt in (400, 450, 500, 550):
        V = math.sqrt(MU / (RE + alt * 1e3))
        cd_par, cd_ram = mc_coefficients(V)
        cf = closed_form_parallel(V)
        print(f"{alt} km | {V:7.1f} | {cd_par:.5f}        | {cf:.5f}                     "
              f"| {100 * (cd_par / cf - 1):+.2f} % | {cd_ram:.3f}")

    print("\nSensitivity of Cd_parallel at 450 km to the gas state (sigma_t = 0.9):")
    V = math.sqrt(MU / (RE + 450e3))
    for T, mamu, note in ((700.0, 16.0, "solar min, O"), (1000.0, 16.0, "model value"),
                          (1300.0, 16.0, "solar max, O"), (800.0, 12.0, "solar min, O+He mix")):
        cd_par, _ = mc_coefficients(V, T_gas=T, m_amu=mamu, n=1_000_000)
        print(f"  T = {T:6.0f} K, m = {mamu:4.1f} amu ({note:20s}): Cd_parallel = {cd_par:.4f}")


if __name__ == "__main__":
    main()
