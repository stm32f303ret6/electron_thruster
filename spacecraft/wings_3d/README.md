# Do bare-metal wing backs collect electrons? (3D, 14 to 80 V)

Exploratory, not a registered stage. `wing_collection.py` puts the two 60 mm solar wings on the
Ø20 × 120 mm can of `concept/collection_model/can_20x120_curve` (140 mm tip to tip), same plasma, with
bare-metal wing backs at the can's bias ([`../design/CAN_20x120_SPEC.md`](../design/CAN_20x120_SPEC.md)).

**Yes: 1.51× the can alone at 14 V.** The flights of [`CAN_20x120.md`](../flights/CAN_20x120.md) take the
settled RZ curve of the can times this 1.51, with the exponent of these runs from 14 to 80 V (0.542).

| Run | Box | Electrons collected | Can / backs |
|---|---|---|---|
| Can alone, 14 V | ±192 mm | 1.441 mA (RZ: 1.401, so 3D reads 3 % above) | – |
| Bare backs, 14 V | ±192 mm | **2.172 mA** (1.51× the can alone) | 0.83 / 1.34 |
| Bare backs, 40 V | ±240 mm | **3.764 mA** | 1.47 / 2.29 |
| Bare backs, 80 V | ±240 mm | **~5.57 mA** | ~40 / 60 % |

- Exponent 0.526 from 14 to 40 V, 0.542 from 14 to 80 V, against 0.556 for the can alone (RZ curve).
- **Use the ratios, not the mA.** The can alone reads 3 % above its RZ curve on the coarser 3D grid
  (2 × 1 × 2 mm).
- **The 80 V current is not steady.** A wave at 9.8 MHz (0.85 f_pe) grows from ~9 µs and ends swinging
  between 4.1 and 8.2 mA. The value is the mean of 8.5–9.5 µs. The RZ cans show a similar wave at 40 V;
  physical or numerical is still open. 80 V was not run with the normal time step.
- **Double time step (`--cfl 1.0`)** is used for the 80 V and can-alone runs. It was checked once, on the
  earlier Ø10 × 90 mm can with bare backs at 14 V: 1.1946 mA against 1.1950. That run was removed on
  2026-12-21 (git history); the check was not repeated on this can.
- The front (cell) face is an insulator, and what lands on it is not counted.
- No plasma flow, no magnetic field, no beam, one seed. Flow and field: [`../wings_flow_field/`](../wings_flow_field/README.md).
- Insulated wing backs were not run on this can.
- A magnetic field along the span breaks the z mirror plane, so that run needs half the craft, not a quarter.

Cost: 14 V 1.5 h and 40 V 4 h on an A100 with `--cfl 0.5`; 80 V 3 h with `--cfl 1.0`. The can alone took
3.7 h on the local RTX 3060. `reference_results/` holds the ledgers, inputs and `run.json` of each run.

## Reproduce

The defaults of `wing_collection.py` are this can and the ±192 mm box:

```bash
python wing_collection.py --shape can  --bias 14 --cfl 1.0 --t-end 11e-6 --out runs/d20_can_14V
python wing_collection.py --shape bare --bias 14            --t-end 11e-6 --out runs/d20_bare_14V
python wing_collection.py --shape bare --bias 40 --box 240e-3           --out runs/d20_bare_40V
python wing_collection.py --shape bare --bias 80 --box 240e-3 --cfl 1.0 --out runs/d20_bare_80V
```
