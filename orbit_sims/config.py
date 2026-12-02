#!/usr/bin/env python3
r"""config.py — the station-keeping scenario schema.

A scenario is a YAML file, merged STRICTLY over DEFAULTS (an unknown key is a
hard error, not a silent no-op), and the merged copy is written next to the
results as `config_used.yaml`. Reproducing a result means reading that file, not
reconstructing a command line.

DEFAULTS below IS the schema: nothing outside it can be set.

Every spacecraft is an axially flown cylinder: drag always faces the end cap
(ram area pi*r^2) while the parallel lateral wall pays free-molecular grazing
friction (see spacecraft.py). Broadside (`lateral`) and `tumbling` modes are
not part of this schema.

Depends on: yamlcfg.
"""

from types import SimpleNamespace

import yamlcfg

THRUSTER_MODES = ("cancel", "off")

DEFAULTS = {
    "mission": {
        # 2024 is a fully observed past year, so NRLMSISE-00 uses real historical
        # F10.7/Ap, and it sits near solar-cycle-25 maximum -- a realistically
        # high drag environment rather than a quiet-sun best case.
        "start_utc": "2024-01-01T12:00:00",
        "duration_days": 365.0,
        "arc_days": 30.0,             # propagate in monthly arcs (bounded memory)
        "output_step_s": 300.0,       # CSV cadence
        "integration_step_s": 60.0,   # fixed RKF7(8) step
        # "cancel": an idealised thruster cancels drag, altitude is held, and
        #           station_keeping.csv carries the demand plus IRI plasma.
        # "off":    no thruster; the orbit decays until orbit.decay_floor_km or
        #           the end of the mission, written to free_fall.csv without
        #           IRI (a lifetime needs no plasma, and multi-year runs outrun
        #           IRI's solar index).
        "thruster": "cancel",
    },
    "orbit": {
        "initial_altitude_km": 400.0,
        "inclination_deg": 0.5,       # near-equatorial
        "eccentricity": 0.0,
        "raan_deg": 0.0,
        "argp_deg": 0.0,
        "true_anomaly_deg": 0.0,
        # Terminate the propagation below this. 120 km is also the floor of the
        # IRI electron/ion TEMPERATURE validity range, so it guards the CSV's
        # Te/Ti columns as well as the dynamics.
        "decay_floor_km": 120.0,
    },
    "spacecraft": {
        "mass_kg": 0.010,
        "cylinder_radius_m": 0.005,
        "cylinder_height_m": 0.030,
        # Optional edge-on mid-wings (—o—): total exposed span outside cylinder,
        # chord parallel to flow, and thickness perpendicular to flow.
        # All 0.0 by default -> byte-identical bare cylinder.
        "wing_span_m": 0.0,
        "wing_chord_m": 0.0,
        "wing_thickness_m": 0.0,
        "cd": 2.2,                    # free-molecular drag coefficient, end-cap ram
        "cr": 1.2,                    # radiation-pressure coefficient
        "sigma_t": 0.9,               # tangential momentum accommodation for parallel
                                      # wall grazing shear. Flight-derived range is
                                      # 0.5-0.9 (falls with altitude); >0.9 warns.
        "exospheric_T_K": 1000.0,     # for the most-probable thermal speed in Cd_side
        "mean_mass_amu": 16.0,        # atomic oxygen dominates at 400-550 km
    },
    "gravity": {
        "sh_degree": 8,               # EGM96 spherical harmonics
        "sh_order": 8,
    },
}


class Config:
    """Merged config as attribute groups (cfg.orbit.initial_altitude_km)."""

    def __init__(self, merged, source_path=None):
        self.raw = merged
        self.source_path = str(source_path) if source_path else None
        for group, vals in merged.items():
            setattr(self, group, SimpleNamespace(**vals))
        self._validate()

    def _validate(self):
        s = self.spacecraft
        if s.cylinder_radius_m <= 0.0 or s.cylinder_height_m <= 0.0:
            raise SystemExit(
                "spacecraft.cylinder_radius_m and cylinder_height_m must both be positive")
        wing_vals = (s.wing_span_m, s.wing_chord_m, s.wing_thickness_m)
        if any(v < 0.0 for v in wing_vals):
            raise SystemExit("spacecraft wing dimensions must be non-negative")
        if any(v > 0.0 for v in wing_vals) and not all(v > 0.0 for v in wing_vals):
            raise SystemExit(
                "spacecraft.wing_span_m, wing_chord_m, and wing_thickness_m must "
                "all be positive when wings are enabled")
        if s.mass_kg <= 0.0:
            raise SystemExit("spacecraft.mass_kg must be positive")
        if not (0.0 < s.sigma_t <= 1.0):
            raise SystemExit("spacecraft.sigma_t must be in (0, 1]")
        if s.sigma_t > 0.9:
            print(f"[warn] sigma_t = {s.sigma_t} is above the flight-derived range "
                  f"(0.5-0.9). Grazing drag will be overstated.", flush=True)
        if self.mission.output_step_s % self.mission.integration_step_s != 0:
            raise SystemExit(
                "mission.output_step_s must be an integer multiple of "
                "integration_step_s (the CSV grid is a decimation of the fine grid)")
        if self.mission.duration_days <= 0.0:
            raise SystemExit("mission.duration_days must be positive")
        if self.mission.thruster not in THRUSTER_MODES:
            raise SystemExit(
                f"mission.thruster must be one of {THRUSTER_MODES}, got {self.mission.thruster!r}")
        if self.mission.arc_days <= 0.0:
            raise SystemExit("mission.arc_days must be positive")
        if self.orbit.decay_floor_km < 120.0:
            print(f"[warn] orbit.decay_floor_km = {self.orbit.decay_floor_km} is below "
                  f"120 km, where IRI electron/ion temperatures stop being valid. "
                  f"Rows written below it would carry meaningless Te/Ti.", flush=True)

    def dump(self, path):
        yamlcfg.dump(self.raw, path)


def load(path):
    """Load a scenario YAML merged over DEFAULTS (strictly: a typo aborts)."""
    return Config(yamlcfg.load_merged(path, DEFAULTS), source_path=path)
