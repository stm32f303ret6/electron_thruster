#!/usr/bin/env python3
"""Ø20 x 120 mm winged can in flowing, magnetized plasma (WarpX, 3D electrostatic).

Exploratory, not a registered stage.  It joins two decks and adds no physics of its own:
- body, grid (2 x 1 x 2 mm), plasma, collisions and booking: ../winged_can_3d/wing_collection.py
  (--shape bare: wing backs at the can's bias, solar-cell faces insulated at -0.4 V);
- flow, field and ions: ../iss_probe/probe_3d.py, checked against ISS flight data (REPORT.md there).

Craft frame for a prograde near-equatorial orbit:
  x = flight axis; the plasma flows along +x at V (x points west, the craft moves east),
  y = zenith = wing normal (the solar-cell face is y > 0),
  z = north = wing span, along B.
E = -V x B = +V B along +y, applied to the particles only; the electrons drift at V as E x B.
The plane z = 0 (the span midplane, normal to B) is a mirror: half the craft is simulated and the
currents are doubled.  Ions are unmagnetized and light (400 me with the O+ ram energy): after each step
they get back the push of E and B, as in probe_3d.py.

The wing is drawn 1.2 mm thick between the node planes y = -1 and 0 mm, so dy must be 1 mm
(see wing_collection.py).

    python can_flow_b.py --bias 14 --box 192e-3 --up 168e-3 --down 248e-3 --out outputs/bare_14V_flow_B

ledger.csv, whole craft [mA]: electrons and ions on the can, wing backs, wing rims and wing fronts,
and the electrons landing on the ram half (x < 0).
"""
import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
from scipy import constants as scc

N0, TE, TI = 1.627e12, 1318.8, 936.2                   # can_20x120_curve plasma row (as wing_collection.py)
Y_BACK, Y_FRONT = -1.1e-3, 0.1e-3                       # wing faces (needs dy = 1 mm)
V_INS = -0.4                                            # insulator floating potential [V]
V_REL = 7100.0                                          # m/s, orbit minus corotation (as ion_drag_2d d20 runs)
E_RAM = 0.5 * 15.999 * scc.atomic_mass * V_REL**2 / scc.e    # O+ ram energy, 4.18 eV
EE_NDT, LEDGER, PHI_EVERY = 20, 200, 40


def parse():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bias", type=float, default=14.0, help="craft vs the undisturbed plasma [V]")
    p.add_argument("--B", type=float, default=30e-6, help="magnetic field [T] (paper: ~30 uT near the equator)")
    p.add_argument("--b-scale", type=float, default=1.0, help="0: no magnetic (and no motional) field")
    p.add_argument("--mass", type=float, default=400.0, help="ion mass [me]")
    p.add_argument("--radius", type=float, default=10e-3, help="can radius [m]")
    p.add_argument("--half-length", type=float, default=60e-3, help="half length of can and wings [m]")
    p.add_argument("--tip", type=float, default=70e-3, help="can axis to wing tip [m]")
    p.add_argument("--box", type=float, default=192e-3, help="half width in y and height in z [m]")
    p.add_argument("--up", type=float, default=168e-3, help="box upstream of the centre [m]")
    p.add_argument("--down", type=float, default=248e-3, help="box downstream [m]")
    p.add_argument("--dx", type=float, default=2e-3, help="cell in x and z [m]")
    p.add_argument("--dy", type=float, default=1e-3, help="cell in y [m]")
    p.add_argument("--crossings", type=float, default=3.0, help="run length in ion crossings of the box")
    p.add_argument("--ee-log", type=float, default=8090.0, help="Coulomb log (can decks: 8090); 0: no collisions")
    p.add_argument("--cfl", type=float, default=1.0, help="fraction of dy crossed per step at the bias energy + 4 vth")
    p.add_argument("--ppc", type=int, default=4)
    p.add_argument("--max-steps", type=int, default=None, help="stop early (benchmark)")
    p.add_argument("--chk-steps", type=int, default=0, help="checkpoint period (0: none; GBs each)")
    p.add_argument("--arena-gb", type=float, default=8.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--restart", type=Path, default=None)
    return p.parse_args()


def one_sided(u, s):
    """Flux / n of a Maxwellian (rms s) drifting at u through a plane, counted in the +normal direction."""
    return s * math.exp(-u * u / (2 * s * s)) / math.sqrt(2 * math.pi) + u * (1 + math.erf(u / (s * math.sqrt(2)))) / 2


def geometry(bias, R, HX, TIP):
    """wing_collection.geometry('bare', ...) with its x (span) and z (flight axis) swapped."""
    can = f"min({R}-sqrt(z*z+y*y), {HX}-abs(x))"
    wing = f"min(min({TIP}-abs(z), min({Y_FRONT}-y, y-({Y_BACK}))), {HX}-abs(x))"
    on_can = f"(z*z+y*y<{(R + 0.3e-3)**2})"
    metal = f"max({on_can},(y<-0.0005))"
    return f"max({can},{wing})", f"{V_INS}+({bias}-({V_INS}))*{metal}"


def main():
    a = parse()
    a.out.mkdir(parents=True, exist_ok=True)
    if abs(a.dy - 1e-3) > 1e-9:
        raise SystemExit("the wing is drawn for dy = 1 mm")
    nx, ny, nz = round((a.up + a.down) / a.dx), round(2 * a.box / a.dy), round(a.box / a.dx)
    if any(n % 8 for n in (nx, ny, nz)):
        raise SystemExit(f"cells {nx}x{ny}x{nz} must be multiples of 8 (blocking factor)")
    lo, hi = [-a.up, -a.box, 0.0], [a.down, a.box, a.box]
    cell = {"x": a.dx, "y": a.dy, "z": a.dx}
    mi = a.mass * scc.m_e
    vte, vti = math.sqrt(scc.k * TE / scc.m_e), math.sqrt(scc.k * TI / mi)
    lam = math.sqrt(scc.epsilon_0 * scc.k * TE / (N0 * scc.e**2))
    u = math.sqrt(2 * E_RAM * scc.e / mi)               # light ions keep the O+ ram energy
    B = a.b_scale * a.B
    E_mot = V_REL * B                                   # E = -V x B along +y
    dt = a.cfl * a.dy / (math.sqrt(2 * scc.e * a.bias / scc.m_e) + 4 * vte)
    crossing = (hi[0] - lo[0]) / u
    steps = LEDGER * math.ceil(a.crossings * crossing / dt / LEDGER)
    wce = scc.e * B / scc.m_e
    meta = dict(vars(a), n0=N0, Te_K=TE, Ti_K=TI, lam_D=lam, cells=[nx, ny, nz], lo=lo, hi=hi,
                u_ion=u, v_rel=V_REL, E_ram_eV=E_RAM, B_T=B, E_mot_Vm=E_mot, V_insulator=V_INS,
                wing_faces=[Y_BACK, Y_FRONT], dt=dt, steps=steps, crossing_s=crossing, wce_dt=wce * dt,
                rL_e_over_R=vte / wce / a.radius if B else None)
    (a.out / "run.json").write_text(json.dumps(meta, indent=1, default=str))
    print(f"{a.bias:g} V, B {B*1e6:.1f} uT, V {V_REL:.0f} m/s: {nx}x{ny}x{nz} = {nx*ny*nz/1e6:.2f}M cells, "
          f"dt {dt*1e12:.0f} ps, {steps} steps ({a.crossings:g} x {crossing*1e6:.2f} us), ppc {a.ppc}", flush=True)

    from pywarpx import amrex as amrex_params
    from pywarpx import collisions as warpx_collisions
    from pywarpx import picmi
    amrex_params.the_arena_init_size = int(a.arena_gb * 1e9)
    warpx_collisions.correct_energy_momentum = 1

    grid = picmi.Cartesian3DGrid(
        number_of_cells=[nx, ny, nz], lower_bound=lo, upper_bound=hi,
        lower_boundary_conditions=["dirichlet", "dirichlet", "neumann"],
        upper_boundary_conditions=["dirichlet"] * 3,
        lower_boundary_conditions_particles=["absorbing", "absorbing", "reflecting"],
        upper_boundary_conditions_particles=["absorbing"] * 3,
        warpx_max_grid_size=512, warpx_blocking_factor=8)
    solver = picmi.ElectrostaticSolver(
        grid=grid, method="Multigrid", required_precision=1e-5, warpx_absolute_tolerance=1e-4,
        maximum_iterations=200, warpx_self_fields_verbosity=0)
    f, pot = geometry(a.bias, a.radius, a.half_length, a.tip)

    # (axis, position, direction, flux / n0) for a Maxwellian drifting along +x
    def faces(vth, drift):
        th = vth / math.sqrt(2 * math.pi)
        return [("x", lo[0], +1, one_sided(drift, vth)), ("x", hi[0], -1, one_sided(-drift, vth)),
                ("y", lo[1], +1, th), ("y", hi[1], -1, th), ("z", hi[2], -1, th)]

    def species(name, vth, **kw):
        drift = u if name == "ions" else V_REL
        fs = [f_ for f_ in faces(vth, drift) if f_[3] > 1e-12 * vth]
        s = picmi.Species(name=name, warpx_save_particles_at_eb=1, initial_distribution=[
            picmi.UniformFluxDistribution(
                flux=N0 * fl, surface_flux_position=pos, flux_normal_axis=ax, flux_direction=sgn,
                gaussian_flux_momentum_distribution=True, directed_velocity=[drift, 0.0, 0.0], rms_velocity=[vth] * 3)
            for ax, pos, sgn, fl in fs], **kw)
        return s, [picmi.PseudoRandomLayout(n_macroparticles_per_cell=fl * dt * a.ppc / cell[ax], grid=grid)
                   for ax, _, _, fl in fs]

    ele, lay_e = species("electrons", vte, particle_type="electron")
    ion, lay_i = species("ions", vti, charge=scc.e, mass=mi)
    kw = {} if a.restart is None else {"warpx_amr_restart": str(a.restart)}
    coll = [] if a.ee_log <= 0 else [picmi.CoulombCollisions(name="ee", species=[ele, ele], CoulombLog=a.ee_log,
                                                             ndt_supercycle=EE_NDT)]
    sim = picmi.Simulation(
        solver=solver, time_step_size=dt, max_steps=steps, particle_shape=1, verbose=0,
        warpx_embedded_boundary=picmi.EmbeddedBoundary(implicit_function=f, potential=pot),
        warpx_random_seed=a.seed, warpx_used_inputs_file=str(a.out / "used_inputs.txt"),
        warpx_collisions=coll, **kw)
    sim.add_species(ele, layout=lay_e)
    sim.add_species(ion, layout=lay_i)
    if B:
        sim.add_applied_field(picmi.ConstantAppliedField(Ex=0.0, Ey=E_mot, Ez=0.0, Bx=0.0, By=0.0, Bz=B))
    if a.chk_steps:
        sim.add_diagnostic(picmi.Checkpoint(name="chk", period=a.chk_steps, write_dir=str(a.out),
                                            warpx_file_min_digits=7))

    from pywarpx import fields
    from pywarpx.callbacks import installafterstep
    from pywarpx.particle_containers import ParticleBoundaryBufferWrapper, ParticleContainerWrapper
    host = lambda x: x.get() if hasattr(x, "get") else np.asarray(x)  # noqa: E731
    st = {"n_phi": 0}
    j0 = int(round(-lo[1] / a.dy))                   # y = 0 node plane (the wing's front plane)
    cols = ("e_can", "e_back", "e_rim", "e_front", "i_can", "i_back", "i_rim", "i_front", "e_ram")

    def after():
        step = sim.extension.warpx.getistep(0)
        if step >= 0.8 * steps and step % PHI_EVERY == 0:   # mean potential, planes z = 0 and y = 0
            phi = np.squeeze(np.asarray(fields.PhiFPWrapper(0)[...]))
            st["xy"] = st.get("xy", 0.0) + phi[:, :, 0]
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
                st["fh"].write("step,t_s," + ",".join(c + "_mA" for c in cols) + "\n")
        row, k = [], 2 * scc.e / (LEDGER * dt) * 1e3        # whole craft (both halves), mA
        for name in ("electrons", "ions"):
            try:
                x, y, z, w = (np.concatenate([host(v) for v in st["buf"].get_particle_boundary_buffer(name, "eb", c, 0)])
                              for c in ("x", "y", "z", "w"))
            except Exception:  # noqa: BLE001  (nothing has hit the craft yet)
                x = y = z = w = np.zeros(0)
            on_can = z * z + y * y < (a.radius + 0.3e-3) ** 2
            back, front = y < Y_BACK + 1e-4, y > Y_FRONT - 1e-4
            row += [k * w[m].sum() for m in (on_can, ~on_can & back, ~on_can & ~back & ~front, ~on_can & front)]
            if name == "electrons":
                ram = k * w[x < 0].sum()
        row.append(ram)
        st["buf"].clear_buffer()
        st["fh"].write(f"{step},{step*dt:.6e}," + ",".join(f"{v:.6e}" for v in row) + "\n")
        st["fh"].flush()
        st["last"] = row

    kB, kE = scc.e * dt * B / mi, scc.e * dt * E_mot / mi

    def unmagnetize_ions():
        """Take back the ions' push by the applied fields: du = q dt (E + v x B) / m, E = (0, E_mot, 0), B = (0, 0, B)."""
        pc = st.setdefault("pc_i", ParticleContainerWrapper("ions"))
        for ux, uy in zip(pc.get_particle_real_arrays("ux", 0), pc.get_particle_real_arrays("uy", 0)):
            ux0 = ux.copy()
            ux -= kB * uy
            uy -= kE - kB * ux0

    if B:
        installafterstep(unmagnetize_ions)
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
        r = st.get("last", [0.0] * 9)
        print(f"[progress] {done}/{steps} t={done*dt*1e6:.2f} us {rate*1e3:.0f} ms/step ETA {rate*(last-done)/3600:.2f} h"
              f"  e- mA: can {r[0]:.3f} back {r[1]:.3f} rim {r[2]:.3f} front {r[3]:.3f} (ram half {r[8]:.3f})", flush=True)
    L = [h - l_ for h, l_ in zip(hi, lo)]
    box = [(lo[0] + 0.1 * L[0], lo[0] + 0.35 * L[0]), (lo[1] + 0.15 * L[1], hi[1] - 0.15 * L[1]), (0.0, 0.85 * L[2])]
    vol = math.prod(b - a_ for a_, b in box)
    for name in ("electrons", "ions"):              # upstream, away from the walls: density and drift
        pc = ParticleContainerWrapper(name)
        x, y, z, w, ux, uy, uz = (np.concatenate([host(v) for v in pc.get_particle_real_arrays(c, 0, copy_to_host=True)])
                                  for c in ("x", "y", "z", "w", "ux", "uy", "uz"))
        m = np.ones(x.size, bool)
        for c, (a_, b) in zip((x, y, z), box):
            m &= (c > a_) & (c < b)
        if m.any():
            print(f"{name} upstream: n/n0 {w[m].sum() / vol / N0:.3f}, mean ux {np.average(ux[m], weights=w[m]):.0f} m/s, "
                  f"uy {np.average(uy[m], weights=w[m]):.0f}, uz {np.average(uz[m], weights=w[m]):.0f} m/s "
                  f"(injected {u if name == 'ions' else V_REL:.0f}, 0; {m.sum()} particles)", flush=True)
    if st["n_phi"]:
        np.savez_compressed(a.out / "phi_mean.npz", xy=(st["xy"] / st["n_phi"]).astype("f4"),
                            xz=(st["xz"] / st["n_phi"]).astype("f4"), lo=lo, hi=hi, dx=a.dx, dy=a.dy)
    print(f"finished at step {done} after {(time.time()-t0)/3600:.2f} h", flush=True)


if __name__ == "__main__":
    main()
