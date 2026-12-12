# Thruster characterization: parameter-only spokes off the RZ capstone

The RZ concept-validation ladder ([`../ladder/`](../ladder/README.md)) ends at the 200 V capstone (`capstone.floating_body`). Every folder here is a **parameter-only characterization spoke**: it moves one physics parameter axis (or the explicit 2×2 voltage × geometry corner) while executing the **exact** code of one ladder rung: the capstone ([`../ladder/capstone/2_chipsat_thruster/`](../ladder/capstone/2_chipsat_thruster/)) for the thruster spokes, and the vacuum gun ([`../ladder/electron_gun/3_voltage_bracket/`](../ladder/electron_gun/3_voltage_bracket/)) for `gun_from_rest`, `gun_floor_ceiling` and `gun_short_gap`.

No spoke under `characterization/` is permitted to contain private `simulation.py`, `helpers.py`, or `analyze.py` files — enforced by `../run_ladder.py --check` and `../tests/test_characterization.py`. Each folder holds only `config.yaml`, `acceptance.yaml`, `README.md`, optional `viz/`, and committed evidence under `reference_results/`.

Studies requiring genuinely new physics (such as the Cartesian 3D transverse-field simulations) live inside [`../ladder/magnetized_3d/`](../ladder/magnetized_3d/README.md), not here.

| spoke | parameter delta from the 200 V anchor | stage id | gated result |
|---|---|---|---|
| [`low_power/`](low_power/README.md) | drive voltage 100 V, $I = 0.121$ mA | `capstone.low_power` | PASS — φ 5.40 V, F 3.42 nN |
| [`high_thrust/`](high_thrust/README.md) | drive voltage 300 V, $I = 0.630$ mA | `capstone.high_thrust` | PASS — φ 36.30 V, F 30.13 nN |
| [`350V_400km/`](350V_400km/README.md) | drive voltage 350 V, $I = 0.793$ mA | `characterization.350V_400km` | PASS — φ 48.29 V, F 40.48 nN |
| [`slender_body/`](slender_body/README.md) | geometry: `z_bot` −30 mm, `cathode_standoff` 4.7 mm ($L/r = 6$) | `characterization.slender_body` | PASS — φ 4.38 V, F 14.22 nN |
| [`350V_400km_slender/`](350V_400km_slender/README.md) | 350 V + slender geometry (2×2 factorial corner) | `characterization.350V_400km_slender` | PASS — φ 14.00 V, F 43.33 nN (laws compose) |
| [`500V_slender/`](500V_slender/README.md) | drive voltage 500 V, $I = 1.355$ mA (slender $L/r = 6$) | `characterization.500V_slender` | PASS (policy `v2`, curr. bal. ≤ 5.5 %; `v1` ≤ 5 % FAIL at 5.06 %) — φ 33.67 V, F 86.93 nN, esc 99.33 % |
| [`thin_plasma/`](thin_plasma/README.md) | density $n_0/3$, `rmax` 40 mm, $t_{\mathrm{end}}$ 2.4 µs | `characterization.thin_plasma` | PASS — φ 42.5 V, F 12.39 nN (law conservative along density) |
| [`slender_450km_night/`](slender_450km_night/README.md) | slender, plasma row = 450 km 2024 night median ($n_0$ 5.918·10¹¹, Tₑ 1220 K, Tᵢ 1086 K); `rmax` 40 mm, 2.4 µs as `thin_plasma` | `characterization.slender_450km_night` | not run (first attempt stopped at step 4,113, ~21 ns of 2.4 µs; not evidence); pre-registered: settled φ 23–47 V, F 12.6–13.5 nN |
| [`slender_450km_day/`](slender_450km_day/README.md) | slender, plasma row = 450 km 2024 day median ($n_0$ 1.433·10¹², Tₑ 1678 K, Tᵢ 1289 K); `rmax` 40 mm, 2.4 µs as `thin_plasma` | `characterization.slender_450km_day` | not run; pre-registered: settled φ 12–15 V, F 13.8–14.0 nN |
| [`magnetized_1x/`](magnetized_1x/README.md) | axial $B_z = 30\ \mu\text{T}$ ($1\times$ LEO) | `characterization.magnetized_1x` | PASS — null: φ 17.2 V, F 13.64 nN |
| [`magnetized_10x/`](magnetized_10x/README.md) | axial $B_z = 300\ \mu\text{T}$ ($10\times$) | `characterization.magnetized_10x` | PASS — collection tax: φ +33 V, F −11 % |
| [`gun_from_rest/`](gun_from_rest/README.md) | gun only (`emitter.voltage_bracket` code): 4.7 mm gap, launch 0.05 mm above the cathode, 200 / 500 V at 1.46× planar $I_{CL}$ + a 2× headroom point | `characterization.gun_from_rest` | PASS — 0 cathode return at 1.46× (200 and 500 V) and at 2.92× (2× headroom); collector ≥ 99.99 % |
| [`gun_floor_ceiling/`](gun_floor_ceiling/README.md) | gun only, `gun_from_rest` deck: 2.92× planar $I_{CL}$ (twice the command) at 50 V and at 500 V: the mission model's 50 V floor and doubled current ceiling | `characterization.gun_floor_ceiling` | PASS: 2.92× transmits at 50 V (collector 98.3 %, lid 1.7 %) and at 500 V (99.999 %), 0 cathode return |
| [`gun_short_gap/`](gun_short_gap/README.md) | gun only, `gun_floor_ceiling` deck with the gap shortened 4.7 → 1.5 mm: 4× the 2.92× ceiling (9.692·10⁻⁴ mA/V^1.5, 1.19× planar at 1.5 mm) at 30 V and 500 V, 5× at 30 V reported: the mission model's current ceiling and 30 V floor | `characterization.gun_short_gap` | PASS (10/10 + 2/2 reported): collector 100.007 % (30 V) and 99.998 % (500 V), 99.996 % at 5×; lid 0, 0 cathode return |

The `350V_400km_slender` spoke is the one deliberate exception to the one-axis rule: both single-axis legs (`slender_body` at 200 V and `350V_400km` at 350 V) are measured, so together with the anchor it completes a 2×2 voltage × geometry factorial testing that the committed laws compose.

## Running a spoke

```bash
conda activate warpx-cpu-mpich-dev

# via the root runner (invokes ladder/capstone/2_chipsat_thruster with the spoke's config)
python ../run_ladder.py --stages characterization.slender_body

# or run all 14 characterization spokes
python ../run_ladder.py --group characterization
```

## Provenance of committed evidence

- `high_thrust` and `low_power` moved here from `capstone/3_…/4_…` with their historical `capstone.*` stage IDs frozen in committed manifests.
- `slender_body`, `thin_plasma`, `magnetized_1x`, and `magnetized_10x` were originally executed as variant decks through `capstone/2_chipsat_thruster` under policy `capstone.exploratory_axes.v1`; their committed `reference_results/` preserve that provenance untouched. Each spoke's `acceptance.yaml` defines the same tolerances under its stage ID for future runs.
- Every future run executed through `../run_ladder.py` or `../ladder/capstone/2_chipsat_thruster/simulation.py --config <spoke>/config.yaml --outputs-dir <spoke>/outputs` automatically snapshots the canonical capstone code into `sources_used/`.
