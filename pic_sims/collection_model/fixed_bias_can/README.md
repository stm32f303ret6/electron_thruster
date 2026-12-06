# `collection.fixed_bias_can`: settled closed-cylinder current collection

Electrostatic RZ WarpX PIC deck for a closed conducting cylinder (`Ø10 × 30.5 mm`, $L/r = 6.1$, $A_{\mathrm{geom}} = 11.15\ \mathrm{cm}^2$) held at a fixed positive bias in the capstone plasma row ($n_0 = 1.627\times 10^{12}\ \mathrm{m}^{-3}$, $T_e = 1318.8\ \mathrm{K}$, $T_i = 936.2\ \mathrm{K}$).

This folder owns the closed-cylinder PIC and analysis code. Two parameter-only studies inside [`../`](../README.md) execute this exact code with zero private scripts:

- [`../ion_mass_equivalence/`](../ion_mass_equivalence/README.md) — proves lowering $m_i$ from $400 \to 100 \to 25\,m_e$ at $+14\ \mathrm{V}$ changes settled current by **0.48 %** (`PASS`).
- [`../slender_curve/`](../slender_curve/README.md) — sweeps $+4.4, +14, +40\ \mathrm{V}$ at $25\,m_e$ to calibrate the settled slender-can collection law; it is now the held-out test of the mission model [`model/simple/simple_model.py`](../../../model/simple/simple_model.py), which is fitted on the 450 km day and night curves (it first fed the legacy [`model/mission_model.py`](../../../model/mission_model.py)).

## Physics & numerical protocol

| Choice | Value | Why |
|---|---|---|
| Body | Closed EB cylinder, $r = 5\ \mathrm{mm}$, $L = 30.5\ \mathrm{mm}$ | Outer collecting skin of the slender can (no gun, no aperture) |
| Boundary & supply | Open Dirichlet walls, one-sided Maxwellian flux, **no reservoir** | Domain sized (`size_domains.py`) so collected current stays $S = I_{\mathrm{body}}/I_{\mathrm{inj}} \le 0.5$ |
| Symmetry | Midplane mirror ($z \in [0, z_{\mathrm{half}}]$, Neumann/reflecting at $z=0$) | Halves compute with identical $S$ |
| Start-up | `initial_fill: empty` | Avoids artificial $t=0$ bound electrons born inside the biased sheath |
| Weak collisions | Binary e–e Coulomb, $\ln\Lambda = 8090$ ($\nu_{ee} \approx 10^6\ \mathrm{s}^{-1}$), per-cell `correct_energy_momentum: true` | Saturates trapped-electron orbits on a $23\ \mu\mathrm{s}$ clock instead of ms physical times |
| Grid | $\Delta r = \Delta z = 0.5\ \mathrm{mm}$ ($\lambda_{De}/\Delta x = 3.93$, 10 cells/radius), `ppc = 16` | Resolves sheath and cylinder cleanly over $80\text{--}128\ \mathrm{mm}$ boxes |
| Pause/resume | Epoch chains via [`run_chain.py`](run_chain.py) + [`ladder_contract.py`](../../ladder_contract.py) | Long runs survive interruption cleanly |

## Committed anchor result (`+14 V, 25 mₑ`)

Reference bundle: [`reference_results/20261122T220908Z_coll_14V_m25_mirror_empty_8x_nu1e6_ec_6002e179/`](reference_results/20261122T220908Z_coll_14V_m25_mirror_empty_8x_nu1e6_ec_6002e179/REFERENCE.md) (**PASS** on all 4 required gates).

| Metric | Value | Gate |
|---|---|---|
| Settled electron current $I_e$ | **$0.3852 \pm 0.0006\ \mathrm{mA}$** | below OML ($0.189 \le 1.05$) |
| Supply margin $S$ | `0.217` | $\le 0.50$ |
| Late drift per ion crossing | `0.0014` | $\le 0.03$ |
| Analytic injection closure | `0.9996` | $1.00 \pm 0.05$ |
| Repelled-ion Boltzmann max dev | `0.061` | reported ($\le 0.15$) |

## Commands

```bash
conda activate warpx-cpu-mpich-dev

# unit tests (no WarpX required)
PYTHONPATH="" PYTHONNOUSERSITE=1 python -m pytest tests/ -q

# single anchor run (+14 V, 25 me; ~3.6 GPU-h on RTX 3060)
python simulation.py
python analyze.py --run outputs/<run-id> --policy acceptance.yaml

# full collection_model group via root runner
python ../../run_ladder.py --group collection
```
