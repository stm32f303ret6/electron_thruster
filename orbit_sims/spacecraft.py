#!/usr/bin/env python3
r"""spacecraft.py — the axial cylinder and the effective drag area that follows.

Only ONE orientation is modeled: axial (end-on) flight, because the electron
thruster fires along the cylinder axis and cancels drag head-on.

  - Ram face:      one end cap, area = pi * r^2, broadside drag coefficient Cd.
  - Parallel wall: lateral cylinder surface, area = 2 * pi * r * h, paying
                   free-molecular grazing shear friction Cd_side (~0.068, ~30x
                   smaller per unit area than broadside Cd, but +37 % total on
                   an L/r = 6 slender can because the wall is 12x the cap area).

Both drag coefficients fold into ONE effective reference area, because
TudatPy's constant-coefficient aero interface takes a single scalar S_ref with
a single Cd:

    rho v^2/2 * (Cd * A_ram + Cd_side * A_parallel)
  = rho v^2/2 * Cd * [A_ram + (Cd_side / Cd) * A_parallel]

Depends on: constants only.
"""

import math
from dataclasses import dataclass

from constants import KB, MU_EARTH, R_EARTH, cauchy_mean_area, orbital_speed

AMU = 1.66053906892e-27


@dataclass(frozen=True)
class Spacecraft:
    mass_kg: float
    cd: float
    cr: float
    radius_m: float
    height_m: float
    external_area_m2: float
    reference_area_m2: float       # effective axial drag area: ram + (Cd_side/Cd)*lateral
    cauchy_area_m2: float          # orientation-averaged reference, reported for context
    lateral_area_m2: float         # side wall, 2*pi*r*h (parallel to flow)
    cap_area_m2: float             # both end caps, 2*pi*r^2
    ram_area_m2: float             # one end cap, pi*r^2 (meets flow head-on)
    cd_side: float                 # free-molecular grazing friction coefficient
    meta: dict

    @property
    def ballistic_coefficient(self):
        """m / (Cd * S_ref) [kg/m^2]. Higher = decays slower."""
        return self.mass_kg / (self.cd * self.reference_area_m2)

    def describe(self):
        return (
            f"cylinder r={self.radius_m*1e3:g} mm h={self.height_m*1e3:g} mm, "
            f"{self.mass_kg:g} kg, axial (end-on): "
            f"S_ref = {self.reference_area_m2:.4e} m^2, "
            f"BC = {self.ballistic_coefficient:.1f} kg/m^2 "
            f"(ram cap {self.ram_area_m2*1e4:.2f} cm^2 + parallel wall "
            f"{self.lateral_area_m2*1e4:.2f} cm^2 at Cd_side = {self.cd_side:.4f})"
        )


def most_probable_speed(T_K, mass_amu):
    """Most probable thermal speed of the ambient neutrals [m/s]: sqrt(2kT/m)."""
    return math.sqrt(2.0 * KB * T_K / (mass_amu * AMU))


def grazing_cd(sigma_t, T_K, mass_amu, altitude_km):
    """Free-molecular drag coefficient of a surface PARALLEL to the flow.

        Cd_side = sigma_t * (v_mp / v_orbit) / sqrt(pi)

    A surface edge-on to a hyperthermal flow sees molecules only through their
    thermal spread, so the coefficient collapses from ~2.2 broadside to ~0.07.
    `sigma_t` is the tangential momentum accommodation coefficient.

    sigma_t is NOT a free parameter to fit. Flight-derived values sit in 0.5-0.9
    (and fall with altitude); it is also partly a surface-finish design choice,
    which is why it is a config key rather than a constant.
    """
    v_mp = most_probable_speed(T_K, mass_amu)
    return sigma_t * (v_mp / orbital_speed(altitude_km * 1e3)) / math.sqrt(math.pi)


def from_dims(*, radius_m, height_m, mass_kg, cd, cr, altitude_km,
              sigma_t=0.9, exospheric_T_K=1000.0, mean_mass_amu=16.0,
              wing_span_m=0.0, wing_chord_m=0.0, wing_thickness_m=0.0):
    """Build an axially flown cylindrical (optionally edge-on winged) Spacecraft.

    When wing_span_m == wing_chord_m == wing_thickness_m == 0.0, reproduces the
    bare axial cylinder bit-for-bit.  With edge-on mid-wings (—o—), `wing_span_m`
    is the total exposed span outside the cylinder (left + right wings):
      - ram area adds W_exp * t_p (thin leading edge at broadside Cd)
      - parallel area adds 2 * W_exp * L_p (both flat faces at grazing Cd_side;
        outer wingtip edges +2*t_p*L_p cancel the cylinder wing-root seam).
    """
    if radius_m <= 0.0 or height_m <= 0.0:
        raise ValueError("cylinder radius and height must both be positive")
    if mass_kg <= 0.0:
        raise ValueError("mass must be positive")
    wing_vals = (wing_span_m, wing_chord_m, wing_thickness_m)
    if any(v < 0.0 for v in wing_vals):
        raise ValueError("wing dimensions must be non-negative")
    if any(v > 0.0 for v in wing_vals) and not all(v > 0.0 for v in wing_vals):
        raise ValueError("wing_span_m, wing_chord_m, and wing_thickness_m must all be positive")

    lateral_cyl = 2.0 * math.pi * radius_m * height_m
    caps = 2.0 * math.pi * radius_m * radius_m
    wing_parallel = 2.0 * wing_span_m * wing_chord_m
    wing_ram = wing_span_m * wing_thickness_m
    lateral = lateral_cyl + wing_parallel
    external = lateral_cyl + caps + wing_parallel + 2.0 * wing_ram
    cauchy = cauchy_mean_area(external)

    ram = math.pi * radius_m ** 2 + wing_ram
    cd_side = grazing_cd(sigma_t, exospheric_T_K, mean_mass_amu, altitude_km)
    s_ref = ram + (cd_side / cd) * lateral

    meta = {
        "shape": "winged_cylinder" if wing_span_m > 0.0 else "cylinder",
        "cylinder_radius_m": radius_m,
        "cylinder_height_m": height_m,
        "wing_span_m": wing_span_m,
        "wing_chord_m": wing_chord_m,
        "wing_thickness_m": wing_thickness_m,
        "orientation": "axial",
        "sigma_t": sigma_t,
        "cd_side": cd_side,
        "exospheric_T_K": exospheric_T_K,
        "mean_mass_amu": mean_mass_amu,
    }

    return Spacecraft(
        mass_kg=mass_kg, cd=cd, cr=cr,
        radius_m=radius_m, height_m=height_m,
        external_area_m2=external, reference_area_m2=s_ref, cauchy_area_m2=cauchy,
        lateral_area_m2=lateral, cap_area_m2=caps, ram_area_m2=ram,
        cd_side=cd_side, meta=meta)


def build(cfg):
    """Config adapter over `from_dims`."""
    s = cfg.spacecraft
    return from_dims(
        radius_m=s.cylinder_radius_m, height_m=s.cylinder_height_m,
        mass_kg=s.mass_kg, cd=s.cd, cr=s.cr,
        altitude_km=cfg.orbit.initial_altitude_km, sigma_t=s.sigma_t,
        exospheric_T_K=s.exospheric_T_K, mean_mass_amu=s.mean_mass_amu,
        wing_span_m=s.wing_span_m, wing_chord_m=s.wing_chord_m,
        wing_thickness_m=s.wing_thickness_m)


def orbital_period_s(cfg, mu=MU_EARTH):
    r = R_EARTH + cfg.orbit.initial_altitude_km * 1e3
    return 2.0 * math.pi * math.sqrt(r ** 3 / mu)
