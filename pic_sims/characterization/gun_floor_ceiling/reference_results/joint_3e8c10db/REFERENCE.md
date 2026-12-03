# reference results -- characterization.gun_floor_ceiling

`joint_3e8c10db/` is the curated snapshot of the two-scenario **floor/ceiling cohort** (the thruster gun of `gun_from_rest`: 4.7 mm gap, 0.5 mm spot, 2.0 mm slit, launch 0.05 mm above the cathode, at twice the commanded current ratio), run with the exact `emitter.voltage_bracket` code. **PASS: all 8 required gates passed** under the policy `characterization.gun_floor_ceiling.v1`, recorded before the run (analysis `20261203T171557Z_ca6a4490`). GPU build, 13 min (A) and 9 min (B), 10,000 steps (10 ns).

| scenario | V | current | × planar $I_{CL}$ | collector | lid (anode) | cathode return | KE error |
|---|---|---|---|---|---|---|---|
| A, floor corner | 50 V | 0.0857 mA | 2.92 | **0.98260** | 0.01743 | **0** | +0.048 eV |
| B, ceiling top | 500 V | 2.71 mA | 2.92 | **0.99999** | 0 | **0** | −0.211 eV |

Budget closure −0.0013 % in both.

What it shows:

1. The gun carries twice its commanded current ratio (2.92× planar $I_{CL}$) at 50 V, with no electron turned back to the cathode. The 1.7 % it loses lands on the lid. That is the expected cost at low voltage, where the thermal launch spread is largest relative to the beam energy, and it is well inside the 4 % allowance.
2. At the 500 V supply cap the same ratio transmits fully, so 2.92× holds at both ends of the 50–500 V range. Launched from rest, transmission at a fixed ratio only improves with voltage (only the thermal spread breaks the scaling), so the range in between is covered.
3. This supports `V_FLOOR = 50 V` and `K_EMIT = 2.423·10⁻⁴ mA/V^1.5` (2.92× planar) in `model/simple/simple_model.py`. Both are inside what this deck tests; see the spoke README for the limits that carry over from `gun_from_rest` (vacuum deck, not the can).
4. The prediction recorded before the run (A ≈ 98 % from the exploratory pass, B ≈ 100 %, no cathode return) held: A 98.26 %, B 99.999 %.

The same suite reran the parent chain (`emitter.negative_cathode`, `emitter.holed_anode` 12/12, `emitter.voltage_bracket` 11/11 required gates), all PASS (suite `20261203T163119Z`).

Files: `metrics.json`, `verdict.json`, `acceptance_used.yaml`, `config_used_<scenario>.yaml`, `run_manifests.json` (the two member runs), `current_<scenario>.csv`, `figures/`.
