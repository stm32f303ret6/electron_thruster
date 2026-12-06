# `collection.slender_450km_day_curve`: settled slender-can $I(\varphi)$ at 450 km day median (2024)

Parameter-only bias sweep executing [`../fixed_bias_can/`](../fixed_bias_can/README.md) verbatim (zero private physics code) for the closed slender cylinder (`Ø10 × 30.5 mm`, $L/r = 6.1$, $A_{\mathrm{geom}} = 11.15\ \mathrm{cm}^2$) at $+4.4, +14.0, +40.0\ \mathrm{V}$ ($25\,m_e$, $23\ \mu\mathrm{s}$, `cell = 0.5 mm`, empty start, supply-sized open mirror domains) in the **450 km 2024 day-side median ionosphere** (`06–18 h` local solar time). Companion: [`../slender_450km_night_curve/`](../slender_450km_night_curve/README.md).

**Used by the mission model.** With the night-side curve, these three points fit the plasma-aware collection law of [`model/simple/simple_model.py`](../../../model/simple/simple_model.py) ($\alpha(r/\lambda_D) = 0.7375\,(\max(r/\lambda_D, 1.60)/2)^{-0.2195}$, $\beta A = 9.237\ \mathrm{cm}^2$; train residuals −1.3 to +2.2 %), the law behind every mission number in the README and the paper.

## Plasma state moved (vs `collection.slender_curve`)

| Parameter | `slender_curve` (capstone) | this stage (450 km day median) | source |
|---|---:|---:|---|
| $n_0$ | $1.627\times 10^{12}\ \mathrm{m}^{-3}$ | **$1.433\times 10^{12}\ \mathrm{m}^{-3}$** | median of day rows (`06–18 h` LST) |
| $T_e$ | $1318.8\ \mathrm{K}$ ($113.6\ \mathrm{meV}$) | **$1678.0\ \mathrm{K}$ ($144.6\ \mathrm{meV}$)** | same rows |
| $T_i$ | $936.2\ \mathrm{K}$ | **$1289.0\ \mathrm{K}$** | same rows |
| $\lambda_D$, $r/\lambda_D$ | $1.96\ \mathrm{mm}$, $2.54$ | **$2.36\ \mathrm{mm}$, $2.12$** | |
| $I_{\mathrm{th}} = A_{\mathrm{geom}} j_{\mathrm{th}}$ | $16.41\ \mu\mathrm{A}$ | **$16.29\ \mu\mathrm{A}$** ($0.993\times$) | nearly constant thermal flux |
| `ee_coulomb_log` | `8090` | **`13183`** | holds $\nu_{ee} = 1.00\times 10^6\ \mathrm{s}^{-1}$ |

Rows: `orbit_sims/validation_cases/slender_can/450km_station_keeping_2024/results/station_keeping.csv` (near-equatorial $0.5^\circ$, IRI-2020 5-min rows over 2024; separate medians of $n_e, T_e, T_i$, matched within `< 0.5 %` by actual orbit rows). Because $j_{\mathrm{th}} \propto n_0\sqrt{T_e}$ is `99.3 %` identical to the capstone row, this curve isolates the $T_e$ scaling ($\chi = e\varphi/kT_e$) and mild $r/\lambda_D$ thickening (`2.54 → 2.12`) on the exact same deck as `slender_curve`.

## Pre-registered predictions (2026-12-01, before any run)

| Scenario | Bias | $\chi$ | Box $r_{\max}$ | **P1** (fixed $\alpha=0.7039, \beta A=8.905$) | **P3** (`thin_plasma` $\beta\propto(r/\lambda_D)^{-0.586}$) | **P2** ($r/\lambda_D$ $\alpha=0.7384$) |
|---|---:|---:|---:|---:|---:|---:|
| `4p4V` | $+4.4\ \mathrm{V}$ | 30.4 | 48 mm | $0.1473\ \mathrm{mA}$ | $0.1640\ \mathrm{mA}$ | $0.1659\ \mathrm{mA}$ |
| `14V` | $+14.0\ \mathrm{V}$ | 96.8 | 80 mm | $0.3275\ \mathrm{mA}$ | $0.3648\ \mathrm{mA}$ | $0.3836\ \mathrm{mA}$ |
| `40V` | $+40.0\ \mathrm{V}$ | 276.6 | 128 mm | $0.6826\ \mathrm{mA}$ | $0.7602\ \mathrm{mA}$ | $0.8287\ \mathrm{mA}$ |

- **P1 (paper's current law):** $\alpha = 0.7039$, $\beta A = 8.905\ \mathrm{cm}^2$ — current drops ~15–17 % vs `slender_curve` at fixed voltage purely because higher $T_e$ lowers $\chi = e\varphi/kT_e$ at fixed $j_{\mathrm{th}}$.
- **P3 / P2 (sheath thickening):** $\beta A \to 9.92\ \mathrm{cm}^2$ or $\alpha \to 0.738$, recovering part of the $T_e$ tax.
- **Supply margin:** $S \in [0.15, 0.26] \ll 0.50$ across all scenarios and hypotheses.

## Measured results (2026-12-01, cohort `joint_b1371582` — PASS)

Executed sequentially on the RTX 3060 (`13.01 GPU-h` total: `1.65 + 3.39 + 7.97 h`). Analysis `20261201T205739Z_c63287a8` under pre-registered policy `collection.slender_450km_day_curve.v1`: **PASS — all 4 required gates** (plus reported residual gate PASS).

| Scenario | Bias $\varphi$ [V] | $\chi$ | Box $r_{\max}$ | Settled $I_e$ [mA] | Boost ($I_e/I_{\mathrm{th}}$) | Supply $S$ | Drift / crossing | Fit residual |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `4p4V` | 4.4 | 30.4 | 48 mm | $0.1674 \pm 0.0002$ | $10.28\times$ | 0.264 | $+0.00039$ | $-1.01\,\%$ |
| `14V` | 14.0 | 96.8 | 80 mm | $0.3719 \pm 0.0004$ | $22.83\times$ | 0.211 | $-0.00063$ | $+2.14\,\%$ |
| `40V` | 40.0 | 276.6 | 128 mm | $0.8229 \pm 0.0008$ | $50.51\times$ | 0.182 | $-0.00310$ | $-1.10\,\%$ |

- **Power-law fit:** **$\alpha = 0.7305$**, **$\beta A = 9.144\ \mathrm{cm}^2$** ($\beta = 0.820$ on $11.15\ \mathrm{cm}^2$), max residual **$2.14\,\%$** ($\le 5\,\%$).
- **Gate margins:** `members_supply_S_max = 0.264 <= 0.50`; `members_drift_max = 0.0031 <= 0.03` (10× margin; no 40 V sheath oscillation, `phi_far_rms = 0.21 kTe`, `boltzmann_maxdev = 0.013–0.042`); `members_oml_max = 0.327 <= 1.05`; `members_injection_maxdev = 0.0010 <= 0.05`.
- **Physics reading vs pre-registered predictions:**
  - Measured currents sit **+13.6 to +20.6 % above P1** (`0.1473 / 0.3275 / 0.6826 mA`) and land squarely on **P2 ($r/\lambda_D$ similarity)** (`0.1659 / 0.3836 / 0.8287 mA`, within `+0.9 / −3.0 / −0.7 %`).
  - $\beta A$ barely changes (`8.91 → 9.14 cm²`, `+2.7 %`), while **$\alpha$ rises `0.7039 → 0.7305`** (`+0.027`, matching P2's `0.7384`) as $r/\lambda_D$ drops `2.54 → 2.12`.
  - Consequence for the legacy `mission_model.py` law (P1, the paper's law when this ran): **conservative on the 450 km day side** — implied day-median floats at the 200 / 350 / 500 V slender currents (`0.337 / 0.786 / 1.346 mA`) are **11.8 / 38.1 / 79.8 V** vs P1's `14.6 / 48.9 / 105.2 V` (`−19 to −24 %`), virtually canceling the +27 % $T_e$ penalty relative to the capstone row (`11.3 / 38.1 / 81.9 V`).
- Curated evidence: [`reference_results/`](reference_results/).

## Running

Estimated RTX 3060 cost: `~1.9 + 3.6 + 8.3 ≈ 13.7 GPU-h` total.

```bash
conda activate warpx-cpu-mpich-dev
cd pic_sims/collection_model/fixed_bias_can
for s in 4p4V 14V 40V; do
  python simulation.py --config ../slender_450km_day_curve/config.yaml \
      --outputs-dir ../slender_450km_day_curve/outputs --scenario "$s"
done
python analyze.py --runs ../slender_450km_day_curve/outputs/<r1> \
    ../slender_450km_day_curve/outputs/<r2> ../slender_450km_day_curve/outputs/<r3> \
    --policy ../slender_450km_day_curve/acceptance.yaml \
    --results-dir ../slender_450km_day_curve/results
```
