# ISS probe check of our electron-collection model: report for an independent reviewer

Written 2026-12-09 for a second reader (human or AI) whose job is to find what is wrong. Everything
here can be rerun from the files listed in section 11. Where a number comes from a run, the run's
output folder is named. When this was written nothing in this folder was committed to git (repo HEAD `cf7c0b8`),
so the timeline in section 2 rests on the session log, not on commits. Since 2026-12-12 the runs are committed in
`reference_results/` here and in the 2D deck's folder, with an extract of each log instead of the full log.

## Summary

| | Sweep 1 | Sweep 2 |
|---|---|---|
| Measured at +40 V vs plasma | 0.705 mA | 1.166 mA |
| **3D, flow + field (pre-registered test)** | **0.892 ± 0.072 mA = 1.27×** | **1.317 ± 0.062 mA = 1.13×** |
| Pass band (±30 %) | 0.493–0.916 mA: **pass** | 0.816–1.516 mA: **pass** |

- **Verdict: pass** under the rule fixed before the decisive box result (section 7). A 1.5× box changes
  the current by 2 % and a coarser grid by 1 %; no collisions, the real field angle, heavier ions, and 4× or
  ¼ of the particles change it by at most 4 %. The simulation reads high on both sweeps: 13–27 % in the pre-registered
  window, −2 % to +25 % across other windows and the settled runs.
- **Without the field** the same method overpredicts 2.7–3.6× (2D and 3D agree to 0.6 %).
- **The mission model's simplified setup** (no flow, no field) gives 0.910 mA = 1.29× for this probe,
  because flow and field happen to cancel here. That does not carry over to the can (Appendix A).
- **Main weak points** (section 8): the band is wide; the 2-crossing runs still swing ±15–25 %; the
  sensitivity runs were made in a box too small for absolute values; what carries electrons across the
  field in the simulation is not identified.

## 1. Context

The project is a small satellite (a Ø20 × 120 mm "winged can") that holds its orbit by collecting
ionospheric electrons on a positive body and expelling them. The mission model needs the electron
current that the can collects at a given bias. That current comes from WarpX particle-in-cell (PIC)
runs ("the collection model"), set up in `concept/collection_model/` and `spacecraft/ion_drag/`.

Two numbers for the can at +40 V (n = 1.627·10¹² m⁻³, Te = 1318.8 K, no magnetic field) frame the problem:

| Run | Flow | Current |
|---|---|---|
| `concept/collection_model/can_20x120_curve` (RZ, ions 25 mₑ, mirror plane, 23 µs) | none | 2.487 ± 0.057 mA (what the mission model uses) |
| `spacecraft/ion_drag/reference_results/d20_40V_m400` (RZ, ions 400 mₑ with the O⁺ ram energy) | 7.1 km/s | 5.746 ± 0.010 mA |
| `spacecraft/ion_drag/reference_results/d20_40V_m1836` (same, ions 1836 mₑ) | 7.1 km/s | 5.755 ± 0.012 mA |

So flow raised the current 2.3× in 2D, and no magnetic field was included. The question was whether
to trust this. No flight has measured a body like the can, but the ISS Floating Potential Measurement
Unit (FPMU) carries a wide-sweep Langmuir probe (WLP): a gold sphere of radius 5.08 cm, swept to
+80 V. It flies at orbital speed through the real field, and its radius is about 5 Debye lengths, like the
can's. Barjatya et al. 2009 publish two full sweeps with their times, and NASA publishes the plasma
measured by the same instrument every second. That makes a clean, simulatable test.

Background reading: `docs/research_notes/flow_and_current_collection_2026-12-08.md` (flight and lab evidence
on flow-enhanced collection; TSS-1R collected 2.2–2.9× the Parker–Murphy magnetic limit).

## 2. The question and the pass mark

**Question.** With the collection model's numerics (box, cell, injection, collisions, light ions, all
copied from the can runs in Debye-length units), plus the ram flow and the Earth's field, does a 3D run
predict the current the ISS probe measured?

**Pass mark** (written in `README.md` before any 3D result; see the timeline): the 3D run with the
magnetic field, at +40 V vs the plasma, must land within ±30 % of the measured current on both sweeps.

| | Sweep voltage | Measured (mean of ±2 V) | Pass band |
|---|---|---|---|
| Sweep 1, 06:58:26 UTC | 48.58 V | 0.705 mA (sd 0.009) | 0.493–0.916 mA |
| Sweep 2, 12:20:45 UTC | 54.17 V | 1.166 mA (sd 0.075, noisy trace) | 0.816–1.516 mA |

**What the pass mark did not fix:** the averaging window. `analyze.py` uses the mean over the last half
ion crossing of each run, with a standard error from 8 block means. That window was written into
`analyze.py` while the first 3D run was in progress and before its result was known. It was not in the
README.

**Timeline** (2026-12-09, local time UTC−3, from the timestamps of the session log's file writes):

| Time | Event |
|---|---|
| 02:36 | 2D sweep-1 flow run (no field) started |
| 03:07 | `probe_3d.py` and the README with the pass mark written; the 2D run was at 14 % (Ie 0.45 mA, still rising) |
| 04:27 | 2D run finished (2.50 mA); first 3D run (sweep 1, with field) started |
| 04:31 | `analyze.py` (window and error definitions) and `data_check.py` written; the window logic was not changed afterwards (later edits only add runs and printouts) |
| 07:38 | first 3D run finished |
| 07:45 onward | box, grid, angle and collision checks added (section 5); these were not pre-registered |

**What was fixed before any 3D result, and what was added after** (for a reviewer looking for forking paths):

| Fixed before the first 3D result (README 03:07, `analyze.py` 04:31) | Added after it (07:38 onward) |
|---|---|
| The measured values and the ±30 % band | The 0 V drift check |
| The deck: box, cell, particles per cell, collisions, light ions, ion correction, 90°, mirror | The `--angle` option (default path unchanged) |
| Run length (2 ion crossings) and the averaging window (last half crossing) | Box runs (0.55×, 1.5×), the 1.5 λ_D grid, 3–4 crossing runs |
| The runs: 2D and 3D, both sweeps, with and without the field | No collisions, 75.1°, 1836 mₑ, 32 and 2 particles per cell, sweep-2 small box and settled run |
| | 2D no flow (the mission setup): planned the night before but not in the README's run list; first with 400 mₑ (stopped as flawed), then 25 mₑ |
| | The decision rule for all of the above (README, 12:45) |

No input or setting of the two pre-registered 3D runs was changed after any result. `analyze.py` gained
printouts and run names only.

**Later timeline** (2026-12-09, local time):

| Time | Event |
|---|---|
| 07:51 | 2D no-flow run (400 mₑ) stopped: ions too slow to fill the box; rerun later with 25 mₑ |
| 08:31 | 0.55× box finished: 0.552 mA, so the box matters |
| 08:59 | 0 V drift check finished |
| 10:51 | 1.5 λ_D grid, 4 crossings finished: 0.898 mA, same as the 1 λ_D test |
| 11:25 | no-collision run finished: no change |
| 12:45 | the user asked whether parameters were being tuned to match; decision rule written into `README.md` |
| 16:50 | 1.5× box finished: agrees with 1× within 1.7 %, box gate passed |
| 17:14 | computer restarted (queue saved in `session_state/`) |
| 18:23 | eight 3D runs queued on a Colab A100 (six ran there; two moved back to the local GPU at 20:57 near the spending cap); 2D runs on the local GPU |
| 19:07 | sweep-2 test result: 1.317 mA (1.13×) |
| 19:18 | 2D no flow, no field: 0.910 mA (1.29×) |
| 21:59 | last cloud run finished; the cloud VM stopped (35.15 compute units used) |
| 22:07 | last local run finished |

## 3. Data: where every input comes from

### 3.1 Plasma (density, temperature, ISS potential)

- NASA CDAWeb dataset `ISS_SP_FPMU`, version 02, DOI [10.48322/5xwv-fq85](https://doi.org/10.48322/5xwv-fq85).
  File `iss_sp_fpmu_20060805_v02.cdf`, SHA1 `9409714f33e58fdcaf00b1587b139f1e4d3f0b70`, which matches NASA's
  SHA1SUM listing.
- `data_check.py` rebuilds every plasma input from that file (needs `cdflib` and `ppigrf`). Its output:

```
== 2006-08-05T06:58:26 UTC
  +- 5 s (10 rows): n 5.816e+10 m^-3 (sd 1.5e+09), Te 1243 K (sd 144), ISS -8.59 V, O+ 91 %, sunlight 7 %
  +-10 s (20 rows): n 5.667e+10 m^-3 (sd 5.1e+09), Te 1268 K (sd 142), ISS -8.58 V, O+ 91 %, sunlight 23 %
  +-30 s (60 rows): n 5.555e+10 m^-3 (sd 8.6e+09), Te 1229 K (sd 334), ISS -8.52 V, O+ 73 %, sunlight 41 %
  at -47.51 deg, 176.96 deg, 360.8 km: v 7371 m/s (ENU [ 6.691e+03  3.092e+03 -2.000e+00]), B 49428 nT (ENU [ 7313. 14559. 46666.]), angle 75.1 deg, O+ ram 4.505 eV
== 2006-08-05T12:20:45 UTC
  +- 5 s (10 rows): n 9.071e+10 m^-3 (sd 3e+09), Te 1778 K (sd 200), ISS -14.16 V, O+ 92 %, sunlight 100 %
  +-10 s (20 rows): n 9.022e+10 m^-3 (sd 2.8e+09), Te 1731 K (sd 261), ISS -14.17 V, O+ 92 %, sunlight 100 %
  +-30 s (45 rows): n 9.106e+10 m^-3 (sd 3e+09), Te 1650 K (sd 253), ISS -14.08 V, O+ 92 %, sunlight 100 %
  at 42.22 deg, -71.36 deg, 340.3 km: v 7379 m/s (ENU [ 6077. -4186.    -7.]), B 45021 nT (ENU [ -4053.  16274. -41781.]), angle 106.2 deg, O+ ram 4.515 eV
```

- The runs use the ±10 s means (`iss_probe.py`, `SWEEPS`). Velocity is relative to the co-rotating
  plasma, from the file's positions (WGS84) over ±10 s. B is IGRF (`ppigrf`). The ions are taken as pure
  O⁺ (91–92 % in the file).
- Ti is not measured; 1000 K is assumed. The ions carry 4.5 eV of ram energy against ~0.09 eV thermal, so
  it should hardly matter.
- **Sunlight.** The paper says both sweeps were in eclipse. The file flags sweep 2 as sunlit and sweep 1 as
  near the terminator (7–41 % of rows sunlit within ±5–30 s; the README's "0 %" was the exact second).
  Photoelectrons should not matter at +40 V: the probe pulls them back.
- **Scatter of the inputs.** Within ±10 s, n varies by 9 % (sweep 1) and 3 % (sweep 2), Te by 11 % and 15 %.
  The current scales roughly with n, so the input scatter alone is a sizeable part of the 30 % band.

### 3.2 The measured currents

- Barjatya, Swenson, Thompson, Wright, *Rev. Sci. Instrum.* 80, 041301 (2009), Fig. 4, left panel. We used
  the author manuscript (`M09-0412.pdf`, 26 A4 pages, SHA1 `5735139f2c77bf3d6b5b35bbd2451dd0f32ca9cb`), page 8.
- `digitize_fig4.py` holds the recipe (render at 300 dpi, crop box) and the axis calibration (column 306 =
  0 V, 6.75 px/V; row 533.6 = 0 mA, 216.6 px/mA, read from the tick marks). Rerunning it on the crop
  reproduces `wlp_fig4_digitized.txt` byte for byte. One pixel is 0.15 V and 0.0046 mA.
- The sweep voltage is measured against the ISS skin. Probe vs plasma = sweep voltage + ISS potential, so
  +40 V vs plasma is a sweep voltage of 40 − (−8.58) = 48.58 V and 40 − (−14.17) = 54.17 V. Check: the
  measured electron current starts rising at about 10.7 V and 14.8 V on the sweep, consistent with ISS
  potentials of −8.6 V and −14.2 V.
- The measured value is the mean of the digitized trace within ±2 V of that sweep voltage. Sweep 2's
  trace is thick and noisy, so the file keeps its median, lowest and highest pixel per column; the median
  is used.

### 3.3 Simple theory for scale (sweep 1 / sweep 2, at +40 V)

| | Sweep 1 | Sweep 2 |
|---|---|---|
| Random thermal current of the whole sphere, I_th | 0.0163 mA | 0.0303 mA |
| OML (no field, thin-sheath limit not applied) | 5.98 mA | 8.15 mA |
| Parker–Murphy, ½ I_th (1 + √(φ/φ₁)), φ₁ = eB²a²/8mₑ | 0.146 mA | 0.298 mA |
| Measured / Parker–Murphy | 4.81 | 3.92 |
| Debye length; probe radius / λ_D | 10.3 mm; 4.9 | 9.6 mm; 5.3 |
| Electron gyroradius; probe radius / r_L | 16.0 mm; 3.2 | 20.5 mm; 2.5 |
| eφ / kTe | 366 | 268 |

The probe is more magnetized than the can (the can's radius is ~0.5 r_L), so this is a harsher test of
the field's effect than the can will see.

## 4. Simulation setup

WarpX 26.05-62-geba7343d7fff, AMReX 26.05-63-gc2eb6db7ee79, pywarpx 26.5, built for CUDA; one RTX 3060
(12 GB, driver 580.178.04), and a Colab A100 for six of the 3D runs (5.7). Electrostatic, multigrid Poisson solver, linear particle shape, explicit Boris
push. Each run writes `run.json` (all derived settings) and `used_inputs.txt` (the exact WarpX input
deck) into its output folder.

### 4.1 The 3D deck, `probe_3d.py` (the test)

Probe frame. The plasma flows along +x at V = 7375 m/s. B is along +z, normal to the flow (measured: 75°
and 106°; see 4.3). The motional field E = V·B = 0.365 V/m (sweep 1) points along +y, so E + V×B = 0 for
the plasma: E×B drift = +V x̂.

| Setting | Value (sweep 1) | Why |
|---|---|---|
| Grid | 216 × 176 × 88 cells of 1 λ_D = 10.32 mm | λ_D-scaled copy of the can runs' resolution order; 3.35 M cells fit one GPU |
| Box | x ∈ [−88, 128] λ_D, y ∈ [−88, 88] λ_D, z ∈ [0, 88] λ_D | about the can box in λ_D, longer downstream for the wake |
| Mirror plane | z = 0 (normal to B): particles reflect, Neumann for φ | halves the cost; exact for B ∥ z (see 10.4) |
| Other faces | φ = 0 (Dirichlet), particles absorbed | |
| Probe | embedded boundary, sphere r = 50.8 mm at the origin, φ = +40 V, absorbs particles | |
| Time step | dt = cell / (√(2e·40 V/mₑ) + 4 v_te) = 2.40 ns | fastest electron crosses ≤ 1 cell per step; ω_pe dt = 0.032, ω_ce dt = 0.021 |
| Run length | 29,600 steps = 2 ion crossings of the box (71 µs) | same rule as the can runs |
| Injection | flux of a drifting Maxwellian through 5 faces (x_lo, x_hi, y_lo, y_hi, z_hi), empty start | as in the can runs |
| Macroparticles | 8 per cell at n₀ | |
| Electrons | Maxwellian, Te = 1268 K, drift +V x̂ | the drift is then held by E×B |
| Ions | mass 400 mₑ, drift u = 62,974 m/s (energy 4.51 eV = O⁺ at 7375 m/s), Ti = 1000 K | light-ion shortcut, see 4.3 |
| e–e collisions | WarpX pairwise Coulomb, ln Λ = 40,867, every 20 steps, energy/momentum correction on | the can runs' artificial collisions, same ν_ee/ω_pe, see 4.3 |
| Ion correction | after each step, remove the applied E and B push from the ions | ions unmagnetized, see 4.3 |

Current measurement: WarpX's boundary buffer records every macroparticle absorbed by the probe. Every
200 steps the weights are summed: I = 2 · e · Σw / (200 dt). The factor 2 accounts for the mirrored half.
`ledger.csv` holds Ie, Ii, the electron current on the ram half (x < 0) and within 45° of B (|z| > R cos 45°).

Command: `python probe_3d.py --sweep s1 --bias 40 --out outputs/s1_40V_B` (defaults give the table above).

### 4.2 The 2D deck, `../ion_drag/ion_drag_rz.py --sphere` (no field)

The can's flow deck with the body replaced by the sphere. RZ, the flow along the axis, ions 400 mₑ with the
O⁺ ram energy, cells 5.25 mm (= the can run's 1 mm × λ_D/λ_D,can, i.e. 0.51 λ_D), box r ≤ 1.26 m, z ∈
[−1.09, 1.60] m (the can box in λ_D), 2 ion crossings, ppc 16, ln Λ = 40,867. `iss_probe.py s1 40` prints
the exact arguments. The no-flow run (5.6) uses ions of 25 mₑ with no ram energy and runs 120 µs, as the can's
no-flow runs do.

### 4.3 Choices and their reasons

1. **λ_D matching.** The test is of "the method", so the numerics are the can runs' expressed in Debye
   lengths: the same box in λ_D, the same cell order, injection and run length. In 3D the cell is 1 λ_D
   (the 2D runs use 0.51 λ_D); section 5 tests 1.5 λ_D.
2. **Collisions.** The can runs use e–e Coulomb collisions with ln Λ = 8090, about 500× the physical value,
   so that trapped electron orbits relax within the run. Here ln Λ is scaled to keep the same ν_ee/ω_pe:
   ln Λ = 8090 · √(n_can/n) · (Te/Te_can)^1.5 → 40,867 (sweep 1) and 51,662 (sweep 2). This gives ν_ee/ω_ce ≈ 0.02;
   the real ratio is ~10⁻⁵. **With a field, collisions let electrons cross field lines, so this can raise the
   current.** Section 5 runs without collisions.
3. **Light ions.** Ion paths in a static field depend only on the ion energy, so the ions are given the O⁺
   ram energy (4.51 eV) at 400 mₑ. They cross the box 8.5× sooner. Tested on the can (no field): 1836 mₑ gives
   5.755 mA against 5.746 mA. With the field, 1836 mₑ in the small box changes the probe current by −4 %
   (5.5); O⁺ itself was not run (weak point 5).
4. **Unmagnetized ions.** O⁺ has a 25 m gyroradius against a 2 m box. In the probe frame a real O⁺ ion at the
   flow speed feels E + V×B = 0. Light ions at 63 km/s would not (they would gyrate with ~3 m radius), and WarpX
   applies external fields to every species. So after each step the deck takes back the ions' push:
   Δu = (q dt/m)(E + u×B), with E = (0, E, 0), B = (0, 0, B): Δu_x = k_B u_y, Δu_y = k_E − k_B u_x. The residual
   error per step is second order in k_B = q B dt/m = 5·10⁻⁵.
5. **B normal to the flow.** The real angles are 75.1° and 106.2°, i.e. 15° and 16° off normal. 90° keeps the
   z = 0 mirror symmetry. A run at 75.1° in a full box is in section 5.
6. **Mirror plane.** With B ∥ z, the plane z = 0 is a symmetry plane: under z → −z, polar vectors flip their
   z component and the axial vector B keeps its z component, so (E + v×B) maps onto itself.

## 5. Checks of the method

All numbers below come from `python analyze.py` unless another script is named. "Window" is the
pre-registered average (last half ion crossing, 8-block standard error). "Last crossing" is the plain
mean of the last four quarter-crossing means that `analyze.py` prints as the history.

### 5.1 Light ions, without a field (the can, 2D)

| Run | Ion mass | Current at +40 V |
|---|---|---|
| `../ion_drag/reference_results/d20_40V_m400` | 400 mₑ, O⁺ ram energy | 5.746 ± 0.010 mA |
| `../ion_drag/reference_results/d20_40V_m1836` | 1836 mₑ (hydrogen), O⁺ ram energy | 5.755 ± 0.012 mA |

The shortcut holds without a field. With the field, see 5.5.

### 5.2 Ion correction and motional field: probe at 0 V (`reference_results/s1_0V_B`, production grid)

At 0 V the time step is 7.8× longer (the dt rule includes the bias): 18.6 ns, ω_ce·dt = 0.16. The log
prints the mean velocity of the particles in the upstream region (x from 10 % to 35 % of the box, y
within the middle 70 %, z below 85 % of the height) at the last step:

| | n/n₀ | uₓ (injected) | u_y | u_z |
|---|---|---|---|---|
| Ions (4.0 M particles) | 1.007 | 62,614 m/s (62,974): −0.6 % | 219 m/s | 3 m/s |
| Electrons (4.0 M particles) | 1.007 | 6,275 m/s (7,375): −15 % | −1,330 m/s | 42 m/s |

- **Ions:** a sign error in `unmagnetize_ions` would make the light ions gyrate (radius ~3 m), and their
  sideways speed would reach several km/s by mid-box. Measured: 0.2 km/s. The correction works.
- **Electrons:** E×B carries them in the right direction (a sign error in E would reverse the drift).
  The −15 % is **not** a precise measure. `drift_check.py` computes the E×B drift from the run's mean
  potential over the same region: uₓ 9,981 m/s, u_y +2,288 m/s, i.e. off in the opposite direction.
  The mean potential at 0 V has patches of ±0.1–0.2 V (1–2 Te) on ~0.3 m scales throughout the box.
  Their field (~0.5 V/m) exceeds the motional field (0.365 V/m), so the region's mean drift depends on
  where the patches sit at the moment of the snapshot. The thermal error (~70 m/s) does not describe this.
- Probe current at 0 V: 0.0137 mA = 0.84 I_th. On the measured trace the knee (0 V vs plasma) sits at a
  sweep voltage of 9–10 V, against 8.58 V implied by the ISS potential, so the voltage mapping is good to
  1–2 V. At +40 V the measured slope is 0.0055 mA/V, so 1–2 V moves the measured value by 1–2 %.

### 5.3 The `--angle` option (added after the first result)

- The default path (90°) is unchanged: `session_state/probe_3d_before_angle.py` is the deck before the
  option; every change is gated on `full = a.angle != 90.0`.
- Smoke test at 0 V, 75.1°, small full box (`session_state/smoke_a75`): ions (62.8, 0.13, 0.07) km/s,
  electrons (5.6, 2.4, −0.1) ± 1.8 km/s. Expected (63.0, 0, 0) and (7.4, 0, 0).
- The 75.1° run (5.5) is a full box with no mirror and no doubling (k = 1). It gives 0.559 mA against
  0.552 mA for the 90° half box doubled, which also checks the doubling (section 10, item 4).

### 5.4 Convergence (with field)

| Run | Cell | Box (× default) | Length | Window | Last crossing |
|---|---|---|---|---|---|
| `s1_40V_B` (the test) | 1.0 λ_D | 1 | 2 crossings | 0.892 ± 0.072 | 0.770 (0.63–1.00) |
| `s1_40V_B_c15` | 1.5 λ_D | 1 (1.09 in y, z) | 4 crossings | 0.898 ± 0.074 | 0.883 (0.79–0.96) |
| `s1_40V_B_c15_big` | 1.5 λ_D | 1.5 | 3 crossings | 0.847 ± 0.025 | 0.868 (0.81–0.89) |
| `s1_40V_B_box48` | 1.0 λ_D | 0.55 | 4 crossings | 0.552 ± 0.010 | 0.536 (0.52–0.56) |
| `s2_40V_B` (sweep 2 test) | 1.0 λ_D | 1 | 2 crossings | 1.317 ± 0.062 | 1.139 (0.79–1.38) |
| `s2_40V_B_c15` (sweep 2) | 1.5 λ_D | 1 (1.09 in y, z) | 4 crossings | 1.403 ± 0.063 | 1.417 (1.26–1.56) |

- **Grid:** 1.0 vs 1.5 λ_D give the same window value (0.892 vs 0.898). The 1.5 λ_D run's box is 9 % wider in y
  and z (side 96 instead of 88 λ_D, so that the cell counts divide by 8), a small confound.
- **Box:** 0.55× is too small (−37 %). The gate compares the two 1.5 λ_D runs, whose boxes differ by 1.5× in x and
  1.375× in y and z: they agree within 1.7 % (last crossing), which passes the
  gate of the decision rule (README, 12:45). In the 1.5× box the potential one cell inside the walls is
  0.00–0.25 V, against 0.06–0.44 V in the 1× box: the structure along B is then contained.
- **Length:** the 2-crossing runs are still swinging by ±15–25 % at the end (period ~10 µs, about the
  light-ion plasma period, 9.4 µs). Over 3–4 crossings the swings shrink to ±5–12 %.

### 5.5 Sensitivity (0.55× box, sweep 1 unless noted)

| Run | Change | Window | vs reference | Machine |
|---|---|---|---|---|
| `s1_40V_B_box48` | reference | 0.552 ± 0.010 | | RTX 3060 |
| `s1_40V_B_box48_nocoll` | no e–e collisions | 0.536 ± 0.014 | −3 % | RTX 3060 |
| `s1_40V_B_box48_a75` | B at 75.1° (measured), full box | 0.559 ± 0.031 | +1 % | A100 |
| `s1_40V_B_box48_m1836` | ions 1836 mₑ (4.01 crossings = 158 µs) | 0.529 ± 0.019 | −4 % | A100 |
| `s1_40V_B_box48_ppc32` | 32 particles per cell (2.78 M upstream electrons, 4.03×) | 0.552 ± 0.026 | 0 % | A100 |
| `s1_40V_B_box48_ppc2` | 2 particles per cell | 0.533 ± 0.014 | −4 % | RTX 3060 |
| `s2_40V_B_box48` | sweep 2 | 0.936 ± 0.018 | −29 % vs the sweep-2 test (sweep 1: −38 %) | RTX 3060 |

- No change moves the current by more than 15 % (decision rule, item 3).
- **Collisions** are not what carries the electrons across the field: without them the current is the same.
- **Noise** is not either: with 4× or ¼ of the particles (2.78 M and 0.18 M upstream electrons against
  0.69 M) the quarter-by-quarter history repeats within a few per cent. The swings are deterministic
  collective motion, not particle noise. With 1836 mₑ ions they appear to be slower in proportion to the ion plasma period, but quarter means are too coarse to be sure.
- These are relative tests in a box that is too small for absolute values (5.4). That the effects stay
  small in the full box is assumed, not shown.

### 5.6 Controls without a field

| Run | Current at +40 V | × measured | Machine |
|---|---|---|---|
| 2D, sweep 1, flow (`../ion_drag/reference_results/iss_s1_40V_flow`) | 2.500 ± 0.005 mA | 3.55 | RTX 3060 |
| 2D, sweep 2, flow (`../ion_drag/reference_results/iss_s2_40V_flow`) | 3.102 ± 0.007 mA | 2.66 | RTX 3060 |
| 3D, sweep 1, flow (`reference_results/s1_40V_noB`) | 2.515 ± 0.001 mA | 3.57 | A100 |
| **2D, sweep 1, no flow** (`../ion_drag/reference_results/iss_s1_40V_noflow_m25`, ions 25 mₑ) | **0.910 ± 0.037 mA** | **1.29** | RTX 3060 |

- The 3D and 2D codes, both without a field, should agree: 3D gives 2.515 mA, 2D 2.500 mA (+0.6 %). The
  3D box walls sit at 0.02–0.07 V, so the no-field structure is contained.
- The last row is the mission model's setup (no flow, no field, light ions, as the can's
  `can_20x120_curve`). For this probe, flow raises the 2D current 2.75× (0.91 → 2.50 mA) and the field
  lowers it 2.8× (2.50 → 0.89 mA, 3D). They cancel, so the simplified setup lands near the measurement.
  That is a property of this probe and plasma, not of the method (Appendix A).
- The first 2D no-flow attempt (400 mₑ ions, 85 µs) was stopped at 07:51 and deleted: thermal ions at
  ~6 km/s cannot fill a 1.3 m box in 85 µs. It was rerun with 25 mₑ ions and 120 µs, as the can runs do.

### 5.7 Machines

Runs on the local RTX 3060 used WarpX `26.05-62-geba7343d7fff` (MPI build with OpenPMD and QED compiled in,
unused). Runs on the Colab A100 (40 GB) used a 3D-only build of the same commit (no MPI), whose version
string carries `-dirty` because one help file (`.claude/skills/.../SKILL.md`) was deleted in the source tree;
no source file differs. The cloud runs used the same `probe_3d.py` (SHA1 `2b4ac3f1...`) and the same
arguments as the local queue (`cloud/jobs.txt`). **No run was repeated on both machines**, so a build
difference cannot be ruled out by direct comparison. The sweep-2 test ran on the A100.

## 6. Results against the measurement

| | Sweep 1 | Sweep 2 |
|---|---|---|
| Measured at +40 V vs plasma | 0.705 mA | 1.166 mA |
| **Pre-registered test (window)** | **0.892 ± 0.072 mA = 1.27×** | **1.317 ± 0.062 mA = 1.13×** |
| Same run, last crossing | 0.770 mA = 1.09× | 1.139 mA = 0.98× |
| Settled run (1.5 λ_D, 4 crossings), last crossing | 0.883 mA = 1.25× | 1.417 mA = 1.22× (window 1.403 ± 0.063; swings ±11 %) |
| Largest box (1.5×), last crossing | 0.868 mA = 1.23× | not run |
| 2D, flow, no field | 2.500 mA = 3.55× | 3.102 mA = 2.66× |
| 2D, no flow, no field (mission setup) | 0.910 mA = 1.29× | not run |
| Parker–Murphy (theory, magnetic limit) | 0.146 mA = 0.21× | 0.298 mA = 0.26× |
| OML (theory, no field) | 5.98 mA = 8.5× | 8.15 mA = 7.0× |

With the field, the simulation lands 13–27 % above the measurement in the pre-registered window, and
−2 % to +25 % across the other reasonable windows and the settled runs. It reproduces the measured
excess over the magnetic-limit theory (measured 4.8× and 3.9× Parker–Murphy).

## 7. Verdict

Applying the rule fixed in `README.md` at 12:45, before the 1.5× box result:

1. **Headline:** the pre-registered runs are inside the ±30 % band on both sweeps (1.27× and 1.13×).
2. **Box gate:** the 1× and 1.5× boxes (both at 1.5 λ_D) agree within 1.7 % (limit 15 %), so the pass stands.
3. **Sensitivity:** no run moved the current by more than 15 % (collisions −3 %, angle +1 %, ion mass −4 %,
   32 particles per cell 0 %, 2 particles per cell −4 %).

**Verdict: pass.** With the measured plasma as input and the can runs' numerics, the 3D PIC run with flow
and field predicts the ISS probe's electron current at +40 V within 13–27 %, high on both sweeps. This is
two sweeps of one instrument; the band is wide (every converged-box run lands in it), so the pass is
moderate evidence, not proof. The weak points are listed in section 8.

**What it does not say:** that the can's mission-model current (2.49 mA, no flow, no field) is right. The
probe test validates the method with full physics; the simplified setup happened to agree for this probe
because flow and field cancel (5.6, Appendix A).

## 8. Weak points (most important first)

1. **Wide band.** ±30 % was chosen before any result, but every run in a converged box lands inside it,
   and so does the too-small 0.55× box (0.78×). The informative number is the ratio, 1.13–1.27×, and that
   both sweeps read high.
2. **Settling and the window.** The 2-crossing runs swing ±15–25 % at the end. Other reasonable windows move
   the result between 0.98× and 1.22× (sweep 2) and 1.09× and 1.27× (sweep 1). The pass does not depend on
   the window, but the size of the excess does.
3. **Sensitivity runs in a small box.** Collisions, angle, ion mass and particle count were tested in the
   0.55× box, which reads 37 % low. That their effects stay within a few per cent in the full box is assumed.
4. **What carries electrons across the field is not identified.** Not collisions, not particle noise (5.5).
   The measured probe also collects 4–5× the magnetic limit, so some cross-field mechanism is real; whether
   the simulation's (collective swings at the light-ion time scale, the flow-driven potential structure) is
   the same one as in the ionosphere is not shown.
5. **Real ion mass with the field.** 1836 mₑ changed the current by −4 %; O⁺ (29,400 mₑ) was not run.
6. **Field angle.** Sweep 1's 75.1° was tested (+1 %); sweep 2's 106.2° was not run (taken as 90°).
7. **Electron drift check is coarse** (5.2): it rules out a sign error, not a 15 % error in the drift.
8. **Inputs.** Within ±10 s, n varies 9 % and 3 %, Te 11 % and 15 %. Ti is assumed (1000 K). The ions are taken
   as pure O⁺ (91–92 %). Sweep 1 sits near the terminator (7–41 % of rows sunlit). The ISS structure, its
   wake and the probe's boom are not modelled; the probe is a lone sphere in uniform plasma.
9. **Measured value.** Digitized from a figure: one pixel is 0.0046 mA and 0.15 V. Sweep 2's trace is noisy
   (sd 0.075 mA within ±2 V).
10. **Two machines, no cross-check** (5.7).
11. **One seed per configuration** (42). Errors are block standard errors within a run.
12. **Choices made after results.** The 0 V check, box, grid, collision, angle, mass and particle-count runs,
    the `--angle` option and the decision rule were all added after the first result (07:38). The rule was
    written after the 0.55× box and 1.5 λ_D results were known and after one progress line of the 1.5× box
    run had been seen. No input or setting of the two pre-registered runs was changed after any result.

## 9. How to reproduce

```bash
# environment: WarpX with Python bindings and CUDA (or CPU, much slower), numpy, scipy
cd spacecraft/iss_probe
python analyze.py                           # every number in sections 2, 3.3, 5 and 6, from the outputs
python drift_check.py reference_results/s1_0V_B       # the E x B comparison of 5.2
python iss_probe.py s1 40                   # the 2D deck arguments
python probe_3d.py --sweep s1 --bias 40 --out outputs/s1_40V_B   # the test (3.2 h on an RTX 3060)

# inputs, independently
curl -O https://spdf.gsfc.nasa.gov/pub/data/international_space_station_iss/sp_fpmu/2006/iss_sp_fpmu_20060805_v02.cdf
pip install cdflib ppigrf && python data_check.py iss_sp_fpmu_20060805_v02.cdf
python digitize_fig4.py wlp_crop.png out.txt   # crop recipe in the script's docstring
```

**Every run in this report** (from this folder; times are wall-clock, machine in each 3D run's `machine.txt`):

```bash
# 2D (RZ), local RTX 3060
cd ../ion_drag
python ion_drag_rz.py --sphere --radius 0.0508 --bias 40.0 --mass 400 --ram-eV 4.5095 --n0 5.6670e+10 --te-K 1268.0 --ti-K 1000.0 --ee-log 40867 --cell 0.00525 --r-max 1.2600 --z-lo -1.0920 --z-hi 1.5960 --t-end 8.537e-05 --out outputs/iss_s1_40V_flow        # 1.85 h
python ion_drag_rz.py --sphere --radius 0.0508 --bias 40.0 --mass 400 --ram-eV 4.5095 --n0 9.0220e+10 --te-K 1731.0 --ti-K 1000.0 --ee-log 51662 --cell 0.00486 --r-max 1.1664 --z-lo -1.0109 --z-hi 1.4774 --t-end 7.903e-05 --out outputs/iss_s2_40V_flow        # 1.64 h
python ion_drag_rz.py --sphere --radius 0.0508 --bias 40.0 --mass 25 --ram-eV 0 --n0 5.6670e+10 --te-K 1268.0 --ti-K 1000.0 --ee-log 40867 --cell 0.00525 --r-max 1.2600 --z-lo -1.0920 --z-hi 1.5960 --t-end 1.2e-04 --out outputs/iss_s1_40V_noflow_m25           # 1.98 h

# 3D, all with --arena-gb 8 --bias 40 unless noted
cd ../iss_probe
python probe_3d.py --sweep s1 --out outputs/s1_40V_B                                                   # the test, RTX 3060, 3.18 h
python probe_3d.py --sweep s2 --out outputs/s2_40V_B                                                   # the test, A100, 0.74 h
python probe_3d.py --sweep s1 --bias 0 --out outputs/s1_0V_B                                           # RTX 3060, 0.48 h
python probe_3d.py --sweep s1 --cell 1.5 --side 96 --crossings 4 --out outputs/s1_40V_B_c15            # RTX 3060, 1.86 h
python probe_3d.py --sweep s1 --cell 1.5 --up 132 --down 192 --side 132 --crossings 3 --out outputs/s1_40V_B_c15_big   # RTX 3060, 5.42 h
python probe_3d.py --sweep s2 --cell 1.5 --side 96 --crossings 4 --out outputs/s2_40V_B_c15            # A100, 0.65 h
python probe_3d.py --sweep s1 --b-scale 0 --out outputs/s1_40V_noB                                     # A100, 0.71 h
SB="--up 48 --down 64 --side 48 --crossings 4"                                                         # the 0.55x box
python probe_3d.py --sweep s1 $SB --out outputs/s1_40V_B_box48                                         # RTX 3060, 0.66 h
python probe_3d.py --sweep s1 $SB --ee-log 0 --out outputs/s1_40V_B_box48_nocoll                       # RTX 3060, 0.56 h
python probe_3d.py --sweep s1 $SB --angle 75.1 --out outputs/s1_40V_B_box48_a75                        # A100, 0.33 h
python probe_3d.py --sweep s1 $SB --mass 1836 --out outputs/s1_40V_B_box48_m1836                       # A100, 0.78 h
python probe_3d.py --sweep s1 $SB --ppc 32 --out outputs/s1_40V_B_box48_ppc32                          # A100, 0.44 h
python probe_3d.py --sweep s1 $SB --ppc 2 --out outputs/s1_40V_B_box48_ppc2                            # RTX 3060, 0.43 h
python probe_3d.py --sweep s2 $SB --out outputs/s2_40V_B_box48                                         # RTX 3060, 0.72 h
```

The cloud pipeline (`cloud/`) is the one used for the A100 runs: `acquire.sh` gets a VM and uploads a prebuilt
WarpX package, `go.sh` runs `jobs.txt` in order, `watch.sh` downloads results and stops the VM at a spending
cap, `skip.py` moved the last two jobs back to the local GPU. `cloud/go.log` has the GPU name and the
start and end time (UTC) of each cloud run.

## 10. Things to try to break

1. **Sign of the motional field.** Plasma flows +x, B is +z. E must satisfy E + V×B = 0: V×B = V x̂ × B ẑ =
   −VB ŷ, so E = +VB ŷ. The deck applies Ey = +V·B (`probe_3d.py`, `E_mot`). The 0 V run checks the result: the
   electrons upstream drift at +x.
2. **Ion correction.** The Boris push gives Δu = (q dt/m)(E + u×B); u×B = (u_y B, −u_x B, 0). The deck
   subtracts k_B u_y from u_x and (k_E − k_B u_x) from u_y (`unmagnetize_ions`). The tilted version adds the
   B_x terms (`unmagnetize_ions_tilted`). If either sign were wrong, the ions would gyrate at twice the rate,
   with ~3 m radius, and their upstream sideways speed would grow to several km/s by mid-box. Measured
   in the 0 V runs: see 5.2 and 5.3.
3. **Sweep voltage.** Probe vs plasma = sweep + ISS potential (ISS negative). If the convention were the other
   way round, +40 V vs plasma would sit at 31.4 V and 25.8 V on the sweep, and the measured currents would be
   lower.
4. **Mirror and doubling.** The ledger doubles the half-probe current. The symmetry argument is in 4.3 (6).
   The full-box run at 75.1° needs no doubling (`k = 1`): it gives 0.559 mA against 0.552 mA for the 90° half
   box doubled, in the same 0.55× box (5.3).
5. **Flux formulas.** `one_sided(u, s)` = s·exp(−u²/2s²)/√(2π) + u·(1 + erf(u/(s√2)))/2 is the flux through a
   plane of a Maxwellian drifting at u (normal component). Check: the x_lo electron flux in `used_inputs.txt`
   is 3.348·10¹⁵ m⁻² s⁻¹ = n₀ × 59.1 km/s.
6. **Collection radius.** The measured 0.705 mA is 43× the random current of the sphere, i.e. an equivalent
   collection radius of 0.33 m (6.6 R). Check that the box holds the structure (5.4: the 0.55× box does not;
   the 1× and 1.5× boxes agree within 1.7 %).
7. **Debye-scaled collisions.** Check the scaling formula and whether ν_ee/ω_pe is the right thing to keep
   (alternatives: ν_ee/ω_ce, or ν_ee × transit time).
8. **Averaging window.** Check whether another reasonable window (e.g. the whole second crossing) changes
   the verdict. `analyze.py` prints the quarter-crossing history for this.

## 11. File index

| File | What it is |
|---|---|
| `README.md` | the setup and the pass mark, written before the 3D result |
| `REPORT.md` | this report |
| `iss_probe.py` | the measured inputs (`SWEEPS`) and the 2D deck arguments |
| `probe_3d.py` | the 3D deck |
| `analyze.py` | recomputes every reported number from `reference_results/` |
| `data_check.py` | rebuilds `SWEEPS` from NASA's file |
| `digitize_fig4.py`, `wlp_fig4_digitized.txt` | the digitizer (with recipe and calibration) and its output |
| `reference_results/<run>/` | per run: `ledger.csv`, `run.json`, `used_inputs.txt`, `phi_mean.npz` (mean φ on the planes z = 0 and y = 0, last 20 % of the run) |
| `reference_results/<run>/log_extract.txt` | from the run's log: code versions, the upstream check and the run time |
| `reference_results/<run>/machine.txt` | which GPU and WarpX build ran it |
| `drift_check.py` | E×B drift from a run's mean potential (5.2) |
| `cloud/` | the Colab A100 pipeline and its log (`go.log`) |
| `session_state/` | working notes in time order (`report_notes.md`), the queue and its log (`q/done.txt`), the deck before `--angle`, smoke tests, the NASA file, the paper; git-ignored |
| `../ion_drag/ion_drag_rz.py` | the 2D deck (can and sphere) |
| `../ion_drag/reference_results/` | 2D runs: the can (`d20_*`) and the probe (`iss_*`), without the potential maps |
| `../flights/scripts/` | the mission-impact scripts of appendix A (`ion_cur.py`, `ion_low.py`; removed on 2026-12-21, now `can_20x120_ion.py`) |
| `../../docs/research_notes/flow_and_current_collection_2026-12-08.md` | background: flight and lab evidence |

## Appendix A. What this means for the Ø20 × 120 mm can

The mission model uses the can's collection curve from 2D runs with **no flow and no field** (2.487 mA at
+40 V in the anchor plasma). Call f the ratio of the real current to that curve. The 1986–2025 orbit
flights (`../flights/scripts/`, run with `/home/rsc/miniforge3/envs/tudat-sk/bin/python`) give:

| Ion drag | f = 1.3 | f = 1.0 | f = 0.85 | f = 0.7 | f = 0.5 |
|---|---|---|---|---|---|
| 0.36× (2D estimate) | survives (498 km) | survives (497 km) | survives (495 km) | survives (491 km) | falls Feb 1989 |
| none | survives (499 km) | survives (498 km) | survives (498 km) | survives (496 km) | survives (492 km) |

Ideal converter (converter efficiency is out of scope, 2026-12-10); lowest altitude in 1989–92. With the 80 % and
70 % converters used first, f = 0.85 already fell with ion drag (Jan 1991 and Mar 1990).

These flights used the earlier collection law (the Ø10 × 90 mm RZ curve scaled to this can at 14 V) and scripts
removed on 2026-12-21 (git history). The flights with the can's own curve are in
[`../flights/ION_DRAG_FLIGHTS.md`](../flights/ION_DRAG_FLIGHTS.md) and [`../flights/CAN_20x120.md`](../flights/CAN_20x120.md).

The probe test does not give f for the can. Two readings:

- **Copy the probe's ratio literally.** The mission setup read 1.29× high on the probe, so f ≈ 1/1.29 = 0.78:
  with ion drag the can still survives (f = 0.7 gives 491 km).
- **Carry the physics over.** For the probe, flow raised the current 2.75× and the field cut it 2.8×. For the
  can the field should cut much less. The ratio of electron gyroradius to Debye length is ω_pe/ω_ce: 1.5
  (sweep 1) and 2.1 (sweep 2) for the probe, against 8–16 for the can (n = 1.627·10¹² m⁻³, B = 25–50 µT).
  The can's sheath is therefore 4–10× less magnetized, flow should win, and f would be above 1, toward the
  2.3× that flow alone gave the can in 2D (5.75 mA).

The second reading is physics, the first is arithmetic, but neither is a simulation. **The decisive run is a
3D can run with flow and field in the anchor plasma.** (Done on 2026-12-10, `../wings_flow_field/`: the winged
can collects 1.73–1.78× its no-flow current at 14 and 40 V, and feels 1.9× the 2D ion drag at 14 V.) The probe test says such a run can be trusted to about
±30 %, reading 13–27 % high.
