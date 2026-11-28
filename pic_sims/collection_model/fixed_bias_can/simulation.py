#!/usr/bin/env python3
"""collection.fixed_bias_can: a closed conducting cylinder at fixed positive
bias in the capstone plasma row (WarpX, electrostatic RZ).

The complete PIC model for this stage:

* the body is an embedded-boundary conductor, min(a - r, h - |z|) > 0, held at
  a fixed bias against 0 V outer walls;
* the ambient plasma is a bulk Maxwellian fill at t = 0 (``initial_fill:
  bulk``, the default) or nothing (``empty``), plus one-sided
  Maxwellian flux injection from the open faces (r = r_max, and z = +-z_half;
  with ``mirror`` only z = z_half, and z = 0 is a Neumann/specular symmetry
  plane);
* there is no reservoir and no recycling, so the domain must be sized for
  supply (helpers.py, ``size_domains.py``);
* a Python ledger reads the particle boundary buffers every
  ``ledger_period`` steps -- charge collected by the body and charge lost
  through each open face, per species -- then clears them.  This replaces the
  openPMD scrape dumps (tens of GB at these currents) with a small CSV;
* at every field frame a census counts electrons with total energy
  E = KE - e*phi < 0.  Every injected electron starts with E >= 0 at the
  phi = 0 wall.  A bulk-filled electron does not: it is loaded with the body
  already biased, so one inside the future sheath starts bound.  With
  ``initial_fill: empty`` a bound electron can only come from the transient.

    python simulation.py [--config config.yaml] [--scenario NAME]
    python analyze.py --run outputs/<run-id>
"""

from __future__ import annotations

import argparse
import re
import sys
import time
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
from helpers import (ELECTRONS, IONS, Config, body_implicit_function,  # noqa: E402
                     load_config, load_study_raw)

DEFAULT_CONFIG = CASE_DIR / "config.yaml"
OUTPUTS_ROOT = CASE_DIR / "outputs"


def _warpx_version() -> str | None:
    try:
        from importlib.metadata import version
        return version("pywarpx")
    except Exception:  # noqa: BLE001
        return None


def _asnumpy(a):
    """Pull a pywarpx array (CuPy on GPU, NumPy on CPU) to host NumPy."""
    get = getattr(a, "get", None)
    return get() if callable(get) else np.asarray(a)


def build_simulation(cfg: Config, run: lc.Run, epoch: dict | None = None):
    """Assemble and return the PICMI Simulation (WarpX is not stepped here).

    ``epoch`` (pause/resume chains only) carries ``seed``, ``end``,
    ``epoch_steps`` and ``restart`` (a parent checkpoint directory or None).
    Without it the deck is exactly the single-run deck."""
    from pywarpx import amrex as amrex_params
    from pywarpx import picmi

    amrex_params.the_arena_init_size = cfg.gpu_arena_bytes

    grid = picmi.CylindricalGrid(
        number_of_cells=[cfg.n_r, cfg.n_z],
        n_azimuthal_modes=1,
        lower_bound=[0.0, cfg.z_lo],
        upper_bound=[cfg.r_max, cfg.z_half],
        lower_boundary_conditions=["none", "neumann" if cfg.mirror else "dirichlet"],
        upper_boundary_conditions=["dirichlet", "dirichlet"],
        lower_boundary_conditions_particles=[
            "none", "reflecting" if cfg.mirror else "absorbing"],
        upper_boundary_conditions_particles=["absorbing", "absorbing"],
        warpx_max_grid_size=1024,
    )

    solver = picmi.ElectrostaticSolver(
        grid=grid,
        method="Multigrid",
        required_precision=1.0e-6,
        warpx_absolute_tolerance=1.0e-5,
        maximum_iterations=500,
        warpx_self_fields_verbosity=0,
    )

    embedded_boundary = picmi.EmbeddedBoundary(
        implicit_function=body_implicit_function(cfg.body_radius,
                                                 cfg.body_half_length),
        potential=cfg.bias,
    )

    # Bulk fill (unless initial_fill is "empty") + one-sided Maxwellian influx.
    # Flux macroweight matches the bulk's: nu = flux*dt*ppc/(n0*d)
    # macroparticles per surface cell per step.
    bulk = cfg.initial_fill == "bulk"

    def make_species(name, vth, flux, kw):
        dists = ([picmi.UniformDistribution(density=cfg.n0,
                                            rms_velocity=[vth, vth, vth])]
                 if bulk else [])
        dists.append(picmi.UniformFluxDistribution(
            flux=flux, surface_flux_position=cfg.r_max,
            flux_normal_axis="r", flux_direction=-1,
            gaussian_flux_momentum_distribution=True,
            rms_velocity=[vth, vth, vth]))
        dists.append(picmi.UniformFluxDistribution(
            flux=flux, surface_flux_position=cfg.z_half,
            flux_normal_axis="z", flux_direction=-1,
            gaussian_flux_momentum_distribution=True,
            rms_velocity=[vth, vth, vth]))
        if not cfg.mirror:
            dists.append(picmi.UniformFluxDistribution(
                flux=flux, surface_flux_position=-cfg.z_half,
                flux_normal_axis="z", flux_direction=+1,
                gaussian_flux_momentum_distribution=True,
                rms_velocity=[vth, vth, vth]))
        save = dict(warpx_save_particles_at_eb=1,
                    warpx_save_particles_at_xhi=1,
                    warpx_save_particles_at_zhi=1)
        if not cfg.mirror:
            save["warpx_save_particles_at_zlo"] = 1
        return picmi.Species(name=name, initial_distribution=dists,
                             **save, **kw), len(dists) - int(bulk)

    electrons, n_faces = make_species(ELECTRONS, cfg.vth_e, cfg.flux_e,
                                      kw=dict(particle_type="electron"))
    ions, _ = make_species(IONS, cfg.vth_i, cfg.flux_i,
                           kw=dict(charge=scc.e, mass=cfg.m_ion))

    sim_kw = {}
    if epoch is not None:
        # WarpX's own signal handling: stop at the end of the current step and
        # flush every dump_last_timestep diagnostic (the checkpoint included).
        sim_kw = dict(warpx_break_signals=["INT", "TERM", "HUP"])
        if epoch["restart"] is not None:
            sim_kw["warpx_amr_restart"] = str(epoch["restart"])
    if cfg.ee_coulomb_log is not None:
        # Controlled e-e scattering (Trapping test): pairwise Coulomb
        # collisions with a fixed, boosted Coulomb log, run every ee_ndt steps.
        sim_kw["warpx_collisions"] = [picmi.CoulombCollisions(
            name="ee", species=[electrons, electrons],
            CoulombLog=cfg.ee_coulomb_log, ndt_supercycle=cfg.ee_ndt)]
        if cfg.ee_correct_energy:
            # RZ macroparticle weights differ, so a binary collision conserves
            # energy and momentum only on average; this restores them per cell
            # (WarpX collisions.correct_energy_momentum, Angus et al. 2025).
            from pywarpx import collisions as warpx_collisions
            warpx_collisions.correct_energy_momentum = 1
    sim = picmi.Simulation(
        solver=solver,
        time_step_size=cfg.dt,
        max_steps=(cfg.max_steps if epoch is None else epoch["end"]),
        particle_shape=1,
        verbose=0,                 # no per-step banner (the deck prints progress)
        warpx_embedded_boundary=embedded_boundary,
        warpx_random_seed=(cfg.random_seed if epoch is None else epoch["seed"]),
        warpx_used_inputs_file=str(run.diags_dir / "used_inputs.txt"),
        **sim_kw,
    )

    bulk_layout = picmi.PseudoRandomLayout(
        n_macroparticles_per_cell=cfg.ppc, grid=grid)

    def flux_layout(flux):
        nu = flux * cfg.dt * cfg.ppc / (cfg.n0 * cfg.cell)
        return picmi.PseudoRandomLayout(n_macroparticles_per_cell=nu, grid=grid)

    head = [bulk_layout] if bulk else []
    sim.add_species(electrons, layout=head + [flux_layout(cfg.flux_e)] * n_faces)
    sim.add_species(ions, layout=head + [flux_layout(cfg.flux_i)] * n_faces)

    sim.add_diagnostic(picmi.FieldDiagnostic(
        name="fields", grid=grid, period=cfg.field_period,
        data_list=["phi", "rho_electrons", "rho_ions"],
        warpx_format="openpmd", warpx_openpmd_backend="h5",
        write_dir=str(run.diags_dir)))
    # The bias switch-on rings the whole box at ~omega_pe (2*pi/omega_pe ~
    # 87 ns, barely damped at k*lambda_D ~ 0.04), so single snapshots alias
    # it.  Each fields_avg frame is the mean over its whole output period;
    # the analysis reads these.
    sim.add_diagnostic(picmi.TimeAveragedFieldDiagnostic(
        name="fields_avg", grid=grid, period=cfg.field_period,
        data_list=["phi", "rho_electrons", "rho_ions"],
        warpx_time_average_mode="dynamic_start",
        warpx_average_period_steps=cfg.field_period - 1,   # must start after step 0
        warpx_format="openpmd", warpx_openpmd_backend="h5",
        write_dir=str(run.diags_dir)))
    sim.add_diagnostic(picmi.ReducedDiagnostic(
        diag_type="ParticleNumber", name="particle_number",
        period=cfg.ledger_period,
        path=f"{run.diags_dir / 'reducedfiles'}/"))
    if epoch is not None:
        # written at the epoch end (period) and at a pause (dump_last_timestep)
        sim.add_diagnostic(picmi.Checkpoint(
            name="chk", period=epoch["epoch_steps"], write_dir=str(run.diags_dir),
            warpx_file_min_digits=8))
    return sim


# ======================================================================
# observers (read-only: they never change the physics)
# ======================================================================

class PhiTracker:
    """Reads the nodal potential at every ledger read.  Keeps a running
    window of the last ``field_period`` worth of reads (the census evaluates
    electron energies against this time-averaged potential, which removes
    the omega_pe ringing) and samples two fixed probe points."""

    def __init__(self, cfg: Config):
        from collections import deque
        self.cfg = cfg
        self.hist: deque = deque(maxlen=max(1, cfg.field_period // cfg.ledger_period))
        # probes on the midplane z = 0 (valid for full and mirror domains)
        self.j0 = int(round((0.0 - cfg.z_lo) / cfg.d_z))
        self.i_far = int(round(0.5 * cfg.n_r))
        self.i_near = min(cfg.n_r, int(round((cfg.body_radius + 2 * cfg.debye) / cfg.d_r)))

    def update(self) -> np.ndarray:
        from pywarpx import fields
        phi = np.squeeze(np.asarray(fields.PhiFPWrapper(0)[...]))
        if phi.shape != (self.cfg.n_r + 1, self.cfg.n_z + 1):
            raise RuntimeError(f"phi shape {phi.shape} != nodal grid "
                               f"{(self.cfg.n_r + 1, self.cfg.n_z + 1)}")
        self.hist.append(phi)
        self.last = phi
        return phi

    def probes(self) -> dict[str, float]:
        return {"phi_far_V": float(self.last[self.i_far, self.j0]),
                "phi_near_V": float(self.last[self.i_near, self.j0])}

    def mean(self) -> np.ndarray:
        return np.mean(np.stack(self.hist), axis=0)


class Ledger:
    """Charge leaving the plasma, per species and boundary, every
    ``ledger_period`` steps.  Values are summed macroparticle weights
    (physical particles) since the previous read; the buffers are then
    cleared, so each row is one interval.  Two potential probes ride along."""

    PROBES = ("phi_far_V", "phi_near_V")

    def __init__(self, cfg: Config, diags_dir: Path):
        from pywarpx.particle_containers import ParticleBoundaryBufferWrapper
        self.cfg = cfg
        self.buf = ParticleBoundaryBufferWrapper()
        self.boundaries = ["eb", "x_hi", "z_hi"] + ([] if cfg.mirror else ["z_lo"])
        self.cols = [f"{sp}_{b}" for sp in (ELECTRONS, IONS) for b in self.boundaries]
        self.fh = open(diags_dir / "ledger.csv", "w")
        self.fh.write("step,t_s," + ",".join(self.cols + list(self.PROBES)) + "\n")
        self.fh.flush()
        self.last_step = 0
        self.last_row: dict[str, float] = {}

    def _weight(self, species: str, boundary: str) -> float:
        try:
            arrs = self.buf.get_particle_boundary_buffer(species, boundary, "w", 0)
        except Exception:  # noqa: BLE001  (an empty container may not exist yet)
            return 0.0
        return float(sum(_asnumpy(a).sum() for a in arrs)) if arrs else 0.0

    def read(self, step: int, probes: dict[str, float]) -> None:
        row = {c: 0.0 for c in self.cols}
        for sp in (ELECTRONS, IONS):
            for b in self.boundaries:
                row[f"{sp}_{b}"] = self._weight(sp, b)
        self.buf.clear_buffer()
        self.fh.write(f"{step},{step * self.cfg.dt:.9e},"
                      + ",".join(f"{row[c]:.9e}" for c in self.cols) + ","
                      + ",".join(f"{probes[p]:.6e}" for p in self.PROBES) + "\n")
        self.fh.flush()
        self.last_row = row
        self.last_step = step

    def close(self) -> None:
        self.fh.close()


class Census:
    """Bound-electron census at each field frame: weight of electrons with
    E = KE - e*phi < 0, overall and inside the sheath (phi > kTe/e).  The
    primary columns use the potential averaged over the last field period
    (PhiTracker); ``w_bound_inst`` uses the instantaneous potential."""

    HEADER = ("step,t_s,w_total,w_bound,w_sheath,w_bound_sheath,"
              "mean_E_bound_eV,w_bound_inst,n_macro\n")

    def __init__(self, cfg: Config, diags_dir: Path):
        from pywarpx.particle_containers import ParticleContainerWrapper
        self.cfg = cfg
        self.pc = ParticleContainerWrapper(ELECTRONS)
        self.fh = open(diags_dir / "census.csv", "w")
        self.fh.write(self.HEADER)
        self.fh.flush()

    def _cat(self, arrs) -> np.ndarray:
        return np.concatenate([_asnumpy(a) for a in arrs]) if arrs else np.zeros(0)

    def take(self, step: int, phi_avg: np.ndarray, phi_inst: np.ndarray) -> None:
        cfg = self.cfg
        # RZ stores the radius as component "r" (the 26.5 get_particle_r
        # wrapper still asks for "x"), so read components by name.
        def comp(name):
            return self._cat(self.pc.get_particle_real_arrays(name, 0, copy_to_host=True))
        r, z, w = comp("r"), comp("z"), comp("w")
        ke = 0.5 * scc.m_e * (comp("ux") ** 2 + comp("uy") ** 2 + comp("uz") ** 2) / scc.e
        # bilinear interpolation of the nodal potential at each electron
        fi = np.clip(r / cfg.d_r, 0.0, cfg.n_r - 1e-9)
        fj = np.clip((z - cfg.z_lo) / cfg.d_z, 0.0, cfg.n_z - 1e-9)
        i0 = fi.astype(int); j0 = fj.astype(int)
        ti = fi - i0; tj = fj - j0

        def interp(phi):
            return ((1 - ti) * (1 - tj) * phi[i0, j0] + ti * (1 - tj) * phi[i0 + 1, j0]
                    + (1 - ti) * tj * phi[i0, j0 + 1] + ti * tj * phi[i0 + 1, j0 + 1])

        ph = interp(phi_avg)
        E = ke - ph                                       # eV (u = gamma*v ~ v)
        bound = E < 0.0
        sheath = ph > cfg.kTe_eV
        wb = float(w[bound].sum())
        mean_eb = float((E[bound] * w[bound]).sum() / wb) if wb > 0 else 0.0
        wb_inst = float(w[(ke - interp(phi_inst)) < 0.0].sum())
        self.fh.write(
            f"{step},{step * cfg.dt:.9e},{w.sum():.9e},{wb:.9e},"
            f"{w[sheath].sum():.9e},{w[bound & sheath].sum():.9e},"
            f"{mean_eb:.6e},{wb_inst:.9e},{w.size}\n")
        self.fh.flush()

    def close(self) -> None:
        self.fh.close()


def observed_final_iteration(run: lc.Run) -> int | None:
    iters = []
    for p in (run.diags_dir / "fields").glob("*.h5"):
        m = re.findall(r"\d+", p.stem)
        if m:
            iters.append(int(m[-1]))
    return max(iters) if iters else None


def banner(cfg: Config, run: lc.Run) -> None:
    print("=" * 76)
    print(f"FIXED-BIAS CAN [{run.run_id}] scenario={cfg.scenario}: closed cylinder "
          f"r={cfg.body_radius*1e3:.2f} mm, L={2*cfg.body_half_length*1e3:.1f} mm "
          f"at {cfg.bias:+.1f} V (RZ, ES{', MIRROR z=0' if cfg.mirror else ''})")
    print(f"  plasma: n0={cfg.n0:.3e} m^-3, kTe={cfg.kTe_eV*1e3:.1f} meV, "
          f"mi={cfg.ion_mass_me:.0f} me; lambda_D={cfg.debye*1e3:.3f} mm, "
          f"c_s={cfg.cs/1e3:.2f} km/s, chi={cfg.chi:.1f}")
    print(f"  domain: r_max={cfg.r_max*1e3:.1f} mm, z=[{cfg.z_lo*1e3:.1f}, "
          f"{cfg.z_half*1e3:.1f}] mm, cell={cfg.cell*1e3:.3f} mm -> "
          f"{cfg.n_r}x{cfg.n_z} = {cfg.n_cells/1e3:.1f}k cells")
    print(f"  currents (full body): I_th={cfg.I_th_e*1e3:.4f} mA, "
          f"I_OML={cfg.I_oml_e*1e3:.3f} mA, I_law(800 ns)={cfg.I_law_e*1e3:.3f} mA")
    print(f"  supply: I_inj,e={cfg.I_inj_e*1e3:.3f} mA (simulated faces) -> "
          f"planned S_law={cfg.supply_S_law:.3f}")
    print(f"  time: dt={cfg.dt*1e12:.1f} ps, steps={cfg.max_steps} -> "
          f"t_end={cfg.t_end*1e6:.2f} us = {cfg.t_end/cfg.t_cross:.2f} ion "
          f"crossings (t_cross={cfg.t_cross*1e6:.2f} us)")
    print(f"  output: {run.dir}")
    print("=" * 76, flush=True)


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="fixed-bias can PIC run")
    ap.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    ap.add_argument("--scenario", default=None,
                    help="scenario name inside a multi-scenario study YAML")
    ap.add_argument("--outputs-dir", type=Path, default=OUTPUTS_ROOT,
                    help="root directory for immutable run directories")
    ap.add_argument("--max-steps-override", type=int, default=None,
                    help="pilot only: stop early (the run is then FAILED, "
                         "never evidence)")
    ap.add_argument("--epoch-steps", type=int, default=None,
                    help="run ONE epoch of a pause/resume chain (run_chain.py drives these)")
    ap.add_argument("--parent", type=Path, default=None,
                    help="the COMPLETE epoch to restart from (its checkpoint)")
    return ap.parse_args(argv)


def plan_epoch(cfg: Config, epoch_steps: int, parent: Path | None):
    """(epoch dict for build_simulation, chain record for begin_run).

    Epoch k runs from its parent's final iteration to the next whole
    multiple of ``epoch_steps`` (or max_steps).  The parent's checkpoint is
    re-hashed and must match the hash the parent sealed."""
    if epoch_steps <= 0 or epoch_steps % cfg.field_period:
        raise ValueError(f"--epoch-steps must be a positive multiple of "
                         f"field_period={cfg.field_period}")
    cid = lc.chain_id(lc.config_sha256(cfg.effective_config()), cfg.random_seed, epoch_steps)
    if parent is None:
        k, first, restart, parent_id, parent_ck = 0, 0, None, None, None
    else:
        pev = lc.load_run(parent)
        pc = pev.manifest.get("chain") or {}
        if pc.get("chain_id") != cid:
            raise lc.ContractError(f"parent {pev.run_id} is not an epoch of {cid}")
        k = int(pc["epoch_index"]) + 1
        first = int(pev.manifest["observed_final_iteration"])
        restart = pev.diags_dir / f"chk{first:08d}"
        if lc.tree_sha256(restart) != pc["checkpoint_sha256"]:
            raise lc.ContractError(f"parent checkpoint {restart} does not match its seal")
        parent_id, parent_ck = pev.run_id, pc["checkpoint_sha256"]
    end = min((first // epoch_steps + 1) * epoch_steps, cfg.max_steps)
    if first >= end:
        raise ValueError(f"chain already complete at step {first}")
    seed = lc.epoch_seed(cfg.random_seed, k)
    epoch = dict(seed=seed, end=end, first=first, epoch_steps=epoch_steps, restart=restart)
    chain = dict(chain_id=cid, epoch_index=k, parent_run_id=parent_id,
                 parent_checkpoint_sha256=parent_ck, first_iteration=first, epoch_seed=seed)
    return epoch, chain


def main(argv=None) -> int:
    args = parse_args(argv)
    cfg = load_config(args.config, scenario=args.scenario, expected_stage_id=None)
    study_raw = load_study_raw(args.config)
    epoch, chain = (plan_epoch(cfg, args.epoch_steps, args.parent)
                    if args.epoch_steps is not None else (None, None))

    run = lc.begin_run(
        run_root=args.outputs_dir, stage_id=cfg.stage_id, scenario=cfg.scenario,
        config=cfg.effective_config(),
        study_config=(study_raw if study_raw is not None else cfg.study_config()),
        random_seed=(cfg.random_seed if epoch is None else epoch["seed"]),
        expected_final_iteration=(cfg.max_steps if epoch is None else epoch["end"]),
        source_files=[CASE_DIR / "simulation.py", CASE_DIR / "helpers.py"],
        provenance={"warpx_version": _warpx_version()}, chain=chain)
    print(f"RUN_ID={run.run_id}", flush=True)
    banner(cfg, run)
    if epoch is not None:
        print(f"  epoch {chain['epoch_index']} of {chain['chain_id']}: steps "
              f"{epoch['first']} -> {epoch['end']}, seed {epoch['seed']}, restart "
              f"{epoch['restart']}", flush=True)

    first = 0 if epoch is None else epoch["first"]
    last = cfg.max_steps if epoch is None else epoch["end"]
    nsteps = last - first if args.max_steps_override is None else \
        min(last - first, args.max_steps_override)
    try:
        from pywarpx.callbacks import installafterstep, installonbreaksignal

        sim = build_simulation(cfg, run, epoch)
        obs: dict = {}                 # built on the first callback, after WarpX init
        paused = {"flag": False}
        installonbreaksignal(lambda: paused.update(flag=True))

        def on_step():
            if not obs:
                obs["phi"] = PhiTracker(cfg)
                obs["ledger"] = Ledger(cfg, run.diags_dir)
                obs["census"] = Census(cfg, run.diags_dir)
            step = sim.extension.warpx.getistep(0)
            if step % cfg.ledger_period == 0:
                phi_now = obs["phi"].update()
                obs["ledger"].read(step, obs["phi"].probes())
                if step % cfg.field_period == 0:
                    obs["census"].take(step, obs["phi"].mean(), phi_now)

        installafterstep(on_step)

        seg = max(cfg.ledger_period, cfg.field_period // 4)
        done = 0
        t0 = time.time()
        while done < nsteps and not paused["flag"]:
            chunk = min(seg, nsteps - done)
            sim.step(chunk)
            done = sim.extension.warpx.getistep(0) - first
            if not obs:                # no callback ran yet (very short pilot)
                continue
            el = time.time() - t0
            row = obs["ledger"].last_row
            q_eb = row.get(f"{ELECTRONS}_eb", 0.0)
            I_eb = q_eb * scc.e / (cfg.ledger_period * cfg.dt) / cfg.sim_fraction
            S_now = I_eb * cfg.sim_fraction / cfg.I_inj_e
            print(f"[progress] step {done}/{nsteps} t={done*cfg.dt*1e6:.3f} us "
                  f"wall={el/3600:.2f} h ({el/done*1e3:.1f} ms/step, ETA "
                  f"{el/done*(nsteps-done)/3600:.2f} h)  I_e,body~{I_eb*1e3:.4f} mA "
                  f"S~{S_now:.3f}", flush=True)
        step_now = sim.extension.warpx.getistep(0)
        if step_now % cfg.ledger_period:          # a pause mid-interval: close it
            obs["phi"].update()
            obs["ledger"].read(step_now, obs["phi"].probes())
        obs["ledger"].close()
        obs["census"].close()
        if args.max_steps_override is not None and nsteps < last - first:
            raise RuntimeError(f"pilot stopped at {first + nsteps}/{last} steps "
                               "(--max-steps-override): not evidence")
        arts = ["fields/*.h5", "fields_avg/*.h5", "ledger.csv", "census.csv",
                "reducedfiles/*.txt"]
        if epoch is None:
            lc.complete_run(run, expected_artifacts=arts,
                            observed_final_iteration=observed_final_iteration(run))
        else:
            ck = run.diags_dir / f"chk{step_now:08d}"
            seal = {"sealed_by": "pause" if step_now < epoch["end"] else "schedule",
                    "checkpoint_sha256": lc.tree_sha256(ck)}
            lc.complete_run(run, expected_artifacts=arts,
                            observed_final_iteration=step_now, seal=seal)
            print(f"sealed epoch {chain['epoch_index']} at step {step_now} "
                  f"({seal['sealed_by']})", flush=True)
    except BaseException as exc:  # noqa: BLE001 -- record then re-raise
        lc.fail_run(run, exc)
        raise
    print(f"done: {cfg.max_steps} steps -> {run.dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
