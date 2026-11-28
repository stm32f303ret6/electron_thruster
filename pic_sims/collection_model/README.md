# `collection_model`: settled current-collection calibration

Everything needed to build and verify the settled return-current collection law for the slender spacecraft body (`Ø10 × 30.5 mm`, $L/r = 6.1$), kept separate from both the concept-validation ladder ([`../ladder/`](../ladder/README.md)) and the parameter-only capstone thruster spokes ([`../characterization/`](../characterization/README.md)).

## Stages (`--group collection`)

| Folder | Stage ID | Role | Code | Result |
|---|---|---|---|---|
| [`fixed_bias_can/`](fixed_bias_can/README.md) | `collection.fixed_bias_can` | Closed-cylinder RZ PIC & analysis deck (`+14 V` anchor) | Self-contained (`simulation.py`, `helpers.py`, `analyze.py`, `tests/`) | **PASS** — $0.3852 \pm 0.0006\ \mathrm{mA}$ |
| [`ion_mass_equivalence/`](ion_mass_equivalence/README.md) | `collection.ion_mass_equivalence` | Proves `25 / 100 / 400 mₑ` give identical settled current at `+14 V` | Parameter-only (`code_stage="collection.fixed_bias_can"`) | **PASS** — **0.48 %** max spread (`joint_d0306b04`) |
| [`slender_curve/`](slender_curve/README.md) | `collection.slender_curve` | Sweeps `+4.4 / +14 / +40 V` at `25 mₑ` to fit $I(\varphi)$ | Parameter-only (`code_stage="collection.fixed_bias_can"`) | **PASS** — $\alpha = 0.7039$, $\beta A = 8.91\ \mathrm{cm}^2$ ($\le 1.2\,\%$ resid.) |

## Why a dedicated closed-cylinder deck?

The full gun-in-can thruster runs ([`../characterization/slender_body/`](../characterization/slender_body/README.md) and [`../characterization/350V_400km_slender/`](../characterization/350V_400km_slender/README.md)) validate beam optics, escape (`98.4–99.1 %`), and thrust (`14.22 / 43.33 nN`) on the ~100–200 ns electron clock, but their `800 ns` duration at `400 mₑ` is a finite-time snapshot on the ion clock. Holding the closed slender cylinder at fixed bias in a supply-sized open domain (`no reservoir`, `empty start`, `mirror symmetry`, energy-corrected weak e–e collisions, `23 µs` settled) isolates the return-current law cleanly and feeds [`model/mission_model.py`](../../model/mission_model.py).

## Commands

```bash
conda activate warpx-cpu-mpich-dev
python ../run_ladder.py --check --group all
python ../run_ladder.py --group collection
```
