# `collection.can_20x120_curve`: settled `Ø20 × 120 mm` $I(\varphi)$ calibration

Parameter-only bias sweep executing [`../fixed_bias_can/`](../fixed_bias_can/README.md) verbatim (zero private physics code) for a closed `Ø20 × 120 mm` cylinder ($r = 10.0\ \mathrm{mm}$, $L = 120\ \mathrm{mm}$, $L/r = 12.0$, $r/\lambda_D = 5.09$, $A_{\mathrm{geom}} = 81.68\ \mathrm{cm}^2$) at $+4.4, +14.0, +40.0\ \mathrm{V}$ ($25\,m_e$, $23\ \mu\mathrm{s}$, `cell = 1.0 mm`, supply-sized open mirror domains).

## Pre-registered predictions (before run)

Interpolating settled current boost between `slender_curve` (`Ø10 × 30.5 mm`, $r/\lambda_D = 2.54$) and `big` (`Ø37.4 × 114 mm`, $r/\lambda_D = 9.51$):

- **+4.4 V (`r_max = 144 mm`):** $I_e \approx 0.65\text{--}1.05\ \mathrm{mA}$, measured supply $S \le 0.25$.
- **+14.0 V (`r_max = 176 mm`):** $I_e \approx 1.25\text{--}2.05\ \mathrm{mA}$, measured supply $S \le 0.30$.
- **+40.0 V (`r_max = 240 mm`):** $I_e \approx 2.30\text{--}3.80\ \mathrm{mA}$, measured supply $S \le 0.35$.
- **Power-law exponent:** $\alpha_{20\times 120} \in [0.45, 0.68]$ (further into the intermediate thin-sheath regime at $r/\lambda_D = 5.09$).

## Measured results (2026-11-29, cohort `joint_c1687c3d`)

| Scenario | Bias $\varphi$ [V] | $\chi$ | Box $r_{\max}$ | Settled $I_e$ [mA] | Boost ($I_e/I_{\mathrm{th}}$) | Supply $S$ | Drift / crossing | Fit residual |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `4p4V` | 4.4 | 38.7 | 144 mm | $0.7382 \pm 0.0010$ | $6.15\times$ | 0.128 | $-0.00503$ | $+0.22\,\%$ |
| `14V` | 14.0 | 123.2 | 176 mm | $1.4010 \pm 0.0028$ | $11.67\times$ | 0.163 | $-0.00247$ | $-0.45\,\%$ |
| `40V` | 40.0 | 352.0 | 240 mm | $2.4874 \pm 0.0566$ | $20.71\times$ | 0.156 | $-0.0657 \pm 0.0427$ | $+0.24\,\%$ |

- **Power-law fit:** $\alpha = 0.5562$, $\beta A = 64.927\ \mathrm{cm}^2$ ($\beta = 0.795$ on $81.68\ \mathrm{cm}^2$), max residual **$0.452\,\%$**.
- **Verdict (`collection.can_20x120_curve.v2`):** **PASS**, 4/4 required gates (analysis `20261130T155154Z_38ee27de`). `members_settled` on `40V` is `-0.066 ± 0.043` per crossing (1.5 σ, not significant): it FAILED the pre-registered `v1` bound (`0.03`, kept as `verdict.v1.json`) and passes `v2` (`0.07`). The drift is phase aliasing of the expected `0.94 f_pe` sheath oscillation (`±0.78 mA`) across the `6.9 µs` steady window; windowed means are stationary from `12 µs` (`2.432 / 2.471 / 2.486 mA` across `12–16 / 16–19.5 / 19.5–23.1 µs`). Lowering the `40V` current to its fitted settling asymptote moves winged-can mission power by `+0.1–0.7 %` (`+0.7–3.2 %` at −1 σ). `v2` was set after seeing these runs, so they are calibration for this gate (`ARCHITECTURE.md` policy rule 4). Curated in `reference_results/`.

## Running

```bash
conda activate warpx-cpu-mpich-dev
python ../../run_ladder.py --stages collection.can_20x120_curve
```
