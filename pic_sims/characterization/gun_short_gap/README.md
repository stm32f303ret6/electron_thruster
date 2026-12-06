# characterization.gun_short_gap: shortened 1.5 mm gap for a 4× current ceiling and 30 V floor

Parameter-only spoke off [`emitter.voltage_bracket`](../../ladder/electron_gun/3_voltage_bracket/README.md): the exact vacuum-gun deck of [`gun_from_rest`](../gun_from_rest/README.md) and [`gun_floor_ceiling`](../gun_floor_ceiling/README.md), moving **one geometry parameter** — shortening the accelerating gap from `4.7 mm` to **`1.5 mm`** ([`OPTIMIZATION_LEVERS.md`](../../../future_work/OPTIMIZATION_LEVERS.md) #1, $I_{CL} \propto 1/d^2$).

## Why

In [`gun_floor_ceiling`](../gun_floor_ceiling/README.md), driving the `4.7 mm`-gap, `0.5 mm`-spot gun harder raised [`model/simple/simple_model.py`](../../../model/simple/simple_model.py)'s current ceiling to `K_EMIT = 2.423·10⁻⁴ mA/V^1.5` (2.92× planar $I_{CL}$, 87 % of Lau's 3.35× 2D patch limit) at `V_FLOOR = 50 V`; pushing that fixed geometry further (`4.38×` at 50 V) failed (`92.8 %` transmission).

Yet in `simple_model.py` (2.92×, 50 V), `65–74 %` of the 2024 rows at `400–550 km` sit on the `K_EMIT` ceiling, and the `50 V` floor binds on `23 %` of the 2019 rows at `450 km`, `74 %` at `500 km` and `85 %` at `550 km` (`23.5 %` of all rows of the eight bare-can missions). A row counts as bound when relaxing that limit alone (ceiling +20 %, floor 45 V) lowers its power. *(Corrected 2026-12-05: this paragraph first read "25–30 %" and "22–23 % of rows at 500–550 km", which a recount did not reproduce.)* Sweeping `(K_EMIT, V_FLOOR)` across the mission trajectories shows that **`4×` today's `K_EMIT` (`9.692·10⁻⁴ mA/V^1.5`) paired with `V_FLOOR = 30 V`** comes within `0.04 %` of the unconstrained float-limited optimum ($V_{\mathrm{opt}}/\varphi \approx 2 + 1/\alpha \approx 3.4$) on six of the eight bare-can missions. At `500 km` and `550 km` in 2019 the `30 V` floor still binds (on `42 %` and `74 %` of rows), leaving them `1.3 %` and `9–11 %` above it:

| case | `2.423·10⁻⁴`, `50 V` (today) | `9.692·10⁻⁴` (`4×`), `30 V` | unconstrained ($K \to \infty$, `10 V`) |
|---|---:|---:|---:|
| `slender_can` 400 km 2024 | 241.5 mW | **236.2 mW** (−2.2 %) | 236.2 mW |
| `slender_can` 450 km 2024 | 91.1 mW | **85.6 mW** (−6.0 %) | 85.6 mW |
| `slender_can` 500 km 2024 | 37.5 mW | **34.5 mW** (−8.0 %, `< 37 mW` body cells) | 34.5 mW |
| `slender_can` 550 km 2024 | 16.3 mW | **15.1 mW** (−7.4 %) | 15.1 mW |
| `slender_can` 500 km 2019 | 1.43 mW | **1.29 mW** (−10.0 %) | 1.27 mW |
| `slender_can` 550 km 2019 | 0.535 mW | **0.447 mW** (−16.5 %) | 0.403 mW |
| Conductive-wing `10×30` 450 km 2024 | 286.3 mW (`F_cap` 193 nN) | **227.6 mW** (−20.5 %, `F_cap` **463 nN**) | 216.8 mW |
| Conductive-wing `10×30` 500 km 2024 | 118.6 mW (`F_cap` 189 nN) | **93.5 mW** (−21.2 %, `F_cap` **390 nN**) | 87.4 mW |

Shortening the accelerating gap to `d = 1.5 mm` (`10` cells in the `0.15 mm` capstone deck) multiplies planar $I_{CL}$ by $(4.7/1.5)^2 = 9.818\times$ (`K_1D = 8.147·10⁻⁴ mA/V^1.5`), with Lau's 2D circular-patch ceiling at $1 + d/(4R) = 1.75\times$ planar (`1.426·10⁻³ mA/V^1.5`, `5.88×` today's `K_EMIT`), and widens the `2.0 mm` aperture half-angle from `18°` to `38°`.

## Setup (parameter delta from `gun_floor_ceiling`)

| parameter | `gun_floor_ceiling` | `gun_short_gap` | note |
|---|---|---|---|
| accelerating gap $d$ | 4.7 mm (`z_min = -4.7 mm`) | **1.5 mm** (`z_min = -1.5 mm`) | single geometry axis moved |
| axial cells `n_z` | 144 (`L_z = 7.2 mm`) | **80** (`L_z = 4.0 mm`) | keeps `dz = 0.05 mm` and `z_max = 2.5 mm` identical |
| spot / lid thickness / hole | `r < 0.5 mm` / `0.4 mm` / `r < 2.0 mm` | unchanged | capstone emitter & slit |
| launch plane | `0.05 mm` above cathode | unchanged | `3.3 %` of gap (vacuum), `< 1 %` with space charge |
| numerics | `dt = 1 ps`, `10 ns`, `ppc = 128`, `seed = 42` | unchanged | 30 V transit `~1.7 ns`, steady window `6–10 ns` |

| scenario | V | current | × planar $I_{CL}$ (`1.5 mm`, `0.5 mm`) | × `simple_model` `K_EMIT` | role |
|---|---:|---:|---:|---:|---|
| `A_30v_4x_floor_corner` | 30 V | 0.1593 mA | 1.19 | **4.0×** | required: 4× ceiling at lowered 30 V floor |
| `B_500v_4x_ceiling_top` | 500 V | 10.836 mA | 1.19 | **4.0×** | required: 4× ceiling at 500 V supply cap |
| `C_30v_5x_headroom` | 30 V | 0.1991 mA | 1.49 | **5.0×** | reported headroom (~85 % of Lau 1.75× 2D limit) |

## Pre-registered predictions (recorded 2026-12-04, before any run)

1. **A (`30 V`, `4×`) and B (`500 V`, `4×`):** collector fraction **≥ 96 %** (expected `> 99 %` for both, because `r_hole = 2.0 mm` clears the `0.5 mm` spot across `1.9 mm` to the exit lip at `38°`, vs `5.2°` thermal spread at 30 V) and **cathode return ≤ 1 %** (expected `0`, at `68 %` of Lau's 2D limit and `~7–10×` below the `2.1 mm` drift-region Bursian limit).
2. **KE conservation & budget closure:** within `±1.5 eV` of the self-consistent launch-plane potential drop and `±0.1 %` particle-number closure across all three scenarios.
3. **C (`30 V`, `5×` headroom, `1.49×` planar):** probes `85 %` of Lau's `1.75×` 2D limit (matching `gun_floor_ceiling`'s `2.92 / 3.35 = 87 %` ratio at lower voltage); gated as reported-only so measuring the boundary cannot invalidate the `4×` pair.

Gates: [`acceptance.yaml`](acceptance.yaml) (`characterization.gun_short_gap.v1`).

## Result (2026-12-05): PASS, 10/10 required gates (+ 2/2 reported)

| scenario | × planar $I_{CL}$ (`1.5 mm`) | × `simple_model` `K_EMIT` | collector | lid | cathode return | KE error |
|---|---:|---:|---:|---:|---:|---:|
| `A_30v_4x_floor_corner` (`30 V`, `0.1593 mA`) | 1.19 | **4.0×** | 100.007 % | 0 | 0 | +0.008 eV |
| `B_500v_4x_ceiling_top` (`500 V`, `10.836 mA`) | 1.19 | **4.0×** | 99.998 % | 0 | 0 | −1.142 eV |
| `C_30v_5x_headroom` (`30 V`, `0.1991 mA`, reported) | 1.49 | **5.0×** | 99.996 % | 0 | 0 | −0.001 eV |

All pre-registered predictions held (`27.2 min` total on RTX 3060, suite `20261205T004838Z`). Shortening the gap to `1.5 mm` eliminates the `1.74 %` low-voltage lid scrape seen at `50 V` in the `4.7 mm` gun, carries `4×` `simple_model`'s `K_EMIT` cleanly from `30 V` to `500 V` with zero space-charge return, and retains full transmission even at `5×` (`30 V`). Evidence: [`reference_results/joint_8c8e0095/`](reference_results/joint_8c8e0095/REFERENCE.md).

**Used by the model.** Since 2026-12-05 [`model/simple/simple_model.py`](../../../model/simple/simple_model.py) uses this gun: `K_EMIT = 9.692·10⁻⁴ mA/V^1.5` and `V_FLOOR = 30 V`. The bare-can mission results are in [`model/simple/results/SUMMARY.md`](../../../model/simple/results/SUMMARY.md); the `4×`, `30 V` column of the sweep table above matches them within 0.7 %. The table's baseline column sits 0.4–1.1 % above the committed 2.92×, 50 V results (it predates the final schedule), so its percentage savings are slightly larger than the model's (−1.9 % to −16.1 %).

## Commands

```bash
conda activate warpx-cpu-mpich-dev
python ../../run_ladder.py --stages characterization.gun_short_gap
```

## Limitations

- Not yet run in the full floating thruster: no `capstone.floating_body` run uses the 1.5 mm gap (`geometry.cathode_standoff = 1.5e-3`). Escape past the floating body and current balance at 30–50 V are inferred from the 4.7 mm thruster runs (96–99.3 % escape at 100–500 V), not measured with this gap. In the 0.15 mm thruster deck the gap would span only 10 cells and the beam would launch 0.3 mm (20 % of the gap) above the cathode.
- Same vacuum-gun scope as [`gun_from_rest`](../gun_from_rest/README.md) and [`gun_floor_ceiling`](../gun_floor_ceiling/README.md): planar cathode and grounded drift region (no ambient plasma, no floating can, no B).
- Emitter current density: at `4×` (`9.692·10⁻⁴ mA/V^1.5`), a `r = 0.5 mm` spot (`7.85·10⁻³ cm²`) draws `0.16 mA` (`20 mA/cm²`) at `30 V`, `1.5–2.2 mA` (`0.2–0.3 A/cm²`) at `400–450 km` solar-max medians, and `10.8 mA` (`1.38 A/cm²`) if driven at the full `500 V` corner (which bare `slender_can` never needs: its max current at `4×` is `2.19 mA`, `0.28 A/cm²`).
