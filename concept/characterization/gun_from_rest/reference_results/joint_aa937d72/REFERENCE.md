# reference results -- characterization.gun_from_rest

`joint_aa937d72/` is the curated snapshot of the three-scenario **gun-from-rest cohort** (the thruster gun: 4.7 mm gap, 0.5 mm spot, 2.0 mm slit, launch 0.05 mm above the cathode), executed with the exact `emitter.voltage_bracket` code. **PASS -- all 10 required gates passed, and both reported (non-required) headroom gates passed too**, under the pre-registered policy `characterization.gun_from_rest.v1` (analysis `20261130T205944Z_5a67702c`). CPU build, ~11 min per scenario (10,000 steps, 10 ns).

| scenario | V | current | × planar $I_{CL}$ | collector | cathode return | KE error |
|---|---|---|---|---|---|---|
| A — anchor command | 200 V | 0.342 mA | 1.46 | **0.99998** | **0** | +0.017 eV |
| B — 500 V command | 500 V | 1.355 mA | 1.46 | **0.99999** | **0** | −0.056 eV |
| C — 2× headroom | 200 V | 0.684 mA | 2.92 | **0.99993** | **0** | −0.007 eV |

Budget closure −0.0013 % in all three.

What it shows:

1. The gun draws its commanded current from rest. Launched with ≤ ~1 % of V in hand (the capstone launches with ~19 %), no electron is turned back by space charge at the thruster's loading, at 200 V or 500 V. The κ ≈ 1 launch correction therefore applies at the commanded current.
2. There is at least 2× headroom: twice the anchor current (2.92× planar $I_{CL}$) also transmits fully. This matches the 2D Child–Langmuir estimate for a 0.5 mm spot in a 4.7 mm gap (Lau 2001, ≈ 3.35× planar) and is evidence for the emission-ceiling lever (`future_work/OPTIMIZATION_LEVERS.md` #1), not a gated claim.
3. All predictions recorded before the run held (`../../README.md`, "Predictions").

The same suite reran `emitter.voltage_bracket` on its modified code (the parameter-only hooks: `--outputs-dir`, `--results-dir`, `expected_stage_id`): same run-id config hashes, 11/11 required gates PASS, every metric within 1e-13 of `ladder/electron_gun/3_voltage_bracket/reference_results/joint_0157ab7c/`.

Files: `metrics.json`, `verdict.json`, `acceptance_used.yaml`, `config_used_<scenario>.yaml`, `run_manifests.json` (the three member runs), `current_<scenario>.csv`, `figures/`.
