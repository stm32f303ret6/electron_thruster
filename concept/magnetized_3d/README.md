# Does a transverse magnetic field change the thrust?

A magnetic field across the beam breaks axial symmetry. This Cartesian 3D study
checks the Boris particle pusher against theory, then compares the floating
thruster in a transverse field with a zero-field control. It runs independently
of the [RZ ladder](../ladder/README.md).

The solid 5.5 mm body charges freely. The prescribed beam at its lid uses the
exhaust measured on the earlier 200 V thruster (`capstone.floating_body`, git
tag `old-gun-4.7mm`). The [current capstone](../ladder/capstone/2_emission/README.md)
resolves the gun inside a 30.5 mm body held at a known potential. Its response
to a transverse field has not been simulated.

| Stage | Test | Result |
|---|---|---|
| [1. Boris verification](1_boris_numerics/README.md) | Compare single-electron gyration and E×B drift with theory on the 3D grid. | The frequency ratio is 0.99968. Radius and drift ratios match unity to the reported precision. |
| [2. Transverse field](2_transverse_thruster/README.md) | Compare thrust and floating potential at 30 µT with the settled zero-field control. | Thrust changes by −0.75 % and the floating potential rises by 2.6 V. |

The [Boris verification](1_boris_numerics/reference_results/joint_18b7e00e/REFERENCE.md)
and [settled pair](2_transverse_thruster/reference_results/joint_211b8936/REFERENCE.md)
have separate verdicts. The [strong-field run](2_transverse_thruster/README.md#follow-up-results-2026-09-02)
at 300 µT stopped at the 150 V limit.

## Commands

From this directory, the existing group name selects only the two stages above.
The runner requires the Boris check to pass before starting the thruster.

```bash
python ../run_ladder.py --check --group ladder_3d
python ../run_ladder.py --group ladder_3d
```
