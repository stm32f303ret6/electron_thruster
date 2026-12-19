# emitter.short_gap: how much current the thruster's gun can deliver

![The gun in cross-section](viz/schematic_3_short_gap.png)

The thruster's own gun, alone in vacuum: 1.5 mm between cathode and lid, 0.5 mm emission spot, 2.0 mm lid hole. Every thruster simulation and the flight model use this gun. The question is whether it delivers `I = 9.692·10⁻⁴ mA/V^1.5 · V^1.5`, the limit in [`model/simple_model.py`](../../../../model/simple_model.py), from the 30 V floor to the 500 V cap.

It replaces `emitter.voltage_bracket` (1.9 mm gap, 1.4 mm hole, 92–300 V), which tested a gun the thruster no longer uses (git tag `old-gun-4.7mm`).

## Setup

Same deck as `emitter.holed_anode`; cells 0.05 mm, `dt = 1 ps`, 10 ns, 128 macroparticles per cell and step, launch 0.05 mm above the cathode (close to rest).

| scenario | V | current | × planar $I_{CL}$ | role |
|---|---:|---:|---:|---|
| `A_30v_floor` | 30 V | 0.1593 mA | 1.19 | the limit at the lowest voltage |
| `B_500v_ceiling` | 500 V | 10.836 mA | 1.19 | the limit at the highest voltage |
| `C_30v_headroom` | 30 V | 0.1991 mA | 1.49 | 25 % more current (reported, not required) |

A spot this small can exceed the planar limit: Lau's 2D limit for it is 1.75 × planar, so A and B sit at 68 % of it and C at 85 %.

## Gates

Policy `emitter.short_gap.v1` ([`acceptance.yaml`](acceptance.yaml)): at 30 V and 500 V, at least 96 % of the beam gets through and at most 1 % returns to the cathode; the two transmissions agree within 2 points; energy closes within 1.5 eV and the particle count within 0.1 %.

## Predictions

A rerun should repeat the result below within 0.1 %. The predictions made before the 2026-12-05 run are in `concept/characterization/gun_short_gap/README.md` at the git tag `old-gun-4.7mm`.

## Result

Passed on 2026-12-05 under its earlier name `characterization.gun_short_gap` ([`reference_results/joint_8c8e0095`](reference_results/joint_8c8e0095/REFERENCE.md)), with the same settings and the same three voltages, currents and hole radius: 100.0 % of the beam gets through at 30 V and at 500 V, and nothing returns to the cathode. It has not been rerun under this stage id, because nothing in the setup changed.

## Commands

```bash
python ../../../run_ladder.py --stages emitter.short_gap
```

About 27 minutes in total on an RTX 3060.

## Limits

- The emitter is prescribed, not modelled: 10.8 mA from this spot is 1.4 A/cm², which a real cathode must be able to supply.
- Electrons only, in vacuum, with a grounded region behind the lid. The plasma and the charged body come in [`capstone.emission`](../../capstone/2_emission/README.md).
