# Spacecraft: does a real craft with this thruster survive in orbit?

[`../concept/`](../concept/README.md) validates the thruster with a simulated chipsat. This folder puts the thruster on a
small can with solar wings and asks whether the craft stays up on its own solar power. It is a capability
demonstration, not a full mission analysis: it takes the ideal thrust relation F = C·I·√(V − φ).

**Answer so far (model estimate): yes, from January 1986 to August 2025, for two sizes of can.** They move between
450 km in quiet years and 500 km in active ones. Without thrust the small one re-enters after 2.3 years.

## The two craft

| | Ø10 × 90 mm, 39 g | Ø20 × 120 mm, 77 g |
|---|---|---|
| Flights | [`flights/SOLAR_CYCLES.md`](flights/SOLAR_CYCLES.md) (in the paper) | [`flights/CAN_20x120.md`](flights/CAN_20x120.md) |
| Electrons collected with wings, no flow, no field | 3D at 14 and 40 V | 3D at 14, 40 and 80 V |
| Electrons collected with flow and magnetic field | not run | 3D at 14 and 40 V: 1.73–1.78× the no-flow value |
| Ion drag | not run | 3D at 14 V: 1.9× the 2D estimate |

## What is here

| Folder | Question | Status |
|---|---|---|
| [`design/`](design/WINGED_CANS_SPEC.md) | Size, mass, cells and parts of the cans; [CAD](design/cad/); [HV converter](design/ELECTRONICS.md) (out of scope since 2026-12-10) | spec of the small cans frozen |
| [`wings_3d/`](wings_3d/README.md) | Do bare-metal wing backs collect electrons? | done: 1.5–1.6× the can alone at 14 V |
| [`iss_probe/`](iss_probe/README.md) | Does the 3D method predict what a real probe collected in orbit? | done: reads 13–27 % high, inside the ±30 % set beforehand |
| [`wings_flow_field/`](wings_flow_field/README.md) | What do flow and field do to the Ø20 can's current and drag? | done at 14 and 40 V; the current is not converged with box size |
| [`ion_drag/`](ion_drag/README.md) | How much drag do the deflected ions add? | done in 2D; 3D at 14 V is in `wings_flow_field/` |
| [`flights/`](flights/README.md) | Does the craft stay in orbit? Power, attitude, deorbit | done for both craft |

## What the ISS probe check does and does not show

- **It supports the 3D method with flow and magnetic field**, the one used in `wings_flow_field/`.
- **It does not validate the simple collection model** (no flow, no field). That model came within 29 % on the probe
  because flow and field nearly cancel there. On the Ø20 can they do not cancel: the 3D runs give 1.73–1.78× the model.

## Rules of this folder

- These are exploratory studies, not registered stages of `concept/`. Each has a README with the question, the
  answer and its limits, the scripts, and `reference_results/` with the evidence.
- `outputs/` and `results/` stay out of git. Copy a run's small files to `reference_results/` before quoting it.
- The PIC decks are kept exactly as they ran (the READMEs record their SHA1), so their comments use the folder names
  from before 2026-12-12: `winged_can_3d` is `wings_3d`, `can_20x120_flow_b` is `wings_flow_field`,
  `ion_drag_2d` is `ion_drag`.
- This folder may read from `concept/`, `model/` and `orbit_sims/`. Nothing in `concept/` may depend on it.
