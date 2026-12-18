# capstone.emission: does the thrust equation hold?

The flights use `F = η · C · I · sqrt(V − φ)` with η = 1 and C = 3.3721 nN/(mA·√V). This stage fires the 1.5 mm gun out of the slender can (Ø10 × 30.5 mm) into the capstone plasma, with the body **held at a known voltage φ**, and measures η.

It replaces `capstone.floating_body`, which let the body charge up by itself. That run spent its 800 ns charging and stopped at 17 V, before it had settled. Here the two halves are separate: the [collection curves](../../../collection_model/README.md) say which voltage the body needs to collect a given current, and this stage says what the beam does at that voltage.

## Why the halves can be separated

The squat chipsat was checked both ways. Held at 17 V and at 26.8 V without any beam, its closed can collects 0.2385 ± 0.0004 and 0.3410 ± 0.0005 mA. It would therefore float at **26.3 V** for the 0.336 mA its beam takes away. The settled 3D thruster run, with the beam on, floats at 26.8 V. The beam does not noticeably change what the body collects.

## Scenarios

| scenario | supply | current | gun load | body held at | equation, η = 1 |
|---|---:|---:|---:|---:|---:|
| `chipsat` | 200 V | 0.342 mA | 0.12 | 11.5 V | 15.8 nN |
| `winged_median` | 261 V | 2.6 mA | 0.64 | 64 V | 123.1 nN |
| `winged_peak` | 500 V | 10.8 mA | 1.00 | 231 V | 597.3 nN |

Gun load is the current over the gun's limit ([`emitter.short_gap`](../../electron_gun/3_short_gap/README.md)). `winged_median` is the median of the winged can at 500 km in 2024. `winged_peak` is the hardest point it reaches: full current at the 500 V cap, 0.1 % of the 1989 rows. The body is the slender can in all three, because RZ cannot carry the wings and the beam only sees the lid, the gun and the voltage.

## How a run goes

1. The plasma fills the box, the body is at φ from the start, and the supply comes on at 50 ns.
2. The gun fires at 100 ns. The beam starts 2 cells (0.3 mm) above the cathode, so it would miss 17–20 % of the voltage. It gets that energy back as a launch velocity. `simulation.py --launch-pilot` measures how much (a vacuum run of about a minute with the beam on), and a gate checks it again in the full run.
3. Thrust and escaping current are averaged over 50 ns. When both change by less than 0.5 % from one average to the next for 200 ns in a row, the run stops. The hard limit is 1 µs.

| launch pilot | launch energy | share of V | beam back on the cathode |
|---|---:|---:|---:|
| `chipsat` | 39.1 eV | 19.5 % | 0 |
| `winged_median` | 47.35 eV | 18.1 % | 0 |
| `winged_peak` | 85.0 eV | 17.0 % | 0 |

The share falls with current because the beam's own charge lowers the potential in the gap.

## Predictions (2026-12-18, before any full run)

Known when writing: the pilots above, and one full-box vacuum pilot of `chipsat` with η = 0.990.

What lowers η is the beam spreading sideways under its own charge, so it should get worse with $I/(V-\varphi)^{1.5}$. A round beam in free space would reach edge angles of about 0.11, 0.29 and 0.47 rad at the end of this box, which costs about 1, 3 and 6 % of thrust with the thermal spread.

| | escape | η | thrust |
|---|---:|---:|---:|
| `chipsat` | > 99 % | 0.98–0.995 | 15.5–15.7 nN |
| `winged_median` | > 99 % | 0.95–0.98 | 117–121 nN |
| `winged_peak` | > 98 % | 0.90–0.95 | 538–567 nN |

If η comes out clearly below 1, the flights must be rerun with it.

## Gates

Policy `capstone.emission.v1` ([`acceptance.yaml`](acceptance.yaml)). Each run must be usable: steady, emitting the commanded current within 2 %, launch energy within 1 % of V, exhaust energy within 2 %, ledger and dumps within 2 %. The two claims are at least 95 % escape and η between 0.95 and 1.01, required for `chipsat` and `winged_median`, reported for `winged_peak`.

## Result

Not run yet. Only a trial of the software exists, made after the predictions were written: 7–10 ns in a box ending 10 mm above the lid, with the plasma not settled. It gave η = 0.997, 0.977 and 0.970. These are not evidence; the beam has much less room to spread there than in the full box.

## Commands

```bash
python simulation.py --scenario chipsat --launch-pilot       # ~1 min, vacuum
python ../../../run_ladder.py --stages capstone.emission     # needs its dependencies to have passed
```

## Limits

- The box ends 35 mm above the lid; the beam keeps spreading beyond it.
- The sheath around a body at 231 V is wider than this 30 mm box, so the ambient current in `winged_peak` is clipped. It is reported, never used: collection comes from the collection curves.
- Ions weigh 400 electron masses, as in every ladder rung, and there is no magnetic field.
