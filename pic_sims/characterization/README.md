# Thruster characterization: parameter-only spokes off the RZ capstone

The RZ concept-validation ladder ([`../ladder/`](../ladder/README.md)) ends at the 200 V capstone (`capstone.floating_body`). Every folder here is a **parameter-only characterization spoke**: it moves one physics parameter axis (or the explicit 2×2 voltage × geometry corner) while executing the **exact** ladder capstone code ([`../ladder/capstone/2_chipsat_thruster/`](../ladder/capstone/2_chipsat_thruster/)).

No spoke under `characterization/` is permitted to contain private `simulation.py`, `helpers.py`, or `analyze.py` files — enforced by `../run_ladder.py --check` and `../tests/test_characterization.py`. Each folder holds only `config.yaml`, `acceptance.yaml`, `README.md`, optional `viz/`, and committed evidence under `reference_results/`.

Studies requiring genuinely new physics (such as the Cartesian 3D transverse-field simulations) live inside [`../ladder/magnetized_3d/`](../ladder/magnetized_3d/README.md), not here.

| spoke | parameter delta from the 200 V anchor | stage id | gated result |
|---|---|---|---|
| [`low_power/`](low_power/README.md) | drive voltage 100 V, $I = 0.121$ mA | `capstone.low_power` | PASS — φ 5.40 V, F 3.42 nN |
| [`high_thrust/`](high_thrust/README.md) | drive voltage 300 V, $I = 0.630$ mA | `capstone.high_thrust` | PASS — φ 36.30 V, F 30.13 nN |
| [`350V_400km/`](350V_400km/README.md) | drive voltage 350 V, $I = 0.793$ mA | `characterization.350V_400km` | PASS — φ 48.29 V, F 40.48 nN |
| [`slender_body/`](slender_body/README.md) | geometry: `z_bot` −30 mm, `cathode_standoff` 4.7 mm ($L/r = 6$) | `characterization.slender_body` | PASS — φ 4.38 V, F 14.22 nN |
| [`350V_400km_slender/`](350V_400km_slender/README.md) | 350 V + slender geometry (2×2 factorial corner) | `characterization.350V_400km_slender` | PASS — φ 14.00 V, F 43.33 nN (laws compose) |
| [`thin_plasma/`](thin_plasma/README.md) | density $n_0/3$, `rmax` 40 mm, $t_{\mathrm{end}}$ 2.4 µs | `characterization.thin_plasma` | PASS — φ 42.5 V, F 12.39 nN (law conservative along density) |
| [`magnetized_1x/`](magnetized_1x/README.md) | axial $B_z = 30\ \mu\text{T}$ ($1\times$ LEO) | `characterization.magnetized_1x` | PASS — null: φ 17.2 V, F 13.64 nN |
| [`magnetized_10x/`](magnetized_10x/README.md) | axial $B_z = 300\ \mu\text{T}$ ($10\times$) | `characterization.magnetized_10x` | PASS — collection tax: φ +33 V, F −11 % |

The `350V_400km_slender` spoke is the one deliberate exception to the one-axis rule: both single-axis legs (`slender_body` at 200 V and `350V_400km` at 350 V) are measured, so together with the anchor it completes a 2×2 voltage × geometry factorial testing that the committed laws compose.

## Running a spoke

```bash
conda activate warpx-cpu-mpich-dev

# via the root runner (invokes ladder/capstone/2_chipsat_thruster with the spoke's config)
python ../run_ladder.py --stages characterization.slender_body

# or run all 8 characterization spokes
python ../run_ladder.py --group characterization
```

## Provenance of committed evidence

- `high_thrust` and `low_power` moved here from `capstone/3_…/4_…` with their historical `capstone.*` stage IDs frozen in committed manifests.
- `slender_body`, `thin_plasma`, `magnetized_1x`, and `magnetized_10x` were originally executed as variant decks through `capstone/2_chipsat_thruster` under policy `capstone.exploratory_axes.v1`; their committed `reference_results/` preserve that provenance untouched. Each spoke's `acceptance.yaml` defines the same tolerances under its stage ID for future runs.
- Every future run executed through `../run_ladder.py` or `../ladder/capstone/2_chipsat_thruster/simulation.py --config <spoke>/config.yaml --outputs-dir <spoke>/outputs` automatically snapshots the canonical capstone code into `sources_used/`.
