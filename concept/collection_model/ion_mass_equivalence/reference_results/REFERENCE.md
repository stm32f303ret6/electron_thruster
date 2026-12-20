# Reference results: `collection.ion_mass_equivalence`

- **Cohort analysis:** `joint_d0306b04/` — **PASS** (`mass_dev_max = 0.00477 <= 0.03`, `members_drift_max = 0.00755 <= 0.03`, `members_supply_S_max = 0.218 <= 0.50`).
- **Member runs (all PASS):**
  - `m25`: `20261122T220908Z_coll_14V_m25_mirror_empty_8x_nu1e6_ec_6002e179` ($0.3852 \pm 0.0006\ \mathrm{mA}$)
  - `m100`: `20261123T052133Z_cmass_14V_m100_mirror_nu1e6_ad4b4791` ($0.3854 \pm 0.0004\ \mathrm{mA}$)
  - `m400`: `20261123T014513Z_cmass_14V_m400_mirror_nu1e6_1e6774c5` ($0.3870 \pm 0.0005\ \mathrm{mA}$)
- **Provenance note:** Artifacts were recorded prior to renaming this study to `collection.ion_mass_equivalence`; their `stage_id`/`policy_id` labels were later updated to `collection.fixed_bias_can` while keeping the original run IDs, physics metrics, and recorded hashes. Live `config.yaml` and `acceptance.yaml` define identical physics and tolerances under `collection.ion_mass_equivalence`.
