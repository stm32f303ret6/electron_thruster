# Concept: does the thruster work?

The evidence that a body which emits electrons and collects them back from the ionosphere makes thrust, and that this
thrust cancels the drag of a bare can without wings. This part is finished; the current work, a craft with solar wings,
is in [`../spacecraft/`](../spacecraft/README.md).

| Folder | What it is |
|---|---|
| [`pic_sims/ladder/`](pic_sims/ladder/README.md) | 11 simulations that check each piece of physics against theory, up to the full thruster |
| [`pic_sims/characterization/`](pic_sims/characterization/README.md) | the same thruster at other voltages, lengths, plasmas and fields; gun-only checks |
| [`pic_sims/collection_model/`](pic_sims/collection_model/README.md) | the current a bare can collects, for several sizes and plasmas |
| `orbit_cases/slender_can/` | 16 TudatPy orbits of the bare can, with and without thrust; run with [`../orbit_sims/`](../orbit_sims/README.md) |
| [`CATHODE_LAUNCH_PLAN.md`](CATHODE_LAUNCH_PLAN.md) | why the mission uses κ = 1 and not the simulated 0.81; `launch_deficit_check.py` checks it |

- The rules for the PIC stages are in [`pic_sims/ARCHITECTURE.md`](pic_sims/ARCHITECTURE.md).
- The collection curves of the Ø10 × 90, Ø15 × 90 and Ø20 × 120 mm cans are here because those runs have no wings. The
  spacecraft studies read them.
- Nothing in this folder may depend on `spacecraft/`.
