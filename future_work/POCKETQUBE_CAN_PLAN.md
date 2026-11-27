# PocketQube-volume can: does collection carry 3.7× up in size?

> **Status (2026-11-24, revision 3, the lean plan): step 1 is still open. At 14 V the ion-mass test passes (25 mₑ within 0.5 % of 400 mₑ, collisional protocol). At 40 V an oscillation near f_pe appears; the 176 mm box test is inconclusive by its rule but points to the body, and the fill test (2026-11-24, stopped at 6.3 µs when the GPU was needed) gives H_fill: with ions present from t = 0 the onset is 2.0 µs, so the oscillation belongs to the body. The 40 V 100 mₑ run is cleared. The cell-size test (2026-11-25) fails: 1 mm cells read 5–7 % low, so the big can needs 0.5 mm, about 8× its 1 mm cost (stage README, "Cell-size read"); the big-can step is re-costed and waits for the author's choice. The lean queue ended 2026-11-25 17:28 UTC: the 4.4 V slender point passes (0.1758 mA; slender curve I ∝ V^0.7 over 4.4–40 V), and the 40 V 100 mₑ test is inconclusive by its rule (onset 15.5 µs, after 14 µs; currents within 2–3 % before the oscillation). The author accepted the recommendations (2026-11-25 19:45 UTC): the big can starts at 14 V with 1 mm and 0.5 mm cells in a 224 mm box after a pause/resume equivalence check, and 40 V keeps 25 mₑ with a ±5 % systematic (stage README, "Big-can start"). Pause/resume passes its equivalence check (+0.83 %, inside 1 %). The big can at 14 V (2026-11-26): 1 mm cells read −0.44 % against 0.5 mm, so the remaining big-can runs use 1 mm, and **R(14 V) = 0.367, interval about [0.33, 0.38]: step 6 verdict alternative** (see "Revision 4"). The big-can curve (2026-11-26 18:28 UTC): R = 0.454 / 0.367 / 0.290 at 4.4 / 14 / 40 V, and the big can follows (1+χ)^0.50 (slender (1+χ)^0.70). The 40 V big-can point fails the `settled` gate on oscillation noise, so it is provisional pending the author's choice (stage README, "Big-can curve read"). Rough mission estimate (2026-11-26, CPU, [`pocketqube_pic_stages/mission_rough/`](pocketqube_pic_stages/mission_rough/README.md)): on 0.52 W the PocketQube holds station near solar maximum only from about 550 km up (supply/demand 1.1–1.3; 500 km 0.45–0.55, against 1.0 under the old law), and near solar minimum it holds 400 km at the margin (0.96–1.15); so it is a lifetime extender at 500 km, pending the high-bias, B-field and orbit-simulation checks listed there. A drag check against Sentman (1961) confirms the orbit code's drag form (side wall exactly his α = 0 cylinder term; cap 2.2 against his 2.13–2.15) but its fixed 1000 K / 16 amu inputs understate solar-maximum drag by about 6 % (about 15 % at 0.9 energy accommodation), which makes 550 km marginal (0.90–1.23). GMAT R2026a verifies the orbit pipeline (2026-11-26, [`gmat_verification/`](gmat_verification/README.md)): with NRLMSISE-00 in both codes the free-fall lifetimes agree within 0.3 % (slender and PocketQube), while the choice of atmosphere model moves them by −8 % to +6 %; PocketQube free fall lasts 0.55 yr from 400 km and 2.5 yr from 500 km starting 2024, and more than 5 yr from 550 km. The plan's 0.52 W was a placeholder: with deployable panels the question is the power each altitude needs (about 8.6 W average at 400 km and 1.1 W at 500 km near solar maximum, whole skin collecting, drag x1.10). `orbit_sims` now has a per-step DRIA drag model (`gsi.py`, default) and a power-capped thruster mode (`thruster.py`); the 33-case solar-cycle matrix (2024-2036, 1-20 W, 400-550 km) is set up in [`pocketqube_pic_stages/mission_cycle/`](pocketqube_pic_stages/mission_cycle/README.md), not yet run (the author needs the computer). The 128-case re-run with the new drag is paused at 32/128 (`orbit_sims/rerun_pending.txt`). The remaining run list is cut to about half (see "Revision 3" below; stage README, "Lean plan").** The first version of
> this plan could not have answered its own question (see "Revision 2" below):
> its fixed-bias domains could not supply the currents they were meant to
> measure, its sheaths were larger than its domains, and its reference values
> were 800 ns snapshots of unsettled runs. The steps below replace Stages 0–2
> and R. The stage deck lives in
> [`pocketqube_pic_stages/1_fixed_bias_can/`](pocketqube_pic_stages/1_fixed_bias_can/).
> Predictions are recorded before the runs they predict.

## Why

Every committed PIC run is a Ø10 mm body, and the mission body is the 3.1 g
slender can. No flown spacecraft class is that small, and the extrapolation to
CubeSats crosses two length scales that do not grow with the craft: the Debye
length (λ_D ≈ 2.0 mm on the committed plasma row) and the thermal electron
gyroradius (r_g ≈ 38 mm at 30 µT, with v_th = √(2kTe/mₑ); 27 mm with
√(kTe/mₑ)). The slender can is smaller than both, the best case for
collection. A CubeSat is far larger than both.

A PocketQube 1P (a 5 cm cube, at most 250 g, 125 cm³) is the smallest flown
class with a standard deployer. The slender can scaled to the same volume sits
between the validated body and a CubeSat on both axes. This plan measures
whether collection per unit area survives that step, then redoes the mission
analysis for the new body.

The gun, the thrust law, the escape fraction and κ are not in question here:
they are properties of the 4.7 mm gun, which this plan does not change. Only
the return circuit, collection over the skin, depends on body size.

## Body

The PIC slender body scaled by 3.737 in every dimension, so the shape (L/r =
6.1, as simulated) is unchanged and only size moves:

| | slender can (PIC) | PocketQube-volume can |
|---|---|---|
| diameter × length | 10 × 30.5 mm | **37.4 × 114.0 mm** |
| L/r | 6.1 | 6.1 |
| volume | 2.4 cm³ | 125 cm³ (PocketQube 1P) |
| skin (closed cylinder) | 11.15 cm² | 155.7 cm² (×13.97) |
| S_ref at 500 km (C_d,side/C_d = 0.031) | 1.08 cm² | 15.1 cm² (×13.97, exact for the same shape) |
| mass | 3.1 g (mission body) | 250 g (**open**: PocketQube 1P maximum) |
| density | 1.3 g/cm³ | 2.0 g/cm³ |
| ballistic coefficient m/(C_d·S_ref) | 13 kg/m² | 75 kg/m² (×5.8 = 3.7 size × 1.5 density) |
| r / λ_D | 2.5 | 9.5 |
| r / r_g (thermal electrons, 30 µT) | 0.13 | 0.49 |
| body-mounted supply (`model/altitude_hold.py` assumptions) | 37 mW | 0.52 W |

The 37.4 mm diameter fits the 5 cm PocketQube cross-section. Whether 114 mm
fits a multi-unit slot is an **open** packaging question, not a physics one.

## What stays fixed

The plasma row and species of every committed deck: n₀ = 1.627 × 10¹² m⁻³,
Te = 1318.8 K, Ti = 936.2 K, 16 macroparticles per cell and species, one-sided
Maxwellian flux injection on the open faces, an embedded-boundary conductor,
electrostatic RZ. What changes against the `collector.biased_*` decks: the
body (closed cylinder instead of a sphere), the cell size (0.5 mm slender,
1 mm big body, against 0.15 mm), the domain (sized for supply), the run length
(in ion crossings) and possibly the ion mass (step 1 decides).

---

## Revision 2 (2026-11-21): what changed and why

1. **The fixed-bias domains could not supply the current.** Plasma enters only
   through the open faces at the thermal flux, so in steady state a body
   collects at most I_inj = e·Γ_th·A_faces. That ceiling was 0.91 mA for the
   planned slender domain (law currents 0.31–2.18 mA) and 1.76 mA for the
   planned big-body domain (4.3–30.4 mA). R would have come out ≈ 0.4 at 4.4 V
   and ≈ 0.14 at 40 V from supply alone, the prior, and no planned gate would
   have caught it. Domains are now sized so that S = I/I_inj ≤ 0.5 (the
   identity behind it is OML: I_OML = J_th · 4π(r√(1+χ))²).
2. **The sheath was larger than the domain.** The Child estimate gives a
   sheath of 51 / 122 / 189 / 269 mm at 4.4 / 14 / 25 / 40 V against the
   49 mm (25 λ_D) margin. The committed slender floats already read 21 and
   58 mV at the wall with a 25 mm margin. Supply-sized domains are 3–7× larger;
   containment is reported in kTe units.
3. **800 ns is not settled.** The one committed run carried to steady state
   (the 3D squat-can control) read 43 % of its settled float at 800 ns and
   settled at ~5 µs. Ions leave the sheath at c_s ≈ 7.1 km/s (400 mₑ), so
   the settling time grows with sheath and domain size: one ion crossing of
   the supply-sized big-body domain is 25–66 µs. Run length is now set in ion
   crossings, with a required settledness gate. The mission law (α = 0.8931,
   β = 0.705) was fitted to 800 ns floats; R and M1 now use only settled
   runs.
4. **Lighter ions.** Repelled ions follow n₀·exp(−eφ/kTi) in steady state, with
   no mass in it, so the steady current should not depend on mᵢ and the run
   time scales as √mᵢ. This is tested first (step 1) because every later cost
   depends on it.
5. **Pause and resume uses WarpX's own machinery.** AMReX installs its
   backtrace-and-abort handler on SIGINT by default, so a Python Ctrl-C
   handler would not have paused anything. `warpx_break_signals` checks every
   step and, through `dump_last_timestep`, flushes the checkpoint and every
   diagnostic at the break.
6. **Corrections to the predictions** (the "Predictions" section):
   - the Child column overstated currents 2–3× (a sphere area ratio on a
     cylinder);
   - the H2 endpoints are squat-can runs, and 0.39 bounds the ratio from
     above, not below;
   - the drag-area ratio is exactly 13.97.

## Revision 4 (2026-11-26): the big can has its own law

What the big-can start found (stage README, "Run C read"):
- **R(14 V) = 0.367**, interval about [0.33, 0.38]. Per unit area the
  PocketQube-sized can collects about 37 % of the slender can, and about
  16 % of the 800 ns law for its area. Step 6's verdict is **alternative**:
  collection per unit area does not hold from the slender size
  (r/λ_D 2.5) to the PocketQube size (r/λ_D 9.5).
- 1 mm cells are good enough on the big can: −0.44 % against 0.5 mm,
  against −7 % on the slender can.
- The big can traps few electrons: 0.02–0.08 of the sheath, against
  0.14–0.26 on the slender can.
- Pause/resume passes its equivalence check, so all long runs are chains.
- On large grids the GPU runs at 0.47 µs per cell-step, against 0.84 at
  50k cells, so costs come in below the size_domains estimates.

What changes:
1. **The big-can curve becomes the PocketQube collection law.** The mission
   (step 8) fits α and β to the big can's own 4.4, 14 and 40 V points. It
   no longer scales the slender law by area or applies R to it.
2. **The scale-invariance claim is contradicted at fixed bias.**
   - Where it was stated: the repo README ("size cancels"),
     `paper/SCALING_LAWS.md` §8c and `model/scale_analysis.py`; all three
     removed 2026-11-27 with the 1U/3U material (in git history).
   - What it assumes: collection grows with skin area.
   - What we measured: between these two sizes it grows about 0.37× as
     fast. A larger craft must float higher to return the same current per
     area, which leaves less of the voltage for the beam.
   - Step 8 now measures how much the corridor shrinks at PocketQube size.
   - The text of those documents is corrected only after the full curve,
     and that is the author's decision.
3. **Trapping drops in priority.** The slender refinements stay dropped: a
   longer 40 V 100 mₑ run, a 0.25 mm slender convergence run, seed repeats.
   The slender curve (4.4 / 14 / 40 V) stays as the reference for R.

Running (from 2026-11-26 09:56 UTC, about 8–10 GPU-h): big can at 4.4 V
(224 mm box) and 40 V (304 mm box, 28 µs), 1 mm, as chains.

Then, for the author to choose:

| run | why | est. GPU-h |
|---|---|---|
| axial B 30 µT, big can, 14 V, 1 mm (step 7) | r/r_g 0.49, so B may matter. The deck needs a constant applied field first. | ~2.5 |
| ion-mass check, big can, 14 V, 100 mₑ, 1 mm | 25 mₑ was validated on the slender can only. | ~3 |
| 25 V big-can point | The curve shape now comes from the big can alone. | ~3–4 |
| a middle-sized can (r/λ_D ≈ 5) at 14 V | R against size, if "size cancels" is to be replaced by a law. | ~1–2 |
| mission (step 8), on the CPU | with the big-can law | — |

## Revision 3 (2026-11-24): the lean plan

The author asked whether the full step 2–7 ladder is still worth its cost.
The answer was to keep a thin collection model but anchor it with fewer
runs. The mission (step 8) still needs a curve I(φ), because the model
solves the floating potential at every orbit point, but three points per
body fix it.

GPU time is dominated by the high-voltage end. The big can at 40 V costs
about 20–32 GPU-h at 25 mₑ, more than its 4.4, 14 and 25 V points
together. Running only the extremes would therefore save the cheap middle
points, not the main cost.

Kept, in order:
1. **40 V fill test** (about 5 h). Is the oscillation set by the body or by
   the box?
2. **40 V ion mass**, slender 100 mₑ (about 8 h), only if (1) says body.
   If it passes, the big 40 V run costs about 20–32 h at 25 mₑ instead of
   about 40–65 h at 100 mₑ.
3. **Cell size**, 1 mm against 0.5 mm at 14 and 40 V (about 3 h).
4. **Slender curve at 4.4 V** (about 1.5 h). The 14 and 40 V points exist.
5. **Big can at 4.4, 14 and 40 V** (about 28–40 h), giving R(φ) at three
   biases. The long runs use the pause/resume chain (step 4), so the GPU
   can be lent without losing work. Its short equivalence check runs first.
6. **Axial B on the big can at 14 V** (about 6 h). 40 V only if 14 V moves
   the current by more than 10 %.
7. **Mission (step 8)** with the settled curve. This runs on the CPU.

Dropped or deferred:
- the 25 V points on both bodies;
- the rest of the step 3 supply ladder at 14 V: the 176 mm box test moved
  the 40 V current by only 1.8 %, inside 3 %;
- the step 5 floating-reservoir run.

Total about 50–60 GPU-h, against about 120 for the full list.

Possible further saving, not adopted: the domains are sized on the 800 ns
law, which overstates the settled current about 2.5×. Sizing them on the
measured current would cut the big 40 V run to about 7 h. This needs one
slender check first, because the 40 V oscillation reaches 85 mm.

What the lean plan gives up:
- the shape of the curve between 14 and 40 V, which comes from a fit
  through three points;
- any second plasma row (caveat 1, unchanged);
- the transverse field (3D, deferred).

## Steps

Costs are measured on the RTX 3060 (1.04 µs per cell-step, one WarpX process
at a time: three concurrent processes ran ~17× slower each).
[`size_domains.py`](pocketqube_pic_stages/1_fixed_bias_can/size_domains.py)
prints every domain and its GPU-hours.

### Step 0: the deck (done 2026-11-21)

`pocketqube_pic_stages/1_fixed_bias_can/`. It has:
- a closed-can EB, with the ion mass as a parameter and an optional midplane
  mirror (Neumann φ, specular particles);
- a Python ledger of the charge absorbed on the body and lost through each
  face (no reservoir);
- a bound-electron census against time-averaged φ, and time-averaged field
  frames. The bias switch-on rings the box at ω_pe, so single snapshots
  alias.

Gates: supply S ≤ 0.5, drift ≤ 3 % per ion crossing, OML ceiling, and
injection closing to the analytic flux within 5 %, which the pilot met at
0.997. Containment (≤ 0.1 kTe/e), Boltzmann ions and trapped electrons are
reported. 13 unit tests.

### Step 1: ion-mass test (running)

Slender can at +14 V in an 80 mm domain: 400, 100 and 25 mₑ, plus 25 mₑ with
the mirror. Then +40 V in a 128 mm domain with the mirror: 100 vs 25 mₑ. Each
run lasts 2 ion crossings. About 23 GPU-h. The pre-registered gates and
predictions are in the stage README.

Decision: production uses 25 mₑ if the cohort passes at both biases;
otherwise the lightest passing mass; if none passes, Boltzmann ions or drop
the 25/40 V big-body points.

Added 2026-11-22: a start-up test, run before the 400 mₑ run and the 40 V
pair. The bulk fill at t = 0 leaves 12 % (25 mₑ) to 18 % (100 mₑ) of the
sheath electrons bound, and that fraction depends on the ion mass. Two
empty-start runs (25 and 100 mₑ, mirror, about 3.7 GPU-h) decide whether
the remaining runs start empty. The stage README ("Start-up test") holds the
predictions and the decision rule. The 25 mₑ empty start halved the trapped
fraction and raised the current 3.1 %, but trapping then builds up during
the run (likely PIC noise acting as collisions). A trapping test, three runs
of 8 crossings (about 8 GPU-h), checks whether it levels off and whether the
two starts converge. Until it reads, the 2-crossing run length and the
step 5–7 costs are provisional.

Trapping test, 16 ppc runs (2026-11-22): neither start levels off by 23 µs
(8 crossings). The bulk and empty starts converge slowly: the current gap
shrinks from 3.6 % to 1.4 %. A joint fit puts the common level at
I∞ ≈ 0.358 mA with τ ≈ 25 µs, about 3.5 % below the 2-crossing values. The
trapping runs on an electron time scale in µs, so the drift gate per ion
crossing passed while the current was still falling. By the pre-registered
rule the 2-crossing cost model is wrong. Run lengths are now set in µs (see
Cost). An 8 ppc run tests whether PIC noise sets τ. Two runs with controlled
e–e collisions (ν = 10⁶ and 3 × 10⁵ s⁻¹, mean free path longer than the
domain) test whether a weak-collision limit gives a level that does not
depend on the rate and is reached sooner.

Collision test (2026-11-22):
- At ν = 10⁶ s⁻¹ the trapping levels off in about 7 µs, and the current is
  flat at 0.386 mA, 4 % above the collisionless value.
- At 3 × 10⁵ s⁻¹ it has not levelled off by 23 µs, and the current reads
  2.1 % lower.
- At a fixed time the current is linear in ν, which is the
  collision-enhanced flux of the weak-collision theory (stage
  `STATE_OF_THE_ART.md`).

By the pre-registered rule, absolute currents are reported as a range,
collisionless to ν = 10⁶ (±2 % at 14 V). The ion-mass test is redone at
ν = 10⁶ with energy-corrected collisions, the only rate that settles inside
23 µs.

Energy-correction check (2026-11-23): with the per-cell correction the
ν = 10⁶ current is 0.3852 mA, −0.18 % from the uncorrected run, and the
fitted trapped level is the same (0.150). The pre-registered limit on the
last-frame bound fraction (1 point) is missed by 0.15 points, inside that
statistic's own frame-to-frame noise. By the rule the corrected run
supersedes the uncorrected one, and a corrected ν = 3 × 10⁵ rerun (3.3 h)
is queued after the mass cohort.

40 V 100 mₑ made conditional (2026-11-23, before any cohort member was
read). On the slender can, 25 and 100 mₑ now cost the same: the 23 µs
trapping floor sets the run length. The saving from 25 mₑ, about
80–90 GPU-h, sits in the big-body runs at 25 and 40 V. The queue now runs
40 V 25 mₑ before 40 V 100 mₑ. The 100 mₑ run goes ahead only if 14 V shows
a hint of a mass effect (25 vs 400 mₑ apart by more than 0.75 %, or the
averaged bound fractions apart by more than 1 point), or if the 40 V 25 mₑ
ions are not Boltzmann. Stage README, "Collisional mass test".

14 V result (2026-11-23): with collisions, 25 and 100 mₑ read within 0.5 %
of 400 mₑ (limit 1.5 %), and the trapped fraction no longer depends on the
mass. Neither threshold of the 40 V rule is crossed, so the 40 V 100 mₑ run
is skipped unless the 40 V 25 mₑ ions fail the Boltzmann gate. Production
uses 25 mₑ. That saves nothing on the slender can (the 23 µs floor sets the
length) and halves the big-body cost against 100 mₑ (step 6: 54 against
105 GPU-h; 210 at 400 mₑ). One reported prediction failed: the 100 mₑ
trapped fraction still rose 1.3 ± 0.6 points over its last 6 µs, a residual
drift of about 0.1 % per µs in the current.

40 V result (2026-11-23): the 40 V 25 mₑ run passes its required gates.
After 8 µs, though, a coherent oscillation at 0.92–0.95 f_pe grows over the
whole domain and saturates at about 12 kTe. Every 14 V run is quiet. The
current swings ±8 % about 0.82 mA, and the ion-Boltzmann and bound-electron
checks lose their meaning. The candidates are the sheath–plasma resonance
instability of a positive electrode (Stenzel 1988), which is physical, or a
cavity mode of the closed box, which is an artefact. Which one it is
decides how the 25 and 40 V points of steps 3–7 must be run. The next run
is to be agreed before the queue resumes.

Box test (agreed 2026-11-24; read 15:30 UTC, inconclusive by its rule, details in the stage README): the same 40 V run in a 176 mm box
for 14 µs, about 9 h. The onset in the 128 mm box (9.0–9.5 µs) matches 2 ion
crossings of that box (9.05 µs). A box-set oscillation would therefore start
near 12.4 µs in the bigger box, and a body-set one at the same time as before.
The decision rule, pre-registered in the stage README, says whether the
40 V 100 mₑ run goes ahead on the 128 mm box or the box or its boundary
changes first. The run is also the collisional 40 V point of step 3. The
14 V ν = 3 × 10⁵ energy-corrected run follows it (3.3 h).

### Step 2: numerics check (slender, 40 V, 25 mₑ, mirror)

1 mm vs 0.5 mm cells (`num_40V_m25_mirror_cell1mm` against
`mass_40V_m25_mirror`). This decides whether the big body may use 1 mm cells;
the slender body has only 5 cells per radius at 1 mm. About 0.6 GPU-h.

### Step 3: supply ladder in RZ (replaces the 1D surrogate)

The planned 1D spherical/cylindrical runs are not possible on this WarpX:
`Source/WarpX.cpp:734` asserts "Electrostatic solver not supported with 1D
cylindrical and spherical". (A CPU 1D build was made to try, in the
ignored `build_1d_cpu/` of the WarpX checkout; it can be deleted.) What the
1D runs were mainly for, finding how small S must be, is measured directly
in the real geometry instead:
- slender at 14 V with the mirror at r_max = z_half = 80 / 112 / 160 mm
  (S_law = 0.48 / 0.25 / 0.12);
- slender at 40 V at 128 / 176 mm (S_law = 0.48 / 0.25).

If the current moves by more than 3 % between S ≈ 0.5 and S ≈ 0.25, the
production domains shrink their S target and grow accordingly. About 20
GPU-h. The sphere/cylinder prior for R is lost; R is measured directly in
step 6 anyway.

### Step 4: pause and resume (built 2026-11-21; equivalence check queued)

`warpx_break_signals = INT TERM HUP` plus a Checkpoint diagnostic with
`dump_last_timestep`, and a run per epoch as specified in
`pic_sims/ARCHITECTURE.md`. The rest of that specification is kept: epoch
manifests, the chain walk, retention, and seeds H(base_seed, epoch_index),
because WarpX does not restore the RNG state.
- No chunked-step pause flag and no 100-step scrape period.
- `chain_id` hashes the epoch length and boundary rule, not the epoch count,
  so extending a chain keeps its id.

Test: kill and resume on a short run.

### Step 5: Stage 0, slender can settled, 4.4 / 14 / 25 / 40 V (about 8 GPU-h at 25 mₑ)

This gives the settled slender collection curve I(φ). Compare it with the
800 ns law (how wrong the snapshot was) and refit α, β. One floating run
in a supply-sized domain without the reservoir tests whether the
reservoir shaped the fitted law. If they move
materially, flag every mission and paper number built on the 800 ns law
(`future_work/README.md` open item 9).

### Step 6: Stage 1, PocketQube-volume can, 4.4 / 14 / 25 / 40 V, 1 mm cells (about 47 GPU-h at 25 mₑ)

4.4 and 14 V first. Domain check at 14 V (×1.4); the 40 V domain effect comes
from step 3.

```
R(φ) = [I_big(φ) / A_big] / [I_slender(φ) / A_slender]     (both settled)
```

R is reported with an error budget (grid, domain, stationarity, block error)
and a three-way verdict: null if the whole interval sits in [0.9, 1.1],
alternative if it is entirely below 0.9, otherwise inconclusive.

### Step 7: Stage 2, axial B = 30 µT on the big body, 14 and 40 V (about 34 GPU-h at 25 mₑ)

Observable: I_B / I_0 at each bias. ω_ce·Δt ≈ 3 × 10⁻⁴. Add a z-extent check:
in RZ an axial field allows no azimuthal cross-field transport, and the flux
tube's supply depends on the domain length along B. The transverse field
needs 3D (deferred).

### Step 8: mission for the PocketQube-volume can

1. **M1 collection law:** the settled law from steps 5–6, times Stage 2's
   I_B / I_0. Not the 800 ns law.
2. **M2 station keeping:** reuse the committed slender CSVs with drag scaled
   by S_ref. The ratio is exactly 13.97 when the orbit body is the same shape.
   Use h = 0.1121 m (3.737 × the orbit sims' 30 mm) or rerun with 0.1140 m,
   but not a mix.
3. **M3 free fall:** 36 cases, `{400..700}km_free_fall_pq{,_iss,_sso}{,_2019}`,
   `mass_kg: 0.25`, `cylinder_radius_m: 0.01869`, the height chosen in M2. The
   ×5.8 scaling estimate underestimates multi-year lifetimes that start at
   solar maximum.
4. **M4 altitude hold:** report the gun count as a curve against voltage,
   under the 0.52 W supply and the float limit. At 500 km the mean demand is
   ~141 nN: about 40 guns at 100 V, or 3–4 guns at 350 V needing ~0.9 W. The
   gun count sets I_esc/area, and so the float.
5. **M5 lifetime under a power cap:** as in Stage 3 of the former `1U_LOW_ORBIT_PLAN.md` (in git history).
   Note that the 0.52 W assumes solar cells on 1/3 of the skin, which then
   does not collect.

### Deferred (not in this plan's run list)

An emitter for ~14× the anchor current (several guns, or a ring emitter,
which RZ can hold). Then a full floating-body run at this size, and the 3D
transverse-field case at this size. The floating decks carry Python-side
state (charge pump Q, reservoir bank, ledgers), which their epoch seal must
include; WarpX's `onbreaksignal` callback is the hook.

## Cost

| step | what | GPU-h |
|---|---|---|
| 1 | ion-mass test, 6 runs | ~23 (running) |
| 2 | 1 mm cell check | ~0.6 |
| 3 | RZ supply ladder (4 runs) | ~20 |
| 4 | pause/resume test | ~1 |
| 5 | slender settled, 4 biases | ~8 |
| 6 | big body, 4 biases + domain check | ~60 |
| 7 | axial B, 2 biases | ~34 |
| | **total** | **~145** at 25 mₑ (about 4× more at 400 mₑ) |

Re-cost after the trapping test (2026-11-22, `size_domains.py --t-min-us T`,
25 mₑ, S ≤ 0.5): each run lasts the longer of 2 ion crossings and T µs.

| run length floor T | step 5 (slender) | step 6 (big body, without the domain check) | step 7 | 5–7 |
|---|---|---|---|---|
| 6 µs (old model) | 8 | 47 | 34 | ~89 |
| 25 µs | 24 | 49 | 35 | ~108 |
| 75 µs (collisionless, ≈ 3τ) | 71 | 121 | 82 | ~274 |

The big-body domains already need 10–33 µs for 2 crossings, so the floor
mostly hits the slender runs. Steps 1–4 grow the same way: the 400 mₑ run,
the 40 V pair and the supply ladder are deferred until the collision test
sets T. The noise-driven τ may also depend on cell size and ppc, which
differ on the big body (1 mm cells). That is a second reason to prefer a
controlled collision rate over noise.

---

## Predictions (recorded before any run; corrected 2026-11-21)

### Collection, Stages 0–1

Currents in mA. "Law" is the mission model's 800 ns law (α = 0.8931,
β = 0.705 of skin) applied by area. "Child" is the thin-sheath estimate of
the former `model/scale_analysis.py` (git history), here with the sheath area of the capped cylinder
grown outward by s. The original column used a sphere's area ratio on a
cylinder and overstated the current 2.1–3.0×. OML is the hard ceiling,
I_th(1 + χ)·A. I_th = 0.0164 mA (slender) and 0.229 mA (PocketQube-volume).

| bias | χ | slender, law | slender, OML | big, law | big, Child (corrected) | big, OML | R from Child | Child sheath |
|---|---|---|---|---|---|---|---|---|
| 4.4 V | 39 | 0.310 | 0.651 | 4.33 | 1.53 | 9.09 | 0.35 | 51 mm |
| 14 V | 123 | 0.858 | 2.04 | 12.0 | 4.94 | 28.4 | 0.41 | 122 mm |
| 25 V | 220 | 1.44 | 3.62 | 20.0 | 9.82 | 50.6 | 0.49 | 189 mm |
| 40 V | 352 | 2.18 | 5.79 | 30.4 | 17.8 | 80.8 | 0.59 | 269 mm |

1. **H0 (800 ns vs settled):** the settled slender currents sit below the
   800 ns law at every bias (the floats were still rising at 800 ns). This
   replaces the ±15 % bridge, which compared two unsettled states.
2. **H1-null:** R = 1 ± 0.1 at every bias. The area-scaled law holds, and the
   PocketQube-volume mission is the slender mission ×14 in current and power.
3. **H1-alternative (the prior):** R < 1. At fixed χ the current per unit
   area falls further below OML as r/λ_D grows (Laframboise 1966), and the
   corrected Child estimate points the same way (R = 0.35–0.59). It still
   sits outside its own thin-sheath assumption (the sheath is 2.7–14× the
   body radius), so it gets little weight.

The ratio R is a ratio of settled currents from this deck. It is independent
of the 800 ns law.

### Field, Stage 2

**H2:** I_B / I_0 between 0.58 and 0.81 at 14 and 40 V, interpolating in
r/r_g between two committed **squat-can** (L/r ≈ 1.1) floating points:
- the 1× axial null at r/r_g = 0.13, where the ratio is 1.0;
- the 10× axial spoke at r/r_g = 1.3, where the float rose from 17.0 to
  48.6 V at fixed current. Through the 800 ns law that is ≈ 0.39 at fixed
  bias. That is an **upper** bound on the ratio, because the 10× float was
  still climbing, though so was the anchor (16.5 vs 14.4 V/µs).

The band's ends: log–log interpolation gives 0.58, linear r/r_g with log
ratio gives 0.75, linear–linear gives 0.81. The null band is ≥ 0.95. Low
confidence: both endpoints are unsettled floating runs on a different shape.

### Mission, Stage M

Mass multiplies the ballistic coefficient by 5.8 (3.7 from size, 1.5 from
density; at the slender body's 1.33 g/cm³ the factor would be 3.8). Free-fall
lifetime scales with it exactly in a static atmosphere. Through a solar cycle
the scaled values underestimate lifetimes that start at maximum. Demand is
the closed form at 100 V before the float tax (the former `SCALE_ANALYSIS.md` Step 1, in git history),
against the 0.52 W supply:

| altitude | slender free fall, SSO 2024 | ×5.8 estimate | demand, 2024 | supply / demand |
|---|---|---|---|---|
| 400 km | 46 d | ~270 d | 2.1 W | 0.25× |
| 500 km | 204 d | ~3.2 yr (likely more) | 0.48 W | 0.8–1.1× |
| 550 km | 329 d | > 5 yr | 0.24 W | 2.2× |

At 500 km the range spans two cases. 0.8× is the slender mission model, whose
single gun is forced above 100 V. 1.1× is the 100 V closed form, which needs
enough guns to stay at 100 V.

Expected outcome, stated in advance so it cannot be read in afterwards:

1. Near solar maximum this body does not need the thruster at 550 km and
   above.
2. At 400 km it needs it but can afford only a quarter of the demand.
   Lifetime grows by about F/(F − C), roughly +30 %.
3. At 500 km it turns a ~3-year mission into an indefinite one only if the
   margin closes, which depends on the emitter.
4. Near solar minimum it holds 400 km (~0.30 W, the slender mean ×14),
   against a free-fall lifetime of a few years.

So for this body the thruster is likely a lifetime extender rather than
mission-deciding. M3 and M5 settle it. All four assume the 800 ns law; the
settled law of step 5 may move them.

## Caveats that travel with every number

1. A single plasma row, as in every committed run. The ion mass is 400 mₑ
   unless step 1 licenses a lighter one; real O⁺ is ~29,400 mₑ.
2. A fixed bias is not a floating thruster: no beam, no gun field, no
   reservoir. Step 5's floating rerun tests the reservoir question.
3. Closed cylinder: no aperture (0.13 cm² against 11 cm² on the slender
   body).
4. Electrostatic and static: no orbital ram flow, as in every committed run.
5. Axial field only; the transverse case is deferred.
6. A φ = 0 outer wall is still a wall. Supply sizing does not guarantee
   containment, which is reported in kTe units.
7. Mission: the emitter count is unresolved, and 0.52 W is the
   `model/altitude_hold.py` example supply, not a design.

## Open questions

1. Mass: 250 g (the PocketQube 1P maximum) or another value? It affects only
   M3–M5, through the ballistic coefficient (3.8× at the slender density,
   5.8× at 250 g).
2. Biases: 4.4 / 14 / 25 / 40 V, or add 80 V for the night-side tail (the
   mission's 99th-percentile floats reach 152 V, and the measured range stops
   at 40 V)?
3. Epoch length for pause/resume: 0.5 µs simulated, or set in ion crossings?
4. Auto-resume at login, or manual `resume` only?
5. Stage 2: 14 and 40 V only, or all four biases?
6. Later, outside this plan: refit the committed mission law from settled
   runs (step 5 says how far it moves).

## Author's considerations (to add before running)

_Reserved for the author's notes; the stages above are revised against them
before execution._
