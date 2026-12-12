# characterization.gun_from_rest: the thruster gun emitting from rest

Parameter-only spoke off [`emitter.voltage_bracket`](../../ladder/electron_gun/3_voltage_bracket/README.md): the same vacuum-gun code, run at the thruster gun's geometry and loading, with electrons launched essentially at rest on the cathode.

## Why

The capstone launches its beam 2 cells (0.3 mm) above the cathode, where the potential is already ~19 % of V up. That launch skips exhaust energy (κ = 0.81; the energy bookkeeping in [`CATHODE_LAUNCH_PLAN.md`](../../../future_work/CATHODE_LAUNCH_PLAN.md) shows it accounts for the whole deficit), and it also softens the near-cathode space-charge limit, because the beam starts with energy in hand. A real cathode emits from rest. The κ ≈ 1 correction (+11 % thrust at the same current) therefore holds only if the gun can still draw its commanded current from rest. This spoke tests that.

## Setup (parameter deltas from `emitter.voltage_bracket`)

| parameter | parent | this spoke | source |
|---|---|---|---|
| accelerating gap | 1.9 mm | **4.7 mm** | capstone `cathode_standoff` |
| anode (lid) thickness / hole radius | 0.2 / 1.4 mm | 0.4 / **2.0 mm** | capstone lid, `r_slit` |
| emission spot | r < 0.5 mm | r < 0.5 mm | capstone `emit_radius` |
| launch plane | 1 cell (0.05 mm) above cathode | same | ≤ ~1 % of V (vacuum), ~0.2 % with space charge |
| domain | 2 × 4 mm | 4 × 7.2 mm | cells stay 0.05 mm |
| run length | 6 ns | 10 ns | from-rest transit ~2 ns at 200 V |

| scenario | V | current | × planar $I_{CL}$ (4.7 mm, 0.5 mm spot) | role |
|---|---|---|---|---|
| A | 200 V | 0.342 mA | 1.46 | capstone anchor command |
| B | 500 V | 1.355 mA | 1.46 | `500V_slender` command |
| C | 200 V | 0.684 mA | 2.92 | headroom (reported, not required) |

The planar cathode is the conservative case: the capstone's 1.5 mm cathode disk inside the can concentrates the near-cathode field, which raises the space-charge limit.

## Predictions (recorded 2026-11-30, before any run)

1. A and B: collector fraction ≥ 96 % and **cathode return ≤ 1 %**. The 2D Child–Langmuir limit for a circular emitting patch (Lau 2001, $J_{2D}/J_{1D} \approx 1 + D/4R = 3.35$ for D = 4.7 mm, R = 0.5 mm) sits about 2.3× above the 1.46× command. The parent stage already transmits 1.34× planar from rest in its 1.9 mm gap (Lau ≈ 1.95×) with zero cathode return.
2. A and B give the same fractions (same perveance fraction), as in the parent's A/B bracket.
3. C (2.92×, under the ~3.35× estimate) is the closest to the limit; either outcome measures the headroom for the emission-ceiling lever ([`OPTIMIZATION_LEVERS.md`](../../../future_work/OPTIMIZATION_LEVERS.md) #1).

Gates: [`acceptance.yaml`](acceptance.yaml) (`characterization.gun_from_rest.v1`).

## Result (2026-11-30): PASS, 10/10 required gates

| scenario | × planar $I_{CL}$ | collector | cathode return |
|---|---|---|---|
| A, 200 V, 0.342 mA | 1.46 | 99.998 % | 0 |
| B, 500 V, 1.355 mA | 1.46 | 99.999 % | 0 |
| C, 200 V, 0.684 mA | 2.92 | 99.993 % | 0 (reported gates also PASS) |

All three predictions held. The gun draws its commanded current from rest with at least 2× headroom, so the κ ≈ 1 launch correction applies at the commanded current. Evidence: [`reference_results/joint_aa937d72/`](reference_results/joint_aa937d72/REFERENCE.md).

## Commands

```bash
conda activate warpx-cpu-mpich-dev
python ../../run_ladder.py --stages characterization.gun_from_rest
```

## Limitations

- Planar cathode and grounded drift region, not the can: tests the near-cathode space-charge limit, not the can's escape optics (the capstone measures those).
- Prescribed-flux emission: a request above the limit shows up as current turned back to the cathode (a virtual cathode), not as a lower emitted current.
- Electrons only, electrostatic, no plasma, no B.
