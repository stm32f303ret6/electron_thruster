# `collection.ion_mass_equivalence`: ion-mass independence at +14 V

Parameter-only study executing [`../fixed_bias_can/`](../fixed_bias_can/README.md) verbatim (zero private physics code) at $m_i / m_e \in \{25, 100, 400\}$ for the closed slender cylinder (`Ø10 × 30.5 mm`, $+14\ \mathrm{V}$, $80\ \mathrm{mm}$ mirror box, $22.9\ \mu\mathrm{s}$).

## Why this study exists

The concept-validation ladder and thruster capstone run at $m_i = 400\,m_e$. For an electron-attracting body ($\varphi > 0$) in electrostatic steady state, repelled ions obey the Boltzmann relation $n_i(\mathbf{r}) = n_0 \exp(-e\varphi / kT_i)$, which is independent of ion mass; $m_i$ only sets the settling speed ($t_{\mathrm{cross}} = r_{\max}/c_s \propto \sqrt{m_i}$). This cohort verifies directly in WarpX that lowering $m_i$ to $25\,m_e$ reproduces the $400\,m_e$ settled current, authorizing `25 mₑ` for [`../slender_curve/`](../slender_curve/README.md).

## Committed cohort result (`joint_d0306b04` — PASS)

| Scenario | $m_i / m_e$ | Settled $I_e$ [mA] | vs $400\,m_e$ | Drift / crossing | Supply $S$ | Verdict |
|---|---:|---:|---:|---:|---:|---|
| `m25` | 25 | $0.3852 \pm 0.0006$ | **−0.48 %** | 0.0014 | 0.217 | PASS |
| `m100` | 100 | $0.3854 \pm 0.0004$ | **−0.43 %** | 0.0075 | 0.217 | PASS |
| `m400` | 400 | $0.3870 \pm 0.0005$ | reference | 0.0063 | 0.218 | PASS |

- **Cohort gate `mass_independence`:** `0.48 % <= 3.0 %` (**PASS**).
- **Cohort gate `members_settled`:** max `0.75 %/crossing <= 3.0 %` (**PASS**).
- **Cohort gate `members_supply_safe`:** max `S = 0.218 <= 0.50` (**PASS**).
- **Reported gates:** `ions_boltzmann_all_masses = 0.061 <= 0.15` (PASS); `trapping_independent_of_mass = 0.0199 <= 0.02` (PASS).

See [`reference_results/REFERENCE.md`](reference_results/REFERENCE.md) for provenance.

## Re-running

```bash
conda activate warpx-cpu-mpich-dev
python ../../run_ladder.py --stages collection.ion_mass_equivalence
```
