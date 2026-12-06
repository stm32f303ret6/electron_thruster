#!/usr/bin/env python3
"""Stage-local physics and configuration for collection.fixed_bias_can.

A closed conducting cylinder (embedded boundary) at a fixed positive bias in
the capstone plasma row, electrostatic RZ.  This file holds the typed config,
the derived plasma/body quantities, the domain-supply bookkeeping and the
closed-form references.  No pywarpx, matplotlib or openPMD here, and no
run/analysis lifecycle (that is ladder_contract).

Why the supply bookkeeping is here:
the ambient plasma enters ONLY through the open faces, as a one-sided
Maxwellian at the thermal flux.  In steady state the body can never collect
more electron current than those faces inject:

    I_body <= I_inj = e * Gamma_th * A_injecting_faces,   Gamma_th = n0 <v>/4

The supply margin S = I_body / I_inj is therefore a property of the domain,
and a run with S near 1 measures the domain, not the plasma.

Analytic references:
  I_th   = e * Gamma_th * A_body            random thermal current
  I_OML  = I_th * (1 + chi)                 sphere-OML ceiling, chi = eV/kTe
  I_law  = beta * I_th * (1 + chi)^alpha    the 800 ns law, used ONLY to size
                                            domains
  n_i    = n0 * exp(-e*phi/kTi)             repelled-ion Boltzmann density
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml
from scipy import constants as scc

ELECTRONS, IONS = "electrons", "ions"
STAGE_ID = "collection.fixed_bias_can"

# The earlier mission model's collection law (removed 2026-12-05), fitted to the
# 800 ns floating runs.  Used here only as a SIZING estimate of the current.
LAW_ALPHA = 0.8931
LAW_BETA = 0.705

_SCHEMA: dict[str, tuple[str, ...]] = {
    "body": ("radius", "half_length", "bias"),
    "plasma": ("n0", "Te_K", "Ti_K", "ion_mass_me"),
    "geometry": ("r_max", "z_half", "cell", "mirror"),
    "numerics": ("cfl", "ion_crossings", "t_min", "ppc", "random_seed"),
    "diagnostics": ("ledger_period", "n_field_frames", "steady_window_frac"),
    "compute": ("gpu_arena_bytes",),
}

# Optional keys and their defaults.  A key left at its default is omitted
# from input_config(), so configs written before the key existed keep their
# hashes (and their sealed runs stay valid).
_OPTIONAL: dict[str, dict[str, Any]] = {
    "numerics": {"initial_fill": "bulk", "ee_coulomb_log": None, "ee_ndt": 20,
                 "ee_correct_energy": False},
}

# How the domain starts.  "bulk": uniform Maxwellian plasma at t = 0 with the
# body already biased, so electrons loaded inside the future sheath start
# bound (E = KE - e*phi < 0) and, without collisions, some never leave.
# "empty": no plasma at t = 0; it enters only through the open faces, so
# every electron starts with E >= 0 at the phi = 0 wall.
FILL_MODES = ("bulk", "empty")


class ConfigError(ValueError):
    """A malformed or physically invalid stage configuration."""


def _reject_unknown(raw: Mapping[str, Any]) -> None:
    allowed_top = set(_SCHEMA) | {"stage_id", "scenario"}
    unknown = set(raw) - allowed_top
    if unknown:
        raise ConfigError(f"unknown top-level config keys: {sorted(unknown)}")
    for section, keys in _SCHEMA.items():
        if section not in raw:
            raise ConfigError(f"missing config section '{section}'")
        block = raw[section]
        if not isinstance(block, Mapping):
            raise ConfigError(f"config section '{section}' must be a mapping")
        unknown = set(block) - set(keys) - set(_OPTIONAL.get(section, {}))
        if unknown:
            raise ConfigError(f"unknown keys in '{section}': {sorted(unknown)}")
        missing = set(keys) - set(block)
        if missing:
            raise ConfigError(f"missing keys in '{section}': {sorted(missing)}")


def _f(section: Mapping[str, Any], key: str) -> float:
    value = float(section[key])
    if not math.isfinite(value):
        raise ConfigError(f"non-finite value for '{key}': {section[key]!r}")
    return value


def _i(section: Mapping[str, Any], key: str) -> int:
    return int(section[key])


def _b(section: Mapping[str, Any], key: str) -> bool:
    v = section[key]
    if not isinstance(v, bool):
        raise ConfigError(f"'{key}' must be true/false, got {v!r}")
    return v


# ----------------------------------------------------------------------
# plain-physics helpers (also used by size_domains.py, no Config needed)
# ----------------------------------------------------------------------

def thermal_flux(n0: float, T_K: float, mass: float) -> float:
    """One-sided Maxwellian particle flux n0 <v>/4 [m^-2 s^-1]."""
    return n0 * math.sqrt(8.0 * scc.k * T_K / (math.pi * mass)) / 4.0


def cylinder_area(radius: float, half_length: float) -> float:
    """Closed cylinder surface: side wall plus both end caps [m^2]."""
    return 2.0 * math.pi * radius * (2.0 * half_length) + 2.0 * math.pi * radius**2


def law_current(n0: float, Te_K: float, area: float, bias: float) -> float:
    """The 800 ns mission law, beta * I_th * (1+chi)^alpha [A] (sizing only)."""
    i_th = scc.e * thermal_flux(n0, Te_K, scc.m_e) * area
    chi = bias / (scc.k * Te_K / scc.e)
    return LAW_BETA * i_th * (1.0 + max(chi, 0.0)) ** LAW_ALPHA


def injecting_area(r_max: float, z_half: float, mirror: bool) -> float:
    """Area of the faces that inject plasma [m^2].

    Full domain z in [-z_half, z_half]: the r_max wall plus both z faces.
    Mirror domain z in [0, z_half]: the r_max wall plus the z_half face only
    (z = 0 is the reflecting symmetry plane).
    """
    z_len = z_half if mirror else 2.0 * z_half
    n_zfaces = 1 if mirror else 2
    return 2.0 * math.pi * r_max * z_len + n_zfaces * math.pi * r_max**2


def ee_collision_rate(n0: float, Te_K: float, coulomb_log: float) -> float:
    """Thermal electron collision rate, NRL formulary nu_e [s^-1]:
    2.91e-6 n[cm^-3] lnL Te[eV]^-3/2.  About 1.6e3 s^-1 for the capstone row
    at its physical lnL ~ 13; a larger ``coulomb_log`` scales it linearly."""
    Te_eV = scc.k * Te_K / scc.e
    return 2.91e-6 * (n0 * 1e-6) * coulomb_log * Te_eV ** -1.5


def ion_sound_speed(Te_K: float, ion_mass_me: float) -> float:
    return math.sqrt(scc.k * Te_K / (ion_mass_me * scc.m_e))


def cfl_time_step(cfl: float, cell: float, bias: float, Te_K: float) -> float:
    """dt = cfl * cell / (bias infall speed + 4 v_th,e), the collector rule."""
    v_fall = math.sqrt(2.0 * scc.e * max(bias, 0.0) / scc.m_e)
    vth_e = math.sqrt(scc.k * Te_K / scc.m_e)
    return cfl * cell / (v_fall + 4.0 * vth_e)


# ----------------------------------------------------------------------
# typed config
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class Config:
    """Typed view of one fixed-bias can config plus derived quantities."""
    stage_id: str
    scenario: str | None
    body_radius: float
    body_half_length: float
    bias: float
    n0: float
    Te_K: float
    Ti_K: float
    ion_mass_me: float
    r_max: float
    z_half: float
    cell: float
    mirror: bool
    cfl: float
    ion_crossings: float
    t_min: float
    ppc: int
    random_seed: int
    ledger_period: int
    n_field_frames: int
    steady_window_frac: float
    gpu_arena_bytes: int
    initial_fill: str = "bulk"
    ee_coulomb_log: float | None = None   # None: no collisions (collisionless PIC)
    ee_ndt: int = 20                      # collide every ee_ndt PIC steps
    ee_correct_energy: bool = False       # WarpX correct_energy_momentum (unequal RZ weights)

    # ----- grid -----
    @property
    def z_lo(self) -> float:
        return 0.0 if self.mirror else -self.z_half

    @property
    def n_r(self) -> int:
        return int(round(self.r_max / self.cell))

    @property
    def n_z(self) -> int:
        return int(round((self.z_half - self.z_lo) / self.cell))

    @property
    def d_r(self) -> float:
        return self.r_max / self.n_r

    @property
    def d_z(self) -> float:
        return (self.z_half - self.z_lo) / self.n_z

    @property
    def n_cells(self) -> int:
        return self.n_r * self.n_z

    # ----- plasma -----
    @property
    def m_ion(self) -> float:
        return self.ion_mass_me * scc.m_e

    @property
    def kTe_eV(self) -> float:
        return scc.k * self.Te_K / scc.e

    @property
    def kTi_eV(self) -> float:
        return scc.k * self.Ti_K / scc.e

    @property
    def vth_e(self) -> float:
        return math.sqrt(scc.k * self.Te_K / scc.m_e)

    @property
    def vth_i(self) -> float:
        return math.sqrt(scc.k * self.Ti_K / self.m_ion)

    @property
    def flux_e(self) -> float:
        return thermal_flux(self.n0, self.Te_K, scc.m_e)

    @property
    def flux_i(self) -> float:
        return thermal_flux(self.n0, self.Ti_K, self.m_ion)

    @property
    def debye(self) -> float:
        return math.sqrt(scc.epsilon_0 * scc.k * self.Te_K / (self.n0 * scc.e**2))

    @property
    def cs(self) -> float:
        """Ion sound speed sqrt(kTe/mi): the ion-evacuation clock."""
        return ion_sound_speed(self.Te_K, self.ion_mass_me)

    @property
    def chi(self) -> float:
        return self.bias / self.kTe_eV

    # ----- body (always quoted for the FULL body) -----
    @property
    def body_area(self) -> float:
        return cylinder_area(self.body_radius, self.body_half_length)

    @property
    def sim_fraction(self) -> float:
        """Fraction of the body inside the simulated domain (mirror: half)."""
        return 0.5 if self.mirror else 1.0

    @property
    def I_th_e(self) -> float:
        return scc.e * self.flux_e * self.body_area

    @property
    def I_oml_e(self) -> float:
        return self.I_th_e * (1.0 + max(self.chi, 0.0))

    @property
    def I_law_e(self) -> float:
        return law_current(self.n0, self.Te_K, self.body_area, self.bias)

    # ----- supply (for the SIMULATED domain; S is mirror-invariant) -----
    @property
    def inject_area(self) -> float:
        return injecting_area(self.r_max, self.z_half, self.mirror)

    @property
    def I_inj_e(self) -> float:
        """Electron current injected by the open faces of the simulated domain."""
        return scc.e * self.flux_e * self.inject_area

    @property
    def I_inj_i(self) -> float:
        return scc.e * self.flux_i * self.inject_area

    @property
    def supply_S_law(self) -> float:
        """Planned supply margin, using the 800 ns law as the current estimate."""
        return self.I_law_e * self.sim_fraction / self.I_inj_e

    # ----- time -----
    @property
    def dt(self) -> float:
        return cfl_time_step(self.cfl, self.cell, self.bias, self.Te_K)

    @property
    def t_cross(self) -> float:
        """One ion crossing of the radial domain at the sound speed."""
        return self.r_max / self.cs

    @property
    def t_end_target(self) -> float:
        return max(self.t_min, self.ion_crossings * self.t_cross)

    @property
    def field_period(self) -> int:
        """Steps between field frames; a whole multiple of ledger_period."""
        steps = math.ceil(self.t_end_target / self.dt)
        per_frame = math.ceil(steps / self.n_field_frames)
        return self.ledger_period * math.ceil(per_frame / self.ledger_period)

    @property
    def max_steps(self) -> int:
        return self.field_period * self.n_field_frames

    @property
    def t_end(self) -> float:
        return self.max_steps * self.dt

    # ----- serialization -----
    def input_config(self) -> dict:
        return {
            "stage_id": self.stage_id,
            "scenario": self.scenario,
            "body": {"radius": self.body_radius,
                     "half_length": self.body_half_length, "bias": self.bias},
            "plasma": {"n0": self.n0, "Te_K": self.Te_K, "Ti_K": self.Ti_K,
                       "ion_mass_me": self.ion_mass_me},
            "geometry": {"r_max": self.r_max, "z_half": self.z_half,
                         "cell": self.cell, "mirror": self.mirror},
            "numerics": {"cfl": self.cfl, "ion_crossings": self.ion_crossings,
                         "t_min": self.t_min, "ppc": self.ppc,
                         "random_seed": self.random_seed,
                         **self._optional_numerics()},
            "diagnostics": {"ledger_period": self.ledger_period,
                            "n_field_frames": self.n_field_frames,
                            "steady_window_frac": self.steady_window_frac},
            "compute": {"gpu_arena_bytes": self.gpu_arena_bytes},
        }

    def _optional_numerics(self) -> dict:
        """Optional numerics keys that differ from their defaults (a key at
        its default is left out, so older configs keep their hashes).
        ``ee_ndt`` and ``ee_correct_energy`` only matter, and are only
        recorded, with collisions on."""
        out = {}
        if self.initial_fill != _OPTIONAL["numerics"]["initial_fill"]:
            out["initial_fill"] = self.initial_fill
        if self.ee_coulomb_log is not None:
            out["ee_coulomb_log"] = self.ee_coulomb_log
            out["ee_ndt"] = self.ee_ndt
            if self.ee_correct_energy:
                out["ee_correct_energy"] = True
        return out

    @property
    def nu_ee(self) -> float:
        """Thermal e-e collision rate the run uses [s^-1] (0 if collisionless)."""
        return (0.0 if self.ee_coulomb_log is None
                else ee_collision_rate(self.n0, self.Te_K, self.ee_coulomb_log))

    def effective_config(self) -> dict:
        """Inputs plus every derived number the run uses (frozen + hashed)."""
        cfg = self.input_config()
        cfg["derived"] = {
            "n_r": self.n_r, "n_z": self.n_z, "z_lo": self.z_lo,
            "dt": self.dt, "max_steps": self.max_steps,
            "field_period": self.field_period, "t_end": self.t_end,
        }
        if self.ee_coulomb_log is not None:
            cfg["derived"]["nu_ee_thermal"] = self.nu_ee
            cfg["derived"]["ee_mean_free_path"] = self.vth_e / self.nu_ee
        return cfg

    def study_config(self) -> dict:
        """What a mass/mirror cohort must share: everything except the ion
        mass, the mirror flag and the run length (which follows the mass)."""
        cfg = self.input_config()
        cfg.pop("scenario")
        cfg["plasma"].pop("ion_mass_me")
        cfg["geometry"].pop("mirror")
        for k in ("ion_crossings", "t_min"):
            cfg["numerics"].pop(k)
        return cfg

    def validate(self, expected_stage_id: str | None = STAGE_ID) -> None:
        if expected_stage_id is not None and self.stage_id != expected_stage_id:
            raise ConfigError(f"stage_id must be {expected_stage_id!r}")
        if not self.stage_id:
            raise ConfigError("stage_id must be non-empty")
        if min(self.body_radius, self.body_half_length) <= 0:
            raise ConfigError("body dimensions must be positive")
        if self.body_radius >= self.r_max or self.body_half_length >= self.z_half:
            raise ConfigError("body must sit inside the domain")
        if self.bias <= 0:
            raise ConfigError("this stage is for positive (electron-attracting) bias")
        if self.n0 <= 0 or self.Te_K <= 0 or self.Ti_K <= 0 or self.ion_mass_me <= 1:
            raise ConfigError("plasma parameters out of range")
        if self.cell >= self.debye:
            raise ConfigError("cell must resolve lambda_De")
        if abs(self.n_r * self.cell - self.r_max) > 1e-9 or \
                abs(self.n_z * self.cell - (self.z_half - self.z_lo)) > 1e-9:
            raise ConfigError("r_max and the z extent must be whole multiples of cell")
        if self.n_r % 8 or self.n_z % 8:
            raise ConfigError(f"cell counts {self.n_r}x{self.n_z} must be multiples "
                              "of 8 (AMReX blocking_factor)")
        if self.body_radius / self.cell < 4:
            raise ConfigError("fewer than 4 cells across the body radius")
        if not (0 < self.cfl < 1):
            raise ConfigError("cfl must be in (0, 1)")
        if self.ion_crossings <= 0 or self.t_min <= 0:
            raise ConfigError("run length must be positive")
        if self.initial_fill not in FILL_MODES:
            raise ConfigError(f"initial_fill must be one of {FILL_MODES}")
        if self.ee_coulomb_log is not None:
            if not self.ee_coulomb_log > 0 or self.ee_ndt < 1:
                raise ConfigError("ee_coulomb_log must be > 0 and ee_ndt >= 1")
            if self.nu_ee * self.ee_ndt * self.dt > 0.01:
                raise ConfigError("e-e collision step too coarse: nu_ee*ee_ndt*dt > 0.01")
        elif self.ee_correct_energy:
            raise ConfigError("ee_correct_energy needs e-e collisions (ee_coulomb_log)")
        if not (0 < self.steady_window_frac <= 0.5):
            raise ConfigError("steady_window_frac must be in (0, 0.5]")
        if self.ledger_period <= 0 or self.n_field_frames < 4:
            raise ConfigError("diagnostic periods out of range")


def _merge_scenario(raw: Mapping[str, Any], scenario: str | None) -> dict[str, Any]:
    """Resolve one scenario out of a multi-scenario study YAML (or return a
    copy of a single-run YAML unchanged)."""
    out = copy.deepcopy(dict(raw))
    scenarios = out.pop("scenarios", None)
    if scenarios is None:
        if scenario is not None and str(out.get("scenario", "")) != scenario:
            raise ConfigError(
                f"scenario {scenario!r} requested, but config has no 'scenarios' list "
                f"and scenario={out.get('scenario')!r}")
        return out
    if not isinstance(scenarios, list) or not scenarios:
        raise ConfigError("'scenarios' must be a non-empty list")
    by_name = {str(entry["name"]): entry for entry in scenarios}
    if scenario is None:
        raise ConfigError(
            f"multi-scenario config requires --scenario (one of {list(by_name)})")
    if scenario not in by_name:
        raise ConfigError(
            f"unknown scenario {scenario!r}; expected one of {list(by_name)}")
    entry = by_name[scenario]
    out["scenario"] = scenario
    for key, val in entry.items():
        if key == "name":
            continue
        if key in _SCHEMA and isinstance(val, Mapping):
            out.setdefault(key, {})
            out[key].update(val)
        else:
            raise ConfigError(
                f"scenario {scenario!r}: override key {key!r} must be a config section "
                f"in {sorted(_SCHEMA)}")
    return out


def list_scenarios(path: Path | str) -> tuple[str, ...]:
    """Return declared scenario names of a multi-scenario study YAML (or ())."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping) or "scenarios" not in raw:
        return ()
    return tuple(str(entry["name"]) for entry in raw["scenarios"])


def load_study_raw(path: Path | str) -> dict[str, Any] | None:
    """Return the raw study dict when the YAML defines a multi-scenario study."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, Mapping) and "scenarios" in raw:
        return dict(raw)
    return None


def load_config(path: Path | str, scenario: str | None = None, *,
                expected_stage_id: str | None = STAGE_ID) -> Config:
    """Parse, coerce and validate a config yaml (or a frozen config_used.yaml)."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping):
        raise ConfigError(f"config {path} is not a mapping")
    raw = _merge_scenario(raw, scenario)
    raw.pop("derived", None)          # frozen configs carry derived values
    _reject_unknown(raw)
    bod, pla, geo = raw["body"], raw["plasma"], raw["geometry"]
    num, dia, com = raw["numerics"], raw["diagnostics"], raw["compute"]
    scn = raw.get("scenario")
    cfg = Config(
        stage_id=str(raw.get("stage_id", "")),
        scenario=(str(scn) if scn is not None else None),
        body_radius=_f(bod, "radius"), body_half_length=_f(bod, "half_length"),
        bias=_f(bod, "bias"),
        n0=_f(pla, "n0"), Te_K=_f(pla, "Te_K"), Ti_K=_f(pla, "Ti_K"),
        ion_mass_me=_f(pla, "ion_mass_me"),
        r_max=_f(geo, "r_max"), z_half=_f(geo, "z_half"), cell=_f(geo, "cell"),
        mirror=_b(geo, "mirror"),
        cfl=_f(num, "cfl"), ion_crossings=_f(num, "ion_crossings"),
        t_min=_f(num, "t_min"), ppc=_i(num, "ppc"),
        random_seed=_i(num, "random_seed"),
        ledger_period=_i(dia, "ledger_period"),
        n_field_frames=_i(dia, "n_field_frames"),
        steady_window_frac=_f(dia, "steady_window_frac"),
        gpu_arena_bytes=_i(com, "gpu_arena_bytes"),
        initial_fill=str(num.get("initial_fill", _OPTIONAL["numerics"]["initial_fill"])),
        ee_coulomb_log=(None if num.get("ee_coulomb_log") is None
                        else _f(num, "ee_coulomb_log")),
        ee_ndt=int(num.get("ee_ndt", _OPTIONAL["numerics"]["ee_ndt"])),
        ee_correct_energy=(_b(num, "ee_correct_energy") if "ee_correct_energy" in num
                           else _OPTIONAL["numerics"]["ee_correct_energy"]),
    )
    cfg.validate(expected_stage_id=expected_stage_id)
    return cfg


def body_implicit_function(radius: float, half_length: float) -> str:
    """EB parser expression, positive inside the closed cylinder.

    In RZ the EB parser is evaluated with x -> r, y -> 0, so sqrt(x*x+y*y) = r.
    """
    return (f"min({radius:.10g} - sqrt(x*x+y*y), "
            f"{half_length:.10g} - abs(z))")
