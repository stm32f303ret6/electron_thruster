# `collection.slender_curve`: settled slender-can $I(\varphi)$ calibration

Parameter-only bias sweep executing [`../fixed_bias_can/`](../fixed_bias_can/README.md) verbatim (zero private physics code) at $+4.4, +14.0, +40.0\ \mathrm{V}$ ($25\,m_e$, $23\ \mu\mathrm{s}$, supply-sized open mirror domains). Its committed `reference_results/` calibrated the slender-can return-current law in the legacy [`model/mission_model.py`](../../../model/mission_model.py); in the mission model [`model/simple/simple_model.py`](../../../model/simple/simple_model.py) they are the held-out test of the law fitted on the 450 km day and night curves (+1.5 / +2.8 / +0.5 % at 4.4 / 14 / 40 V).

## Committed curve points (all 3 PASS required gates)

| Scenario | Bias $\varphi$ [V] | $\chi = e\varphi / kT_e$ | Box $r_{\max}$ | Settled $I_e$ [mA] | Supply $S$ | Drift / crossing | Fit residual |
|---|---:|---:|---:|---:|---:|---:|---:|
| `4p4V` | 4.4 | 38.7 | 48 mm | $0.1758 \pm 0.0002$ | 0.275 | 0.0001 | −0.58 % |
| `14V` | 14.0 | 123.2 | 80 mm | $0.3852 \pm 0.0006$ | 0.217 | 0.0014 | +1.23 % |
| `40V` | 40.0 | 352.0 | 128 mm | $0.8186 \pm 0.0265$ | 0.180 | 0.0172 | −0.64 % |

## Power-law fit ($I_e = \beta A\,j_{\mathrm{th}}(1+\chi)^\alpha$)

- **$\alpha_{\mathrm{slender}} = 0.7039$** (physically between sphere OML `1.0` and infinite-cylinder OML `0.5`)
- **$\beta A_{\mathrm{slender}} = 8.905\ \mathrm{cm}^2$** ($\beta = 0.799$ on $A_{\mathrm{geom}} = 11.15\ \mathrm{cm}^2$)
- **Validated $\chi$ envelope:** `38.7 – 352.0` (residuals within $\pm 1.2\,\%$)

### Disclosed numerical systematics

1. **Grid resolution:** `0.5 mm` vs `1.0 mm` cells shifts current by ~5–7 % (higher current at finer grid → slightly lower float, conservative sign).
2. **40 V sheath–plasma oscillation:** A mode near $0.94 f_{pe}$ grows at $+40\ \mathrm{V}$, bounding mass sensitivity there to ~$\pm 3\text{--}5\,\%$.
3. **Boosted weak collisions:** Energy-corrected e–e Coulomb collisions ($\nu_{ee} \approx 10^6\ \mathrm{s}^{-1}$) saturate trapped sheath electrons in $23\ \mu\mathrm{s}$, adding ~+2–4 % over the collisionless lower bound.

See [`reference_results/REFERENCE.md`](reference_results/REFERENCE.md) for provenance.

## Re-running

```bash
conda activate warpx-cpu-mpich-dev
python ../../run_ladder.py --stages collection.slender_curve
```
