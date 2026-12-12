#!/usr/bin/env python3
"""ISS FPMU wide-sweep probe in flowing, magnetized plasma (WarpX, 3D electrostatic).

Exploratory: not a registered stage.  Plasma of one measured sweep (iss_probe.SWEEPS), the
same flux injection, empty start and weak e-e collisions as the can decks.

Probe frame: the plasma flows along +x at the ISS speed V, B is along +z (the measured angle
to the flow is 75 and 106 degrees; taken as 90).  Electrons drift at V, kept by the motional
field E = V B along +y (applied to the particles only) as E x B.  Ions are unmagnetized, as
O+ nearly is (gyroradius ~25 m against a ~2 m box): WarpX applies external fields to every
species, so after each step the ions get back the push of E and B.  That lets them stay
light and fast (O+ ram energy, as in ion_drag_rz.py).  The plane z = 0, normal to B, is a
mirror: half the probe is simulated, and the currents are doubled.  --angle other than 90 tilts B
in the x-z plane (B = B (cos a, 0, sin a), E = V B sin a along +y) and simulates the whole box.

    python probe_3d.py --sweep s1 --bias 40 --out outputs/s1_40V_B
    python probe_3d.py --sweep s1 --bias 40 --b-scale 0 --out outputs/s1_40V_noB    (control)

ledger.csv, full probe: Ie_mA, Ii_mA, Ie_ram_mA (x < 0 half), Ie_pole_mA (within 45 deg of B).
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import constants as scc

sys.path.insert(0, str(Path(__file__).resolve().parent))
from iss_probe import CAN, E_RAM, MASS, RADIUS, SWEEPS, TI, V_REL  # noqa: E402

EE_NDT, LEDGER, PHI_EVERY = 20, 200, 40


def parse():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sweep", choices=sorted(SWEEPS), required=True)
    p.add_argument("--bias", type=float, default=40.0, help="probe vs the undisturbed plasma [V]")
    p.add_argument("--b-scale", type=float, default=1.0, help="0: no magnetic (and no motional) field")
    p.add_argument("--angle", type=float, default=90.0,
                   help="angle between the flow and B [deg]; other than 90: B in the x-z plane and a full box (no mirror)")
    p.add_argument("--mass", type=float, default=MASS, help="ion mass [me]")
    p.add_argument("--cell", type=float, default=1.0, help="cell [Debye lengths]")
    p.add_argument("--up", type=float, default=88.0, help="box upstream of the centre [Debye lengths]")
    p.add_argument("--down", type=float, default=128.0, help="box downstream [Debye lengths]")
    p.add_argument("--side", type=float, default=88.0, help="box half width in y and height in z [Debye lengths]")
    p.add_argument("--crossings", type=float, default=2.0, help="run length in ion crossings of the box")
    p.add_argument("--ee-log", type=float, default=None, help="Coulomb log; default keeps the can's nu_ee/omega_pe")
    p.add_argument("--cfl", type=float, default=1.0, help="cells crossed per step at the bias energy + 4 vth")
    p.add_argument("--ppc", type=int, default=8)
    p.add_argument("--max-steps", type=int, default=None, help="stop early (benchmark)")
    p.add_argument("--chk-steps", type=int, default=0, help="checkpoint period (0: none; ~GB each)")
    p.add_argument("--arena-gb", type=float, default=8.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--restart", type=Path, default=None)
    return p.parse_args()


def one_sided(u, s):
    """Flux / n of a Maxwellian (rms s) drifting at u through a plane, counted in the +normal direction."""
    return s * math.exp(-u * u / (2 * s * s)) / math.sqrt(2 * math.pi) + u * (1 + math.erf(u / (s * math.sqrt(2)))) / 2


def main():
    a = parse()
    a.out.mkdir(parents=True, exist_ok=True)
    sw = SWEEPS[a.sweep]
    n0, te = sw["n"], sw["te"]
    lam = math.sqrt(scc.epsilon_0 * scc.k * te / (n0 * scc.e**2))
    d = a.cell * lam
    full = a.angle != 90.0                            # tilted B breaks the z -> -z symmetry: no mirror plane
    nx, ny, nz = (round(v / a.cell) for v in (a.up + a.down, 2 * a.side, (2 if full else 1) * a.side))
    lo, hi = [-a.up * lam, -a.side * lam, -a.side * lam if full else 0.0], [a.down * lam, a.side * lam, a.side * lam]
    mi = a.mass * scc.m_e
    vte, vti = math.sqrt(scc.k * te / scc.m_e), math.sqrt(scc.k * TI / mi)
    u = math.sqrt(2 * E_RAM * scc.e / mi)            # light ions keep the O+ ram energy (see ion_drag_rz.py)
    B = a.b_scale * sw["B"]
    th_b = math.radians(a.angle)
    Bx, Bz = (B * math.cos(th_b), B * math.sin(th_b)) if full else (0.0, B)
    E_mot = V_REL * Bz                                 # E = -V x B; its E x B drift is V's part normal to B
    ee_log = a.ee_log if a.ee_log is not None else (
        CAN["ee_log"] * math.sqrt(CAN["n"] / n0) * (te / CAN["te"]) ** 1.5)
    dt = a.cfl * d / (math.sqrt(2 * scc.e * a.bias / scc.m_e) + 4 * vte)
    crossing = (hi[0] - lo[0]) / u
    steps = LEDGER * math.ceil(a.crossings * crossing / dt / LEDGER)
    wce = scc.e * B / scc.m_e
    meta = dict(vars(a), n0=n0, Te_K=te, Ti_K=TI, lam_D=lam, cell_m=d, cells=[nx, ny, nz], lo=lo, hi=hi,
                radius=RADIUS, u_ion=u, v_rel=V_REL, E_ram_eV=E_RAM, B_T=B, E_mot_Vm=E_mot, ee_log_used=ee_log,
                full_box=full, Bx_T=Bx, Bz_T=Bz,
                dt=dt, steps=steps, crossing_s=crossing, wce_dt=wce * dt, rL_e_over_R=vte / wce / RADIUS if B else None)
    (a.out / "run.json").write_text(json.dumps(meta, indent=1, default=str))
    print(f"{a.sweep} {a.bias:g} V, B {B*1e6:.1f} uT: {nx}x{ny}x{nz} = {nx*ny*nz/1e6:.2f}M cells of {d*1e3:.2f} mm, "
          f"dt {dt*1e9:.2f} ns, {steps} steps ({a.crossings:g} x {crossing*1e6:.1f} us), lnL {ee_log:.0f}", flush=True)

    from pywarpx import amrex as amrex_params
    from pywarpx import collisions as warpx_collisions
    from pywarpx import picmi
    amrex_params.the_arena_init_size = int(a.arena_gb * 1e9)
    warpx_collisions.correct_energy_momentum = 1

    grid = picmi.Cartesian3DGrid(
        number_of_cells=[nx, ny, nz], lower_bound=lo, upper_bound=hi,
        lower_boundary_conditions=["dirichlet", "dirichlet", "dirichlet" if full else "neumann"],
        upper_boundary_conditions=["dirichlet"] * 3,
        lower_boundary_conditions_particles=["absorbing", "absorbing", "absorbing" if full else "reflecting"],
        upper_boundary_conditions_particles=["absorbing"] * 3,
        warpx_max_grid_size=512, warpx_blocking_factor=8)
    solver = picmi.ElectrostaticSolver(
        grid=grid, method="Multigrid", required_precision=1e-5, warpx_absolute_tolerance=1e-4,
        maximum_iterations=200, warpx_self_fields_verbosity=0)

    # (axis, position, direction, flux / n0) for a Maxwellian drifting along +x
    def faces(vth, drift):
        th = vth / math.sqrt(2 * math.pi)
        return [("x", lo[0], +1, one_sided(drift, vth)), ("x", hi[0], -1, one_sided(-drift, vth)),
                ("y", lo[1], +1, th), ("y", hi[1], -1, th), ("z", hi[2], -1, th)] + ([("z", lo[2], +1, th)] if full else [])

    def species(name, vth, **kw):
        drift = u if name == "ions" else V_REL
        fs = [f for f in faces(vth, drift) if f[3] > 1e-12 * vth]
        s = picmi.Species(name=name, warpx_save_particles_at_eb=1, initial_distribution=[
            picmi.UniformFluxDistribution(
                flux=n0 * f, surface_flux_position=pos, flux_normal_axis=ax, flux_direction=sgn,
                gaussian_flux_momentum_distribution=True, directed_velocity=[drift, 0.0, 0.0], rms_velocity=[vth] * 3)
            for ax, pos, sgn, f in fs], **kw)
        return s, [picmi.PseudoRandomLayout(n_macroparticles_per_cell=f * dt * a.ppc / d, grid=grid) for *_, f in fs]

    ele, lay_e = species("electrons", vte, particle_type="electron")
    ion, lay_i = species("ions", vti, charge=scc.e, mass=mi)
    kw = {} if a.restart is None else {"warpx_amr_restart": str(a.restart)}
    coll = [] if ee_log <= 0 else [picmi.CoulombCollisions(name="ee", species=[ele, ele], CoulombLog=ee_log,
                                                           ndt_supercycle=EE_NDT)]
    sim = picmi.Simulation(
        solver=solver, time_step_size=dt, max_steps=steps, particle_shape=1, verbose=0,
        warpx_embedded_boundary=picmi.EmbeddedBoundary(implicit_function=f"{RADIUS}-sqrt(x*x+y*y+z*z)",
                                                       potential=a.bias),
        warpx_random_seed=a.seed, warpx_used_inputs_file=str(a.out / "used_inputs.txt"),
        warpx_collisions=coll, **kw)
    sim.add_species(ele, layout=lay_e)
    sim.add_species(ion, layout=lay_i)
    if B:
        sim.add_applied_field(picmi.ConstantAppliedField(Ex=0.0, Ey=E_mot, Ez=0.0, Bx=Bx, By=0.0, Bz=Bz))
    if a.chk_steps:
        sim.add_diagnostic(picmi.Checkpoint(name="chk", period=a.chk_steps, write_dir=str(a.out),
                                            warpx_file_min_digits=7))

    from pywarpx import fields
    from pywarpx.callbacks import installafterstep
    from pywarpx.particle_containers import ParticleBoundaryBufferWrapper, ParticleContainerWrapper
    host = lambda x: x.get() if hasattr(x, "get") else np.asarray(x)  # noqa: E731
    st = {"n_phi": 0}
    j0 = int(round(-lo[1] / d))                      # y = 0 node plane
    k0 = int(round(-lo[2] / d))                      # z = 0 node plane
    bx, bz = (Bx / B, Bz / B) if B else (0.0, 1.0)   # unit vector along B (z without field)

    def after():
        step = sim.extension.warpx.getistep(0)
        if step >= 0.8 * steps and step % PHI_EVERY == 0:   # mean potential, planes z = 0 and y = 0
            phi = np.squeeze(np.asarray(fields.PhiFPWrapper(0)[...]))
            st["xy"] = st.get("xy", 0.0) + phi[:, :, k0]
            st["xz"] = st.get("xz", 0.0) + phi[:, j0, :]
            st["n_phi"] += 1
        if step % LEDGER:
            return
        if "fh" not in st:
            st["buf"] = ParticleBoundaryBufferWrapper()
            path = a.out / "ledger.csv"
            new = a.restart is None or not path.exists()
            st["fh"] = open(path, "w" if new else "a")
            if new:
                st["fh"].write("step,t_s,Ie_mA,Ii_mA,Ie_ram_mA,Ie_pole_mA\n")
        row = []
        for name in ("electrons", "ions"):
            try:
                x, z, w = (np.concatenate([host(v) for v in st["buf"].get_particle_boundary_buffer(name, "eb", c, 0)])
                           for c in ("x", "z", "w"))
            except Exception:  # noqa: BLE001  (nothing has hit the probe yet)
                x = z = w = np.zeros(0)
            k = (1 if full else 2) * scc.e / (LEDGER * dt) * 1e3      # whole probe (both halves), mA
            row.append(k * w.sum())
            if name == "electrons":
                extra = [k * w[x < 0].sum(), k * w[np.abs(x * bx + z * bz) > RADIUS * math.cos(math.pi / 4)].sum()]
        row += extra
        st["buf"].clear_buffer()
        st["fh"].write(f"{step},{step*dt:.6e}," + ",".join(f"{v:.6e}" for v in row) + "\n")
        st["fh"].flush()
        st["last"] = row

    kB, kE = scc.e * dt * B / mi, scc.e * dt * E_mot / mi
    kBx, kBz = scc.e * dt * Bx / mi, scc.e * dt * Bz / mi

    def unmagnetize_ions():
        """Take back the ions' push by the applied fields: du = q dt (E + v x B) / m, E = (0, E_mot, 0), B = (0, 0, B)."""
        pc = st.setdefault("pc_i", ParticleContainerWrapper("ions"))
        for ux, uy in zip(pc.get_particle_real_arrays("ux", 0), pc.get_particle_real_arrays("uy", 0)):
            ux0 = ux.copy()
            ux -= kB * uy
            uy -= kE - kB * ux0

    def unmagnetize_ions_tilted():
        """The same with B = (Bx, 0, Bz): du = q dt / m (uy Bz, E_mot + uz Bx - ux Bz, -uy Bx)."""
        pc = st.setdefault("pc_i", ParticleContainerWrapper("ions"))
        for ux, uy, uz in zip(pc.get_particle_real_arrays("ux", 0), pc.get_particle_real_arrays("uy", 0),
                              pc.get_particle_real_arrays("uz", 0)):
            ux0, uy0 = ux.copy(), uy.copy()
            ux -= kBz * uy0
            uy -= kE + kBx * uz - kBz * ux0
            uz += kBx * uy0

    if B:
        installafterstep(unmagnetize_ions_tilted if full else unmagnetize_ions)
    installafterstep(after)
    sim.initialize_inputs()
    sim.initialize_warpx()
    first = sim.extension.warpx.getistep(0)
    last = steps if a.max_steps is None else min(steps, first + a.max_steps)
    t0, done, t_prev, d_prev = time.time(), first, time.time(), first
    while done < last:
        sim.step(min(1000, last - done))
        done = sim.extension.warpx.getistep(0)
        now = time.time()
        rate = (now - t_prev) / max(done - d_prev, 1)
        t_prev, d_prev = now, done
        r = st.get("last", [0.0] * 4)
        print(f"[progress] {done}/{steps} t={done*dt*1e6:.2f} us {rate*1e3:.0f} ms/step ETA {rate*(last-done)/3600:.2f} h"
              f"  Ie {r[0]:.4f} mA (ram {r[2]:.4f}, pole {r[3]:.4f})  Ii {r[1]*1e3:.2f} uA", flush=True)
    L = [h - l_ for h, l_ in zip(hi, lo)]
    box = [(lo[0] + 0.1 * L[0], lo[0] + 0.35 * L[0]), (lo[1] + 0.15 * L[1], hi[1] - 0.15 * L[1]),
           (lo[2] + 0.15 * L[2], hi[2] - 0.15 * L[2]) if full else (0.0, 0.85 * L[2])]
    vol = math.prod(b - a_ for a_, b in box)
    for name in ("electrons", "ions"):              # upstream, away from the walls: density and drift
        pc = ParticleContainerWrapper(name)
        x, y, z, w, ux, uy, uz = (np.concatenate([host(v) for v in pc.get_particle_real_arrays(c, 0, copy_to_host=True)])
                                  for c in ("x", "y", "z", "w", "ux", "uy", "uz"))
        m = np.ones(x.size, bool)
        for c, (a_, b) in zip((x, y, z), box):
            m &= (c > a_) & (c < b)
        if m.any():
            print(f"{name} upstream: n/n0 {w[m].sum() / vol / n0:.3f}, mean ux {np.average(ux[m], weights=w[m]):.0f} m/s, "
                  f"uy {np.average(uy[m], weights=w[m]):.0f}, uz {np.average(uz[m], weights=w[m]):.0f} m/s (injected {u if name == 'ions' else V_REL:.0f}, 0; "
                  f"{m.sum()} particles)", flush=True)
    if st["n_phi"]:
        np.savez_compressed(a.out / "phi_mean.npz", xy=(st["xy"] / st["n_phi"]).astype("f4"),
                            xz=(st["xz"] / st["n_phi"]).astype("f4"), lo=lo, hi=hi, d=d)
    print(f"finished at step {done} after {(time.time()-t0)/3600:.2f} h", flush=True)


if __name__ == "__main__":
    main()
