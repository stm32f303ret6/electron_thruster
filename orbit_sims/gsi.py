r"""gsi.py — free-molecular drag coefficient of the held cylinder (DRIA, shape factor).

The legacy model (spacecraft.py, drag_model "legacy") puts Cd = 2.2 on the ram
face and folds in a grazing side-wall term computed from a FIXED 1000 K / 16
amu and the inertial orbital speed.  This module replaces that with what the
literature uses today (future_work/pocketqube_pic_stages/mission_rough/
DRAG_GSI_LITERATURE.md):

* DRIA: Sentman's (1961, LMSC-448514) diffuse-reflection flat-plate equations
  with an energy accommodation coefficient alpha (Koppenwallner convention, as
  in ADBSat coeff_DRIA.m):
      C(g) = P/sqrt(pi) + g (1 + 1/(2 s^2)) (1 + erf(g s))
             + g/2 (Vr/V) [g sqrt(pi) (1 + erf(g s)) + P],   P = exp(-g^2 s^2)/s
      (Vr/V)^2 = 1/2 [1 + alpha (4 k Tw / (m V^2) - 1)]
  per unit plate area, g = cosine between the flow and the inward normal.
* per-species speed ratio s_k = V / sqrt(2 k T / m_k) from the LOCAL
  NRLMSISE-00 temperature and composition, the air-relative speed V, and
  mass-fraction weighting of the species coefficients;
* shape factor: the density models (NRLMSISE-00 included) were built on a
  ~2.2 sphere drag coefficient, so the body's coefficient is carried over as
      Cd_body = cd_ref * C_body / C_sphere      (same local conditions)
  which removes the double counting of a physical Cd against a density model
  calibrated with Cd = 2.2.  The ratio barely depends on alpha.

Bodies (reference area in brackets, the area that meets the flow):
  axial    end-first cylinder: front cap C(1) + (2h/r) sigma_t C(0) + rear cap C(-1)   [pi r^2]
  lateral  broadside cylinder: Sentman's closed-form crossflow side (his Sec. III-C,
           eq. 13 at 90 deg, Bessel functions) + 2 caps parallel to the flow     [2 r h]
  sphere   Sentman's closed form                                                 [pi R^2]

sigma_t scales the side-wall (grazing) incident-tangential term only; DRIA
itself is fully diffuse (sigma_t = 1, the mainstream value in the literature).

Depends on: scipy (Bessel functions, lateral pose only).
"""

import math

from scipy.special import i0e, i1e

KB = 1.380649e-23
AMU = 1.66053906892e-27
SQRT_PI = math.sqrt(math.pi)
PI_32 = math.pi ** 1.5

# NRLMSISE-00 species in the order of the Tudat independent variables used in
# environment.py: He, O, N2, O2, Ar, H, N, anomalous O.
SPECIES_AMU = (4.002602, 15.999, 28.0134, 31.9988, 39.948, 1.00794, 14.0067, 15.999)
SPECIES_KG = tuple(m * AMU for m in SPECIES_AMU)


def vr_over_v(m_kg, V, alpha, Tw):
    """Re-emitted to incident speed ratio, Koppenwallner/Doornbos convention."""
    return math.sqrt(max(0.5 * (1.0 + alpha * (4.0 * KB * Tw / (m_kg * V * V) - 1.0)), 0.0))


def plate(g, s, vr):
    """DRIA drag coefficient per unit area of a flat plate (Sentman eq. form)."""
    gs = g * s
    P = math.exp(-gs * gs) / s
    e = 1.0 + math.erf(gs)
    return P / SQRT_PI + g * (1.0 + 0.5 / (s * s)) * e + 0.5 * g * vr * (g * SQRT_PI * e + P)


def sphere(s, vr):
    """Sentman sphere, referenced to the cross-section."""
    s2 = s * s
    return ((2.0 * s2 + 1.0) / (SQRT_PI * s2 * s) * math.exp(-s2)
            + (4.0 * s2 * s2 + 4.0 * s2 - 1.0) / (2.0 * s2 * s2) * math.erf(s)
            + (2.0 * SQRT_PI / 3.0) * vr)


def cylinder_axial(s, vr, h_over_r, sigma_t=1.0):
    """End-first closed cylinder, referenced to the cap area pi r^2."""
    return plate(1.0, s, vr) + 2.0 * h_over_r * sigma_t * plate(0.0, s, vr) + plate(-1.0, s, vr)


def cylinder_lateral(s, vr, h_over_r, sigma_t=1.0):
    """Broadside closed cylinder, referenced to 2 r h (Sentman crossflow, alpha = 90 deg)."""
    x = 0.5 * s * s
    side = (s * SQRT_PI * (2.0 + 1.0 / (s * s)) * (i0e(x) + i1e(x))
            + 2.0 * SQRT_PI / s * i0e(x) + vr * PI_32 / 2.0)       # per r*h
    caps = 2.0 * math.pi * sigma_t * plate(0.0, s, vr)             # per r^2 (both caps)
    return (side + caps / h_over_r) / 2.0


def make_shape_factor_cd(rotation, h_over_r, cd_ref=2.2, alpha=1.0, sigma_t=1.0, wall_T_K=300.0):
    """Return f(V, T, n_species...) -> Cd of the body on its ram area, shape-factor model."""
    body = {"axial": cylinder_axial, "lateral": cylinder_lateral}[rotation]

    def cd(V, T, *n):
        num = den = 0.0
        for m, nk in zip(SPECIES_KG, n):
            if nk <= 0.0:
                continue
            w = nk * m                              # mass density of the species
            s = V / math.sqrt(2.0 * KB * T / m)
            vr = vr_over_v(m, V, alpha, wall_T_K)
            num += w * body(s, vr, h_over_r, sigma_t)
            den += w * sphere(s, vr)
        return cd_ref * num / den if den > 0.0 else cd_ref

    return cd
