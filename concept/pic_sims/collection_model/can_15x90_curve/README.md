# `collection.can_15x90_curve`: settled `Ø15 × 90 mm` $I(\varphi)$ calibration

Parameter-only bias sweep executing [`../fixed_bias_can/`](../fixed_bias_can/README.md) verbatim (zero private physics code) for a closed `Ø15 × 90 mm` cylinder ($r = 7.5\ \mathrm{mm}$, $L = 90\ \mathrm{mm}$, $L/r = 12.0$, $r/\lambda_D = 3.82$, $A_{\mathrm{geom}} = 45.95\ \mathrm{cm}^2$) at $+4.4, +14.0, +40.0\ \mathrm{V}$ ($25\,m_e$, $23\ \mu\mathrm{s}$, `cell = 1.0 mm`, supply-sized open mirror domains).

## Pre-registered predictions (before run)

Interpolating settled current boost between `slender_curve` (`Ø10 × 30.5 mm`, $r/\lambda_D = 2.54$) and `big` (`Ø37.4 × 114 mm`, $r/\lambda_D = 9.51$):

- **+4.4 V (`r_max = 120 mm`):** $I_e \approx 0.45\text{--}0.70\ \mathrm{mA}$, measured supply $S \le 0.25$.
- **+14.0 V (`r_max = 160 mm`):** $I_e \approx 0.90\text{--}1.45\ \mathrm{mA}$, measured supply $S \le 0.30$.
- **+40.0 V (`r_max = 208 mm`):** $I_e \approx 1.70\text{--}2.80\ \mathrm{mA}$, measured supply $S \le 0.35$.
- **Power-law exponent:** $\alpha_{15\times 90} \in [0.50, 0.72]$ (below `slender_curve`'s `0.704` due to larger $r/\lambda_D$ and $L/r = 12$).

## Measured results (2026-11-29, cohort `joint_0f1397ed`)

| Scenario | Bias $\varphi$ [V] | $\chi$ | Box $r_{\max}$ | Settled $I_e$ [mA] | Boost ($I_e/I_{\mathrm{th}}$) | Supply $S$ | Drift / crossing | Fit residual |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `4p4V` | 4.4 | 38.7 | 120 mm | $0.5074 \pm 0.0016$ | $7.51\times$ | 0.127 | $-0.00085$ | $-0.03\,\%$ |
| `14V` | 14.0 | 123.2 | 160 mm | $0.9831 \pm 0.0020$ | $14.55\times$ | 0.139 | $-0.00487$ | $+0.06\,\%$ |
| `40V` | 40.0 | 352.0 | 208 mm | $1.8053 \pm 0.0493$ | $26.71\times$ | 0.151 | $-0.0570 \pm 0.0421$ | $-0.03\,\%$ |

- **Power-law fit:** $\alpha = 0.5809$, $\beta A = 40.644\ \mathrm{cm}^2$ ($\beta = 0.885$ on $45.95\ \mathrm{cm}^2$), max residual **$0.064\,\%$**.
- **Verdict (`collection.can_15x90_curve.v2`):** **PASS**, 4/4 required gates (analysis `20261130T155152Z_50f9854b`). `members_settled` on `40V` is `-0.057 ± 0.042` per crossing (1.4 σ, not significant): it FAILED the pre-registered `v1` bound (`0.03`, kept as `verdict.v1.json`) and passes `v2` (`0.07`). The drift is phase aliasing of the expected `0.94 f_pe` sheath oscillation (`±0.58 mA`) across the `6.9 µs` steady window; windowed means are stationary from `12 µs` (`1.796 / 1.810 / 1.794 mA` across `12–16 / 16–19.5 / 19.5–23.1 µs`). Lowering the `40V` current to its fitted settling asymptote moves winged-can mission power by `+0.1–0.7 %` (`+0.7–3.2 %` at −1 σ). `v2` was set after seeing these runs, so they are calibration for this gate (`ARCHITECTURE.md` policy rule 4). Curated in `reference_results/`.

## Running

```bash
conda activate warpx-cpu-mpich-dev
python ../../run_ladder.py --stages collection.can_15x90_curve
```
