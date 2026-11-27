#!/usr/bin/env python3
"""Check of the orbit sims' drag coefficients (orbit_sims/spacecraft.py, pose
'axial') against Sentman 1961, LMSC-448514 (diffuse reflection):
  front cap, flat plate one side at normal incidence (Sec. III-B eq. 8, alpha_plate = 0):
     C = (1 + 1/(2S^2))(1 + erf S) + e^{-S^2}/(S sqrt(pi))
         + sqrt(Tr/Ti) [ sqrt(pi)/(2S) (1 + erf S) + e^{-S^2}/(2 S^2) ]
  side wall at zero angle of attack (Sec. III-C eq. 14, alpha = 0): C_A = (r y2/A_ref) 2 sqrt(pi)/S,
     i.e. 1/(S sqrt(pi)) per unit side area (sigma = 1, fully diffuse)
  rear cap: ~0 at S ~ 7 (e^{-S^2}, 1 - erf S terms).
  S = v / sqrt(2 k Ti / m) (Sec. V-D); complete thermal accommodation: Tr = Tw.
  Incomplete energy accommodation alpha_E: Tr from E_r = E_i - alpha_E (E_i - E_w), E = 2kT per
  re-emitted molecule, E_i = m v^2/2 + 2 k Ti (Sec. V-D says Tr must then come from an energy balance).
Code: Cd_cap = 2.2, Cd_side = sigma_t / (S sqrt(pi)) with sigma_t 0.9, Ti 1000 K, m 16 amu fixed."""
import math
from scipy.special import erf

KB, AMU, MU, RE = 1.380649e-23, 1.66053906892e-27, 3.986004418e14, 6.3781e6
SP = math.sqrt(math.pi)
SIDE_OVER_CAP = 12.0                     # 2h/r for h/r = 6 (both cans)


def v_orb(h_km):
    return math.sqrt(MU / (RE + h_km * 1e3))


def S_of(h_km, T, m):
    return v_orb(h_km) / math.sqrt(2 * KB * T / (m * AMU))


def cap_sentman(S, tr_ti):
    e = math.exp(-S * S)
    return ((1 + 1 / (2 * S * S)) * (1 + erf(S)) + e / (S * SP)
            + math.sqrt(tr_ti) * (SP / (2 * S) * (1 + erf(S)) + e / (2 * S * S)))


def tr_of(h_km, T, m, alpha_e, Tw=300.0):
    Ei = 0.5 * m * AMU * v_orb(h_km) ** 2 + 2 * KB * T
    Er = Ei - alpha_e * (Ei - 2 * KB * Tw)
    return Er / (2 * KB)


def total(cap, side):                    # drag area in units of the cap area
    return cap + SIDE_OVER_CAP * side


rows = []
for h in (400, 500, 550, 600, 700):
    Sc = S_of(h, 1000.0, 16.0)
    code = total(2.2, 0.9 / (Sc * SP))
    rows.append((h, Sc, code))
print("code (Cd_cap 2.2, sigma_t 0.9, 1000 K, 16 amu): drag area / cap area")
for h, Sc, code in rows:
    print(f"  {h} km: S {Sc:.2f}  side Cd {0.9/(Sc*SP):.4f}  total {code:.3f}")

print("\nSentman (diffuse, sigma = 1), 500 km unless noted; ratio = Sentman total / code total")
code500 = rows[1][2]
cases = [("code's own inputs: 1000 K, 16 amu, alpha_E 1", 500, 1000, 16, 1.0),
         ("Sentman's figures: S = 7, sqrt(Tr/Ti) = 0.425", None, None, None, None),
         ("solar max, Ti 1300 K, 16 amu, alpha_E 1", 500, 1300, 16, 1.0),
         ("solar max, Ti 1300 K, 16 amu, alpha_E 0.95", 500, 1300, 16, 0.95),
         ("solar max, Ti 1300 K, 16 amu, alpha_E 0.90", 500, 1300, 16, 0.90),
         ("solar min, Ti 800 K, 15 amu, alpha_E 1", 500, 800, 15, 1.0),
         ("700 km solar min, He-rich: Ti 750 K, 7 amu, alpha_E 1", 700, 750, 7, 1.0)]
for label, h, T, m, a in cases:
    if h is None:
        S, trti, ref = 7.0, 0.425 ** 2, code500
    else:
        S = S_of(h, T, m)
        trti = (300.0 if a == 1.0 else tr_of(h, T, m, a)) / T
        ref = rows[[r[0] for r in rows].index(h)][2]
    cap, side = cap_sentman(S, trti), 1 / (S * SP)
    tot = total(cap, side)
    print(f"  {label:55s} S {S:5.2f}  cap {cap:.3f}  side {side:.4f}  total {tot:.3f}  ratio {tot/ref:.3f}")
