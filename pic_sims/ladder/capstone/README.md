# Capstone: the ladder terminus

Two stages: the vacuum EB check and the anchor, the validated 200 V
operating point every other device run hangs off.

| folder | stage id | what it is |
|---|---|---|
| `1_two_node_laplace` | `capstone.two_node_laplace` | two-node EB in vacuum (seconds) |
| `2_chipsat_thruster` | `capstone.floating_body` | 200 V anchor, Ø10 × 5.5 mm can (~6.3 GPU-h). φ 16.98 V, F 13.65 nN, escape 98.44 %, KE 147.5 eV (`reference_results/20260801T142601Z_2f822a95`) |

The RZ ladder ends here on purpose. Every run that varies parameters off the
200 V anchor (the 100 / 300 / 350 V voltage points, the slender geometry,
thin plasma, and axial $B_z$) is a parameter-only characterization spoke under
[`../../characterization/`](../../characterization/README.md) that executes
`2_chipsat_thruster/{simulation,analyze}.py` directly without duplicating code.
The Cartesian 3D transverse-field simulations introduce genuinely new 3D
physics and live alongside this branch in
[`../magnetized_3d/`](../magnetized_3d/README.md).

Historical note. Before 2026-08-11 those spokes ran as variant decks through
`2_chipsat_thruster` under the exploratory policy
`capstone.exploratory_axes.v1` (still committed here as
`2_chipsat_thruster/acceptance_exploratory.yaml`, whose header records the
required-vs-reported gate rationale). Their run manifests therefore carry
`stage_id: capstone.floating_body`. Pre-registered predictions and results
live in each spoke's README under
[`../../characterization/`](../../characterization/README.md).
