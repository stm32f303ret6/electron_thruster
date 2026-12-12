# Validation ladder: summary of evidence

One page answering, for each step, what it tests, what it measured, and how
close that is to theory. All numbers below come from the committed,
machine-readable `reference_results/` snapshots (each carries its run ID,
config hash, policy ID/hash, git commit, and WarpX version). This file is a
human-readable digest, never the authoritative record. Every step ran on the
committed build (WarpX 26.5, RZ electrostatic, seed 42; backend recorded per
reference) and PASSed all of its required gates.

The plasma everywhere is the chipsat capstone's ionospheric row:
n₀ = 1.627·10¹² m⁻³, kTe = 113.6 meV (1318.8 K), Ti = 936.2 K, reduced ion
mass 400 mₑ (a ladder-wide caveat: not real O⁺).

---

## Emitter branch (vacuum, prescribed-current beams)

### 1. `emitter.negative_cathode`: plane diode, no embedded boundary

The test: a −100 V cathode plane emits a 10 µA electron beam toward a
grounded collector across a 6 mm vacuum gap. Before the beam starts, the
potential must be the exact Laplace ramp; after, every emitted electron must
arrive with the full gap energy.

| measured | theory | agreement |
|---|---|---|
| vacuum potential vs Laplace ramp | exact linear ramp | max error **35 µV** on 100 V |
| collected / emitted current | 1 (stiff beam) | **1.0002** |
| arrival kinetic energy error | 0 (energy conservation) | **0.028 eV** on ~100 eV |
| particle budget closure | 0 % | **0.00075 %** |

### 2. `emitter.holed_anode`: beam through a holed anode plate (3 scenarios)

The test: the same gun fires through a grounded plate with a hole.

1. A: a stiff low-current beam must pass nearly untouched.
2. B: raising the current 40× makes space charge blow the spot up against the small hole.
3. C: widening the hole must restore transmission.

This is a mechanism check. Transmission has to respond to space charge and
geometry in the right direction and magnitude.

| scenario | collector fraction | expectation |
|---|---|---|
| A: 10 µA, r_hole 0.7 mm | **0.973** | ≥ 0.95 (only the thermal tail clips) |
| B: 400 µA, r_hole 0.7 mm | **0.900** | space-charge drop vs A (measured −7.3 pts) |
| C: 400 µA, r_hole 1.4 mm | **1.000** | big hole restores transmission (anode hits ~10⁻⁶) |

Arrival-energy error ≤ 0.025 eV in all three. Planar Child–Langmuir is
printed as a rough scale only, never gated (plan C8).

---

### 3. `emitter.voltage_bracket`: the gun along the voltage axis (new step, closes gap G3's voltage row)

The test: the same holed-anode gun with the accelerating voltage promoted
to the study axis. The capstone's 200 V anchor and 300 V ceiling commands
(both 23.9 % of the gun's planar Child–Langmuir scale) must transmit
identically. The 92.4 V fixed-thrust throttle command (133.5 % of the
planar scale) probes what an over-scale command costs in the isolated-gun
geometry.

| measured | expectation | agreement |
|---|---|---|
| A (200 V) collector fraction | ≥ 0.96 | **0.99999** |
| B (300 V) collector fraction | ≥ 0.96 | **1.00005** |
| \|A − B\| transmission spread | ≤ 2 pp (voltage independence) | **0.006 pp** |
| C (92.4 V, 133.5 % of planar I_CL) | flat vs A (v2; see below) | **0.99988** |
| energy conservation (each) | ≤ 1.5 eV | 0.02–0.04 eV |
| particle budget (each) | ≤ 0.1 % | ≤ 0.001 % |

A recorded refutation:

1. The v1 policy required scenario C to lose ≥ 3 pp to space-charge current limiting.
2. The cohort refuted it. The planar I_CL over the spot is a conservative
   scale for this geometry: `holed_anode` B's loss at 79 % of the same scale
   was aperture clipping through the small hole, not virtual-cathode limiting.
3. The v1 FAIL analysis is retained under `results/`; the v2 policy gates the measured mechanism.
4. Consequence for the throttle campaign: the capstone's escape collapse at
   the same command is a can phenomenon, not gun optics.

## Collector branch (ambient plasma, conducting sphere)

The sphere (a = 0.75 mm, a/λ_De = 0.38, 5 cells) sits in the capstone plasma
maintained by one-sided Maxwellian flux injection. dx = 0.15 mm and
ppc = 16 are the capstone's own numbers, so these gates validate the
capstone's configuration as well as the code.

### 4. `collector.thermal`: sphere at 0 V, the exact answer

The test: an absorber at plasma potential creates no field, so the
collected current of each species is the closed-form one-sided thermal flux
I_th = n₀·e·⟨v⟩/4 · 4πa². This is exact for any convex probe, with no sheath
model and no free parameter.

| measured | theory | agreement |
|---|---|---|
| electron current | I_th_e = 0.10393 µA | **0.9921** of exact (−0.8 %) |
| ion current | I_th_i = 4.379 nA | **1.0096** of exact (+1.0 %) |
| I_e/I_i ratio | √((mi/me)(Te/Ti)) = 23.74 | **0.983** of theory (−1.7 %) |
| far-shell density | n₀ | **0.997** |
| far-shell quasineutrality | 0 | **0.005** |

### 5. `collector.biased_3v`: OML ceiling at χ = eV/kTe = 26.4

The test: at +3 V the small-sphere Orbit-Motion-Limited ceiling is
I_OML = I_th·(1+χ) = 2.847 µA. A finite sphere collects a fraction of the
ceiling, because an effective-potential barrier forms and the reduction grows
with a/λ_De and χ (Laframboise 1966). A value below 1 is expected physics.

| measured | reference | agreement |
|---|---|---|
| I_e/I_OML | ∈ [0.85, 1.05]; pre-refactor GPU baseline 0.852 | **0.8526** |
| I_e/I_OML (v2 re-gate, 2026-08-07) | same band, literature-anchored rationale | **0.8523** |
| sheath radius (\|φ\| = kTe/e) | grows with bias | **4.12 mm** |

### 6. `collector.biased_10v`: sheath growth at χ = 88

The test: at +10 V (I_OML = 9.249 µA) the barrier deepens. The collected
fraction must fall below the 3 V value, and the sheath must grow yet stay
contained inside the domain.

| measured | reference | agreement |
|---|---|---|
| I_e/I_OML | ∈ [0.80, 1.05]; GPU baseline 0.8087 | **0.8090** |
| sheath radius | > 3 V value (4.12 mm) | **6.89 mm** (GPU baseline 6.88) |
| edge \|φ\| (containment) | ≤ 0.2 V | **0.003 V** |

### 7. `collector.floating`: the capstone's charge pump vs the floating potential (new step, closes gap G2)

The test: the same sphere, but nothing prescribes its voltage. The chipsat
capstone's charge-pump mechanism (Gauss-law capacitance calibration,
per-step scraped-charge accounting dQ = e·(w_i − w_e),
`set_potential_on_eb` rewrite every step) must drive it to the floating
potential, the bias where electron and ion collection balance. The anchor
brackets the two limiting ion-collection models: thermal-ion
φ_f = −0.360 V, OML-ion φ_f = −0.213 V. φ_f is independent of C, so the gate
isolates the charge accounting itself.

| measured | theory | agreement |
|---|---|---|
| floating potential (tail mean) | in [−0.40, −0.19] V | **−0.251 V** — between the models, leaning OML as expected at a/λ_De = 0.38 |
| equilibrium current balance \|I_e−I_i\|/I_i | → 0 | **0.9 %** (I_e 16.16 nA vs I_i 16.01 nA) |
| Gauss-law C / 4πε₀a | ~1.07 (grounded-box correction) | **1.068** (89.1 fF vs 83.4 fF) |
| ledger vs openPMD scraped charge | identical | **5·10⁻⁹** |

### 8. `capstone.two_node_laplace`: the capstone's two-node EB in vacuum (new step, closes gap G1)

The test: the chipsat's conducting can carries two potentials on one
embedded boundary (BODY floats; CATHODE = body − 200 V). This step solves
that exact geometry in vacuum with both nodes pinned (+16 V / −184 V)
through the same potential string and per-step rewrite the capstone uses.
With zero space charge the solve is Laplace's equation, so exact mathematics
gates it.

| measured | theory | agreement |
|---|---|---|
| cathode surface potential | −184 V assigned | error **0.0 V** |
| body surface potential | +16 V assigned | error **0.22 V** (cut cells) |
| maximum principle (vacuum φ within boundary values) | exact | violation **0.0 V** |
| vs independent sparse-direct stair-step solver | agree away from surfaces | **1.86 V** max at ≥ 20 cells (gate 4 V) |
| per-step rewrite idempotency | bit-exact | **0.0 V** |

---

## Capstone

### 9. `capstone.floating_body`: the full chipsat (emitter + collector + float)

The test: the complete system. The can floats via the charge pump, the
cathode rides at body − 200 V, and a 0.342 mA beam exits the lid hole into the
ionospheric plasma with an infinite-reservoir recycle, reproducing the
validated float200 baseline (159,160 steps, 800 ns). Evidence kind:
system-integration regression. The escape/thrust/φ anchors were read off
the validated float200 run itself (disclosed calibration, plan §9.3). The
theory-anchored gates are the current balance, the momentum bound,
containment, and the ledger-vs-dump consistency checks.

| measured | anchor / theory | agreement |
|---|---|---|
| beam escape fraction | ~98.5 % (float200) | **98.44 %** |
| thrust F_beam | 13.6 nN ± 15 % (float200) | **13.65 nN** |
| body potential φ_body | +16 ± 4 V (float200) | **+16.98 V** |
| steady current balance | = 0 (floating equilibrium identity) | **3.2 %** |
| \|F_net\|/F_beam | ≤ 1 (momentum bound) | **0.0035** |
| exhaust KE | −φ(injection plane) = 148.1 eV | **147.5 eV** |
| ledger vs dumps (ambient-e / beam-escape) | identical | **3·10⁻⁹ / 5·10⁻⁹** |

## Magnetized 3D branch (`ladder/magnetized_3d/`)

Transverse geomagnetic fields ($B \perp \hat{z}$, the near-equatorial flight geometry) break RZ axisymmetry and introduce genuinely new 3D physics (Cartesian 3D grid, solid single-node EB, prescribed lid exhaust, GPU Lorentz-force momentum ledger), so this branch lives inside `ladder/` rather than `characterization/`.

### 10. `characterization.transverse_b_numerics` (`magnetized_3d/1_boris_numerics`)

Single test electrons on the exact 3D measurement grid (1.0 mm cells, 36.7 ps) vs closed-form gyration ($1\times$ and $10\times$ LEO) and $\mathbf{E}\times\mathbf{B}$ drift ($10\times$). All 8 required gates PASS (`reference_results/joint_18b7e00e/`): $\omega/\omega_c = 0.99968$ (to $3\times 10^{-4}$), $r_g$ exact to $10^{-6}$, $v_d/(E/B) = 1.000000$.

### 11. `characterization.magnetized_transverse` (`magnetized_3d/2_transverse_thruster`)

3D solid-body floating thruster with $B_x = 0, 30, 300\ \mu\text{T}\ \perp \hat{z}$ (`reference_results/joint_211b8936/`, settled 6 µs pair, all 18 required gates PASS):
- Control ($B=0$, 6 µs): $\varphi = 26.76\text{ V}$, $F = 13.91\text{ nN}$ (closes on RZ capstone within 2 %), escape 99.83 %.
- Flight strength ($30\ \mu\text{T}\ \perp$, 6 µs): $\varphi = 29.35\text{ V}$ ($\Delta\varphi = +2.6\text{ V}$), $F = 13.81\text{ nN}$ ($\Delta F = -0.75\,\%$), escape 99.82 %, Lorentz correction +0.03 % — flight-orientation null holds settled.
- $10\times$ flight ($300\ \mu\text{T}\ \perp$, wide ±60 mm box): chokes monotonically through the 150 V ceiling (no benign equilibrium; field-aligned axial $B_z$ is the amplified-field mode).

---

## Parameter-only characterization spokes (`../characterization/`)

All nine RZ parameter sweeps off `capstone.floating_body` (`low_power`, `high_thrust`, `350V_400km`, `slender_body`, `350V_400km_slender`, `500V_slender`, `thin_plasma`, `magnetized_1x`, `magnetized_10x`) execute `capstone/2_chipsat_thruster/{simulation,analyze}.py` directly with only `config.yaml` and `acceptance.yaml` changed (no private physics code). See [`../characterization/README.md`](../characterization/README.md) for the full table and provenance.

## Settled current-collection calibration (`../collection_model/`)

Because the full gun-in-can runs settle thrust on the electron clock while stopping at 800 ns on the $400\,m_e$ ion clock, settled return-current collection across cylinder radii lives in [`../collection_model/`](../collection_model/README.md):

- `collection.fixed_bias_can`: closed-cylinder RZ deck (`+14 V, 25 mₑ`, 23 µs, supply-sized open box, empty start, energy-corrected $\nu_{ee} \approx 10^6\ \mathrm{s}^{-1}$) — **PASS** ($0.3852 \pm 0.0006\ \mathrm{mA}$).
- `collection.ion_mass_equivalence` (parameter-only): `+14 V` at `25 / 100 / 400 mₑ` — **PASS** (**0.48 %** max spread, `joint_d0306b04`).
- `collection.slender_curve` (parameter-only): `Ø10 × 30.5 mm`, `+4.4 / +14 / +40 V` at `25 mₑ` — **PASS** (`0.1758 / 0.3852 / 0.8186 mA`, $\alpha = 0.7039$, $\beta A = 8.91\ \mathrm{cm}^2$, residuals $\le 1.2\,\%$).
- `collection.can_10x90_curve` (parameter-only): `Ø10 × 90 mm`, `+4.4 / +14 / +40 V` at `25 mₑ` — `0.3090 / 0.6542 / 1.3017 mA`, $\alpha = 0.6583$, $\beta A = 18.62\ \mathrm{cm}^2$, residual `0.03 %`; **PASS**.
- `collection.can_15x90_curve` (parameter-only): `Ø15 × 90 mm`, `+4.4 / +14 / +40 V` at `25 mₑ` — `0.5074 / 0.9831 / 1.8053 mA`, $\alpha = 0.5809$, $\beta A = 40.64\ \mathrm{cm}^2$, residuals $\le 0.06\,\%$.
- `collection.can_20x120_curve` (parameter-only): `Ø20 × 120 mm`, `+4.4 / +14 / +40 V` at `25 mₑ` — `0.7382 / 1.4010 / 2.4874 mA`, $\alpha = 0.5562$, $\beta A = 64.93\ \mathrm{cm}^2$, residuals $\le 0.45\,\%$.

### Fixed-thrust throttle stages (removed 2026-12-12)

Three gated runs (fixed 13.65 nN demand at 125 / 92.4 / 78 V) measured the geometry-specific cost of off-design low-voltage operation inside the can (escape collapses from 93.8 → 80.0 → 57.4 %). They ran on the 4.7 mm gap gun and nothing current depends on them; pre-registration, code and reference results are in git history at commit `624317e` (`future_work/ucurve_pic_stages/`).


## Cross-stage checks (all green in the suite verdict)

1. Collector current-fraction trend: 0.992 (0 V) ≥ 0.853 (3 V) ≥ 0.809
   (10 V). The barrier deepens with χ.
2. Sheath-radius ordering: 4.12 mm (3 V) ≤ 6.89 mm (10 V).
3. Shared plasma: all collector steps hash-match plasma/ppc/probe radius.
4. Emitter transmission consistency: no-plate 1.000 vs holed-A 0.973.
5. Capstone inherits the validated configuration: frozen plasma/dx/ppc
   hash-match `collector.thermal`'s.
6. Floating step shares thermal's configuration (new).
7. Two-node step solves the capstone's exact geometry/dx/offset (new).

## What this ladder does not yet establish

Kept visible on purpose (details: `../ARCHITECTURE.md` open items,
`capstone/2_chipsat_thruster/VALIDATION_GAPS.md`):

- Convergence (C12): every number above is one grid, one ppc, one domain,
  one seed.
- Stationarity (C6): steady means are windowed averages without a formal
  stationarity test. The capstone's 800 ns plateau is a finite-time
  equilibrium on the ion clock; late dφ/dt is reported as measured.
- Beam + plasma coexistence (G6) first appears at the capstone; no
  cheaper step can close it.
- The reduced ion mass (400 mₑ) is internally consistent everywhere but
  makes every real-O⁺ conclusion an extrapolation.
- The capstone's escape/thrust/φ_body gates are regression anchors, not
  independent theory.
