#!/usr/bin/env python3
"""Stage-local physics and configuration for capstone.emission.

The thruster's beam at a known body voltage.  The conducting-can Geometry and
the grid / time-step / plasma derivations are those of the retired floating
capstone (capstone.floating_body, git history), verbatim.  New here: a scenario
table (supply, current, held body voltage, launch energy), the directed launch
velocity, the steady-state stop rule, and the thrust equation the stage tests.

No pywarpx/PICMI, matplotlib, or openPMD here, and no run/analysis lifecycle
(that is ladder_contract).  numpy-free too: the geometry masks work on any
array-like via operator broadcasting.
"""

from __future__ import annotations

import functools
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Optional

import yaml
from scipy import constants as scc

STAGE_ID = "capstone.emission"

BEAM, AMB_E, AMB_I = "beam_electrons", "ambient_electrons", "ambient_ions"

E = scc.e
ME = scc.m_e
EPS0 = scc.epsilon_0
KB = scc.k

C_THRUST = math.sqrt(2.0 * ME / E) * 1e6   # 3.3721 nN / (mA sqrt(V)), as model/simple_model.py
SCRAPES_PER_DUMP = 10   # scrape dumps per field dump (memory, not physics)
K_EMIT = 9.692e-4                          # mA / V^1.5, the 1.5 mm gun (emitter.short_gap)


def thrust_nN(i_mA: float, v_supply: float, phi: float, eta: float = 1.0) -> float:
    """F = eta * C * I * sqrt(V - phi), the equation this stage tests."""
    return eta * C_THRUST * i_mA * math.sqrt(v_supply - phi)

_SHARED_SCHEMA: dict[str, tuple[str, ...]] = {
    "beam": ("rms_velocity", "flux_correction"),
    "timing": ("t_supply", "t_on"),
    "geometry": ("r_probe", "wall_thickness", "lid_thickness",
                 "floor_thickness", "z_bot", "z_top", "r_slit", "r_cathode",
                 "emit_radius", "cathode_standoff"),
    "plasma": ("n0", "Te_K", "Ti_K", "ion_mass_me"),
    "reservoir": ("enabled", "frac", "every"),
    "domain": ("rmax", "aspect", "zmargin_lo", "zmargin_hi"),
    "numerics": ("dx", "dt", "ppc", "ppc_beam"),
    "run": ("t_end", "steady_window", "steady_tol", "steady_hold",
            "dump_interval"),
    "compute": ("gpu_arena_bytes",),
}
_SCENARIO_KEYS = ("name", "cathode_offset", "i_beam", "phi_body",
                  "launch_energy_eV")


class ConfigError(ValueError):
    """A malformed or physically invalid stage configuration."""


def _check_shared(raw: Mapping[str, Any], extra_top: set[str]) -> None:
    allowed_top = set(_SHARED_SCHEMA) | {"stage_id"} | extra_top
    unknown = set(raw) - allowed_top
    if unknown:
        raise ConfigError(f"unknown top-level config keys: {sorted(unknown)}")
    for section, keys in _SHARED_SCHEMA.items():
        if section not in raw:
            raise ConfigError(f"missing config section '{section}'")
        block = raw[section]
        if not isinstance(block, Mapping):
            raise ConfigError(f"config section '{section}' must be a mapping")
        if set(block) != set(keys):
            raise ConfigError(
                f"'{section}': unknown {sorted(set(block) - set(keys))}, "
                f"missing {sorted(set(keys) - set(block))}")


def _check_scenario(block: Any) -> None:
    if not isinstance(block, Mapping) or set(block) != set(_SCENARIO_KEYS):
        raise ConfigError(f"a scenario needs exactly {_SCENARIO_KEYS}, got {block!r}")


def _f(section: Mapping[str, Any], key: str) -> float:
    value = float(section[key])
    if not math.isfinite(value):
        raise ConfigError(f"non-finite value for '{key}': {section[key]!r}")
    return value


def _i(section: Mapping[str, Any], key: str) -> int:
    return int(section[key])


# ======================================================================
# geometry (float200 can, transcribed)
# ======================================================================

def _disk(zlo, zhi, R):
    """Solid where z in [zlo,zhi] and r < R (a filled disk / cylinder)."""
    return f"min(z-({zlo:.10g}), min(({zhi:.10g})-z, ({R:.10g})-x))"


def _ring(zlo, zhi, rin, rout):
    """Solid where z in [zlo,zhi] and r in [rin,rout] (an annulus / tube)."""
    return (f"min(z-({zlo:.10g}), min(({zhi:.10g})-z, "
            f"min(x-({rin:.10g}), ({rout:.10g})-x)))")


class Geometry:
    """The conducting can and its two electrical nodes, as WarpX EB expressions.

    Cross-section (RZ; the EB/flux parsers use x->r, z axial; metres):

          r=0 (axis)                         r_probe
      z_top    +---hole---+------------------+   <- lid (BODY): washer r in [r_slit, r_probe]
               | r_slit   |                  |
               |          ^ beam (+z)        |   <- can wall (BODY)
      z_bot    +--CATHODE--+ gap +-----------+   <- floor: cathode disk r < r_cathode
               |  phi_body + offset | BODY   |      + body floor annulus r > r_cathode+2dx,
               +-----------+----+---+--------+      separated by a >=2-cell insulating gap.

    Two nodes only:
      BODY    = wall + perforated lid + floor annulus -> phi_body (floats)
      CATHODE = central emitting disk                 -> phi_body + cathode_offset

    Float and fixed metal are inset by >= 2*dx so no EB cut-cell straddles two
    potentials.

    ELONGATED VARIANT (cathode_standoff set): the floor assembly is lifted onto
    an internal pedestal so the GUN GAP stays at `cathode_standoff` no matter
    how long the can is, and a solid BODY cap closes the can bottom:

      z_top    +---hole---+------------------+   <- lid (BODY)
               |          ^ beam             |      gap = cathode_standoff
               +--CATHODE-+ gap +------------+   <- raised floor assembly
               |     (sealed dead cavity)    |   <- can wall (BODY)
      z_bot    +-----------------------------+   <- bottom cap (BODY)

    Without it, lengthening the can stretches the gun gap instead of the body,
    and Child-Langmuir (I_CL ~ 1/d^2) chokes the emitter.
    """

    def __init__(self, *, dx: float, r_probe: float, wall_thickness: float,
                 lid_thickness: float, floor_thickness: float, z_bot: float,
                 z_top: float, r_slit: float, r_cathode: float,
                 emit_radius: float, cathode_standoff: Optional[float] = None):
        self.dx = dx
        self.pad = 0.5 * dx
        self.r_p = r_probe
        self.tw = wall_thickness
        self.z_bot = z_bot
        self.z_top = z_top
        self.tfloor = floor_thickness
        self.tlid = lid_thickness
        self.we = emit_radius
        self.r_slit = r_slit
        self.r_cath = r_cathode

        self.standoff = cathode_standoff

        # derived
        self.r_in = self.r_p - self.tw                 # inner cavity radius
        self.zlidb = self.z_top - self.tlid            # lid bottom
        if cathode_standoff is None:                   # baseline: floor at the can bottom
            self.zfloort = self.z_bot + self.tfloor    # cathode (floor top) surface
            self.z_floorb = self.z_bot                 # (exactly z_bot, no round-off)
        else:                                          # elongated: floor on a pedestal
            self.zfloort = self.zlidb - cathode_standoff
            self.z_floorb = self.zfloort - self.tfloor # floor-assembly underside
        self.r_cath_out = self.r_cath + 2.0 * dx       # BODY floor-annulus inner radius
        # Emit 2 cells ABOVE the cathode top: launching on the EB face itself puts
        # macroparticles in the covered cut-cell, where WarpX scrapes them at once.
        self.z_emit = self.zfloort + 2.0 * dx
        # accelerating gap (no anode): cathode top -> lid front
        self.d_gap = self.zlidb - self.zfloort

        self._validate()

    def _validate(self) -> None:
        dx = self.dx

        def req(cond: bool, msg: str) -> None:
            if not cond:
                raise ConfigError(f"geometry: {msg}")

        req(self.we < self.r_slit, "emission spot must clear the lid hole")
        req(self.r_slit < self.r_p - 2 * dx,
            "lid ring has no metal (r_slit too close to wall)")
        req(self.z_emit < self.zlidb,
            "cathode must be below the lid (open exhaust path, beam +z)")
        req(self.we < self.r_cath, "emission spot must fit on the cathode disk")
        req(self.r_cath > 2 * dx, "cathode disk not resolved")
        req((self.r_cath_out - self.r_cath) >= 2 * dx - 1e-12,
            "cathode/body-floor gap < 2 cells")
        req(self.r_cath_out < self.r_p - 2 * dx, "body floor annulus has no metal")
        if self.standoff is not None:
            req(self.standoff > 0, "geometry.cathode_standoff must be positive")
            req(self.z_floorb >= self.z_bot + self.tfloor + 2 * dx,
                "raised floor assembly leaves no cavity above the bottom cap: "
                "shorten cathode_standoff or lengthen the can")

    # ---- solid region (implicit function): union (max) of all conductors ----
    def implicit_function(self) -> str:
        regions = [
            _ring(self.z_bot, self.z_top, self.r_in, self.r_p),           # can wall (BODY)
            _disk(self.z_floorb, self.zfloort, self.r_cath),              # CATHODE disk
            _ring(self.z_floorb, self.zfloort, self.r_cath_out, self.r_p),# BODY floor annulus
            _ring(self.zlidb, self.z_top, self.r_slit, self.r_p),         # perforated lid (BODY)
        ]
        if self.standoff is not None:                                     # seal the can bottom
            regions.append(_disk(self.z_bot, self.z_bot + self.tfloor, self.r_p))
        return functools.reduce(lambda acc, r: f"max({acc}, {r})", regions)

    # ---- boolean membership expressions (0/1) for each node ----
    def _body_bools(self) -> str:
        p = self.pad
        wall = (f"(z>{self.z_bot-p:.10g})*(z<{self.z_top+p:.10g})"
                f"*(x>{self.r_in-p:.10g})*(x<{self.r_p+p:.10g})")
        floor_ann = (f"(z>{self.z_floorb-p:.10g})*(z<{self.zfloort+p:.10g})"
                     f"*(x>{self.r_cath_out-p:.10g})*(x<{self.r_p+p:.10g})")
        lid = (f"(z>{self.zlidb-p:.10g})*(z<{self.z_top+p:.10g})"
               f"*(x>{self.r_slit-p:.10g})*(x<{self.r_p+p:.10g})")
        terms = [wall, floor_ann, lid]
        if self.standoff is not None:
            terms.append(f"(z>{self.z_bot-p:.10g})"
                         f"*(z<{self.z_bot+self.tfloor+p:.10g})*(x<{self.r_p+p:.10g})")
        return f"({'+'.join(terms)})"

    def _cathode_bools(self) -> str:
        p = self.pad
        return (f"((z>{self.z_floorb-p:.10g})*(z<{self.zfloort+p:.10g})"
                f"*(x<{self.r_cath+p:.10g}))")

    def potential_string(self, phi_body: float, phi_cathode: float) -> str:
        """Piecewise EB Dirichlet potential: BODY -> phi_body, CATHODE -> phi_cathode."""
        return (f"(({self._body_bools()})>0.5)*({phi_body:.10g}) + "
                f"(({self._cathode_bools()})>0.5)*({phi_cathode:.10g})")

    # ---- classify scraped (r,z) EB hits into electrode regions ----
    def regions(self, r, z) -> dict:
        """A scraped particle sits up to ~1 cell outside the nominal metal, so pad
        every bound by tol = dx.  The >=2*dx BODY/CATHODE separation keeps the masks
        disjoint even after padding.  Returns dict of boolean masks."""
        t = self.dx
        wall = ((z > self.z_bot - t) & (z < self.z_top + t)
                & (r > self.r_in - t) & (r < self.r_p + t))
        zfloor = (z > self.z_floorb - t) & (z < self.zfloort + t)
        cathode = zfloor & (r < self.r_cath + t)                             # emitter disk
        floor_ann = zfloor & (r > self.r_cath_out - t) & (r < self.r_p + t)  # BODY annulus
        if self.standoff is not None:   # the bottom cap is BODY floor metal too
            floor_ann = floor_ann | ((z > self.z_bot - t)
                                     & (z < self.z_bot + self.tfloor + t)
                                     & (r < self.r_p + t))
        lid = ((z > self.zlidb - t) & (z < self.z_top + t)
               & (r > self.r_slit - t) & (r < self.r_p + t))
        return dict(wall=wall, floor_ann=floor_ann, cathode=cathode, lid=lid)

    def describe(self) -> str:
        return (f"can r<{self.r_p*1e3:.1f} mm, z in [{self.z_bot*1e3:.1f},"
                f"{self.z_top*1e3:.1f}] mm; cathode disk r<{self.r_cath*1e3:.2f} mm, "
                f"lid hole r<{self.r_slit*1e3:.2f} mm; emit r<{self.we*1e3:.2f} mm; "
                f"accel gap {self.d_gap*1e3:.2f} mm"
                + ("" if self.standoff is None else
                   f"; cathode on a pedestal (floor top at z={self.zfloort*1e3:.2f} mm,"
                   f" sealed cavity below)"))


# ======================================================================
# config
# ======================================================================

@dataclass(frozen=True)
class Config:
    """One scenario, typed, plus every derived number the deck needs."""
    stage_id: str
    scenario: str
    # scenario
    cathode_offset: float
    i_beam: float
    phi_body: float
    launch_energy_eV: float
    # beam + timing
    rms_velocity: float
    flux_correction: float
    t_supply: float
    t_on: float
    # geometry (raw numbers; the Geometry object is built on demand)
    r_probe: float
    wall_thickness: float
    lid_thickness: float
    floor_thickness: float
    z_bot: float
    z_top: float
    r_slit: float
    r_cathode: float
    emit_radius: float
    cathode_standoff: float
    # plasma
    n0: float
    Te_K: float
    Ti_K: float
    ion_mass_me: float
    # reservoir
    reservoir_enabled: bool
    reservoir_frac: float
    reservoir_every: int
    # domain
    rmax_requested: float
    aspect: float
    zmargin_lo: float
    zmargin_hi: float
    # numerics
    dx: float
    dt_explicit: Optional[float]
    ppc: int
    ppc_beam: int
    # run
    t_end: float
    steady_window: float
    steady_tol: float
    steady_hold: float
    dump_interval: float
    # compute
    gpu_arena_bytes: int
    study: Optional[dict] = None   # the full source study (live config only)

    # ---- plasma derivations (contactor _derive_plasma) ----
    @property
    def m_ion(self) -> float:
        return self.ion_mass_me * ME

    @property
    def vth_e(self) -> float:
        return math.sqrt(KB * self.Te_K / ME)

    @property
    def vth_i(self) -> float:
        return math.sqrt(KB * self.Ti_K / self.m_ion)

    @property
    def flux_e(self) -> float:
        """One-sided Maxwellian face flux n*vth/sqrt(2*pi) (== n*vbar/4)."""
        return self.n0 * self.vth_e / math.sqrt(2.0 * math.pi)

    @property
    def flux_i(self) -> float:
        return self.n0 * self.vth_i / math.sqrt(2.0 * math.pi)

    @property
    def lamD(self) -> float:
        return math.sqrt(EPS0 * KB * self.Te_K / (self.n0 * E**2))

    @property
    def wpe(self) -> float:
        return math.sqrt(self.n0 * E**2 / (ME * EPS0))

    @property
    def kTe_eV(self) -> float:
        return KB * self.Te_K / E

    @property
    def V_GAP(self) -> float:
        """The gun gap: the cathode tracks the body at a fixed offset, so the
        accelerating voltage is |offset| regardless of where the body floats."""
        return abs(self.cathode_offset)

    @property
    def v_launch(self) -> float:
        """Directed launch velocity worth the potential skipped by starting
        2 cells above the cathode: 1/2 m v^2 = e * launch_energy_eV."""
        return math.sqrt(2.0 * E * self.launch_energy_eV / ME)

    @property
    def gun_load(self) -> float:
        """Current over the measured limit of the 1.5 mm gun (emitter.short_gap)."""
        return self.i_beam * 1e3 / (K_EMIT * self.V_GAP**1.5)

    @property
    def f_ideal_nN(self) -> float:
        """The thrust equation with eta = 1 at the commanded current."""
        return thrust_nN(self.i_beam * 1e3, self.V_GAP, self.phi_body)

    # ---- geometry ----
    def geometry(self) -> Geometry:
        return Geometry(
            dx=self.dx, r_probe=self.r_probe,
            wall_thickness=self.wall_thickness, lid_thickness=self.lid_thickness,
            floor_thickness=self.floor_thickness, z_bot=self.z_bot,
            z_top=self.z_top, r_slit=self.r_slit, r_cathode=self.r_cathode,
            emit_radius=self.emit_radius, cathode_standoff=self.cathode_standoff)

    # ---- beam / gun derivations (contactor finalize) ----
    @property
    def d_gap(self) -> float:
        return self.geometry().d_gap

    @property
    def I_CL(self) -> float:
        """Planar Child-Langmuir scale for the accel gap over the spot (a rough
        SCALE for a non-planar geometry; printed, never gated -- plan C8)."""
        j = (4.0 / 9.0) * EPS0 * math.sqrt(2.0 * E / ME) \
            * self.V_GAP**1.5 / self.d_gap**2
        return j * math.pi * self.emit_radius**2

    @property
    def flux0(self) -> float:
        return self.i_beam / (math.pi * self.emit_radius**2 * E)

    @property
    def flux0_used(self) -> float:
        return self.flux0 / self.flux_correction

    @property
    def v_beam(self) -> float:
        return math.sqrt(2.0 * E * self.V_GAP / ME)

    @property
    def vmax(self) -> float:
        return self.v_beam + 4.0 * self.vth_e

    @property
    def dt(self) -> float:
        return self.dt_explicit if self.dt_explicit else 0.3 * self.dx / self.vmax

    @property
    def cfl(self) -> float:
        return self.dt * self.vmax / self.dx

    # ---- grid (contactor finalize; snap up to multiples of 8 cells) ----
    @property
    def nr(self) -> int:
        return int(math.ceil(self.rmax_requested / self.dx / 8.0)) * 8

    @property
    def rmax(self) -> float:
        return self.nr * self.dx

    @property
    def _zbounds_raw(self) -> tuple[float, float]:
        zspan_can = self.z_top - self.z_bot
        zmargin = max(self.zmargin_lo,
                      (self.aspect * self.rmax_requested - zspan_can) / 2.0)
        zmin = self.z_bot - zmargin
        zmax = self.z_top + max(zmargin, self.zmargin_hi)
        return zmin, zmax

    @property
    def nz(self) -> int:
        zmin, zmax = self._zbounds_raw
        return int(math.ceil((zmax - zmin) / self.dx / 8.0)) * 8

    @property
    def zmin(self) -> float:
        return self._zbounds_raw[0]

    @property
    def zmax(self) -> float:
        return self.zmin + self.nz * self.dx

    @property
    def R_res(self) -> float:
        """Inner radius of the reservoir recycle shell."""
        return self.r_probe + self.reservoir_frac * (self.rmax - self.r_probe)

    # ---- steps: whole dump intervals, so every stop lands on a dump ----
    @property
    def diag_period(self) -> int:
        n = int(round(self.dump_interval / self.dt / SCRAPES_PER_DUMP))
        return max(1, n) * SCRAPES_PER_DUMP

    @property
    def scrape_period(self) -> int:
        """Steps between dumps of the particles that left the box.  They stay in
        GPU memory until then: at one dump per field dump (25 ns) a run grew past
        12-19 GB."""
        return self.diag_period // SCRAPES_PER_DUMP

    @property
    def max_steps(self) -> int:
        """The hard limit; a run normally stops earlier (steady state)."""
        return max(1, int(math.ceil(self.t_end / self.dt / self.diag_period))) * self.diag_period

    # ---- serialization ----
    def effective_config(self) -> dict:
        """The physics dict frozen to config_used.yaml and hashed (dt resolved)."""
        return {
            "stage_id": self.stage_id,
            "beam": {"rms_velocity": self.rms_velocity,
                     "flux_correction": self.flux_correction},
            "timing": {"t_supply": self.t_supply, "t_on": self.t_on},
            "geometry": {
                "r_probe": self.r_probe, "wall_thickness": self.wall_thickness,
                "lid_thickness": self.lid_thickness,
                "floor_thickness": self.floor_thickness,
                "z_bot": self.z_bot, "z_top": self.z_top,
                "r_slit": self.r_slit, "r_cathode": self.r_cathode,
                "emit_radius": self.emit_radius,
                "cathode_standoff": self.cathode_standoff,
            },
            "plasma": {"n0": self.n0, "Te_K": self.Te_K, "Ti_K": self.Ti_K,
                       "ion_mass_me": self.ion_mass_me},
            "reservoir": {"enabled": self.reservoir_enabled,
                          "frac": self.reservoir_frac,
                          "every": self.reservoir_every},
            "domain": {"rmax": self.rmax_requested, "aspect": self.aspect,
                       "zmargin_lo": self.zmargin_lo,
                       "zmargin_hi": self.zmargin_hi},
            "numerics": {"dx": self.dx, "dt": self.dt, "ppc": self.ppc,
                         "ppc_beam": self.ppc_beam},
            "run": {"t_end": self.t_end, "steady_window": self.steady_window,
                    "steady_tol": self.steady_tol,
                    "steady_hold": self.steady_hold,
                    "dump_interval": self.dump_interval},
            "compute": {"gpu_arena_bytes": self.gpu_arena_bytes},
            "scenario": {
                "name": self.scenario, "cathode_offset": self.cathode_offset,
                "i_beam": self.i_beam, "phi_body": self.phi_body,
                "launch_energy_eV": self.launch_energy_eV},
        }

    def validate(self) -> None:
        if self.cathode_offset >= 0.0:
            raise ConfigError(
                "cathode_offset must be negative (the cathode is the "
                f"most-negative node); got {self.cathode_offset:+g} V")
        if not 0.0 <= self.phi_body < self.V_GAP:
            raise ConfigError(
                f"phi_body {self.phi_body:g} V must lie in [0, supply "
                f"{self.V_GAP:g} V): above it the beam cannot leave")
        if not 0.0 <= self.launch_energy_eV < 0.5 * self.V_GAP:
            raise ConfigError("launch_energy_eV must lie in [0, half the supply)")
        if self.t_on < self.t_supply:
            raise ConfigError("the supply must be live before the gun fires "
                              f"(t_on {self.t_on:g} < t_supply {self.t_supply:g})")
        if self.z_top <= self.z_bot:
            raise ConfigError("geometry.z_top must be above z_bot (inverted can)")
        if self.i_beam <= 0 or self.flux_correction <= 0:
            raise ConfigError("i_beam and flux_correction must be positive")
        if self.gun_load > 1.02:
            raise ConfigError(
                f"i_beam is {self.gun_load:.2f} x the measured limit of the "
                "1.5 mm gun (emitter.short_gap)")
        if self.n0 <= 0 or self.Te_K <= 0 or self.Ti_K <= 0:
            raise ConfigError("plasma density/temperatures must be positive")
        if self.dx >= self.lamD:
            raise ConfigError(
                f"numerics.dx ({self.dx:g}) must resolve lambda_D ({self.lamD:g} m)")
        if not (0.0 < self.reservoir_frac < 1.0) or self.reservoir_every < 1:
            raise ConfigError("reservoir.frac must be in (0, 1) and every >= 1")
        if self.ppc < 1 or self.ppc_beam < 1:
            raise ConfigError("ppc / ppc_beam must be >= 1")
        if not (0.0 < self.steady_tol < 0.1 and self.dump_interval > 0.0
                and self.steady_window > 0.0
                and self.steady_hold >= self.steady_window):
            raise ConfigError("invalid steady-state stop rule")
        if self.t_end < self.t_on + self.steady_window + self.steady_hold:
            raise ConfigError("run.t_end leaves no room for the steady-state rule")
        if self.cfl >= 0.5:
            raise ConfigError(f"dt too large: CFL={self.cfl:.2f} (must be < 0.5)")
        if self.wpe * self.dt >= 0.2:
            raise ConfigError(
                f"plasma frequency not resolved: wpe*dt={self.wpe*self.dt:.3f}")
        if self.dx > self.r_slit / 5.0:
            raise ConfigError(
                f"lid hole not resolved: dx={self.dx:g} > r_slit/5={self.r_slit/5:g}")
        geom = self.geometry()          # runs the geometric invariants
        if geom.d_gap < 7.0 * self.dx:
            raise ConfigError(
                f"accelerating gap {geom.d_gap*1e3:.2f} mm is < 7 cells: "
                f"under-resolved gaps give spurious beam loss")
        if self.r_probe >= self.rmax - 2 * self.dx:
            raise ConfigError("can radius reaches the radial boundary")
        if not (self.zmin < self.z_bot and self.z_top < self.zmax):
            raise ConfigError("can is not inside the axial domain")
        if self.R_res >= self.rmax - 2 * self.dx:
            raise ConfigError("reservoir shell has no room inside rmax")


def _read(path: Path | str) -> Mapping[str, Any]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping):
        raise ConfigError(f"config {path} is not a mapping")
    return raw


def scenario_names(path: Path | str) -> list[str]:
    return [str(s["name"]) for s in _read(path)["scenarios"]]


def load_config(path: Path | str, scenario: str | None = None) -> Config:
    """Read the live study (``scenario`` selects one) or a frozen
    config_used.yaml (which already carries a single resolved scenario)."""
    raw = _read(path)
    if "scenarios" in raw:                                   # live study
        _check_shared(raw, {"scenarios"})
        for block in raw["scenarios"]:
            _check_scenario(block)
        names = [str(b["name"]) for b in raw["scenarios"]]
        if len(set(names)) != len(names):
            raise ConfigError(f"duplicate scenario names: {names}")
        if scenario is None:
            raise ConfigError(f"pick a scenario: {names}")
        if scenario not in names:
            raise ConfigError(f"unknown scenario {scenario!r}; have {names}")
        scn, study = raw["scenarios"][names.index(scenario)], dict(raw)
    else:                                                    # frozen run
        _check_shared(raw, {"scenario"})
        _check_scenario(raw.get("scenario"))
        scn, study = raw["scenario"], None
        if scenario is not None and scenario != scn["name"]:
            raise ConfigError(f"frozen run is {scn['name']!r}, not {scenario!r}")
    if str(raw.get("stage_id", "")) != STAGE_ID:
        raise ConfigError(f"stage_id {raw.get('stage_id')!r} != expected {STAGE_ID!r}")
    bea, tim, geo, pla = raw["beam"], raw["timing"], raw["geometry"], raw["plasma"]
    res, dom, num, run = raw["reservoir"], raw["domain"], raw["numerics"], raw["run"]
    cfg = Config(
        stage_id=STAGE_ID, scenario=str(scn["name"]),
        cathode_offset=_f(scn, "cathode_offset"), i_beam=_f(scn, "i_beam"),
        phi_body=_f(scn, "phi_body"),
        launch_energy_eV=_f(scn, "launch_energy_eV"),
        rms_velocity=_f(bea, "rms_velocity"),
        flux_correction=_f(bea, "flux_correction"),
        t_supply=_f(tim, "t_supply"), t_on=_f(tim, "t_on"),
        **{k: _f(geo, k) for k in _SHARED_SCHEMA["geometry"]},
        **{k: _f(pla, k) for k in _SHARED_SCHEMA["plasma"]},
        reservoir_enabled=bool(res["enabled"]),
        reservoir_frac=_f(res, "frac"), reservoir_every=_i(res, "every"),
        rmax_requested=_f(dom, "rmax"), aspect=_f(dom, "aspect"),
        zmargin_lo=_f(dom, "zmargin_lo"), zmargin_hi=_f(dom, "zmargin_hi"),
        dx=_f(num, "dx"),
        dt_explicit=(None if num["dt"] is None else _f(num, "dt")),
        ppc=_i(num, "ppc"), ppc_beam=_i(num, "ppc_beam"),
        **{k: _f(run, k) for k in _SHARED_SCHEMA["run"]},
        gpu_arena_bytes=_i(raw["compute"], "gpu_arena_bytes"), study=study)
    cfg.validate()
    return cfg


class SteadyState:
    """The stop rule: thrust and escaping current, averaged over one window,
    both within ``tol`` of the previous window, for ``hold`` in a row."""

    def __init__(self, cfg: Config):
        self.window = cfg.steady_window
        self.tol = cfg.steady_tol
        self.need = int(math.ceil(cfg.steady_hold / cfg.steady_window - 1e-9))
        self.t_next = cfg.t_on + cfg.steady_window
        self.sums = [0.0, 0.0, 0.0]       # thrust*dt, current*dt, dt
        self.last: Optional[tuple[float, float]] = None
        self.flat = 0
        self.history: list[dict] = []

    def add(self, t: float, f_beam: float, i_escape: float, win: float) -> bool:
        """Feed one ledger row ending at ``t``; True once steady."""
        if t <= self.t_next - self.window:
            return False
        self.sums[0] += f_beam * win
        self.sums[1] += i_escape * win
        self.sums[2] += win
        if t < self.t_next:
            return self.steady
        now = (self.sums[0] / self.sums[2], self.sums[1] / self.sums[2])
        change = None
        if self.last is not None and all(x > 0.0 for x in self.last):
            change = max(abs(a / b - 1.0) for a, b in zip(now, self.last))
            self.flat = self.flat + 1 if change < self.tol else 0
        self.history.append({"t_ns": t * 1e9, "F_nN": now[0] * 1e9,
                             "I_escape_mA": now[1] * 1e3, "change": change})
        self.last, self.sums = now, [0.0, 0.0, 0.0]
        self.t_next += self.window
        return self.steady

    @property
    def steady(self) -> bool:
        return self.flat >= self.need
