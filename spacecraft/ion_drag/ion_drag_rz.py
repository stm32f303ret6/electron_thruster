#!/usr/bin/env python3
"""Ion drag of a positive can flying end-on through the ionosphere (WarpX, electrostatic RZ).

Exploratory: not a registered stage.  Plasma, collisions and empty start are those of
pic_sims/collection_model/can_20x120_curve; this deck adds the ion flow (along +z, so the
front of the can is at z < 0), with no mirror plane and a longer box behind the can.

Ions keep the 4.18 eV of O+ at 7.1 km/s but are lighter, so they cross the box sooner.
Paths and momentum flux in a steady field depend only on energy, as long as the ions stay
much slower than the electrons (0.43 of vth_e at 400 me, 0.20 at 1836 me).

ledger.csv, every LEDGER steps, full body:
  Ie_mA        electrons collected by the can
  ion_nN       ion momentum entering minus leaving the box  (the ion drag)
  ele_nN       the same for electrons
  wall_nN      Maxwell stress on the z walls
  total drag = ion + ele + wall, once the box is steady

    python ion_drag_rz.py --bias 40 --mass 400 --out runs/d20_40V_m400

--sphere makes the body a sphere of radius --radius (the ISS FPMU probe, see ../iss_probe/);
--n0 / --te-K / --ti-K / --ee-log set another plasma (defaults: the can's anchor row).
"""
import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
from scipy import constants as scc

N0_ANCHOR, TE_ANCHOR, TI_ANCHOR = 1.627e12, 1318.8, 936.2
E_RAM = 0.5 * 15.999 * scc.atomic_mass * 7100.0**2 / scc.e          # eV
EE_LOG, EE_NDT = 8090, 20
LEDGER, PHI_EVERY = 200, 40


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bias", type=float, default=40.0)
    p.add_argument("--mass", type=float, default=400.0, help="ion mass [me]")
    p.add_argument("--ram-eV", type=float, default=E_RAM, help="0: no flow")
    p.add_argument("--radius", type=float, default=10e-3)
    p.add_argument("--sphere", action="store_true", help="sphere of --radius instead of the can")
    p.add_argument("--n0", type=float, default=N0_ANCHOR)
    p.add_argument("--te-K", type=float, default=TE_ANCHOR)
    p.add_argument("--ti-K", type=float, default=TI_ANCHOR)
    p.add_argument("--ee-log", type=float, default=EE_LOG, help="Coulomb log of the weak e-e collisions")
    p.add_argument("--half-length", type=float, default=60e-3)
    p.add_argument("--r-max", type=float, default=240e-3)
    p.add_argument("--z-lo", type=float, default=-208e-3)
    p.add_argument("--z-hi", type=float, default=304e-3)
    p.add_argument("--cell", type=float, default=1e-3)
    p.add_argument("--cfl", type=float, default=1.0, help="cells crossed per step at the bias energy + 4 vth")
    p.add_argument("--ppc", type=int, default=16)
    p.add_argument("--t-end", type=float, default=24e-6)
    p.add_argument("--max-steps", type=int, default=None, help="stop early (benchmark)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    N0, TE, TI = a.n0, a.te_K, a.ti_K  # noqa: N806  (the plasma of this run)

    m = {"electrons": scc.m_e, "ions": a.mass * scc.m_e}
    vte, vti = math.sqrt(scc.k * TE / scc.m_e), math.sqrt(scc.k * TI / m["ions"])
    v0 = math.sqrt(2 * a.ram_eV * scc.e / m["ions"])
    dt = a.cfl * a.cell / (math.sqrt(2 * scc.e * a.bias / scc.m_e) + 4 * vte)
    steps = LEDGER * math.ceil(a.t_end / dt / LEDGER)
    last = steps if a.max_steps is None else min(steps, a.max_steps)
    nr, nz = round(a.r_max / a.cell), round((a.z_hi - a.z_lo) / a.cell)
    end, side = math.pi * a.r_max**2, 2 * math.pi * a.r_max * (a.z_hi - a.z_lo)

    def one_sided(u, s):
        """Flux / n0 and normal momentum flux / (n0 m) of a Maxwellian drifting at u through a plane."""
        g, e = math.exp(-u * u / (2 * s * s)) / math.sqrt(2 * math.pi), (1 + math.erf(u / (s * math.sqrt(2)))) / 2
        return s * g + u * e, (u * u + s * s) * e + u * s * g

    th_e, th_i = vte / math.sqrt(2 * math.pi), vti / math.sqrt(2 * math.pi)
    (up, p_up), (down, p_down) = one_sided(v0, vti), one_sided(-v0, vti)
    P_in = N0 * m["ions"] * (end * (p_up - p_down) + side * th_i * v0) * 1e9               # nN
    q_ram = N0 * m["ions"] * v0**2                                                          # Pa
    meta = dict(vars(a), dt=dt, steps=steps, cells=[nr, nz], v0=v0, v0_over_vte=v0 / vte,
                crossing_s=(a.z_hi - a.z_lo) / v0 if v0 else None, P_in_nN=P_in, ram_Pa=q_ram, n0=N0, Te_K=TE, Ti_K=TI)
    (a.out / "run.json").write_text(json.dumps(meta, indent=1, default=str))
    print(json.dumps(meta, default=str), flush=True)

    from pywarpx import amrex as amrex_params
    from pywarpx import collisions as warpx_collisions
    from pywarpx import picmi
    amrex_params.the_arena_init_size = int(4e9)
    warpx_collisions.correct_energy_momentum = 1
    grid = picmi.CylindricalGrid(
        number_of_cells=[nr, nz], n_azimuthal_modes=1, lower_bound=[0.0, a.z_lo], upper_bound=[a.r_max, a.z_hi],
        lower_boundary_conditions=["none", "dirichlet"], upper_boundary_conditions=["dirichlet"] * 2,
        lower_boundary_conditions_particles=["none", "absorbing"],
        upper_boundary_conditions_particles=["absorbing"] * 2, warpx_max_grid_size=1024)
    solver = picmi.ElectrostaticSolver(grid=grid, method="Multigrid", required_precision=1e-6,
                                       warpx_absolute_tolerance=1e-5, maximum_iterations=500,
                                       warpx_self_fields_verbosity=0)

    def species(name, vth, faces, drift, **kw):
        """faces: (axis, position, direction, flux / n0)"""
        faces = [f for f in faces if f[3] > 1e-12 * vth]
        s = picmi.Species(
            name=name, warpx_save_particles_at_eb=1, warpx_save_particles_at_xhi=1,
            warpx_save_particles_at_zhi=1, warpx_save_particles_at_zlo=1,
            initial_distribution=[picmi.UniformFluxDistribution(
                flux=N0 * f, surface_flux_position=pos, flux_normal_axis=ax, flux_direction=d,
                gaussian_flux_momentum_distribution=True, directed_velocity=[0.0, 0.0, drift],
                rms_velocity=[vth] * 3) for ax, pos, d, f in faces], **kw)
        return s, [picmi.PseudoRandomLayout(n_macroparticles_per_cell=f * dt * a.ppc / a.cell, grid=grid)
                   for *_, f in faces]

    ele, lay_e = species("electrons", vte, [("r", a.r_max, -1, th_e), ("z", a.z_hi, -1, th_e), ("z", a.z_lo, 1, th_e)],
                         0.0, particle_type="electron")
    ion, lay_i = species("ions", vti, [("r", a.r_max, -1, th_i), ("z", a.z_hi, -1, down), ("z", a.z_lo, 1, up)],
                         v0, charge=scc.e, mass=m["ions"])
    sim = picmi.Simulation(
        solver=solver, time_step_size=dt, max_steps=steps, particle_shape=1, verbose=0,
        warpx_embedded_boundary=picmi.EmbeddedBoundary(
            implicit_function=(f"{a.radius}-sqrt(x*x+z*z)" if a.sphere else
                                f"min({a.radius}-x, {a.half_length}-abs(z))"), potential=a.bias),
        warpx_random_seed=a.seed, warpx_used_inputs_file=str(a.out / "used_inputs.txt"),
        warpx_collisions=[picmi.CoulombCollisions(name="ee", species=[ele, ele], CoulombLog=a.ee_log,
                                                  ndt_supercycle=EE_NDT)])
    sim.add_species(ele, layout=lay_e)
    sim.add_species(ion, layout=lay_i)

    from pywarpx import fields
    from pywarpx.callbacks import installafterstep
    from pywarpx.particle_containers import ParticleBoundaryBufferWrapper, ParticleContainerWrapper
    host = lambda x: x.get() if hasattr(x, "get") else np.asarray(x)  # noqa: E731
    rn = np.arange(nr + 1) * a.cell
    ring = 2 * math.pi * rn * a.cell
    frame = max(1, round(1e-6 / dt / LEDGER)) * LEDGER               # one averaged potential per us
    st = dict(sum=0.0, n=0, wall=[], row=None)
    fh = open(a.out / "ledger.csv", "w")
    fh.write("step,t_s,Ie_mA,Ii_mA,ion_nN,ele_nN,wall_nN,ele_impact_nN\n")

    def after():
        step = sim.extension.warpx.getistep(0)
        if step % PHI_EVERY == 0:
            phi = np.squeeze(np.asarray(fields.PhiFPWrapper(0)[...]))
            st["sum"], st["n"] = st["sum"] + phi, st["n"] + 1
            Ehi, Elo = (phi[:, -2] - phi[:, -1]) / a.cell, (phi[:, 1] - phi[:, 0]) / a.cell
            st["wall"].append(0.5 * scc.epsilon_0 * ((Ehi**2 - Elo**2) * ring).sum() * 1e9)
        if step % LEDGER:
            return
        buf = st.setdefault("buf", ParticleBoundaryBufferWrapper())

        def total(sp, b):
            """(particles, z momentum) that left through b since the last read."""
            try:
                w, u = (np.concatenate([host(x) for x in buf.get_particle_boundary_buffer(sp, b, c, 0)])
                        for c in ("w", "uz"))
            except Exception:  # noqa: BLE001  (nothing has crossed it yet)
                return np.zeros(2)
            return np.array([w.sum(), m[sp] * (w * u).sum()])
        T = LEDGER * dt
        out = {sp: {b: total(sp, b) / T for b in ("eb", "x_hi", "z_hi", "z_lo")} for sp in m}
        buf.clear_buffer()
        lost = {sp: sum(v[1] for v in out[sp].values()) * 1e9 for sp in m}
        eb = out["electrons"]["eb"], out["ions"]["eb"]
        # particles that hit the can give it their momentum, so they do not count as leaving
        row = [scc.e * eb[0][0] * 1e3, scc.e * eb[1][0] * 1e3, P_in - lost["ions"] + eb[1][1] * 1e9,
               -lost["electrons"] + eb[0][1] * 1e9, float(np.mean(st["wall"])), eb[0][1] * 1e9]
        st["wall"], st["row"] = [], row
        fh.write(f"{step},{step * dt:.6e}," + ",".join(f"{v:.6e}" for v in row) + "\n")
        fh.flush()
        if step % frame == 0:
            np.savez_compressed(a.out / f"phi_{step:07d}.npz", phi=(st["sum"] / st["n"]).astype("f4"))
            st["sum"], st["n"] = 0.0, 0

    installafterstep(after)
    sim.initialize_inputs()
    sim.initialize_warpx()
    t0 = t1 = time.time()
    done = 0
    while done < last:
        n = min(2000, last - done)
        sim.step(n)
        done += n
        now = time.time()
        r = st["row"]
        print(f"[progress] {done}/{steps} t={done * dt * 1e6:.2f} us {(now - t1) / n * 1e3:.0f} ms/step ETA "
              f"{(now - t1) / n * (last - done) / 3600:.2f} h  Ie {r[0]:.3f} mA  ion {r[2]:.1f} ele {r[3]:.1f} nN", flush=True)
        t1 = now
    pc = ParticleContainerWrapper("ions")
    r, z, w, uz = (np.concatenate([host(x) for x in pc.get_particle_real_arrays(c, 0, copy_to_host=True)])
                   for c in ("r", "z", "w", "uz"))
    bins = [np.arange(0, a.r_max + 1e-9, 4e-3), np.arange(a.z_lo, a.z_hi + 1e-9, 4e-3)]
    H, P = (np.histogram2d(r, z, bins=bins, weights=x)[0] for x in (w, w * uz))
    vol = math.pi * np.diff(bins[0]**2)[:, None] * 4e-3
    np.savez_compressed(a.out / "ions.npz", n=(H / vol).astype("f4"), uz=(P / np.maximum(H, 1e-30)).astype("f4"))
    print(f"finished at step {done} after {(time.time() - t0) / 3600:.2f} h, {r.size} ion macroparticles", flush=True)


if __name__ == "__main__":
    main()
