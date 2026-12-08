# Do bare-metal wing backs collect electrons? (3D, 14 and 40 V)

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
