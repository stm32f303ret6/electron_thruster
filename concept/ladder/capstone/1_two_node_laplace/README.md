# capstone.two_node_laplace: the can geometry in vacuum

The thruster's two-node EB geometry (slender can, 1.5 mm gun gap) solved in vacuum, without particles. BODY at +11.5 V, CATHODE at −188.5 V, using the same `set_potential_on_eb` per-step rewrite the capstone uses. This shows the vacuum Laplace field is correct before any plasma is added.

## Setup

![schematic](viz/schematic_1_two_node_laplace.png)

- grid: the capstone's exact grid (200 × 608, dx = 0.15 mm)
- particles: none
- solver: every solve is Laplace's equation ($\nabla^2 \varphi = 0$)

## How the PIC works

1. No particles: grid, EB and electrostatic solver only.
2. EB init: the boundary starts at uniform 1 V (mirrors the capstone's capacitance calibration).
3. Two-node imposition: an after-init callback rewrites BODY = +11.5 V, CATHODE = −188.5 V via `set_potential_on_eb`.
4. Per step: 5 multigrid solves. Re-imposing the unchanged potential tests idempotency.
5. Output: φ dumped every step. The analysis gates surface values, the maximum principle, the independent solver match, and rewrite drift.

## Results

**PASS, 5/5**, on the slender can with the 1.5 mm gap: run [`20261218T232417Z_9b9b4f5f`](reference_results/20261218T232417Z_9b9b4f5f/REFERENCE.md), policy v3. The earlier squat can with the 4.7 mm gap (+16 V / −184 V) passed the same check under v2 (`20260806T142600Z_f44044c6`). Policy v3 keeps the limits but gates only cells fully inside the metal: in a trial run of the new geometry the cells cut by the lid's surface, which average metal and vacuum, were off by 3.8 V while the 540 cells inside the body were exact.

| check | measured | target |
|---|---|---|
| body potential vs assigned (cells inside the metal) | 0 V error | ≤ 1 V |
| cathode potential vs assigned | 0 V error | ≤ 1 V |
| maximum principle | 0 V violation | ≤ 0.1 V |
| independent RZ solver | 1.956 V diff | ≤ 4 V |
| per-step rewrite idempotency | 0 V drift | ≤ 1 mV |

The independent solver is a scipy sparse direct factorization with a stair-step EB, a different representation and solver than WarpX. The comparison excludes the 3-cell skin near surfaces.

## Dependencies

None (leaf step). The capstone requires this stage.

## Cost

Seconds. Five Laplace solves, no particles.

## Commands

```bash
python simulation.py
python analyze.py --run outputs/<run-id> --policy acceptance.yaml
```

## Reference figures

| | |
|---|---|
| ![fields](reference_results/20261218T232417Z_9b9b4f5f/figures/fields.png) | ![phi axis](reference_results/20261218T232417Z_9b9b4f5f/figures/phi_axis.png) |

## Validates for capstone

The capstone's exact two-node EB geometry and piecewise `set_potential_on_eb` rewrite, checked in vacuum before plasma is added.

## Limitations

- the independent solver uses a stair-step EB; the comparison is only meaningful a few cells from surfaces
- the EB potential is static here (the capstone changes it dynamically via the charge pump)
