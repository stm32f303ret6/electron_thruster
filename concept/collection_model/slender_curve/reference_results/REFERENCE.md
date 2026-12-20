# Reference results: `collection.slender_curve`

All three settled closed-cylinder bias points (**PASS** on all 4 required gates: `supply_margin`, `settled`, `below_oml_ceiling`, `injection_matches_analytic`), the held-out test of [`model/simple_model.py`](../../../../model/simple_model.py)'s collection law:

- `4p4V` (`+4.4 V, 25 mₑ`): `20261125T080206Z_curve_4p4V_m25_mirror_nu1e6_c6268458` — $0.1758 \pm 0.0002\ \mathrm{mA}$
- `14V` (`+14.0 V, 25 mₑ`): `20261122T220908Z_coll_14V_m25_mirror_empty_8x_nu1e6_ec_6002e179` — $0.3852 \pm 0.0006\ \mathrm{mA}$
- `40V` (`+40.0 V, 25 mₑ`): `20261123T084848Z_cmass_40V_m25_mirror_nu1e6_50f06b75` — $0.8186 \pm 0.0265\ \mathrm{mA}$

**Provenance note:** Artifacts were recorded prior to renaming this study to `collection.slender_curve`; their `stage_id`/`policy_id` labels were later updated to `collection.fixed_bias_can` while keeping the original run IDs, physics metrics, and recorded hashes. Live `config.yaml` and `acceptance.yaml` define identical physics and tolerances under `collection.slender_curve`.
