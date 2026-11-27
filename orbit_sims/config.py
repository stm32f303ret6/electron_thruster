#!/usr/bin/env python3
r"""config.py — the station-keeping scenario schema.

A scenario is a YAML file, merged STRICTLY over DEFAULTS (an unknown key is a
hard error, not a silent no-op), and the merged copy is written next to the
results as `config_used.yaml`. Reproducing a result means reading that file, not
reconstructing a command line.

DEFAULTS below IS the schema: nothing outside it can be set.

Renames vs the predecessor (`steps/step0_orbit/core/config.py`):
    orbit.altitude_km            -> orbit.initial_altitude_km
    spacecraft.cylinder_r_m/h_m  -> spacecraft.cylinder_radius_m/height_m
    spacecraft.attitude          -> spacecraft.rotation  (and 'endon' -> 'axial',
                                    plus the new 'lateral' broadside pose)
Dropped blocks: propulsion, solar, expect — this half of the repo stops at the
CSV.

Depends on: yamlcfg, spacecraft.
"""

import os
from pathlib import Path
from types import SimpleNamespace

import yamlcfg
from spacecraft import VALID_ROTATIONS

THRUSTER_MODES = ("cancel", "off", "capped")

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
        # "capped": a thruster limited by its power supply, with altitude
        #           feedback (thruster.py and the "thruster" group below);
        #           written to capped.csv with the thrust column.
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
        # CSSI space-weather file driving NRLMSISE-00 (F10.7, Ap), relative to
        # orbit_sims/ or absolute; None = Tudat's bundled sw19571001.txt.
        # Tudat reads the blank Ap of the file's MONTHLY_PREDICTED lines as
        # Ap = 0 (density 26-37 % low at 500 km), so runs past the daily
        # predictions need the extended file (space_weather/extend_space_weather.py).
        "space_weather_file": "space_weather/sw19571001_extended.txt",
    },
    "spacecraft": {
        "mass_kg": 0.1,
        "cylinder_radius_m": 0.005,
        "cylinder_height_m": 0.005,
        "cd": 2.2,                    # free-molecular drag coefficient, broadside
        "cr": 1.2,                    # radiation-pressure coefficient
        # --- rotation ------------------------------------------------------
        # "axial":    axis along the velocity vector; drag hits the END CAPS.
        # "lateral":  broadside; drag hits the SIDE WALL.
        # "tumbling": uncontrolled; reference area = Cauchy mean A_ext/4.
        # See spacecraft.py for why the two held poses both carry a grazing
        # friction term, and why broadside is the LOW-drag pose at r = h.
        "rotation": "axial",
        # --- drag model (gsi.py; future_work/pocketqube_pic_stages/mission_rough/
        # DRAG_GSI_LITERATURE.md) -------------------------------------------
        # "dria_shape": Sentman/DRIA per species from the local NRLMSISE-00 T and
        #   composition and the air-relative speed at every step, carried over to
        #   the density model's 2.2 sphere convention as cd * C_body/C_sphere, on
        #   the ram area (held poses; tumbling keeps the legacy Cauchy model).
        # "legacy": constant cd on the folded S_ref below (the committed runs
        #   before 2026-11-27).
        "drag_model": "dria_shape",
        "dria_alpha": 1.0,            # energy accommodation (Koppenwallner convention);
                                      # the shape factor barely depends on it
        "dria_sigma_t": 1.0,          # side-wall tangential accommodation in dria_shape
                                      # (DRIA is fully diffuse; 1.0 is the mainstream value)
        "dria_wall_T_K": 300.0,
        "drag_scale": 1.0,            # multiplies Cd in either model (uncertainty bands)
        # --- legacy model only ----------------------------------------------
        "sigma_t": 0.9,               # tangential momentum accommodation, held poses.
                                      # The mainstream value is 1.0 (fully diffuse);
                                      # one study gives 0.5-0.9 near 500 km. 0.9 is a
                                      # middle value (DRAG_GSI_LITERATURE.md, Q3).
        "exospheric_T_K": 1000.0,     # FIXED T for the speed ratio of Cd_side (legacy)
        "mean_mass_amu": 16.0,        # FIXED mass for the same (legacy)
    },
    "thruster": {                     # mission.thruster "capped" only (thruster.py)
        "power_W": 1.0,               # orbit-average electrical power for the thruster
        "target_altitude_km": None,   # None: orbit.initial_altitude_km
        "capability": "table",        # "table": fit vs F10.7_81, any date | "iri": per update, needs IRI coverage
        "collecting": "pq",           # table key prefix: "pq" whole skin collects, "pq23" cells on 1/3
        "table_file": "../future_work/gmat_verification/thruster/capability_table.json",
        "space_weather_file": None,   # F10.7_81 source; None: orbit.space_weather_file
        "collection": {               # "iri" capability: settled law vs radius/Debye length
            "anchors": [[2.545, 0.704, 0.7985], [9.513, 0.499, 0.7743]],
            "area_fraction": 1.0,
        },
        "update_s": 300.0,            # control and capability update cadence (simulated time)
        "mean_tau_s": 5700.0,         # running-mean altitude time constant (~ one orbit)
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
        if s.rotation not in VALID_ROTATIONS:
            raise SystemExit(
                f"spacecraft.rotation must be one of {VALID_ROTATIONS}, got {s.rotation!r}")
        if s.cylinder_radius_m <= 0.0 or s.cylinder_height_m <= 0.0:
            raise SystemExit(
                "spacecraft.cylinder_radius_m and cylinder_height_m must both be positive")
        if s.mass_kg <= 0.0:
            raise SystemExit("spacecraft.mass_kg must be positive")
        if not (0.0 < s.sigma_t <= 1.0):
            raise SystemExit("spacecraft.sigma_t must be in (0, 1]")
        if s.drag_model not in ("legacy", "dria_shape"):
            raise SystemExit(f"spacecraft.drag_model must be 'legacy' or 'dria_shape', "
                             f"got {s.drag_model!r}")
        if not (0.0 <= s.dria_alpha <= 1.0) or not (0.0 < s.dria_sigma_t <= 1.0):
            raise SystemExit("spacecraft.dria_alpha must be in [0, 1] and dria_sigma_t in (0, 1]")
        if s.rotation != "tumbling" and min(s.sigma_t, s.dria_sigma_t) < 0.5:
            print(f"[warn] a tangential accommodation below 0.5 is below the reported "
                  f"range (0.5-1.0, DRAG_GSI_LITERATURE.md Q3).", flush=True)
        if self.mission.output_step_s % self.mission.integration_step_s != 0:
            raise SystemExit(
                "mission.output_step_s must be an integer multiple of "
                "integration_step_s (the CSV grid is a decimation of the fine grid)")
        if self.mission.duration_days <= 0.0:
            raise SystemExit("mission.duration_days must be positive")
        if self.mission.thruster not in THRUSTER_MODES:
            raise SystemExit(
                f"mission.thruster must be one of {THRUSTER_MODES}, got {self.mission.thruster!r}")
        if self.mission.thruster == "capped":
            t = self.thruster
            if t.power_W <= 0.0 or t.update_s <= 0.0 or t.mean_tau_s <= 0.0:
                raise SystemExit("thruster.power_W, update_s and mean_tau_s must be positive")
            if t.capability not in ("table", "iri"):
                raise SystemExit(f"thruster.capability must be 'table' or 'iri', got {t.capability!r}")
        if s.drag_scale <= 0.0:
            raise SystemExit("spacecraft.drag_scale must be positive")
        if self.mission.arc_days <= 0.0:
            raise SystemExit("mission.arc_days must be positive")
        for sw in (self.orbit.space_weather_file, self.thruster.space_weather_file):
            if sw is not None and not resolve_path(sw).is_file():
                raise SystemExit(f"space-weather file not found: {resolve_path(sw)}")
        if self.orbit.decay_floor_km < 120.0:
            print(f"[warn] orbit.decay_floor_km = {self.orbit.decay_floor_km} is below "
                  f"120 km, where IRI electron/ion temperatures stop being valid. "
                  f"Rows written below it would carry meaningless Te/Ti.", flush=True)

    def dump(self, path):
        yamlcfg.dump(self.raw, path)


def resolve_path(p):
    """A config path: absolute, or relative to orbit_sims/."""
    p = Path(os.path.expanduser(str(p)))
    return p if p.is_absolute() else Path(__file__).resolve().parent / p


def load(path):
    """Load a scenario YAML merged over DEFAULTS (strictly: a typo aborts)."""
    return Config(yamlcfg.load_merged(path, DEFAULTS), source_path=path)
