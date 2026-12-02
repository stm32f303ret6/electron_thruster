# characterization.slender_450km_night: the plasma-state axis (450 km, night, 2024)

Same system as [`slender_body`](../slender_body/README.md) (the paper's slender
can, Ø10 × 30.5 mm, L/r = 6; 200 V, 0.342 mA) in the **night-side median
ionosphere of the paper's orbit at 450 km near solar maximum**. Companion:
[`slender_450km_day`](../slender_450km_day/README.md).

## The axis moved

| | `slender_body` (capstone row) | this spoke | source |
|---|---|---|---|
| n₀ | 1.627·10¹² m⁻³ | **5.918·10¹¹ m⁻³** | median of night rows (18–06 h local solar time) |
| Tₑ | 1318.8 K | **1220 K** | same rows |
| Tᵢ | 936.2 K | **1086 K** | same rows |
| λ_D, r/λ_D | 1.96 mm, 2.54 | 3.13 mm, 1.60 | |

Rows: `orbit_sims/validation_cases/slender_can/450km_station_keeping_2024/`
(near-equatorial 0.5°, IRI-2020 along the TudatPy track, 5-min rows over 2024;
medians of n_e, Tₑ, Tᵢ taken separately). At 450 km in 2024 the night side
carries 38 % of the year's beam energy; its floats in the mission model are
9.9 / 44.1 / 142.8 V (p5 / p50 / p95).

Everything else is `slender_body` verbatim (gun, geometry, 400 mₑ ions,
reservoir, cell 0.15 mm, ppc), except three settings taken from
[`thin_plasma`](../thin_plasma/README.md), the precedent for a plasma axis:
`rmax` 40 mm (the sheath grows with λ_D; thin_plasma's λ_D was 3.40 mm),
`t_end` 2.4 µs (the float settles on the ion clock; thin_plasma's rose ×1.44
from 800 ns to its settled value), `phi_ceiling` 180 V. The 800 ns value stays
in the time series for the direct comparison with `slender_body` (φ 4.38 V,
F 14.22 nN at 800 ns).

## Pre-registered predictions (2026-12-01, before any run)

Settled body float and beam thrust at 200 V / 0.342 mA (escape 98.42 % as in
`slender_body`; thrust anchored to its measured 14.22 nN and moved only by the
float tax, F ∝ √(V − φ)):

| Prediction | Settled float φ | Thrust F |
|---|---|---|
| **P1** paper's settled law (α = 0.7039, βA = 8.905 cm², j_th and χ at this n, Tₑ) | 47.0 V | 12.6 nN |
| **P3** thin_plasma trend (β × ((r/λ_D)₀ / (r/λ_D))^0.586) | 31.8 V | 13.2 nN |
| **P2** r/λ_D similarity (α ∝ (r/λ_D)^−0.26 → 0.794) | 23.3 V | 13.5 nN |
| reference: the same law at the capstone row | 11.3 V | 14.0 nN |

Expectation: settled float between P2 and P1, most likely near P3 (~32 V), so
the law conservative at night by a float factor of ~1.5; thrust −5 to −10 %
from `slender_body`. Decision rule on the settled float: within ±10 % of P1 →
the law holds at night; below 0.9 × P1 → conservative (the paper's night power
is an upper bound); above 1.1 × P1 → optimistic (disclose, night power
understated). Benign-float gate (reported): φ ≤ 50 V.

Caveat: the law was fitted on 25 mₑ fixed-bias runs at 23 µs; this spoke runs
the full device at 400 mₑ for 2.4 µs. `slender_body` itself was only run to
800 ns, so the settled night float is compared with the law, and the 800 ns
values with `slender_body`.

## Cost and commands

272 × 608 cells, ~476 000 steps (2.4 µs): ~27 GPU-h estimated on the RTX 3060
(thin_plasma: 19 estimated, 22.4 h wall).

```bash
conda activate warpx-cpu-mpich-dev
cd pic_sims/ladder/capstone/2_chipsat_thruster
python simulation.py --config ../../../characterization/slender_450km_night/config.yaml \
    --outputs-dir ../../../characterization/slender_450km_night/outputs
python analyze.py --run ../../../characterization/slender_450km_night/outputs/<run-id> \
    --policy ../../../characterization/slender_450km_night/acceptance.yaml \
    --results-dir ../../../characterization/slender_450km_night/results
```
