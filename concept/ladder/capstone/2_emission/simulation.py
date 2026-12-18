#!/usr/bin/env python3
"""capstone.emission: the thruster's beam at a known body voltage (WarpX, RZ).

The slender can sits in the capstone plasma with its body HELD at phi_body; the
1.5 mm gun inside fires through the lid.  Measured: how much of the beam
escapes, the thrust, and the efficiency eta in F = eta*C*I*sqrt(V - phi).
Which voltage a given current needs is the collection curves' job
(collection_model/), so nothing here waits for the body to charge up.

The deck (grid, solver, two-node embedded boundary, species, reservoir,
per-step observer) is the retired floating capstone's, verbatim.  Different:

  - HELD BODY: phi_body from t = 0, the cathode drops by the supply voltage at
    t_supply.  The embedded-boundary potential is rewritten only then.
  - DIRECTED LAUNCH: the beam starts 2 cells above the cathode, with the energy
    it would have gained over those 2 cells (launch_energy_eV) as a directed
    velocity.  The potential it skips is measured every 100 steps and gated.
  - STOP AT STEADY STATE: the run ends when thrust and escaping current are
    flat (run.steady_*), or at run.t_end if they never are.

    python simulation.py --scenario chipsat          # full run
    python simulation.py --scenario chipsat --launch-pilot
        # vacuum, small box, ~1 min: prints the launch energy the field asks
        # for; put it in config.yaml and repeat until it stops changing
    python analyze.py --runs outputs/<A> outputs/<B> outputs/<C> --policy acceptance.yaml

Run ONE WarpX case at a time on a small GPU (docs/SETUP.md).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy import constants as scc

CASE_DIR = Path(__file__).resolve().parent
_pic_root = CASE_DIR  # walk up to pic_sims/ (ladder_contract, shared plumbing)
while not (_pic_root / "ladder_contract.py").is_file():
    _pic_root = _pic_root.parent
sys.path.insert(0, str(_pic_root))
sys.path.insert(0, str(CASE_DIR))             # this stage's helpers.py

import ladder_contract as lc  # noqa: E402
from helpers import (  # noqa: E402
    AMB_E, AMB_I, BEAM, Config, Geometry, SteadyState, load_config,
    thrust_nN,
)

DEFAULT_CONFIG = CASE_DIR / "config.yaml"
OUTPUTS_ROOT = CASE_DIR / "outputs"

E = scc.e
ME = scc.m_e
CC = scc.c

RANDOM_SEED = 42          # the validated capstone's seed (hardcoded there too)
RESERVOIR_SEED = 2024     # reservoir re-injection RNG (contactor value)
LOG_EVERY = 100           # CSV ledger cadence [steps]
MAX_GRID_SIZE = 1024      # single box (single-GPU)

CSV_HEADER = ("step,t,phi_body,V_cathode,I_emit,I_cathode,I_body,I_escape,"
              "I_side,I_amb_e,I_amb_i,F_beam_N,F_net_N,pct_cathode,pct_body,"
              "pct_escape,pct_inflight,beam_escape_KE_mean,dphi_launch_V\n")
PILOT_T_END = 4.0e-9      # [s] launch pilot: the beam crosses its small box in ~1.5 ns


class BeamLost(RuntimeError):
    """Nothing left the domain although the gun has been on for a while."""


def _warpx_version() -> str | None:
    try:
        from importlib.metadata import version
        return version("pywarpx")
    except Exception:  # noqa: BLE001
        return None


# ======================================================================
# held body
# ======================================================================

def _get_field(sim, name: str, level: int = 0):
    """Fetch a registered MultiFab as an indexable wrapper.

    Newer pywarpx exposes ``sim.fields.get(name, level=...)``; the 26.5 registry
    binding has no ``get``, so fall back to the classic fields-module wrappers
    (same global-index ``[...]``/``.shape`` semantics)."""
    registry = sim.fields
    get = getattr(registry, "get", None)
    if callable(get):
        return get(name, level=level)
    from pywarpx import fields as f
    if name == "phi_fp":
        return f.PhiFPWrapper(level)
    if name == "rho_fp":
        return f.RhoFPWrapper(level)
    raise KeyError(f"no wrapper fallback for MultiFab {name!r}")


class HeldBody:
    """BODY at phi_body from t = 0; CATHODE follows it, then drops by the supply
    voltage at t_supply.  The EB string is rewritten only when it changes."""

    def __init__(self, sim, geom: Geometry, cfg: Config):
        self.sim, self.geom = sim, geom
        self.phi = cfg.phi_body
        self.offset = cfg.cathode_offset
        self.t_supply = cfg.t_supply
        self._now: float | None = None

    def cathode(self, t: float) -> float:
        return self.phi + (self.offset if t >= self.t_supply else 0.0)

    def impose(self, t: float) -> None:
        v = self.cathode(t)
        if v != self._now:
            self.sim.extension.warpx.set_potential_on_eb(
                self.geom.potential_string(self.phi, v))
            self._now = v


class LaunchPlane:
    """Potential between the cathode and the plane the beam starts from,
    averaged over the emission spot (uniform flux -> area weight)."""

    def __init__(self, sim, geom: Geometry, cfg: Config):
        self.sim = sim
        r = np.arange(int(np.floor(geom.we / cfg.dx)) + 1) * cfg.dx
        # annulus around each radial node, clipped to the spot
        hi = np.minimum(r + 0.5 * cfg.dx, geom.we)
        lo = np.maximum(r - 0.5 * cfg.dx, 0.0)
        self.w = np.maximum(hi**2 - lo**2, 0.0)
        self.w /= self.w.sum()
        x = (geom.z_emit - cfg.zmin) / cfg.dx
        self.k = int(np.floor(x))
        self.fr = x - self.k

    def above_cathode(self, v_cathode: float) -> float:
        n = self.w.size
        phi = np.asarray(_get_field(self.sim, "phi_fp")[:n, self.k:self.k + 2])
        prof = (1.0 - self.fr) * phi[:, 0] + self.fr * phi[:, 1]
        return float((prof * self.w).sum()) - v_cathode


# ======================================================================
# observer (the floating capstone's, transcribed)
# ======================================================================

def _asnumpy(a):
    """Pull a pywarpx array (CuPy on GPU, NumPy on CPU) to host NumPy."""
    get = getattr(a, "get", None)
    return get() if callable(get) else np.asarray(a)


def _sum_tiles(arrs) -> float:
    return float(sum(_asnumpy(a).sum() for a in arrs)) if arrs else 0.0


class Diagnostics:
    """Observe the run, never mutate it.  Single reader of the scrape buffers;
    returns the collected ambient charge and writes the CSV ledger."""

    def __init__(self, geom: Geometry, cfg: Config, diags_dir: Path,
                 ambient: bool = True):
        from pywarpx.particle_containers import (
            ParticleBoundaryBufferWrapper, ParticleContainerWrapper)

        self.geom = geom
        self.ambient = ambient             # False in the vacuum launch pilot
        self.dt = cfg.dt
        self.m_ion = cfg.m_ion
        self.buf = ParticleBoundaryBufferWrapper()
        self.beam_pc = ParticleContainerWrapper(BEAM)
        self.W_beam_last: float | None = None
        self._acc = self._zero_acc()
        self._acc_steps = 0
        self._ke_hist: list = []           # (KE_eV, w) of beam ESCAPED via z_hi
        self.cum_emitted = 0.0             # cumulative beam fate (real weight)
        self.cum_cathode = 0.0
        self.cum_body = 0.0
        self.cum_escape = 0.0
        self._report_last_t = -1.0
        self.logf = open(diags_dir / "contactor_log.csv", "w")
        self.logf.write(CSV_HEADER)
        self.logf.flush()

    @staticmethod
    def _zero_acc() -> dict:
        # charge per electrode [C] + escaped z-momentum (F_beam) + all-EB impact
        # z-momentum (F_net), reset every LOG_EVERY
        return dict(emit=0.0, cathode=0.0, body=0.0, escape=0.0, side=0.0,
                    amb_e=0.0, amb_i=0.0,
                    pz_escape=0.0, pz_impact=0.0)

    # ---- scrape-buffer readers ----
    def _comp(self, species: str, comp: str, boundary: str = "eb"):
        """This-step scraped component at `boundary`, concatenated over tiles."""
        try:
            arrs = self.buf.get_particle_scraped_this_step(
                species, boundary, comp, 0)
        except Exception:  # noqa: BLE001  (comp/boundary may not exist)
            return np.zeros(0)
        return np.concatenate([_asnumpy(a) for a in arrs]) if arrs else np.zeros(0)

    def _scraped_rz_w(self, species: str):
        return (self._comp(species, "r"), self._comp(species, "z"),
                self._comp(species, "w"))

    def _pz_eb(self, species: str, mass: float, w_eb) -> float:
        """z-momentum of `species` absorbed on the EB this step: mass*sum(w*uz)."""
        uz = self._comp(species, "uz", "eb")
        if w_eb.size and uz.size == w_eb.size:
            return mass * float((w_eb * uz).sum())
        return 0.0

    @staticmethod
    def _ke_eV(ux, uy, uz):               # u = gamma*v (proper velocity)
        u2 = ux * ux + uy * uy + uz * uz
        g = np.sqrt(1.0 + u2 / CC**2)
        return (g - 1.0) * ME * CC**2 / E

    @staticmethod
    def _msum(w, masks, keys) -> float:
        if w.size == 0:
            return 0.0
        m = np.zeros(w.shape, dtype=bool)
        for k in keys:
            m |= masks[k]
        return float(w[m].sum())

    # ---- per-step harvest; returns the ambient charge to refill ----
    def collect(self) -> dict:
        g = self.geom

        # in-domain beam weight -> dW_beam (net created minus scraped this step)
        W_beam = _sum_tiles(self.beam_pc.get_particle_weight(0))
        if self.W_beam_last is None:
            self.W_beam_last = W_beam
        dW_beam = W_beam - self.W_beam_last
        self.W_beam_last = W_beam

        # beam EB scrapes, classified by electrode
        rb, zb, wb = self._scraped_rz_w(BEAM)
        reb = g.regions(rb, zb) if wb.size else None
        beam_cathode = self._msum(wb, reb, ("cathode",)) if reb else 0.0
        beam_body = self._msum(wb, reb, ("wall", "lid", "floor_ann")) if reb else 0.0

        # ALL ambient collected on the EB -> reservoir bank
        none = np.zeros(0)
        we_eb = self._comp(AMB_E, "w", "eb") if self.ambient else none
        wi_eb = self._comp(AMB_I, "w", "eb") if self.ambient else none
        amb_e_coll = float(we_eb.sum()) if we_eb.size else 0.0
        amb_i_coll = float(wi_eb.sum()) if wi_eb.size else 0.0

        # beam that LEFT the domain this step (ESCAPED -> thrust) + z-momentum
        w_zhi = self._comp(BEAM, "w", "z_hi")
        w_zlo = self._comp(BEAM, "w", "z_lo")
        w_xhi = self._comp(BEAM, "w", "x_hi")
        beam_escape = float(w_zhi.sum() + w_zlo.sum() + w_xhi.sum())
        uz_zhi = self._comp(BEAM, "uz", "z_hi")
        uz_xhi = self._comp(BEAM, "uz", "x_hi")
        pz_escape = ME * (float((w_zhi * uz_zhi).sum())
                          if w_zhi.size and uz_zhi.size == w_zhi.size else 0.0)
        pz_escape += ME * (float((w_xhi * uz_xhi).sum())
                           if w_xhi.size and uz_xhi.size == w_xhi.size else 0.0)

        # F_net: z-momentum of ALL species absorbed on the craft's EB surfaces
        pz_impact = self._pz_eb(BEAM, ME, wb)
        if self.ambient:
            pz_impact += (self._pz_eb(AMB_E, ME, we_eb)
                          + self._pz_eb(AMB_I, self.m_ion, wi_eb))

        # cumulative beam fate since gun-on
        emitted = dW_beam + beam_cathode + beam_body + beam_escape
        self.cum_emitted += emitted
        self.cum_cathode += beam_cathode
        self.cum_body += beam_body
        self.cum_escape += beam_escape

        # averaged-log accumulators
        self._acc["emit"] += E * emitted
        self._acc["side"] += E * float(w_xhi.sum())
        self._acc["cathode"] += E * beam_cathode
        self._acc["body"] += E * beam_body
        self._acc["escape"] += E * beam_escape
        self._acc["amb_e"] += E * amb_e_coll
        self._acc["amb_i"] += E * amb_i_coll
        self._acc["pz_escape"] += pz_escape
        self._acc["pz_impact"] += pz_impact
        self._acc_steps += 1

        # exhaust KE spectrum of the escaped beam (mean exhaust energy)
        if w_zhi.size:
            ux = self._comp(BEAM, "ux", "z_hi")
            uy = self._comp(BEAM, "uy", "z_hi")
            if ux.size == w_zhi.size and uy.size == w_zhi.size:
                self._ke_hist.append((self._ke_eV(ux, uy, uz_zhi), w_zhi))

        return dict(amb_e_coll=amb_e_coll, amb_i_coll=amb_i_coll)

    # ---- averaged CSV row every LOG_EVERY steps ----
    def due(self) -> bool:
        return self._acc_steps >= LOG_EVERY

    def log(self, step_count: int, phi_body: float, v_cathode: float,
            dphi_launch: float) -> dict | None:
        """Write one averaged row and return what the stop rule needs.  Also
        called for the last, partial window, so the ledger covers every step
        (the charge-consistency gate compares it against the openPMD dumps)."""
        if self._acc_steps == 0:
            return None
        win = self._acc_steps * self.dt
        t = step_count * self.dt
        ke_mean = np.nan
        if self._ke_hist:
            kes = np.concatenate([k for k, _ in self._ke_hist])
            wts = np.concatenate([w for _, w in self._ke_hist])
            ke_mean = float(np.average(kes, weights=wts)) if wts.sum() > 0 else np.nan
        a = self._acc
        ce = self.cum_emitted
        pct_cathode = 100.0 * self.cum_cathode / ce if ce > 0 else 0.0
        pct_body = 100.0 * self.cum_body / ce if ce > 0 else 0.0
        pct_escape = 100.0 * self.cum_escape / ce if ce > 0 else 0.0
        pct_inflight = max(0.0, 100.0 - pct_cathode - pct_body - pct_escape)
        f_beam = a["pz_escape"] / win     # N (directed-beam thrust)
        f_net = a["pz_impact"] / win      # N (all-EB impact momentum on craft)
        self.logf.write(
            f"{step_count},{t:.6e},{phi_body:.6e},{v_cathode:.6e},{a['emit']/win:.6e},"
            f"{a['cathode']/win:.6e},{a['body']/win:.6e},{a['escape']/win:.6e},"
            f"{a['side']/win:.6e},"
            f"{a['amb_e']/win:.6e},{a['amb_i']/win:.6e},{f_beam:.6e},{f_net:.6e},"
            f"{pct_cathode:.4f},{pct_body:.4f},{pct_escape:.4f},{pct_inflight:.4f},"
            f"{ke_mean:.6e},{dphi_launch:.6e}\n")
        self.logf.flush()
        if ce > 0 and (t - self._report_last_t) >= 10e-9:
            self._report_last_t = t
            print(f"[fate t={t*1e9:7.1f} ns] body={phi_body:+.1f}V "
                  f"cath={v_cathode:+.0f}V | ESCAPE={pct_escape:5.1f}% "
                  f"body={pct_body:5.1f}% cathode={pct_cathode:4.1f}% "
                  f"inflight={pct_inflight:4.1f}% | F_beam={f_beam*1e9:+.3f} nN "
                  f"F_net={f_net*1e9:+.3f} nN exhaustKE={ke_mean:.1f} eV",
                  flush=True)
        row = dict(t=t, win=win, F=f_beam, I_escape=a["escape"] / win,
                   I_emit=a["emit"] / win, I_cathode=a["cathode"] / win, KE=ke_mean,
                   dphi=dphi_launch)
        self._acc = self._zero_acc()
        self._acc_steps = 0
        self._ke_hist = []
        return row

    def close(self) -> None:
        if self.logf is not None:
            self.logf.close()
            self.logf = None


# ======================================================================
# reservoir (the floating capstone's, transcribed)
# ======================================================================

class Reservoir:
    """The infinite-ionosphere refill: bank every EB-collected ambient particle
    and re-inject it as a fresh Maxwellian at n_inf into the outer radial shell.
    Without it the body would drain the finite domain."""

    def __init__(self, geom: Geometry, cfg: Config):
        self.enabled = cfg.reservoir_enabled
        self.every = cfg.reservoir_every
        dx = geom.dx
        self.R_res = cfg.R_res
        self.r_hi = cfg.rmax - 2.0 * dx
        self.z_lo = cfg.zmin + 2.0 * dx
        self.z_hi = cfg.zmax - 2.0 * dx
        self.vth_e = cfg.vth_e
        self.vth_i = cfg.vth_i
        self._res_e = 0.0
        self._res_i = 0.0
        self.n_injected = 0
        # reference macro-weight so we inject a sensible macroparticle count
        r_mid = 0.5 * (self.R_res + cfg.rmax)
        self.w_ref = cfg.n0 * (2.0 * np.pi * r_mid * dx * dx) / cfg.ppc
        self.rng = np.random.default_rng(RESERVOIR_SEED)
        self.pc_e = None   # wrappers exist only once species are added
        self.pc_i = None

    def _wrappers(self):
        if self.pc_e is None:
            from pywarpx.particle_containers import ParticleContainerWrapper
            self.pc_e = ParticleContainerWrapper(AMB_E)
            self.pc_i = ParticleContainerWrapper(AMB_I)
        return self.pc_e, self.pc_i

    def bank(self, amb_e_coll: float, amb_i_coll: float) -> None:
        if not self.enabled:
            return
        self._res_e += amb_e_coll
        self._res_i += amb_i_coll

    def maybe_inject(self, step_count: int) -> None:
        if self.enabled and step_count % self.every == 0:
            self._inject()

    def _inject(self) -> None:
        """Spend the banked weight into the outer shell (RZ r-weighted radii
        keep the injected density uniform in area)."""
        pc_e, pc_i = self._wrappers()
        for pc, W, vth in ((pc_e, self._res_e, self.vth_e),
                           (pc_i, self._res_i, self.vth_i)):
            if W <= 0.0:
                continue
            N = int(min(max(round(W / self.w_ref), 50), 20000))
            w_each = W / N
            u = self.rng.random(N)
            r = np.sqrt(self.R_res**2 + u * (self.r_hi**2 - self.R_res**2))
            th = self.rng.random(N) * 2.0 * np.pi
            x = r * np.cos(th)
            y = r * np.sin(th)
            z = self.z_lo + self.rng.random(N) * (self.z_hi - self.z_lo)
            ux = self.rng.normal(0.0, vth, N)
            uy = self.rng.normal(0.0, vth, N)
            uz = self.rng.normal(0.0, vth, N)
            pc.add_particles(x=x, y=y, z=z, ux=ux, uy=uy, uz=uz,
                             w=np.full(N, w_each), unique_particles=False)
            self.n_injected += N
        self._res_e = 0.0
        self._res_i = 0.0


# ======================================================================
# deck assembly
# ======================================================================

def build_species(cfg: Config, geom: Geometry, grid, ambient: bool = True):
    """Return (species_list, layouts_list): the gated beam + two ambient species
    (bulk fill at t=0 plus one-sided Maxwellian influx from the three open faces,
    flux-layout macroweight nu-matched to the bulk's)."""
    from pywarpx import picmi

    rms = cfg.rms_velocity
    beam_flux = picmi.AnalyticFluxDistribution(
        flux=f"flux0*(sqrt(x*x+y*y)<we)*(t>{cfg.t_on:.10g})",
        flux_normal_axis="z", surface_flux_position=geom.z_emit,
        flux_direction=+1, gaussian_flux_momentum_distribution=True,
        rms_velocity=[rms, rms, rms],
        directed_velocity=[0.0, 0.0, cfg.v_launch],
        flux0=cfg.flux0_used, we=geom.we)
    beam = picmi.Species(
        name=BEAM, particle_type="electron", initial_distribution=beam_flux,
        warpx_save_particles_at_zlo=1, warpx_save_particles_at_zhi=1,
        warpx_save_particles_at_xhi=1, warpx_save_particles_at_eb=1)
    beam_layout = picmi.PseudoRandomLayout(
        n_macroparticles_per_cell=cfg.ppc_beam, grid=grid)
    if not ambient:
        return [beam], [beam_layout], beam

    def make_ambient(name, vth, flux, kw):
        bulk = picmi.UniformDistribution(
            density=cfg.n0, rms_velocity=[vth, vth, vth])
        flux_r = picmi.UniformFluxDistribution(
            flux=flux, surface_flux_position=cfg.rmax, flux_normal_axis="r",
            flux_direction=-1, gaussian_flux_momentum_distribution=True,
            rms_velocity=[vth, vth, vth])
        flux_zhi = picmi.UniformFluxDistribution(
            flux=flux, surface_flux_position=cfg.zmax, flux_normal_axis="z",
            flux_direction=-1, gaussian_flux_momentum_distribution=True,
            rms_velocity=[vth, vth, vth])
        flux_zlo = picmi.UniformFluxDistribution(
            flux=flux, surface_flux_position=cfg.zmin, flux_normal_axis="z",
            flux_direction=+1, gaussian_flux_momentum_distribution=True,
            rms_velocity=[vth, vth, vth])
        return picmi.Species(
            name=name, initial_distribution=[bulk, flux_r, flux_zhi, flux_zlo],
            warpx_save_particles_at_zlo=1, warpx_save_particles_at_zhi=1,
            warpx_save_particles_at_xhi=1, warpx_save_particles_at_eb=1, **kw)

    amb_e = make_ambient(AMB_E, cfg.vth_e, cfg.flux_e,
                         dict(particle_type="electron"))
    amb_i = make_ambient(AMB_I, cfg.vth_i, cfg.flux_i,
                         dict(charge=E, mass=cfg.m_ion))

    bulk_layout = picmi.PseudoRandomLayout(
        n_macroparticles_per_cell=cfg.ppc, grid=grid)

    def flux_layout(flux):
        nu = flux * cfg.dt * cfg.ppc / (cfg.n0 * cfg.dx)
        return picmi.PseudoRandomLayout(n_macroparticles_per_cell=nu, grid=grid)

    species = [beam, amb_e, amb_i]
    layouts = [beam_layout,
               [bulk_layout] + [flux_layout(cfg.flux_e)] * 3,
               [bulk_layout] + [flux_layout(cfg.flux_i)] * 3]
    return species, layouts, beam


def build_simulation(cfg: Config, geom: Geometry, diags_dir: Path,
                     pilot: bool = False):
    """Assemble and return the PICMI Simulation (WarpX is not stepped here)."""
    from pywarpx import amrex as amrex_params
    from pywarpx import picmi

    amrex_params.the_arena_init_size = cfg.gpu_arena_bytes

    grid = picmi.CylindricalGrid(
        number_of_cells=[cfg.nr, cfg.nz], n_azimuthal_modes=1,
        lower_bound=[0.0, cfg.zmin], upper_bound=[cfg.rmax, cfg.zmax],
        lower_boundary_conditions=["none", "dirichlet"],
        upper_boundary_conditions=["dirichlet", "dirichlet"],
        lower_boundary_conditions_particles=["none", "absorbing"],
        upper_boundary_conditions_particles=["absorbing", "absorbing"],
        warpx_max_grid_size=MAX_GRID_SIZE)
    solver = picmi.ElectrostaticSolver(
        # 1e-5 takes half the time of 1e-6 and moves the potential by at most
        # 2.4 mV (chipsat, 400 steps with plasma, same seed).
        grid=grid, method="Multigrid", required_precision=1e-5,
        # In vacuum the field stops changing and a relative criterion can no
        # longer be met (as in capstone.two_node_laplace).
        warpx_absolute_tolerance=1.0e-2 if pilot else 0.0,
        maximum_iterations=500, warpx_self_fields_verbosity=0)
    embedded_boundary = picmi.EmbeddedBoundary(
        implicit_function=geom.implicit_function(), potential=cfg.phi_body)

    species, layouts, beam = build_species(cfg, geom, grid, ambient=not pilot)

    sim = picmi.Simulation(
        solver=solver, time_step_size=cfg.dt, max_steps=cfg.max_steps,
        particle_shape=1, warpx_embedded_boundary=embedded_boundary,
        warpx_random_seed=RANDOM_SEED,
        warpx_used_inputs_file=str(diags_dir / "used_inputs.txt"))

    for sp, layout in zip(species, layouts):
        sim.add_species(sp, layout=layout)
    if pilot:
        return sim                       # the CSV ledger is all a pilot needs

    rho_list = ["Er", "Ez", "phi", "rho",
                "rho_beam_electrons", "rho_ambient_electrons",
                "rho_ambient_ions"]
    sim.add_diagnostic(picmi.FieldDiagnostic(
        name="fields", grid=grid, period=cfg.diag_period, data_list=rho_list,
        warpx_format="openpmd", warpx_openpmd_backend="h5",
        write_dir=str(diags_dir)))
    sim.add_diagnostic(picmi.ParticleDiagnostic(
        name="particles", period=cfg.diag_period, species=[beam],
        data_list=["position", "momentum", "weighting"],
        warpx_format="openpmd", warpx_openpmd_backend="h5",
        write_dir=str(diags_dir)))
    sim.add_diagnostic(picmi.ParticleBoundaryScrapingDiagnostic(
        name="scrape", period=cfg.scrape_period, species=species,
        warpx_format="openpmd", warpx_openpmd_backend="h5",
        warpx_dump_last_timestep=True, write_dir=str(diags_dir)))
    # ParticleNumber heartbeat at the CSV cadence (observer-side addition;
    # gives in-domain weights for budget cross-checks).
    sim.add_diagnostic(picmi.ReducedDiagnostic(
        diag_type="ParticleNumber", name="particle_number", period=LOG_EVERY,
        path=f"{diags_dir / 'reducedfiles'}/"))
    return sim


# ======================================================================
# per-step orchestration
# ======================================================================

class Coordinator:
    def __init__(self, cfg: Config, body: HeldBody, plane: LaunchPlane,
                 diag: Diagnostics, res: Reservoir | None):
        self.cfg, self.body, self.plane = cfg, body, plane
        self.diag, self.res = diag, res
        self.rule = SteadyState(cfg)
        self.rows: list[dict] = []        # ledger rows since gun-on
        self.step_count = 0
        self.ready = False

    def on_init_esolve(self) -> None:
        self.body.impose(0.0)
        self.ready = True

    def on_esolve(self) -> None:
        if not self.ready:
            return
        self.step_count += 1
        terms = self.diag.collect()
        if self.res is not None:
            self.res.bank(terms["amb_e_coll"], terms["amb_i_coll"])
            self.res.maybe_inject(self.step_count)
        if self.diag.due():               # phi is this step's fresh solution
            self.log()
        self.body.impose(self.step_count * self.cfg.dt)

    def log(self) -> None:
        t = self.step_count * self.cfg.dt
        v = self.body._now
        row = self.diag.log(self.step_count, self.body.phi, v,
                            self.plane.above_cathode(v))
        if row is not None and t > self.cfg.t_on:
            self.rows.append(row)
            self.rule.add(t, row["F"], row["I_escape"], row["win"])


# ======================================================================
# main
# ======================================================================

def observed_final_iteration(run: lc.Run) -> int | None:
    """Largest iteration actually written to the field diagnostic on disk."""
    iters = []
    for p in (run.diags_dir / "fields").glob("*.h5"):
        m = re.findall(r"\d+", p.stem)
        if m:
            iters.append(int(m[-1]))
    return max(iters) if iters else None


def banner(cfg: Config, geom: Geometry, where, what: str) -> None:
    print("=" * 78)
    print(f"EMISSION [{cfg.scenario}] {cfg.stage_id}  ({what})")
    print(f"  plasma: ne={cfg.n0:.3e} m^-3  kTe={cfg.kTe_eV*1e3:.1f} meV  "
          f"mi={cfg.ion_mass_me:.0f} me  lambda_D={cfg.lamD*1e3:.3f} mm  "
          f"wpe*dt={cfg.wpe*cfg.dt:.2e}")
    print(f"  gun: V={cfg.V_GAP:.0f} V  I={cfg.i_beam*1e3:.3f} mA "
          f"({100*cfg.gun_load:.0f}% of the gun's limit)  launch energy "
          f"{cfg.launch_energy_eV:.2f} eV  supply on {cfg.t_supply*1e9:.0f} ns, "
          f"gun on {cfg.t_on*1e9:.0f} ns")
    print(f"  body held at {cfg.phi_body:+.1f} V; equation with eta = 1: "
          f"{cfg.f_ideal_nN:.2f} nN")
    print("  geometry: " + geom.describe())
    print(f"  grid: r in [0,{cfg.rmax*1e3:.2f}] mm  z in [{cfg.zmin*1e3:.2f},"
          f"{cfg.zmax*1e3:.2f}] mm  {cfg.nr}x{cfg.nz}  dx={cfg.dx*1e3:.3f} mm")
    print(f"  dt={cfg.dt:.3e} s  steps<={cfg.max_steps}  "
          f"limit={cfg.max_steps*cfg.dt*1e9:.0f} ns  CFL={cfg.cfl:.2f}")
    print(f"  output: {where}")
    print("=" * 78)
    sys.stdout.flush()


def assemble(cfg: Config, geom: Geometry, diags_dir: Path, pilot: bool):
    """Build the simulation and hook the coordinator into it."""
    from pywarpx.callbacks import installafterEsolve, installafterInitEsolve

    sim = build_simulation(cfg, geom, diags_dir, pilot=pilot)
    diag = Diagnostics(geom, cfg, diags_dir, ambient=not pilot)
    coord = Coordinator(cfg, HeldBody(sim, geom, cfg), LaunchPlane(sim, geom, cfg),
                        diag, None if pilot else Reservoir(geom, cfg))
    installafterInitEsolve(coord.on_init_esolve)
    installafterEsolve(coord.on_esolve)
    return sim, coord


def launch_pilot(cfg: Config) -> int:
    """Beam in vacuum: which launch energy does the field ask for?

    A small box is enough: the launch plane sits inside the can, behind the
    lid, and sees 0.1 % of what happens outside."""
    cfg = dataclasses.replace(cfg, t_supply=0.0, t_on=0.1e-9, rmax_requested=15.0e-3,
                              aspect=0.0, zmargin_lo=5.0e-3, zmargin_hi=10.0e-3)
    geom = cfg.geometry()
    with tempfile.TemporaryDirectory() as tmp:
        banner(cfg, geom, "(none)", "RZ, vacuum, launch pilot")
        sim, coord = assemble(cfg, geom, Path(tmp), pilot=True)
        sim.step(int(math.ceil(PILOT_T_END / cfg.dt)))
        coord.diag.close()
    rows = coord.rows[len(coord.rows) // 2:]

    def mean(k):
        return float(np.mean([r[k] for r in rows]))
    print("LAUNCH_PILOT=" + json.dumps({
        "scenario": cfg.scenario, "launch_energy_used_eV": cfg.launch_energy_eV,
        "skipped_potential_V": round(mean("dphi"), 3),
        "I_emit_mA": mean("I_emit") * 1e3,
        "escape": mean("I_escape") / mean("I_emit"),
        "cathode_return": mean("I_cathode") / mean("I_emit")}), flush=True)
    return 0


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="thruster emission PIC run")
    ap.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    ap.add_argument("--outputs-dir", type=Path, default=OUTPUTS_ROOT,
                    help="directory under which outputs/<run-id>/ is created")
    ap.add_argument("--scenario", default=None, help="scenario name")
    ap.add_argument("--launch-pilot", action="store_true",
                    help="vacuum, ~1 min: measure the launch energy and exit")
    ap.add_argument("--max-steps", type=int, default=None,
                    help="smoke test only: stop here; the run is marked FAILED")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    cfg = load_config(args.config, scenario=args.scenario)
    if args.launch_pilot:
        return launch_pilot(cfg)
    geom = cfg.geometry()

    # The final iteration is not known in advance (the run stops when steady):
    # stop.json says why and where it stopped, and is a required artifact.
    run = lc.begin_run(
        run_root=args.outputs_dir, stage_id=cfg.stage_id, scenario=cfg.scenario,
        config=cfg.effective_config(), study_config=cfg.study,
        random_seed=RANDOM_SEED,
        source_files=[CASE_DIR / "simulation.py", CASE_DIR / "helpers.py"],
        provenance={"warpx_version": _warpx_version()})
    print(f"RUN_ID={run.run_id}", flush=True)
    banner(cfg, geom, run.dir, "RZ, ES, body held")

    try:
        sim, coord = assemble(cfg, geom, run.diags_dir, pilot=False)
        done, steady = 0, False
        # One dump interval at a time, so any stop lands on a dump.
        while done < cfg.max_steps and not steady:
            chunk = cfg.diag_period
            if args.max_steps is not None:
                chunk = min(chunk, args.max_steps - done)
            sim.step(chunk)
            done += chunk
            if coord.step_count != sim.extension.warpx.getistep(0):
                raise RuntimeError("coordinator and WarpX disagree on the step")
            if args.max_steps is not None and done >= args.max_steps:
                raise RuntimeError(f"smoke test: stopped at step {done} as asked")
            steady = coord.rule.steady
            h = coord.rule.history
            if len(h) >= 2 and h[-1]["I_escape_mA"] <= 0.0:
                raise BeamLost("no beam leaves the domain")
        coord.log()                       # flush the last, partial ledger row
        coord.diag.close()
        lc.write_json_atomic(run.diags_dir / "stop.json", {
            "reason": "steady" if steady else "time_limit", "iteration": done,
            "t_ns": done * cfg.dt * 1e9, "windows": coord.rule.history})
        observed = observed_final_iteration(run)
        if observed != done:
            raise RuntimeError(f"last field dump is {observed}, stopped at {done}")
        lc.complete_run(
            run,
            expected_artifacts=["fields/*.h5", "contactor_log.csv", "stop.json",
                                "reducedfiles/*.txt"],
            observed_final_iteration=observed)
    except BaseException as exc:  # noqa: BLE001 -- record then re-raise
        lc.fail_run(run, exc)
        raise
    print(f"done: {cfg.scenario} {done} steps "
          f"({'steady' if steady else 'time limit'}) -> {run.dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
