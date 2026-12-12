# Do bare-metal wing backs collect electrons? (3D, 14 to 80 V)

Exploratory, not a registered stage. `wing_collection.py` puts the solar wings on the
Ø10 × 90 mm can of `pic_sims/collection_model/can_10x90_curve`, same plasma.

**Yes: 1.61× the can alone at 14 V, about 1.46× at 40 V.** The gain fades with voltage.
These runs feed the 1986–2025 flight of [`SOLAR_CYCLES.md`](../mission_analysis/SOLAR_CYCLES.md) and the paper.

| Body, 14 V | Electrons collected | vs can alone (3D) |
|---|---|---|
| Can alone (check) | 0.740 mA | 1 |
| Insulated wings | 0.491 mA | 0.66 |
| Bare-metal wing backs | 1.195 mA (backs 0.781, can 0.412) | **1.61** |

Bare backs at 40 V: **2.155 mA** (backs 1.39, can 0.76), exponent α = 0.565 between the two
voltages, against 0.658 for the can alone. The 40 V gain divides by the RZ can (1.302 mA)
raised by the 13 % below; the can alone was not run in 3D at 40 V, and its RZ current swings
by several percent.

Means from 7 µs on; the 14 V runs are flat from ~6 µs, the 40 V run still gains ~0.2 % per µs. The front (cell) face is an insulator
in all winged runs, and what lands on it is not counted.

- **The check reads 13 % above the RZ curve (0.654 mA).** The coarser 3D grid (2 × 1 × 2 mm)
  is the suspect, not tested. Use the ratios, not the mA.
- Insulated wings at 14 V only. In 2024 the bare-back craft floats at ~80 V (median), above both voltages.
- No plasma flow, no magnetic field, no beam, one seed.

Run on a Colab A100 (2026-12-06/07): ~1.3 h each at 14 V, 2 h at 40 V (box ±192 mm instead
of ±144 mm, 10 µs). The check was stopped at 11.5 of 12 µs by
the spending cap. `reference_results/` holds the ledgers and inputs.

## The Ø20 × 120 mm can (60 mm wings, 2026-12-08)

`--radius 10e-3 --half-length 60e-3 --tip 70e-3`, same plasma, bare-metal backs. Used by
[`CAN_20x120.md`](../mission_analysis/CAN_20x120.md).

| Run | Box | Electrons collected | Can / backs |
|---|---|---|---|
| Can alone, 14 V | ±192 mm | 1.441 mA (RZ: 1.401, so 3D reads 3 % above) | – |
| 14 V | ±192 mm | **2.172 mA** (1.51× the can alone) | 0.83 / 1.34 |
| 40 V | ±240 mm | **3.764 mA** | 1.47 / 2.29 |
| 80 V | ±240 mm | **~5.57 mA** | ~40 / 60 % |

- Exponent 0.526 from 14 to 40 V, 0.542 from 14 to 80 V.
- **The 80 V current is not steady.** A wave at 9.8 MHz (0.85 f_pe) grows from ~9 µs and ends swinging
  between 4.1 and 8.2 mA. The value is the mean of 8.5–9.5 µs. The RZ cans show a similar wave at 40 V
  (`PROJECT_CONTEXT.md` §9.2); physical or numerical is still open. 80 V was not run with the normal time step.
- **Double time step (`--cfl 1.0`)** is used for the 80 V and can-alone runs. Check on the Ø10 bare-back run
  at 14 V (`bare_14V_cfl1`): 1.1946 mA against 1.1950.
- Cost: 14 V 1.5 h and 40 V 4 h on an A100 with `--cfl 0.5`; 80 V 3 h with `--cfl 1.0`. The can alone took
  3.7 h on the local RTX 3060.
- A magnetic field along the span breaks the z mirror plane, so that run needs half the craft, not a quarter.
