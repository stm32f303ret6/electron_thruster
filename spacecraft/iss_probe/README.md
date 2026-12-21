# Check against flight: the ISS probe (FPMU wide-sweep probe)

Exploratory, not a registered stage. Started 2026-12-09.

**Outcome (2026-12-09).** The 3D setup with flow and field passes: 13–27 % above the measured current on both
sweeps (full write-up in `REPORT.md`). The mission's collection model (no flow, no field) read 29 % high on this
probe, because flow and field nearly cancelled. The project keeps that model; validating it for the craft needs
3D can runs with flow and field, left beyond this project (noted in the paper's Limits). Since done for the
Ø20 × 120 mm can at 14 and 40 V ([`../wings_flow_field/`](../wings_flow_field/README.md)): 1.73–1.78× the model,
now in the paper's Limits.

**Question:** does our collection model (the PIC setup of the can runs) predict what a real probe
collected in orbit, with ram flow and the Earth's magnetic field?

**Why this probe.** It is a 10 cm gold sphere on the ISS, swept up to +80 V. Its radius is about 5 Debye
lengths, like our can, and it flies at orbital speed through the real magnetic field. TSS-1R (1.6 m) is
far too large to simulate (2.6–23 billion cells) and sits in a different regime.

## Data

| | Sweep 1 | Sweep 2 |
|---|---|---|
| Time (UTC, 2006-08-05) | 06:58:26 | 12:20:45 |
| Where | 47.5° S, 177° E, 361 km | 42.2° N, 71.4° W, 340 km |
| Density n (±10 s) | 5.67·10¹⁰ m⁻³ | 9.02·10¹⁰ m⁻³ |
| Electron temperature (±10 s) | 1268 K (0.109 eV) | 1731 K (0.149 eV) |
| ISS skin vs plasma | −8.58 V | −14.17 V |
| Debye length | 10.3 mm (probe: 4.9 λ_D) | 9.6 mm (5.3 λ_D) |
| Flow speed vs co-rotating plasma | 7371 m/s | 7379 m/s |
| B (IGRF), angle to the flow | 49.4 µT, 75° | 45.0 µT, 106° |
| Sunlight (data file) | 0 % (eclipse) | 100 % |

- Sweeps: Barjatya et al. 2009, *Rev. Sci. Instrum.* 80, 041301, Fig. 4, digitized from the 300 dpi page (`wlp_fig4_digitized.txt`).
  The paper says both are in eclipse; the data file says sweep 2 was in sunlight. Photoelectrons should
  not matter at positive bias (the probe pulls them back).
- Plasma: NASA CDAWeb `ISS_SP_FPMU` v02 ([doi:10.48322/5xwv-fq85](https://doi.org/10.48322/5xwv-fq85)),
  file `iss_sp_fpmu_20060805_v02.cdf`, SHA1 `9409714f…`, matches NASA's checksum.
- The sweep voltage is relative to the ISS skin; the probe vs plasma is the sweep voltage plus the ISS
  potential. The measured current starts rising at 10.7 V and 14.8 V on the sweep, consistent with
  −8.6 V and −14.2 V.

## Pass mark (fixed before any result)

The 3D run with the magnetic field, at **+40 V vs the plasma**, must land **within 30 %** of the measured
current on **both** sweeps:

| | Sweep voltage | Measured (±2 V mean) | Pass band |
|---|---|---|---|
| Sweep 1 | 48.6 V | **0.705 mA** | 0.49–0.92 mA |
| Sweep 2 | 54.2 V | **1.17 mA** (noisy, sd 0.08) | 0.82–1.52 mA |

For scale, simple theory at +40 V: OML 5.97 and 8.15 mA; Parker–Murphy (magnetic limit,
½ I_th (1 + √(φ/φ₁))) 0.146 and 0.298 mA. The measured currents are 4.8× and 3.9× Parker–Murphy.

If it passes, the method can be trusted for a small positive body in orbit with flow and field. It does
not check the wings, the beam, or the can's denser plasma.

## Decision rule for the extra runs (fixed 2026-12-09 12:45 local, before the 1.5× box result)

The first sweep-1 test gave 0.89 mA (inside the band), but the current depends on the box size (0.55× box:
0.55 mA). The extra runs check whether the simulated number can be trusted. They must not become a
search for agreement. So, written before the remaining results:

1. **The headline numbers are the pre-registered runs** (`s1_40V_B`, `s2_40V_B`, default deck, last half
   ion crossing). They are reported first and are not replaced by any other run.
2. **Box gate.** Compare `s1_40V_B_c15` (cell 1.5 λ_D, 1× box) with `s1_40V_B_c15_big` (same cell,
   about 1.5× box), each as the mean over its **last full ion crossing** (c15: 0.883 mA). If they differ by
   more than 15 %, the verdict is **"not converged: this test can neither confirm nor reject the model"**,
   whatever the two numbers are and even if both sit in the band. Only if they agree within 15 % does the
   pass or fail of rule 1 stand.
3. **Sensitivity runs** (angle 75°, 1836 mₑ, 32 and 2 particles per cell, no collisions, no field) are reported
   as they come out. None of them replaces a headline number. Any that moves the current by more than 15 %
   is listed as an open weak point on which the verdict depends.
4. **No new runs or deck changes before the verdict is written**, except to fix a crash. Anything run after
   that goes into a separate follow-up with its own rule, written first.
5. The ±30 % band is wide: every run so far (0.54–0.90 mA) falls inside it. A pass is therefore weak
   evidence on its own, and the report must say so.

Disclosure: the 1.5× box run's progress line had been seen once (0.66 mA at 1.1 crossings, while the box
was still filling) when this rule was written.

## Setup

- `iss_probe.py`: the measured values above, and the arguments for the 2D deck
  (`../ion_drag/ion_drag_rz.py --sphere`).
- `probe_3d.py`: 3D, flow along +x, B along +z (taken as 90° to the flow; really 75° and 106°), half box
  (mirror plane z = 0, normal to B), 216 × 176 × 88 cells of 1 λ_D, two ion crossings, ppc 8.
- **Copied from the can runs, in Debye lengths:** box, cell, flux injection, empty start, ion mass 400 mₑ with the
  O⁺ ram energy (the 1836 mₑ check gave the same current), and the weak e–e collisions. These keep the
  can's ν_ee/ω_pe, so the Coulomb log is 40,867 and 51,662 instead of 8090.
- **Electrons** drift at the flow speed, kept by the motional field E = V·B (applied to the particles).
  **Ions** are unmagnetized, as O⁺ nearly is (gyroradius ~25 m, box ~2 m). WarpX applies external fields
  to every species, so after each step the ions get back the push of E and B. Check, no probe bias, two
  crossings: upstream density 1.02 n₀ for both species, electrons drift at 6.8 km/s against 7.4, and ions
  keep 62.2 km/s against 63.0 with a sideways speed of 0.3 km/s.
- Ti = 1000 K (not measured; the ions carry 4.5 eV of ram energy, so it hardly matters).

**Known weak point (checked):** with a field, electrons cross field lines through collisions, and ours are
much stronger than real ones. A run without collisions gave the same current (−3 %), so they are not what
sets it.

## Runs and results

Full report for an independent check: [`REPORT.md`](REPORT.md). Headline (pre-registered runs, last half ion crossing):

| Run | Purpose | Result |
|---|---|---|
| 2D, sweep 1, flow, no B | flow alone | 2.50 mA = 3.55× measured |
| 3D, sweep 1, B | **the test** | **0.892 mA = 1.27×: pass** |
| 3D, sweep 1, no B | control: must match the 2D run | 2.515 mA (2D 2.500) |
| 3D, sweep 2, B | **the test** | **1.317 mA = 1.13×: pass** (run on a Colab A100) |
| 2D, sweep 2, flow, no B | flow alone | 3.10 mA = 2.66× |

Added after the first result (decision rule above): box 0.55× and 1.5×, grid 1.5 λ_D, 3–4 crossing runs, no
collisions, B at 75.1°, ions 1836 mₑ, 32 and 2 particles per cell, the 0 V drift check, and the 2D no-flow run
(the mission model's setup: 0.910 mA = 1.29×). The 1.5× box agrees with 1× within 1.7 % and no sensitivity run
moves the current by more than 4 %. Details and weak points: `REPORT.md` sections 5–8.
