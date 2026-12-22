# Spacecraft: does a real craft with this thruster survive in orbit?

[`../concept/`](../concept/README.md) validates the thruster with a simulated chipsat. This folder puts the thruster on
one craft, a Ø20 × 120 mm metal can with two 60 mm solar wings (77 g), and asks whether it stays up on its own
solar power. It is a capability demonstration, not a full mission analysis: it takes the ideal thrust relation
F = C·I·√(V − φ).

**Answer so far (model estimate): yes, from January 1986 to August 2025.** The can moves between 450 km in quiet
years and 500 km in active ones, on a near-equatorial orbit (0.5°), and never drops below 499 km in a solar
maximum. Without thrust it re-enters after 1.9 years. It survives losing 34 % of its solar power or 55 % of its electron current, and it stays up with the
current and ion drag measured in 3D with plasma flow and the geomagnetic field. Polar and sun-synchronous orbits
were not flown: near the equator the ionosphere is densest and the field weakest, the best case for this thruster.

![The Ø20 × 120 mm can, cells up](design/cad/imgs/winged_can_front.png)

## What is here

| Folder | Question | Status |
|---|---|---|
| [`design/`](design/CAN_20x120_SPEC.md) | Size, mass, cells and parts of the can; [CAD](design/cad/); [HV converter](design/ELECTRONICS.md) (out of scope since 2026-12-10) | spec written; mass assumed |
| [`wings_3d/`](wings_3d/README.md) | Do bare-metal wing backs collect electrons? | done: 1.51× the can alone at 14 V; 14, 40 and 80 V |
| [`iss_probe/`](iss_probe/README.md) | Does the 3D method predict what a real probe collected in orbit? | done: reads 13–27 % high, inside the ±30 % set beforehand |
| [`wings_flow_field/`](wings_flow_field/README.md) | What do flow and field do to the can's current and drag? | done at 14 and 40 V: 1.73–1.78× the no-flow current; the current is not converged with box size |
| [`ion_drag/`](ion_drag/README.md) | How much drag do the deflected ions add? | done in 2D; 3D at 14 V (1.9× the 2D estimate) is in `wings_flow_field/` |
| [`flights/`](flights/README.md) | Does the craft stay in orbit? Power, attitude, deorbit | done: [`CAN_20x120.md`](flights/CAN_20x120.md) |

## What the ISS probe check does and does not show

- **It supports the 3D method with flow and magnetic field**, the one used in `wings_flow_field/`.
- **It does not validate the simple collection model** (no flow, no field). That model came within 29 % on the probe
  because flow and field nearly cancel there. On this can they do not cancel: the 3D runs give 1.73–1.78× the model.

## Rules of this folder

- One craft: the Ø20 × 120 mm can of [`design/CAN_20x120_SPEC.md`](design/CAN_20x120_SPEC.md). The earlier Ø10 × 90 mm
  can (the paper's 1986–2025 flight until 2026-12-21), its 3D wing runs, its spec and the any-size sizing scripts were removed on
  2026-12-21; they are in git history up to commit `0fc5c1f`.
- These are exploratory studies, not registered stages of `concept/`. Each has a README with the question, the
  answer and its limits, the scripts, and `reference_results/` with the evidence.
- `outputs/` and `results/` stay out of git. Copy a run's small files to `reference_results/` before quoting it.
- The PIC decks are kept exactly as they ran (the READMEs record their SHA1), so their comments use the folder names
  from before 2026-12-12: `winged_can_3d` is `wings_3d`, `can_20x120_flow_b` is `wings_flow_field`,
  `ion_drag_2d` is `ion_drag`. The one exception is `wings_3d/wing_collection.py`, whose defaults became this can
  on 2026-12-21 (its runs record their geometry in `run.json`).
- This folder may read from `concept/`, `model/` and `orbit_sims/`. Nothing in `concept/` may depend on it.
