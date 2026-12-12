# `collection_model`: settled current-collection calibration

Everything needed to build and verify the settled return-current collection law for the slender spacecraft body (`Ø10 × 30.5 mm`, $L/r = 6.1$), kept separate from both the concept-validation ladder ([`../ladder/`](../ladder/README.md)) and the parameter-only capstone thruster spokes ([`../characterization/`](../characterization/README.md)).

## Stages (`--group collection`)

| Folder | Stage ID | Role | Code | Result |
|---|---|---|---|---|
| [`fixed_bias_can/`](fixed_bias_can/README.md) | `collection.fixed_bias_can` | Closed-cylinder RZ PIC & analysis deck (`+14 V` anchor) | Self-contained (`simulation.py`, `helpers.py`, `analyze.py`, `tests/`) | **PASS** — $0.3852 \pm 0.0006\ \mathrm{mA}$ |
| [`ion_mass_equivalence/`](ion_mass_equivalence/README.md) | `collection.ion_mass_equivalence` | Proves `25 / 100 / 400 mₑ` give identical settled current at `+14 V` | Parameter-only (`code_stage="collection.fixed_bias_can"`) | **PASS** — **0.48 %** max spread (`joint_d0306b04`) |
| [`slender_curve/`](slender_curve/README.md) | `collection.slender_curve` | Sweeps `+4.4 / +14 / +40 V` on `Ø10 × 30.5 mm` (`L/r = 6.1`) | Parameter-only (`code_stage="collection.fixed_bias_can"`) | **PASS** — $\alpha = 0.7039$, $\beta A = 8.91\ \mathrm{cm}^2$ ($\le 1.2\,\%$ resid.) |
| [`can_10x90_curve/`](can_10x90_curve/README.md) | `collection.can_10x90_curve` | Sweeps `+4.4 / +14 / +40 V` on `Ø10 × 90 mm` (`L/r = 18.0`) | Parameter-only (`code_stage="collection.fixed_bias_can"`) | **PASS** (`v1`) — $\alpha = 0.6583$, $\beta A = 18.62\ \mathrm{cm}^2$ (`0.03 %` resid.) |
| [`can_15x90_curve/`](can_15x90_curve/README.md) | `collection.can_15x90_curve` | Sweeps `+4.4 / +14 / +40 V` on `Ø15 × 90 mm` (`L/r = 12.0`) | Parameter-only (`code_stage="collection.fixed_bias_can"`) | **PASS** (`v2`: 40 V settled ≤ 7 %; `v1` ≤ 3 % FAIL, 40 V osc.) — $\alpha = 0.5809$, $\beta A = 40.64\ \mathrm{cm}^2$ (`0.06 %` resid.) |
| [`can_20x120_curve/`](can_20x120_curve/README.md) | `collection.can_20x120_curve` | Sweeps `+4.4 / +14 / +40 V` on `Ø20 × 120 mm` (`L/r = 12.0`) | Parameter-only (`code_stage="collection.fixed_bias_can"`) | **PASS** (`v2`: 40 V settled ≤ 7 %; `v1` ≤ 3 % FAIL, 40 V osc.) — $\alpha = 0.5562$, $\beta A = 64.93\ \mathrm{cm}^2$ (`0.45 %` resid.) |
| [`slender_450km_day_curve/`](slender_450km_day_curve/README.md) | `collection.slender_450km_day_curve` | Sweeps `+4.4 / +14 / +40 V` on `Ø10 × 30.5 mm` in 450 km 2024 day median ($n_0 = 1.433\times 10^{12}$, $T_e = 1678\ \mathrm{K}$, $T_i = 1289\ \mathrm{K}$) | Parameter-only (`code_stage="collection.fixed_bias_can"`) | **PASS** (`v1`, `joint_b1371582`) — $\alpha = 0.7305$, $\beta A = 9.14\ \mathrm{cm}^2$ (`2.14 %` resid.; matches P2 $r/\lambda_D$ similarity, P1 conservative) |
| [`slender_450km_night_curve/`](slender_450km_night_curve/README.md) | `collection.slender_450km_night_curve` | Sweeps `+4.4 / +14 / +40 V` on `Ø10 × 30.5 mm` in 450 km 2024 night median ($n_0 = 5.918\times 10^{11}$, $T_e = 1220\ \mathrm{K}$, $T_i = 1086\ \mathrm{K}$) | Parameter-only (`code_stage="collection.fixed_bias_can"`) | **PASS** (`v1`, `joint_3c9ad96d`) — $\alpha = 0.7727$, $\beta A = 9.34\ \mathrm{cm}^2$ (`2.02 %` resid.; matches $r/\lambda_D$ similarity, P1 conservative by ~45–54 % on $\varphi$) |

## Why a dedicated closed-cylinder deck?

The full gun-in-can thruster runs ([`../characterization/slender_body/`](../characterization/slender_body/README.md) and [`../characterization/350V_400km_slender/`](../characterization/350V_400km_slender/README.md)) validate beam optics, escape (`98.4–99.1 %`), and thrust (`14.22 / 43.33 nN`) on the ~100–200 ns electron clock, but their `800 ns` duration at `400 mₑ` is a finite-time snapshot on the ion clock. Holding the closed slender cylinder at fixed bias in a supply-sized open domain (`no reservoir`, `empty start`, `mirror symmetry`, energy-corrected weak e–e collisions, `23 µs` settled) isolates the return-current law cleanly. The 450 km day and night curves fit the mission model's plasma-aware law in [`model/simple_model.py`](../../../model/simple_model.py), with `slender_curve` held out as its test.

## Commands

```bash
conda activate warpx-cpu-mpich-dev
python ../run_ladder.py --check --group all
python ../run_ladder.py --group collection
```
