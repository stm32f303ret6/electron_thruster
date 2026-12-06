# `collection.slender_450km_night_curve`: settled slender-can $I(\varphi)$ at 450 km night median (2024)

Parameter-only bias sweep executing [`../fixed_bias_can/`](../fixed_bias_can/README.md) verbatim (zero private physics code) for the closed slender cylinder (`Ø10 × 30.5 mm`, $L/r = 6.1$, $A_{\mathrm{geom}} = 11.15\ \mathrm{cm}^2$) at $+4.4, +14.0, +40.0\ \mathrm{V}$ ($25\,m_e$, $23\ \mu\mathrm{s}$, `cell = 0.5 mm`, empty start, supply-sized open mirror domains) in the **450 km 2024 night-side median ionosphere** (`18–06 h` local solar time). Companion: [`../slender_450km_day_curve/`](../slender_450km_day_curve/README.md).

**Used by the mission model.** With the day-side curve, these three points fit the plasma-aware collection law of [`model/simple/simple_model.py`](../../../model/simple/simple_model.py) ($\alpha(r/\lambda_D) = 0.7375\,(\max(r/\lambda_D, 1.60)/2)^{-0.2195}$, $\beta A = 9.237\ \mathrm{cm}^2$; train residuals −1.3 to +2.2 %), the law behind every mission number in the README and the paper.

## Plasma state moved (vs `collection.slender_curve`)

| Parameter | `slender_curve` (capstone) | this stage (450 km night median) | source |
|---|---:|---:|---|
| $n_0$ | $1.627\times 10^{12}\ \mathrm{m}^{-3}$ | **$5.918\times 10^{11}\ \mathrm{m}^{-3}$** ($0.364\times$) | median of night rows (`18–06 h` LST) |
| $T_e$ | $1318.8\ \mathrm{K}$ ($113.6\ \mathrm{meV}$) | **$1220.0\ \mathrm{K}$ ($105.1\ \mathrm{meV}$)** | same rows |
| $T_i$ | $936.2\ \mathrm{K}$ | **$1086.0\ \mathrm{K}$** | same rows |
| $\lambda_D$, $r/\lambda_D$ | $1.96\ \mathrm{mm}$, $2.54$ | **$3.13\ \mathrm{mm}$, $1.60$** | |
| $I_{\mathrm{th}} = A_{\mathrm{geom}} j_{\mathrm{th}}$ | $16.41\ \mu\mathrm{A}$ | **$5.74\ \mu\mathrm{A}$** ($0.350\times$) | $2.86\times$ lower thermal flux |
| `ee_coulomb_log` | `8090` | **`19789`** | holds $\nu_{ee} = 1.00\times 10^6\ \mathrm{s}^{-1}$ |

Rows: `orbit_sims/validation_cases/slender_can/450km_station_keeping_2024/results/station_keeping.csv` (near-equatorial $0.5^\circ$, IRI-2020 5-min rows over 2024; separate medians of $n_e, T_e, T_i$, matched within `< 0.5 %` by actual orbit rows). Unlike a single-current floating thruster run, this 3-point curve directly separates $\alpha$ from $\beta A$ at $r/\lambda_D = 1.60$ on the exact same no-reservoir open-supply deck as `slender_curve`.

## Pre-registered predictions (2026-12-01, before any run)

| Scenario | Bias | $\chi$ | Box $r_{\max}$ | **P1** (fixed $\alpha=0.7039, \beta A=8.905$) | **P3** (`thin_plasma` $\beta\propto(r/\lambda_D)^{-0.586}$) | **P2** ($r/\lambda_D$ $\alpha=0.7947$) |
|---|---:|---:|---:|---:|---:|---:|
| `4p4V` | $+4.4\ \mathrm{V}$ | 41.9 | 56 mm | $0.0645\ \mathrm{mA}$ | $0.0848\ \mathrm{mA}$ | $0.0908\ \mathrm{mA}$ |
| `14V` | $+14.0\ \mathrm{V}$ | 133.2 | 88 mm | $0.1441\ \mathrm{mA}$ | $0.1894\ \mathrm{mA}$ | $0.2248\ \mathrm{mA}$ |
| `40V` | $+40.0\ \mathrm{V}$ | 380.5 | 136 mm | $0.3006\ \mathrm{mA}$ | $0.3952\ \mathrm{mA}$ | $0.5158\ \mathrm{mA}$ |

- **P1 (paper's current law):** $\alpha = 0.7039$, $\beta A = 8.905\ \mathrm{cm}^2$ — law holds unchanged at night.
- **P3 (`thin_plasma` trend):** $\alpha \approx 0.704$, $\beta A \approx 11.7\ \mathrm{cm}^2$ (+31 % prefactor boost; mission law conservative).
- **P2 ($r/\lambda_D$ similarity):** $\alpha \approx 0.795$, $\beta A \approx 8.91\ \mathrm{cm}^2$ (exponent rises toward sphere OML as $r/\lambda_D$ falls $2.54 \to 1.60$; mission law strongly conservative).
- **Supply margin:** $S_{\mathrm{P1}} \in [0.17, 0.21]$ ($S_{\mathrm{P3}} \le 0.28$, $S_{\mathrm{P2}} \le 0.30 \ll 0.50$) and $18\text{--}43\,\lambda_D$ radial standoff.
- **Future `+100 V` extension:** modular — add a `100V` scenario (`r_max = 192 mm`) later and re-run `analyze.py --runs` over all 4 completed outputs without re-running `4.4 / 14 / 40 V`.

## Measured results (2026-12-02, cohort `joint_3c9ad96d` — PASS)

Executed sequentially on the RTX 3060 (`16.84 GPU-h` total: `1.81 + 4.58 + 10.45 h`). Analysis `20261202T150713Z_077bb162` under pre-registered policy `collection.slender_450km_night_curve.v1`: **PASS — all 4 required gates** (plus reported residual gate PASS).

| Scenario | Bias $\varphi$ [V] | $\chi$ | Box $r_{\max}$ | Settled $I_e$ [mA] | Boost ($I_e/I_{\mathrm{th}}$) | Supply $S$ | Drift / crossing | Fit residual |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `4p4V` | 4.4 | 41.9 | 56 mm | $0.0885 \pm 0.0001$ | $15.43\times$ | 0.291 | $-0.00042$ | $-0.95\,\%$ |
| `14V` | 14.0 | 133.2 | 88 mm | $0.2075 \pm 0.0003$ | $36.18\times$ | 0.276 | $-0.00406$ | $+2.02\,\%$ |
| `40V` | 40.0 | 380.5 | 136 mm | $0.4797 \pm 0.0005$ | $83.62\times$ | 0.267 | $-0.00658$ | $-1.04\,\%$ |

- **Power-law fit:** **$\alpha = 0.7727$**, **$\beta A = 9.343\ \mathrm{cm}^2$** ($\beta = 0.838$ on $11.15\ \mathrm{cm}^2$), max residual **$2.02\,\%$** ($\le 5\,\%$).
- **Gate margins:** `members_supply_S_max = 0.291 <= 0.50`; `members_drift_max = 0.0066 <= 0.03` (4.5× margin; zero 40 V sheath oscillation, `phi_far_rms = 0.118 kTe`, `boltzmann_maxdev = 0.016–0.027`); `members_oml_max = 0.360 <= 1.05`; `members_injection_maxdev = 0.00077 <= 0.05`.
- **Physics reading vs pre-registered predictions:**
  - Measured currents sit **+37.2 to +59.6 % above P1** (`0.0645 / 0.1441 / 0.3006 mA`) and closely track **P2 ($r/\lambda_D$ similarity)** (`0.0908 / 0.2248 / 0.5158 mA`, within `−2.5 / −7.7 / −7.0 %`).
  - Across all three slender plasma states (`slender_curve` → `slender_450km_day_curve` → `slender_450km_night_curve`, $r/\lambda_D = 2.54 \to 2.12 \to 1.60$), the fitted parameters follow a clean monotonic scaling: **$\alpha = 0.7039 \to 0.7305 \to 0.7727$** ($\alpha \propto (r/\lambda_D)^{-0.202}$ across all three pairs to `< 0.3 %`!) while $\beta A$ drifts only weakly (`8.905 → 9.144 → 9.343 cm²`, `+4.9 %` total).
  - Consequence for the legacy `mission_model.py` law (P1, the paper's law when this ran): **strongly conservative on the 450 km night side** — implied night-median floats at the 200 / 350 / 500 V slender currents (`0.337 / 0.786 / 1.346 mA`) drop by **~45–54 %**, from P1's `47.0 / 157.1 / 337.2 V` down to **25.6 / 76.9 / 154.4 V**.
- Curated evidence: [`reference_results/`](reference_results/).

## Running

Estimated RTX 3060 cost: `~1.9 + 3.7 + 8.7 ≈ 14.2 GPU-h` total.

```bash
conda activate warpx-cpu-mpich-dev
cd pic_sims/collection_model/fixed_bias_can
for s in 4p4V 14V 40V; do
  python simulation.py --config ../slender_450km_night_curve/config.yaml \
      --outputs-dir ../slender_450km_night_curve/outputs --scenario "$s"
done
python analyze.py --runs ../slender_450km_night_curve/outputs/<r1> \
    ../slender_450km_night_curve/outputs/<r2> ../slender_450km_night_curve/outputs/<r3> \
    --policy ../slender_450km_night_curve/acceptance.yaml \
    --results-dir ../slender_450km_night_curve/results
```
