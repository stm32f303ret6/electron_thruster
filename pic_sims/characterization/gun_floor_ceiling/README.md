# characterization.gun_floor_ceiling: a 50 V floor and a doubled current ceiling

Parameter-only spoke off [`emitter.voltage_bracket`](../../ladder/electron_gun/3_voltage_bracket/README.md): the deck of [`gun_from_rest`](../gun_from_rest/README.md) (the thruster gun emitting from rest), with only the scenario table changed.

## Why

The simplified mission model ([`model/simple/`](../../../model/simple/README.md)) limits the gun with two constants:

- `V_FLOOR = 100 V`, the lowest supply voltage. It came from the gun-in-can escape collapse at 78–92 V, but those runs drove the beam at 8–15× planar $I_{CL}$.
- `K_EMIT = 1.2115·10⁻⁴ mA/V^1.5`, i.e. 1.46× planar $I_{CL}$ over the 0.5 mm spot: the commanded ratio, not a measured limit. `gun_from_rest` C already transmits 2.92× at 200 V.

For a given thrust, beam power grows roughly as √V, so a lower floor saves power whenever the gun can carry the larger current that low voltage needs. Run with `V_FLOOR = 50 V` and `K_EMIT` doubled (2.92×), the model's mean power falls in every bare-can case:

| case | today | 50 V, 2.92× |
|---|---|---|
| 400 km 2024 | 260 mW | −8 % |
| 450 km 2024 | 100 mW | −10 % |
| 500 km 2024 | 41.5 mW | −10 % |
| 550 km 2024 | 18.2 mW | −11 % |
| 400 km 2019 | 19.4 mW | −7 % |
| 450 km 2019 | 5.37 mW | −14 % |
| 500 km 2019 | 1.84 mW | −23 % |
| 550 km 2019 | 0.715 mW | −26 % |

The 400 km 2024 storm dip also falls from 12.5 m (23 orbits short) to 3.0 m (none). This spoke tests whether the gun supports that pair.

## Setup (only the scenarios differ from `gun_from_rest`)

| scenario | V | current | × planar $I_{CL}$ (4.7 mm, 0.5 mm spot) | role |
|---|---|---|---|---|
| A | 50 V | 0.0857 mA | 2.92 | the hardest corner: doubled ceiling at the floor |
| B | 500 V | 2.71 mA | 2.92 | doubled ceiling at the supply cap |

Launched from rest, the beam optics at a fixed $I/V^{1.5}$ do not depend on V except through the small thermal launch spread (0.25 eV), which matters most at low voltage. Transmission at a fixed ratio therefore only improves with voltage. If A passes, every voltage from 50 V up passes at 2.92×. B checks the other end, at the 500 V cap the schedule uses (`gun_from_rest` C tested 2.92× only at 200 V).

## Predictions (recorded 2026-12-03, before any run)

Not blind. The two points were chosen from an exploratory pass (2026-12-03, about 60 runs on a private copy of this deck at 64 particles per cell, since deleted). That pass gave:

- **A:** collector ≈ 98 %, no cathode return. The losses were on the lid, from space charge and the thermal spread.
- **B:** collector ≈ 100 %, no cathode return. 2.92× at 200 V gave 100.0 %.
- **Floor and ceiling interact.** At the 1.46× command the spot passed 97.5 % at 30 V, but 4.38× failed at 50 V (92.8 %) while passing at 100 V (97.1 %) and 200 V (99.05 %). So a 3× ceiling and a 30 V floor are not a valid pair; 2.92× with 50 V is the pair that lowers power in every case.

Gates: [`acceptance.yaml`](acceptance.yaml) (`characterization.gun_floor_ceiling.v1`): collector ≥ 96 %, cathode return ≤ 1 %, KE within 1.5 eV, budget within 0.1 %, all required.

## Result (2026-12-03): PASS, 8/8 required gates

| scenario | × planar $I_{CL}$ | collector | lid | cathode return |
|---|---|---|---|---|
| A, 50 V, 0.0857 mA | 2.92 | 98.26 % | 1.74 % | 0 |
| B, 500 V, 2.71 mA | 2.92 | 99.999 % | 0 | 0 |

The prediction held. The gun carries 2.92× planar $I_{CL}$ from 50 V to 500 V with no current turned back to the cathode. The 1.7 % lost at 50 V lands on the lid. This supported `V_FLOOR = 50 V` and `K_EMIT = 2.423·10⁻⁴ mA/V^1.5` in [`model/simple/simple_model.py`](../../../model/simple/simple_model.py) until 2026-12-05, when the model moved to the 1.5 mm-gap gun of [`gun_short_gap`](../gun_short_gap/README.md) (4× this ceiling, 30 V floor). The parent chain reran in the same suite and passed. Evidence: [`reference_results/joint_3e8c10db/`](reference_results/joint_3e8c10db/REFERENCE.md).

## Commands

```bash
conda activate warpx-cpu-mpich-dev
python ../../run_ladder.py --stages characterization.gun_floor_ceiling
```

## Limitations

- The limitations of `gun_from_rest` carry over: planar cathode and grounded drift region, not the can; prescribed-flux emission; electrons only, electrostatic, no plasma, no B.
- The vacuum deck passes about 1.5 % more beam than the gun-in-can runs at the same command (99.998 % vs 98.44 % at 200 V). The can was never run below 200 V at the commanded ratio.
- The cathode itself must deliver the current: at 2.92× and 500 V the 0.5 mm spot draws 2.7 mA (0.35 A/cm²).
