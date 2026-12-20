# Reference result: `collection.fixed_bias_can` (+14 V, 25 mₑ anchor)

- **Run ID:** `20261122T220908Z_coll_14V_m25_mirror_empty_8x_nu1e6_ec_6002e179`
- **Analysis ID:** `20261123T014511Z_c09cd126`
- **Verdict:** **PASS** (all 4 required gates pass: `supply_margin = 0.217`, `settled = 0.0014/crossing`, `below_oml_ceiling = 0.189`, `injection_matches_analytic = 0.9996`).
- **Measured current:** $I_e = 0.3852 \pm 0.0006\ \mathrm{mA}$ over $22.9\ \mu\mathrm{s}$ (8 ion crossings in an $80\ \mathrm{mm}$ mirror box, $\Delta x = 0.5\ \mathrm{mm}$, empty start, energy-corrected $\nu_{ee} \approx 10^6\ \mathrm{s}^{-1}$).
- **Provenance note:** Artifacts were recorded prior to renaming this stage to `collection.fixed_bias_can`; their `stage_id`/`policy_id` labels were later updated to `collection.fixed_bias_can` while keeping the original run IDs, physics metrics, and recorded hashes. Live `config.yaml` and `acceptance.yaml` define identical physics and tolerances under `collection.fixed_bias_can`.
