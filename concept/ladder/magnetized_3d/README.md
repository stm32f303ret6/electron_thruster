# Magnetized 3D branch (`ladder/magnetized_3d/`)

Cartesian 3D electrostatic verification and transverse-field thruster simulations (tier M2: external magnetic field **perpendicular** to the thrust axis, the flight geometry on a near-equatorial orbit).

Because a transverse magnetic field breaks RZ axisymmetry and requires genuinely new 3D physics — a Cartesian 3D solver, solid single-node EB, prescribed lid exhaust, and a GPU Lorentz-force momentum ledger — these stages have their own decks. The beam starts at the lid with the exhaust energy of the earlier 200 V RZ thruster (`capstone.floating_body`, 4.7 mm gap, git tag `old-gun-4.7mm`), so the gun's gap does not enter.

| Step | Folder | Stage ID | What it tests |
|---|---|---|---|
| 1 | [`1_boris_numerics`](1_boris_numerics/README.md) | `characterization.transverse_b_numerics` | Single-electron gyration ($1\times$, $10\times$) and $\mathbf{E}\times\mathbf{B}$ drift on the 3D measurement grid vs closed-form theory (PASS, $\omega$ to $3\times 10^{-4}$, $r_g$ and $v_d$ exact) |
| 2 | [`2_transverse_thruster`](2_transverse_thruster/README.md) | `characterization.magnetized_transverse` | 3D floating body ($B_x = 0, 30, 300\ \mu\text{T}$): $B=0$ control within 2 % of the earlier RZ thruster (13.65 nN); $1\times$ LEO ($30\ \mu\text{T}\ \perp$) holds settled at 6 $\mu$s ($\Delta F = -0.75\ \%$, $\Delta\varphi = +2.6\ \text{V}$); $10\times$ chokes through 150 V |

*(Frozen `stage_id`s are retained from initial evidence commitment so all manifests and verdicts under `reference_results/` remain intact.)*

## Commands

```bash
conda activate warpx-cpu-mpich-dev
python ../../run_ladder.py --group ladder_3d
```
