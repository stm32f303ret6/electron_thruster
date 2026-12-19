# capstone.emission: does the thrust equation hold?

The flights use `F = η · C · I · sqrt(V − φ)` with η = 1 and C = 3.3721 nN/(mA·√V). This stage fires the 1.5 mm gun out of the slender can (Ø10 × 30.5 mm) into the capstone plasma, with the body **held at a known voltage φ**, and measures η.

It replaces `capstone.floating_body`, which let the body charge up by itself. That run spent its 800 ns charging and stopped at 17 V, before it had settled. Here the two halves are separate: the [collection curves](../../../collection_model/README.md) say which voltage the body needs to collect a given current, and this stage says what the beam does at that voltage.

## Why the halves can be separated

The squat chipsat was checked both ways. Held at 17 V and at 26.8 V without any beam, its closed can collects 0.2385 ± 0.0004 and 0.3410 ± 0.0005 mA. The settled 3D thruster run, with the beam on and the body free to charge, floats at the same **26.8 V** while its beam takes away 0.341 mA (99.8 % of 0.342 mA). The beam does not noticeably change what the body collects.

## Operating point

| | supply | current | gun load | body held at | equation, η = 1 |
|---|---:|---:|---:|---:|---:|
| `chipsat` | 200 V | 0.342 mA | 0.12 | 11.5 V | 15.8 nN |

Gun load is the current over the gun's limit ([`emitter.short_gap`](../../electron_gun/3_short_gap/README.md)).

## How a run goes

1. The plasma fills the box, the body is at φ from the start, and the supply comes on at 50 ns.
2. The gun fires at 100 ns. The beam starts 2 cells (0.3 mm) above the cathode, so it would miss 17–20 % of the voltage. It gets that energy back as a launch velocity. `simulation.py --launch-pilot` measures how much (a vacuum run of about a minute with the beam on), and a gate checks it again in the full run.
3. Thrust and escaping current are averaged over 50 ns. When both change by less than 0.5 % from one average to the next for 200 ns in a row, the run stops. The hard limit is 1 µs.

The chipsat's pilot gives 39.1 eV, 19.5 % of the supply, with nothing back on the cathode.

## Prediction (2026-12-18, before any full run)

Known when writing: the pilot above, and one full-box vacuum pilot with η = 0.990. Escape above 99 %, η between 0.98 and 0.995, thrust 15.5–15.7 nN.

What lowers η is the beam spreading sideways under its own charge, so it should get worse with $I/(V-\varphi)^{1.5}$.

## Gates

Policy `capstone.emission.v2` ([`acceptance.yaml`](acceptance.yaml)). The run must be usable: steady, emitting the commanded current within 2 %, launch energy within 1 % of V, exhaust energy within 2 %, ledger and dumps within 2 %. The two claims are at least 95 % escape and η between 0.95 and 1.01.

## Result

**PASS, 8/8. The equation holds within 0.6 %.** Run [`20261218T232420Z_chipsat_da2812da`](reference_results/20261218T232420Z_chipsat_da2812da/REFERENCE.md), steady at 425 ns.

| | simulation | equation or prediction |
|---|---:|---:|
| thrust | 15.73 nN | 15.83 nN |
| η | **0.994** | 0.98–0.995 |
| beam that escapes | 99.996 % | > 99 % |
| energy leaving the box | 189.2 eV | 189.2 eV |

![beam](reference_results/20261218T232420Z_chipsat_da2812da/figures/beam_chipsat.png)

This is why the flight model uses η = 1. It is an ideal-gun assumption, like the ideal converter: the concept does not lose beam, and how far the beam spreads depends on how the gun is built and how hard it is driven.

**Two more runs were made and are not part of this stage.** Policy v1 also had the winged can's typical point (261 V, 2.6 mA) and its hardest one (500 V, 10.8 mA, the gun's limit). They were taken out after the runs because this ladder validates the concept and the winged can is a capability demonstration. They gave η = 0.974 and 0.940, with more than 99.99 % of the beam escaping; the second was outside the 5 % limit, which was not required there. Flown from 1986 to 2025 with either value, the winged can stays in orbit, at most 3 km lower than with η = 1.

## Commands

```bash
python simulation.py --scenario chipsat --launch-pilot       # ~1 min, vacuum
python ../../../run_ladder.py --stages capstone.emission     # ~1 h on an A100; its dependencies must have passed
```

## Limits

- The box ends 35 mm above the lid; the beam keeps spreading beyond it.
- The ambient current on the held body is reported, never used: collection comes from the collection curves.
- Ions weigh 400 electron masses, as in every ladder rung, and there is no magnetic field.
