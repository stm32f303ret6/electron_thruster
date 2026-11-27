# Future work: controller optimization and geometry-specific studies

This folder holds engineering work deliberately excluded from the
concept-feasibility argument (scope decision below). The main contribution
claims only that the thruster mechanism is physically and energetically
plausible. Everything here is about optimizing it for a selected cathode,
geometry, and mission.

## The scope decision (2026-08-09)

The concept paper presents the throttle as a theoretical principle, not a
validated flight controller: use the largest feasible useful (escaped)
current, then apply only enough acceleration voltage to reach the thrust
target, with `F = K·I_esc·√(V−φ)` and `P_ideal = V·I` as the ideal
beam-supply power. This is never "spacecraft power": gate power, converter
losses, control electronics, and intercepted current are future engineering.
"Feasible current" is bounded by the emitter, ambient return-current
availability, acceptable spacecraft potential, and beam escape; these are
acknowledged, not modeled.

Demoted from the main narrative accordingly:

- the 125 V universal optimum
- V ≈ 3.1φ as a global controller
- the adaptive-controller design
- geometry-specific escape-vs-perveance fits

The U-curve stays as geometry-specific supporting evidence only (below). The
full decision memo (`CONCEPT_FEASIBILITY_SCOPE.md`) is preserved in git
history.

## The simple power law used for the concept paper

The concept paper uses the ideal law only:

```
F [nN] = c_F · I [mA] · sqrt(kappa · V [V])
P [mW] = F · sqrt(V) / c_eff              c_eff = c_F · sqrt(kappa) = 2.934
```

Validated to 4–6 % against the three PIC frontier anchors (100/200/300 V).
See [`model/mission_model.py`](../model/mission_model.py) (`--closed-form`) and
[`model/README.md`](../model/README.md).

The measured overhead factor against the ideal bound (P_real / P_ideal ≈
1.4–1.5 at the off-design points) decomposes into exactly two things,
neither of which belongs in the concept argument:

1. Non-optimized voltage. The fixed-thrust slice held the demand at voltages
   away from the minimum-power operating point, so part of the excess is
   simply operating off the optimum the ideal law would pick.
2. Real inefficiencies: beam interception / self-scrape inside the can
   (plume divergence against the aperture), the float tax, and
   emission-type overheads (gate power etc.). All of these are geometry- and
   cathode-specific. The 0.81 energy fraction was listed here too, but it is
   a launch-plane artifact of the simulation, not a device loss ("Open
   items" below, [`CATHODE_LAUNCH_PLAN.md`](CATHODE_LAUNCH_PLAN.md)).

The theoretical lower bound plus its measured 4–7 % closure in the
high-escape regime is therefore sufficient for the concept paper. The
attribution is already confirmed at one demand inside the committed data.
The model's minimum feasible voltage for the anchor's own 13.65 nN demand is
196 V, so the 200 V anchor is effectively that run, and there the bound
closes to 4 % with 98.4 % escape, while every 1.5–2× point commanded 2.7–10×
over the emission ceiling (voltages the throttle principle would never
select). A cheap targeted PIC run at the model-selected optimum for a
different demand (predicted: escape ≥ 96 %, power within ~6 % of the bound)
would generalize the confirmation. That is a good first item when this
folder's work resumes.

## The U-curve throttle measurements

The fixed-thrust throttle slice ([`UCURVE_PLAN.md`](UCURVE_PLAN.md))
measured power at a fixed 13.65 nN demand across four voltages. The PIC
simulation stages live here under
[`ucurve_pic_stages/`](ucurve_pic_stages/) (formerly capstone stages 5–7)
as geometry-specific supporting evidence, with their reference results and
pre-registration intact.

| V | escape | delivered F (nN) | P/F (mW/nN) |
|---:|---:|---:|---:|
| 78 V | 57.4 % | 10.38 (−24 %) | 6.31 |
| 92.4 V | 79.9 % | 11.59 (−15 %) | 4.79 |
| 125 V | 93.8 % | 13.09 (−4 %) | 4.43 (valley) |
| 200 V (anchor) | 98.4 % | 13.65 | 5.01 |

The decisive observation: below ~100 V, escape collapses due to beam
self-scrape inside the capstone can geometry. The simple power model
correctly predicts operating points in the high-escape regime (≥ 96 %) and
diverges where escape collapses. That divergence is the geometry-specific
loss that belongs here rather than in the concept paper.

The same 92.4 V command transmitted 99.99 % in the clean isolated-gun
geometry, which confirms the loss is attributable to the can/gap/lid rather
than to a universal electron-gun limit.

## Deferred items

1. Optimization levers ledger,
   [`OPTIMIZATION_LEVERS.md`](OPTIMIZATION_LEVERS.md): every lever from the
   measured 1.19–1.22× gap to the ideal bound plus the envelope levers, each
   with mechanism, measured tax, maximum recovery, campaign cost, and
   measurability against the ±4–7 % grid band. Priority: emission ceiling
   first (moves mission verdicts), ideal-constant recovery second.
2. Adaptive controller design, distilled below ("The adaptive controller").
   The full control review (2026-08-08, `UCURVE_CONTROL_REVIEW.md`) is
   preserved in git history.
3. U-curve targeting script, [`ucurve_targeting.py`](ucurve_targeting.py):
   commanded currents for the fixed-thrust throttle stages, solving the
   calibrated laws at fixed demand.
4. The U-curve as a control surface. A tax-aware servo needs the
   escape-vs-perveance surface those three points bracket
   (U-curve table in [`model/results/CLOSED_FORM.md`](../model/results/CLOSED_FORM.md)).
5. Magnetized axis. Tier M1 (field-aligned Bz, executed 2026-08-10) closed
   the near-field half: null at 1× LEO, an ~11 % thrust tax through the
   float at 10× (`../pic_sims/characterization/magnetized_1x/`,
   `magnetized_10x/`). Transverse B (tier M2, the flight geometry) is
   executed 2026-09-01 as a 3D deck with the body resolved
   (`../pic_sims/characterization/magnetized_transverse/`);
   [`M2_TRANSVERSE_B.md`](M2_TRANSVERSE_B.md) keeps the earlier far-field
   design and the reason it was not built. Closed 2026-09-04 with the
   settled 6 µs pair (18/18 gates): at flight strength the operating point
   survives (Δφ +2.6 V, ΔF −0.75 %, escape unchanged); at 10× the circuit
   does not close (choke through the 150 V ceiling) and field-aligned
   firing is the amplified-field mode.
6. Cathode selection. Spindt / field-emitter arrays: emitting area, gate
   power, collimation (single-gate angular spread is appreciable; double-gate
   collimation is only demonstrated at 20 keV), and downstream space-charge
   limits in ambient plasma.

## The adaptive controller (distilled from the 2026-08-08 control review)

The capstone U-curve is an open-loop sweep of one geometry at one plasma
condition, not a global control law. The portable principle it supports:

> At each thrust command, estimate escaped axial current from the
> return-current and spacecraft-charge balance, regulate the minimum
> acceleration voltage that closes the thrust error, and increase emission
> only while measured total bus power falls, subject to floating-potential,
> transport, emitter, thermal, and voltage guards.

1. Control on escaped current, not emitted. The decisive measurement: from
   92.4 V to 78 V the emitted current rose ~40 % while escaped current stayed
   ≈ 0.48 mA; the extra emission self-scraped inside the can. Estimate
   `I_esc = I_col,net + C·dφ/dt` (a settled point drops the capacitive
   term). φ alone does not give current magnitude, so a flight implementation
   needs an instrumented collector or another net-current observer.
2. Thrust loop. `F = 3.372 · I_esc · √(κ(V − φ)) · η_θ`; regulate V to the
   thrust command; a slower orbit-error loop absorbs residual κ/η_θ error.
3. Extremum-seeking current search. Perturb the emission reference and
   increase useful current only while measured total bus power falls. This
   learns the local U-valley without a geometry-specific lookup table.
   Acquire from the high-voltage side: overshoot is cheap (the valley is
   shallow rightward, +13 % power at 200 V), undershoot hits escape collapse.
4. Hard guards: benign-float limit; collapse of dI_esc/dI_emit;
   emitter/gate/thermal/converter limits; voltage ceiling; unsettled φ̇ or
   current balance; unreachable thrust target → an explicit infeasible state
   and duty-cycling, never more current.
5. The untaxed closed form `V_opt = ((2α+1)/α)·φ ≈ 3.1φ` is a hard lower
   bound only. The measured valley sits at V/φ ≈ 5.9 (`UCURVE_PLAN.md`
   amendment).
6. A field-emitter array improves the plant (emitting area, no heater, fast
   electronic current control, separable extraction/acceleration/
   collimation) but does not remove the collection/charging trade, and
   single-gate arrays carry appreciable angular spread. Double-gate
   collimation is demonstrated only at 20 keV (Tsujino et al., Nat. Commun.).

## Open items (distilled 2026-08-21)

From the external optimistic-hypotheses review (2026-08-07;
`OPTIMISTIC_HYPOTHESES.md`, preserved in git history) and the thin-plasma
plan amendment, what remains open after the M1, thin-plasma, and 350 V
campaigns:

1. `edge_phi_max` is in the wrong units (a real defect, not an upside). The
   containment gate allows 1.0 V at the injection boundary, which is
   eφ/kTe ≈ 8.8 at kTe = 113.6 meV. Re-express it in kTe (the physically
   meaningful bound is of order 0.01 V). Fixing it moves results in the
   device's favor.
2. Domain truncation under-collects. The OML capture radius at the 200 V
   anchor (~61 mm) exceeds rmax = 30 mm, so ambient plasma is injected as an
   undisturbed Maxwellian inside the device's own capture fan: simulated φ is
   an over-estimate and the committed thrust a floor. One run at rmax ≈ 60 mm
   (~2× cells) bounds it; expect φ down, F up.
3. Long capstone with real O⁺ (gap G8): coarse grid, ≥ 20 µs. If φ, escape,
   and F land inside the existing gate tolerances, the most-cited caveat in
   the repo (800 ns is a snapshot on the ion clock) becomes a measured band.
4. The orbit-config mass is unphysical. `mass_kg: 0.1` on the Ø10 × 5 mm
   cylinder is ~255 g/cm³ (11× osmium). No committed drag row changes (drag
   force is mass-independent), but a physical mass should be chosen,
   ΔV-authority statements re-derived, and the ~100× drop in attitude inertia
   disclosed. It makes the unaddressed attitude-control problem harder, not
   easier. Partly addressed 2026-09-23: the mission body is now the slender
   can at 3.1 g (1.33 g/cm³), and mass enters the free-fall and
   sink-rate results through the ballistic coefficient; the legacy squat-can
   cases keep 0.1 kg, and the attitude-inertia point stands.
5. Full-return null fixture. A configuration where every beam electron
   returns to the craft, so the measured thrust must read ~0. This is the
   falsification test of the momentum diagnostic itself, and turns the
   momentum-cancellation objection (README FAQ) into a figure.
6. Removed 2026-11-27: the 1U CubeSat plan, with the rest of the 1U/3U
   material (the number is kept so later items keep theirs).
7. κ = 0.81 is a launch-plane artifact (2026-09-23): the simulated beam is
   born 0.3 mm above the cathode, 19 % of V up, so a real cathode would give
   ~11 % more thrust per ampere. Docs corrected; the PIC confirmation (a
   matched pair run to settled floats) and the mission recalibration are
   planned in [`CATHODE_LAUNCH_PLAN.md`](CATHODE_LAUNCH_PLAN.md).
8. A PocketQube-volume can (2026-11-21, step 1 running): the slender can
   scaled ×3.7 to 125 cm³ (Ø37.4 × 114.0 mm, r/λ_D 9.5, r/r_g 0.49). It
   measures whether settled collection per unit area holds at that size, then
   redoes the mission analysis for a 250 g body. Revision 2 sized the
   fixed-bias domains for electron supply: the first version's domains could
   inject only 0.91 and 1.76 mA against law currents up to 2.2 and 30 mA. The
   plan opens with an ion-mass test. Since 2026-11-22 the run length is set
   in µs by electron trapping, not in ion crossings (item 10).
   [`POCKETQUBE_CAN_PLAN.md`](POCKETQUBE_CAN_PLAN.md), deck in
   [`pocketqube_pic_stages/1_fixed_bias_can/`](pocketqube_pic_stages/1_fixed_bias_can/).
9. The mission collection law is an 800 ns snapshot (2026-11-21). α = 0.8931
   and β = 0.705 were fitted to floating runs read at 800 ns. The one
   committed run carried to steady state (the 3D squat-can control) read only
   43 % of its settled float at 800 ns: the same current needed 26.8 V settled
   instead of 11.6 V, so at a given voltage the settled collection is roughly
   half the law's. Separately, the slender floating run collected 0.337 mA in
   a domain whose flux injection supplies only 0.334 mA (S ≈ 1.01); it held up
   only through the reservoir's recycling, so the law may partly describe the
   reservoir. Thrust is barely affected (−2 % in the settled 3D pair); floats,
   power and the mission numbers are. Step 5 of the PocketQube plan measures
   the settled slender curve and refits α, β, and a floating rerun in a
   supply-sized domain without the reservoir tests the reservoir.
10. Trapped electrons in long electrostatic PIC: a possible short paper
    (2026-11-22; documented, not pursued). Step 1 of the PocketQube plan
    found three things:
    - Around the positively biased slender can (+14 V, 120 kTe/e), PIC noise
      keeps scattering electrons onto bound orbits. The trapped fraction in
      the sheath rises about 0.5 points per µs. The current falls about
      0.2 % per µs and has not levelled off after 23 µs.
    - The 2-crossing drift gate cannot see this. Trapping runs in µs, so a
      lighter ion does not shorten it.
    - Boosted e–e Coulomb collisions (ν = 10⁶ s⁻¹) level the trapping off in
      about 7 µs, and the current comes out about 4 % higher, not lower.

    The literature review is
    [`pocketqube_pic_stages/1_fixed_bias_can/STATE_OF_THE_ART.md`](pocketqube_pic_stages/1_fixed_bias_can/STATE_OF_THE_ART.md).
    - Already published: noise-driven trapping in long PIC of an
      ion-attracting probe (Werner et al. 2022, Phys. Plasmas 29, 013502).
      The weak-collision theory for charge-exchange ions: the trapped level
      does not depend on ν, and the extra current is ∝ ν (Goree 1992; Lampe
      et al. 2003). Numerical collisionality ∝ 1/N_D (Hockney 1971; Jubin
      et al. 2024).
    - Not found: the electron-attracting, high-bias RZ case; the measured
      current shift and its opposite sign for noise and collisions; and
      controlled weak collisions used to reach the steady state and then
      extrapolated to the physical ν.

    A short Physics of Plasmas paper would need:
    - a ν × ppc grid of at least 3 rates × 2 particle counts, with
      collisionless references;
    - a fit I(ν) = I* + aν extrapolated to ν_phys ≈ 1.6 × 10³ s⁻¹;
    - a check against stationary theory with trapped orbits empty;
    - numerical checks: dt, a bias ramp, energy correction and the σ_max cap.

    That is roughly 30–40 GPU-h beyond the current queue (estimate).

    The author decided not to pursue the paper. The PocketQube plan uses
    the result only to set its protocol: an empty start and run length in
    µs. Energy-corrected e–e collisions at ν = 10⁶ s⁻¹ are also used,
    pending the collision test in the stage README.
