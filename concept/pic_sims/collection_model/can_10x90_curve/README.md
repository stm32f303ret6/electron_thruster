# `collection.can_10x90_curve`: settled `Ø10 × 90 mm` $I(\varphi)$ calibration

Parameter-only bias sweep executing [`../fixed_bias_can/`](../fixed_bias_can/README.md) verbatim for a closed `Ø10 × 90 mm` cylinder ($L/r = 18.0$, $r/\lambda_D = 2.54$, $A_{\mathrm{geom}} = 29.85\ \mathrm{cm}^2$), the body of `can_10x90_winged`, at $+4.4, +14.0, +40.0\ \mathrm{V}$. Numerics and domains are those of [`../can_15x90_curve/`](../can_15x90_curve/README.md) (1.0 mm cells); radius and plasma are those of [`../slender_curve/`](../slender_curve/README.md), so the difference from it is the length (plus the 5–7 % cell-size systematic).

**Status: PASS (2026-12-06, `joint_beac8523`).** The can is simulated alone: the solar wings of `can_10x90_winged` are not in this deck (`spacecraft/collection/wings_3d/` tests them in 3D).

## Pre-registered predictions (before run)

Upper end: the slender can's current scaled by skin area (α = 0.704). Lower end: α = 0.50 (infinite-cylinder OML) with β = 0.80.

| Bias | $I_e$ range |
|---|---|
| +4.4 V | 0.22–0.47 mA |
| +14 V | 0.39–1.03 mA |
| +40 V | 0.66–2.19 mA |

Expected exponent: α in [0.50, 0.70].

## Measured results (2026-12-06)

| Bias | $I_e$ [mA] | $I_e/I_{\mathrm{th}}$ | Supply $S$ | Drift / crossing |
|---|---:|---:|---:|---:|
| +4.4 V | 0.3090 ± 0.0016 | 7.0 | 0.077 | −0.002 |
| +14 V | 0.6542 ± 0.0016 | 14.9 | 0.092 | 0.000 |
| +40 V | 1.3017 ± 0.0375 | 29.7 | 0.109 | −0.037 ± 0.034 |

- **Fit:** $\alpha = 0.658$, $\beta A = 18.62\ \mathrm{cm}^2$ ($\beta = 0.62$ on the geometric area), residual 0.03 %. All three currents and α are inside the predicted ranges.
- **Verdict (`v1`):** PASS, 4/4 required gates. The 40 V current oscillates as in `can_15x90_curve`.
- **Length:** 2.7× the slender can's area collects 1.6–1.8× its current. A line through the two lengths at 14 V puts about a third of this can's current around its two ends.
- The runs were made with uncommitted changes in the repository (recorded in the manifests).

## Running

`run_ladder.py --stages collection.can_10x90_curve` also re-runs every stage it depends on. To run only this curve (`warpx-cpu-mpich-dev` environment, from `concept/pic_sims/`):

```bash
for s in 4p4V 14V 40V; do
  python collection_model/fixed_bias_can/simulation.py --scenario $s \
    --config collection_model/can_10x90_curve/config.yaml \
    --outputs-dir collection_model/can_10x90_curve/outputs
done
```
