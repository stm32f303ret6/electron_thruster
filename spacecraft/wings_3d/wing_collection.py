#!/usr/bin/env python3
"""Electron collection of a can with its solar wings (WarpX, 3D electrostatic).

Default body: Ø20 x 120 mm, 140 mm tip to tip; --radius, --half-length and --tip change it.
(The defaults were the earlier Ø10 x 90 mm body until 2026-12-21.  The Ø20 runs set radius,
half length and box explicitly, as their run.json records; the can-alone run kept the old --tip,
which --shape can does not use.  So they run the same either way.)

Exploratory: not a registered stage, no acceptance policy.  Plasma, collisions,
empty start and flux injection are those of concept/collection_model/can_20x120_curve;
this deck adds the wings, which the RZ deck cannot represent.

  --shape can        the can alone (control: must reproduce the RZ curve)
  --shape insulated  both wing faces at the floating potential of an insulator
  --shape bare       zenith face (y > 0) insulated, back face (y < 0) at the can's bias

One quarter is simulated: x (span) and z (flight axis) are mirror planes, y is
the wing normal.  No plasma flow, no magnetic field.

AMReX takes the body potential from the grid nodes inside the body, so a wing
with two different faces needs two node planes: y = -dy (back) and y = 0
(front).  It is therefore drawn 1.2 mm thick (real: 0.45 mm), from y = -1.1 to
+0.1 mm.  Electrons are booked by where they land: can, wing back, wing rim
(the drawn edge) and wing front.

    python wing_collection.py --shape bare --bias 14 --out runs/d20_bare_14V [--restart runs/d20_bare_14V/chkNNNNNN]
"""
import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
from scipy import constants as scc

N0, TE, TI, MI = 1.627e12, 1318.8, 936.2, 25.0          # can_20x120_curve plasma
Y_BACK, Y_FRONT = -1.1e-3, 0.1e-3                       # wing faces (needs dy = 1 mm)
V_INS = -0.4                                            # insulator floating potential [V], ~3.5 kTe
EE_LOG, EE_NDT = 8090, 20
LEDGER = 200


def parse():
    p = argparse.ArgumentParser()
    p.add_argument("--shape", choices=("can", "insulated", "bare"), required=True)
    p.add_argument("--bias", type=float, default=14.0)
    p.add_argument("--radius", type=float, default=10.0e-3, help="can radius [m]")
    p.add_argument("--half-length", type=float, default=60.0e-3, help="half length of can and wings [m]")
    p.add_argument("--tip", type=float, default=70.0e-3, help="can axis to wing tip [m]")
    p.add_argument("--box", type=float, default=192e-3, help="half width of the domain [m]")
    p.add_argument("--dx", type=float, default=2e-3, help="cell in x and z [m]")
    p.add_argument("--dy", type=float, default=1e-3, help="cell in y [m]")
    p.add_argument("--cfl", type=float, default=0.5, help="fraction of dy crossed per step")
    p.add_argument("--ppc", type=int, default=8)
    p.add_argument("--t-end", type=float, default=12e-6)
    p.add_argument("--max-steps", type=int, default=None, help="stop early (benchmark)")
    p.add_argument("--chk-steps", type=int, default=10000)
    p.add_argument("--arena-gb", type=float, default=12.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--restart", type=Path, default=None)
    return p.parse_args()


def geometry(shape, bias, R, HZ, TIP):
    """(implicit function, > 0 inside the body; potential on the body)."""
    can = f"min({R}-sqrt(x*x+y*y), {HZ}-abs(z))"
    if shape == "can":
        return can, f"{bias}"
    wing = f"min(min({TIP}-abs(x), min({Y_FRONT}-y, y-({Y_BACK}))), {HZ}-abs(z))"
    on_can = f"(x*x+y*y<{(R + 0.3e-3)**2})"
    metal = on_can if shape == "insulated" else f"max({on_can},(y<-0.0005))"
    return f"max({can},{wing})", f"{V_INS}+({bias}-({V_INS}))*{metal}"


def main():
    a = parse()
    a.out.mkdir(parents=True, exist_ok=True)
    kTe = scc.k * TE / scc.e
    mi = MI * scc.m_e
    vte, vti = math.sqrt(scc.k * TE / scc.m_e), math.sqrt(scc.k * TI / mi)
    flux = {"electrons": N0 * vte / math.sqrt(2 * math.pi), "ions": N0 * vti / math.sqrt(2 * math.pi)}
    dt = a.cfl * a.dy / (math.sqrt(2 * scc.e * a.bias / scc.m_e) + 4 * vte)
    steps = LEDGER * math.ceil(a.t_end / dt / LEDGER)
    if abs(a.dy - 1e-3) > 1e-9 and a.shape != "can":
        raise SystemExit("the wing is drawn for dy = 1 mm")
    nx, ny = round(a.box / a.dx), round(2 * a.box / a.dy)
    I_inj = scc.e * flux["electrons"] * 24 * a.box**2 * 1e3          # full box, mA
    meta = dict(vars(a), dt=dt, steps=steps, cells=[nx, ny, nx], I_inj_mA=I_inj,
                n0=N0, Te_K=TE, Ti_K=TI, ion_mass_me=MI, V_insulator=V_INS, wing_faces=[Y_BACK, Y_FRONT])
    (a.out / "run.json").write_text(json.dumps(meta, indent=1, default=str))
    print(f"{a.shape} {a.bias:g} V: {nx}x{ny}x{nx} = {nx*ny*nx/1e6:.2f}M cells, dt {dt*1e12:.0f} ps, "
          f"{steps} steps, supply {I_inj:.2f} mA, chi {a.bias/kTe:.0f}", flush=True)

    from pywarpx import amrex as amrex_params
    from pywarpx import picmi
    amrex_params.the_arena_init_size = int(a.arena_gb * 1e9)

    grid = picmi.Cartesian3DGrid(
        number_of_cells=[nx, ny, nx],
        lower_bound=[0.0, -a.box, 0.0], upper_bound=[a.box] * 3,
        lower_boundary_conditions=["neumann", "dirichlet", "neumann"],
        upper_boundary_conditions=["dirichlet"] * 3,
        lower_boundary_conditions_particles=["reflecting", "absorbing", "reflecting"],
        upper_boundary_conditions_particles=["absorbing"] * 3,
        warpx_max_grid_size=512, warpx_blocking_factor=8)
    solver = picmi.ElectrostaticSolver(
        grid=grid, method="Multigrid", required_precision=1e-5, warpx_absolute_tolerance=1e-4,
        maximum_iterations=200, warpx_self_fields_verbosity=0)
    f, pot = geometry(a.shape, a.bias, a.radius, a.half_length, a.tip)

    faces = [("x", a.box, -1), ("y", a.box, -1), ("y", -a.box, +1), ("z", a.box, -1)]
    cell = {"x": a.dx, "y": a.dy, "z": a.dx}

    def species(name, vth, **kw):
        return picmi.Species(name=name, warpx_save_particles_at_eb=1, initial_distribution=[
            picmi.UniformFluxDistribution(
                flux=flux[name], surface_flux_position=pos, flux_normal_axis=ax, flux_direction=s,
                gaussian_flux_momentum_distribution=True, rms_velocity=[vth] * 3)
            for ax, pos, s in faces], **kw)

    ele = species("electrons", vte, particle_type="electron")
    ion = species("ions", vti, charge=scc.e, mass=mi)
    kw = {} if a.restart is None else {"warpx_amr_restart": str(a.restart)}
    sim = picmi.Simulation(
        solver=solver, time_step_size=dt, max_steps=steps, particle_shape=1, verbose=0,
        warpx_embedded_boundary=picmi.EmbeddedBoundary(implicit_function=f, potential=pot),
        warpx_random_seed=a.seed, warpx_used_inputs_file=str(a.out / "used_inputs.txt"),
        warpx_collisions=[picmi.CoulombCollisions(
            name="ee", species=[ele, ele], CoulombLog=EE_LOG, ndt_supercycle=EE_NDT)], **kw)
    for sp in (ele, ion):
        sim.add_species(sp, layout=[picmi.PseudoRandomLayout(
            n_macroparticles_per_cell=flux[sp.name] * dt * a.ppc / (N0 * cell[ax]), grid=grid)
            for ax, _, _ in faces])
    sim.add_diagnostic(picmi.Checkpoint(name="chk", period=a.chk_steps, write_dir=str(a.out),
                                        warpx_file_min_digits=7))

    state = {}
    cols = ("e_can", "e_back", "e_rim", "e_front", "i_can", "i_back", "i_rim", "i_front")

    def ledger():
        step = sim.extension.warpx.getistep(0)
        if step % LEDGER:
            return
        from pywarpx.particle_containers import ParticleBoundaryBufferWrapper
        if not state:
            state["buf"] = ParticleBoundaryBufferWrapper()
            path = a.out / "ledger.csv"
            new = a.restart is None or not path.exists()
            state["fh"] = open(path, "w" if new else "a")
            if new:
                state["fh"].write("step,t_s," + ",".join(c + "_mA" for c in cols) + "\n")
        buf, out = state["buf"], []
        for name in ("electrons", "ions"):
            def get(comp):
                try:
                    arrs = buf.get_particle_boundary_buffer(name, "eb", comp, 0)
                except Exception:  # noqa: BLE001  (no particle has hit the body yet)
                    return np.zeros(0)
                arrs = [x.get() if hasattr(x, "get") else np.asarray(x) for x in arrs]
                return np.concatenate(arrs) if arrs else np.zeros(0)
            x, y, w = get("x"), get("y"), get("w")
            on_can = x * x + y * y < (a.radius + 0.3e-3) ** 2
            back, front = y < Y_BACK + 1e-4, y > Y_FRONT - 1e-4
            parts = (on_can, ~on_can & back, ~on_can & ~back & ~front, ~on_can & front)
            out += [4 * scc.e * w[m].sum() / (LEDGER * dt) * 1e3 for m in parts]   # full body
        buf.clear_buffer()
        state["fh"].write(f"{step},{step*dt:.6e}," + ",".join(f"{v:.6e}" for v in out) + "\n")
        state["fh"].flush()
        state["last"] = out

    from pywarpx.callbacks import installafterstep
    installafterstep(ledger)
    sim.initialize_inputs()
    sim.initialize_warpx()
    first = sim.extension.warpx.getistep(0)
    last = steps if a.max_steps is None else min(steps, first + a.max_steps)
    t0, done, t_prev, d_prev = time.time(), first, time.time(), first
    while done < last:
        sim.step(min(1000, last - done))
        done = sim.extension.warpx.getistep(0)
        now = time.time()
        rate = (now - t_prev) / (done - d_prev)
        t_prev, d_prev = now, done
        I = state.get("last", [0.0] * 8)
        print(f"[progress] {done}/{steps} t={done*dt*1e6:.2f} us {rate*1e3:.0f} ms/step "
              f"ETA {rate*(last-done)/3600:.2f} h  e- mA: can {I[0]:.3f} back {I[1]:.3f} "
              f"rim {I[2]:.3f} front {I[3]:.3f}", flush=True)
    from pywarpx import fields
    phi = np.squeeze(np.asarray(fields.PhiFPWrapper(0)[...]))
    np.savez_compressed(a.out / f"phi_{done:07d}.npz", phi=phi.astype("f4"))
    print(f"finished at step {done} after {(time.time()-t0)/3600:.2f} h", flush=True)


if __name__ == "__main__":
    main()
