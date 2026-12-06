# reference results -- characterization.gun_short_gap

`joint_8c8e0095/` is the curated snapshot of the three-scenario **shortened-gap gun cohort** (`d = 1.5 mm` gap shortened from `gun_from_rest`/`gun_floor_ceiling`'s `4.7 mm`, keeping the `0.5 mm` spot, `0.4 mm` lid, `2.0 mm` slit, `0.05 mm` cells, and launch `0.05 mm` above the cathode), executed with the exact `emitter.voltage_bracket` code. **PASS: all 10 required gates + both reported headroom gates passed (12/12)** under the pre-registered policy `characterization.gun_short_gap.v1` (analysis `20261205T004859Z_23c756f2`). GPU build (RTX 3060), 10.1 min (A), 6.6 min (B), and 10.5 min (C), 10,000 steps (10 ns).

| scenario | V | current | × planar $I_{CL}$ (`1.5 mm`) | × `simple_model` `K_EMIT` | collector | lid (anode) | cathode return | KE error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A, floor corner | 30 V | 0.1593 mA | 1.19 | **4.0×** | **1.00007** | 0 | **0** | +0.008 eV |
| B, ceiling top | 500 V | 10.836 mA | 1.19 | **4.0×** | **0.99998** | 0 | **0** | −1.142 eV |
| C, headroom (reported) | 30 V | 0.1991 mA | 1.49 | **5.0×** | **0.99996** | 0 | **0** | −0.001 eV |

Budget closure `−0.00127 %` across all three scenarios.

What it shows:

1. Shortening the accelerating gap from `4.7 mm` to `1.5 mm` carries **4× `simple_model`'s current ceiling** (`K_EMIT = 9.692·10⁻⁴ mA/V^1.5`) across the full **30–500 V** range with **zero cathode return** and **zero lid interception** (vs `1.74 %` lid interception at `50 V` and `2.92×` in the `4.7 mm` gap of `gun_floor_ceiling`), because the `2.0 mm` aperture half-angle widens from `18°` to `38°`.
2. Even at **5× `simple_model`'s ceiling** (`C`, `1.2115·10⁻³ mA/V^1.5`, `1.49×` planar $I_{CL}$, ~85 % of Lau's `1.75×` 2D circular-patch limit) and `30 V`, `99.996 %` reaches the collector with `0` cathode return, confirming clean space-charge headroom above the `4×` operating ceiling.
3. In the Step 0 mission sweep, `(K_EMIT = 9.692·10⁻⁴ mA/V^1.5, V_FLOOR = 30 V)` reaches the unconstrained float-limited optimum on `slender_can` (`500 km` 2024 drops to `34.5 mW`, `< 37 mW` body solar) and raises a conductive-wing `10×30` craft's `450 km` 2024 thrust ceiling to `463 nN` (`228 mW` mean). Confirming in-can plasma escape (`Step 1B`) is the remaining check before promoting this gun into the mission model.

Suite `20261205T004838Z` verified the full parent chain (`emitter.negative_cathode`, `emitter.holed_anode` 12/12, `emitter.voltage_bracket` 11/11, `characterization.gun_short_gap` 10/10 required + 2/2 reported), all PASS.

Files: `metrics.json`, `verdict.json`, `acceptance_used.yaml`, `config_used_<scenario>.yaml`, `run_manifests.json` (the three member runs), `current_<scenario>.csv`, `figures/`.
