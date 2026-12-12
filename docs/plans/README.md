# Future work: controller optimization and geometry-specific studies

**The winged-can work moved to [`../../spacecraft/`](../../spacecraft/README.md) on 2026-12-12**, and the cathode launch
check to [`../../concept/`](../../concept/README.md). What stays here are plans that have not started
([1U CubeSat](1U_LOW_ORBIT_PLAN.md), [T-shape ChipSat](T_CHIPSAT_PLAN.md),
[optimization levers](OPTIMIZATION_LEVERS.md)), one design note that was not built
([`M2_TRANSVERSE_B.md`](M2_TRANSVERSE_B.md)), and the scope decision below.

This folder holds engineering work deliberately excluded from the
concept-feasibility argument (scope decision below). The main contribution
claims only that the thruster mechanism is physically and energetically
plausible. Everything here is about optimizing it for a selected cathode,
geometry, and mission.

Mission numbers in these plans (power, dips, 1U) were computed with the
earlier `mission_model.py` (fitted c_F, 1.46× / 100 V gun) unless a file says
otherwise. That model was removed on 2026-12-05 (it is in git history up to
commit `26cf792`); revise those numbers against
[`model/simple_model.py`](../../model/README.md) (κ = 1, ideal thrust law,
plasma-aware collection, the 1.5 mm-gap gun at 30–500 V) before acting on
them. It covers the bare slender can only.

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

The U-curve runs were geometry-specific supporting evidence only (below). The
full decision memo (`CONCEPT_FEASIBILITY_SCOPE.md`) is preserved in git
history.

## The simple power law used for the concept paper

The concept paper uses the ideal law only:

```
F [nN] = c_F · I [mA] · sqrt(kappa · V [V])
P [mW] = F · sqrt(V) / c_eff              c_eff = c_F · sqrt(kappa) = 3.267  (kappa = 1)
```

Validated to 4–6 % against the three PIC frontier anchors (100/200/300 V),
using their own launch (PIC-measured kappa = 0.806, c_eff = 2.934); the
mission uses kappa = 1 since 2026-11-30 ([`CATHODE_LAUNCH_PLAN.md`](../../concept/CATHODE_LAUNCH_PLAN.md)),
and the mission model `model/simple_model.py` uses the ideal constant
c_eff = C = sqrt(2 m_e / e) = 3.372 (no fitted c_F).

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
   items" below, [`CATHODE_LAUNCH_PLAN.md`](../../concept/CATHODE_LAUNCH_PLAN.md)).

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

The fixed-thrust throttle slice measured power at a fixed 13.65 nN demand
across four voltages, on the 4.7 mm gap gun. The three PIC stages and their
plan were removed on 2026-12-12 because nothing current depends on them; the
code, pre-registration and reference results are in git history at commit
`624317e` (`future_work/ucurve_pic_stages/`, `future_work/UCURVE_PLAN.md`).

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
3. U-curve targeting: the commanded currents of the fixed-thrust throttle
   stages were solved from the calibrated laws at fixed demand by
   `ucurve_targeting.py`, removed on 2026-12-05 with the model it imported
   (git history up to `26cf792`); the targets are recorded in
   `UCURVE_PLAN.md` at commit `624317e`.
4. The U-curve as a control surface. A tax-aware servo needs the
   escape-vs-perveance surface those three points bracket
   (table above).
5. Magnetized axis. Tier M1 (field-aligned Bz, executed 2026-08-10) closed
   the near-field half: null at 1× LEO, an ~11 % thrust tax through the
   float at 10× (`../../concept/characterization/magnetized_1x/`,
   `magnetized_10x/`). Transverse B (tier M2, the flight geometry) is
   executed 2026-09-01 as a 3D deck with the body resolved
   (`../../concept/ladder/magnetized_3d/2_transverse_thruster/`);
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
7. Mission analysis (2026-12-01), moved to [`spacecraft/flights/`](../../spacecraft/flights/README.md) on 2026-12-12:
   spacecraft-level design beyond the concept paper. The winged `—o—` can
   family (spec, 500 V coast-and-recover report, OpenSCAD model), altitude
   limits below 400 km, size vs shape, Sun geometry (β) and edge-on panel
   layouts, and an orbit comparison (equatorial, ISS-like, SSO 10:30,
   dawn–dusk) with drag, plasma, power and supply. Includes the T-shape
   ChipSat plan and GPU-hour estimates for a thin-plasma collection curve.
   Main result (2026-12-07, in the paper): the winged can stays in orbit through
   1986–2025 on its own solar power
   ([`SOLAR_CYCLES.md`](../../spacecraft/flights/SOLAR_CYCLES.md)). A bigger Ø20 × 120 mm can does too, with
   less margin ([`CAN_20x120.md`](../../spacecraft/flights/CAN_20x120.md), not in the paper).
8. Electronics (2026-12-08), now in `spacecraft/design/`, [`ELECTRONICS.md`](../../spacecraft/design/ELECTRONICS.md): a −500 V flyback converter for the
   Ø20 × 120 mm can. Paper design, nothing built.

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
   bound only. The measured valley sits at V/φ ≈ 5.9.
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
   can at 3.1 g (3U density, 1.33 g/cm³), and mass enters the free-fall and
   sink-rate results through the ballistic coefficient; the legacy squat-can
   cases keep 0.1 kg, and the attitude-inertia point stands.
5. Full-return null fixture. A configuration where every beam electron
   returns to the craft, so the measured thrust must read ~0. This is the
   falsification test of the momentum diagnostic itself, and turns the
   momentum-cancellation objection (README FAQ) into a figure.
6. A 1U CubeSat at 400–500 km (2026-09-23, plan only): station keeping,
   free fall, and lifetime under a power-limited thruster in the orbit loop.
   [`1U_LOW_ORBIT_PLAN.md`](1U_LOW_ORBIT_PLAN.md), awaiting the author's
   considerations before any run.
7. κ = 0.81 is a launch-plane artifact (2026-09-23): the simulated beam is
   born 0.3 mm above the cathode, 19 % of V up, so a real cathode would give
   ~11 % more thrust per ampere. Docs corrected; the PIC confirmation (a
   matched pair run to settled floats) and the mission recalibration are
   planned in [`CATHODE_LAUNCH_PLAN.md`](../../concept/CATHODE_LAUNCH_PLAN.md).
