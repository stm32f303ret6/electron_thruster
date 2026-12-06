# Electron thruster for LEO drag compensation: full project context

This file is a self-contained briefing on the whole repository, written so that an AI model, a plasma physicist or an electric-propulsion engineer can understand, check and critique the project without reading the other ~90 Markdown files first. It covers the concept, the physics, the simulation method, every PIC result, the current-collection calibration, the orbit simulations, both mission models, and the known limits.

Every number here is copied from a committed `README.md`, `REFERENCE.md`, `metrics.json` digest or generated results file. The source path is given next to each block. Where this file adds its own arithmetic or a reviewer's remark, it says so ("derived here", "reviewer note"). Where two repository documents disagree, the conflict is listed in [§14](#14-documentation-drift-and-inconsistencies-found-while-compiling-this-file) and not silently resolved.

**Snapshot.** 2026-12-05, branch `re-architecture` at commit `567b98e` (which adds `pic_sims/characterization/gun_short_gap/`, run 2026-12-05, and `orbit_sims/gmat_crosscheck/`, run 2026-12-04), plus the same-day switch of every mission number to `model/simple/simple_model.py` with the 1.5 mm-gap gun (uncommitted at the time of writing). 159 commits since 2026-07-30. Author: Ricardo Sebastián Casimiro (ORCID 0009-0008-5188-1326). License MIT. Concept DOI 10.5281/zenodo.22115923 (v1.2: 10.5281/zenodo.22955751). Public repo: `github.com/stm32f303ret6/electron_thruster`.

---

## Contents

1. [Summary and headline claims](#1-summary-and-headline-claims)
2. [The concept](#2-the-concept)
3. [Physics and governing equations](#3-physics-and-governing-equations)
4. [Simulation method (WarpX) and the evidence contract](#4-simulation-method-warpx-and-the-evidence-contract)
5. [The verification ladder (11 stages)](#5-the-verification-ladder-11-stages)
6. [Thruster characterization (parameter-only spokes)](#6-thruster-characterization-parameter-only-spokes)
7. [Gun-only spokes: emission from rest, floor and ceiling, short gap](#7-gun-only-spokes-emission-from-rest-floor-and-ceiling-short-gap)
8. [The 3D transverse-B branch](#8-the-3d-transverse-b-branch)
9. [The settled current-collection model](#9-the-settled-current-collection-model)
10. [Orbit simulations and the GMAT cross-check](#10-orbit-simulations-and-the-gmat-cross-check)
11. [Mission models and mission results](#11-mission-models-and-mission-results)
12. [Bench experiment](#12-bench-experiment)
13. [Limitations and open items](#13-limitations-and-open-items)
14. [Documentation drift and inconsistencies](#14-documentation-drift-and-inconsistencies-found-while-compiling-this-file)
15. [Suggested review questions](#15-suggested-review-questions)
16. [Repository map and reproduction](#16-repository-map-and-reproduction)
17. [Symbols and glossary](#17-symbols-and-glossary)
18. [Chronology](#18-chronology)

---

## 1. Summary and headline claims

**The idea.** A small spacecraft carries a cathode held a few hundred volts below its own conducting body. The cathode emits an electron beam out through an aperture. The escaping beam produces reaction thrust and charges the body positive. The positive body collects ambient ionospheric electrons over its skin until collection equals emission, and the supply re-emits those collected electrons. The ionosphere closes the circuit, so there is no propellant, no tank and no neutralizer: only a cathode, an aperture, an HV supply and the spacecraft skin.

**The trade.** For any thruster $F/P = 2\eta/v_e$. Electrons accelerated through ~100–500 V leave at $v_e \approx 5\text{–}11\times10^6$ m/s, so the device gives ~0.15–0.3 µN/W, about 200× less than a gridded ion thruster (~40 µN/W). That rules it out at millinewton scale. At the nanonewton drag levels of chip-scale spacecraft in LEO, the absolute power is milliwatts (tens of mW instead of ~1 mW for an ion thruster), and the hardware simplicity becomes the deciding factor.

**Evidence base.**

- PIC (WarpX 26.05, electrostatic RZ and 3D, single RTX 3060): an 11-stage verification ladder (9 RZ + 2 3D), 9 thruster characterization spokes (100–500 V, geometry, density, axial B), 3 gun-only spokes, 3 fixed-thrust "U-curve" stages (future work), and a 7-stage settled closed-cylinder current-collection calibration.
- Orbit (TudatPy, NRLMSISE-00 with real F10.7/Ap, IRI-2020 plasma): 16 cases for a 10 g Ø10 × 30 mm slender can in a near-equatorial orbit, 400–550 km, solar maximum (2024) and minimum (2019), station keeping and free fall; cross-checked against NASA GMAT.
- One mission model (`model/simple/simple_model.py`) coupling the PIC laws to the orbit data row by row; the older `model/mission_model.py` is kept as a legacy model for bodies the simple one does not cover.
- One qualitative bench test of a negative-cathode emitter.

**Headline claims and how strong the evidence is** (strength assessment is this file's reading of the repository's own caveats):

| claim | numbers | evidence | strength |
|---|---|---|---|
| The floating-body circuit closes self-consistently and the beam escapes | escape 96–99.3 % at the commanded 1.46 I_CL loading, current balance ≤ 5 % (5.06 % at 500 V), $\lvert F_{net}\rvert/F_{beam}$ 0.0004–0.03 | every committed gun-in-can run, 100–500 V, all required gates PASS | strong inside the model (electrostatic, reduced ion mass, one grid/seed per point) |
| Thrust follows the momentum law across 100–500 V | $F = 3.2675\,I\sqrt{KE}$ (nN, mA, eV), 0.97 of ideal; KE = 0.8063 (V − φ) in the PIC runs | 100/200/300/350/500 V runs within ~1.5 % | strong |
| A real cathode emitting at cathode potential gives κ ≈ 1 (+11 % thrust at 200 V) | launch plane skipped 19 % of V; bookkeeping closes the deficit to 93–99 % in 13 runs | field-map bookkeeping + `gun_from_rest` | medium-strong (no direct corrected-launch thrust run) |
| The Ø10 mm thruster gun carries 2.92× planar Child–Langmuir from 50 to 500 V from rest; with the gap shortened to 1.5 mm (the mission gun) it carries 4× that from 30 to 500 V | collector ≥ 98.3 % (4.7 mm) and ≥ 99.996 % (1.5 mm), zero cathode return | vacuum gun PIC | strong for the gun alone; neither loading nor the 1.5 mm gap tested inside the floating can |
| Settled return-current law for the slender body | $I = \beta A\,j_{th}(1+\chi)^\alpha$, α 0.704 → 0.773 as r/λ_D falls 2.54 → 1.60, βA ≈ 8.9–9.3 cm² | 3 plasma states × 3 biases, 23 µs settled, mass-independent to 0.48 % | strong inside χ 30–380, r/λ_D 1.6–2.54; extrapolated on 47–100 % of mission rows |
| Flight-strength transverse geomagnetic field does not change the operating point | ΔF −0.75 %, Δφ +2.6 V, escape unchanged (settled 6 µs 3D) | 3D Cartesian PIC | strong; 10× field chokes |
| A 10 g slender can holds 400–550 km near solar max on 15–236 mW and near solar min on 0.44–18 mW, within 3 m of altitude under a 500 V cap | `simple_model.py` (κ = 1, 1.5 mm gun); the legacy `mission_model.py` gave 18–41 % more | model estimates on orbit data | estimate; collection extrapolated, mission gun vacuum-tested only, beam power only |
| Feasibility depends on shape, not size; a 3U flown end-on has the slender can's margins | 3U ~2–8 W at 450–550 km near solar max | area algebra + extrapolated collection | estimate across a sheath-regime boundary |

---

## 2. The concept

### 2.1 Components and circuit

1. **Negative cathode.** Emits electrons and accelerates them out through an aperture in the lid. The escaping beam is the thrust.
2. **Spacecraft structure.** The bare conducting skin is the second electrode and the return-current collector.
3. **HV supply.** Holds the cathode a fixed voltage $V$ below the body. It is an internal EMF: beam electrons that land back on the body or cathode cause no net charge change; only escape does.

### 2.2 Operating sequence

1. The spacecraft floats in the ionosphere near the usual (slightly negative) floating potential.
2. The supply turns on and the cathode emits.
3. Escaping beam electrons leave the body net positive.
4. The positive body attracts ambient electrons and repels ions.
5. Collection grows until $I_{esc} = I_{e,col} - I_{i,col}$. The body sits at a steady float φ (relative to the plasma). There is no cycle, only a continuous equilibrium; the capacitance only sets the time to reach it.

### 2.3 Why the beam is not recaptured

Energy asymmetry. Beam electrons carry 77–376 eV; the float is 4–49 V in the 800 ns runs and ~11–82 V settled at the anchor-row plasma. Ambient electrons are thermal (~0.11 eV at the anchor row), so the same float collects them easily. Slow electrons are captured, fast ones escape. Measured escape is 96.1 % at 100 V and 98.4–99.3 % at 200–500 V.

### 2.4 Does the returning current cancel the thrust?

The per-step ledger separates $F_{beam}$ (momentum flux of escaped beam electrons) from $F_{net}$ (momentum deposited by everything landing on the craft). Measured $\lvert F_{net}\rvert/F_{beam}$: 0.0035 at the 200 V anchor, 0.0098 at 300 V, 0.011 at 350 V, 0.00044 at 500 V slender, at most 0.029 (thin plasma) and 0.048 (3D, 10× field). The README gives a physics ceiling: at current balance collected electrons arrive with ~eφ, so even if all arrived from directly astern the cancellation could not exceed $\sqrt{\varphi/KE}$ (≈ 34–40 % at the anchor); isotropic arrival brings it to the measured percent level. A "full-return null fixture" (every beam electron returns, thrust must read ~0) is listed as a future falsification test of the momentum diagnostic (`future_work/README.md`).

In the 3D transverse-field deck, momentum conservation is written for a control volume: the force on the craft is $-(\text{net momentum flux out}) + \sum q\,\mathbf{v}\times\mathbf{B}$ over particles in the box. The Lorentz term is the geomagnetic field pushing beam electrons, its reaction is on the source of B, and it grows with box size by construction; the craft only feels the emission recoil, impacts and its own sheath stress (`pic_sims/ladder/magnetized_3d/2_transverse_thruster/README.md`).

### 2.5 Simulated hardware

Two bodies, both Ø10 mm, same internal gun (`paper/main.tex` Table 1, `ladder/capstone/2_chipsat_thruster/config.yaml`):

| parameter | value |
|---|---|
| body diameter | 10 mm |
| body length | compact (squat) 5.5 mm, L/r ≈ 1.1 (ladder anchor); slender 30.5 mm, L/r = 6.1 (main mission case) |
| wall, lid, floor thickness | 0.4 mm |
| cathode disk radius | 1.5 mm |
| emission spot radius | 0.5 mm |
| aperture (lid hole) radius | 2.0 mm |
| cathode-to-lid gap | 4.7 mm (pinned by `cathode_standoff` in the slender body) |
| beam launch | 2 cells (0.30 mm) above the cathode in the capstone family; 0.05 mm in the gun-only spokes |
| beam thermal spread | 2.6·10⁵ m/s per axis (~0.39 eV/axis) |
| skin area | squat 3.17 cm², slender 11.0–11.15 cm² |

### 2.6 Flight configuration assumed by the mission work

- Body: Ø10 × 30 mm cylinder (approximating the 30.5 mm PIC body), 10 g, flown **axial (end-on)**: drag hits the end cap ($\pi r^2$, $C_d$ = 2.2) plus free-molecular grazing shear on the side wall ($C_{d,side} \approx 0.068$, +37 % to $S_{ref}$). The beam leaves through the aft face, so the thrust axis is the low-drag axis.
- Orbit: circular, near-equatorial (0.5°), 400/450/500/550 km. Chosen as the most favorable orbit: densest equatorial ionosphere (the float is ~3× lower than in polar SSO; independently confirmed 2.8–3.5× in `future_work/mission_analysis/`) and the weakest field (~30 µT), which matches the 3D transverse-B validation.
- Geomagnetic geometry: in a near-equatorial orbit the field is roughly horizontal and perpendicular to the velocity, so B ⊥ thrust axis. That is why the transverse 3D branch is the flight-relevant test and the axial-B RZ runs are the "field-aligned firing" fallback mode.
- No attitude control is modeled; the axial pose is assumed.

---

## 3. Physics and governing equations

### 3.1 Thrust

Momentum flux of the escaping beam:

$$F = \frac{I_{esc}\sqrt{2 m_e\,KE}}{e}, \qquad I_{esc} = f_{esc} I$$

In engineering units with every electron escaping at full energy: $F\,[\text{nN}] = 3.3721\,I\,[\text{mA}]\,\sqrt{KE\,[\text{eV}]}$, where $3.3721 = \sqrt{2m_e/e}$ in these units. The fitted PIC slope (emitted current, interception and divergence folded in) is $c_F$ = 3.2675 (per-anchor 3.216–3.300 on the squat frontier; 3.29–3.31 on the slender runs), 97 % of ideal. Divergence factor ≈ 0.97. `simple_model.py` finds $c_F/(C\cdot f_{esc})$ = 0.988–0.992 over all six full-device runs, i.e. ~1 % divergence and energy spread beyond the escape loss.

### 3.2 Exhaust energy and κ

$$KE = \kappa\,e\,(V - \varphi)$$

The body floats at +φ and the cathode rides at φ − V, so the beam gains $e(V-\varphi)$ while the supply pays $eV$: the float robs the beam.

The PIC runs measure κ = 0.8063 (per anchor 0.797–0.816). This is a **launch-plane artifact**, not device physics (`future_work/CATHODE_LAUNCH_PLAN.md`):

- The beam is born 2 cells (0.3 mm) above the cathode because a launch on the embedded-boundary face would put macroparticles in the covered cut cell, where WarpX scrapes them.
- A vacuum Laplace solve puts that plane 19.0 % of V above the cathode.
- The deficit (V − φ) − KE is a fixed fraction of V (17.4–18.1 % at I/I_CL = 1.46), independent of φ, density and B. At higher loading it shrinks (16.5 / 14.6 / 11.6 % in the U-curve runs), the opposite of a space-charge depression.
- `future_work/launch_deficit_check.py` reads the potential at the launch plane from each run's own last field dump: the skipped potential accounts for 93–99 % of the deficit in all 13 runs with saved fields (100–500 V, φ 4–49 V, n₀/3, B 0–300 µT, both grids); residual +0.5 to +3.2 V in the device's favour. A cathode launch would give KE = (1.00–1.01) e(V − φ).
- It also explains most of the grid-convergence shift: at 0.10 mm cells the launch is 0.2 mm up, skipping 26.1 V instead of 37.3 V.

Consequence at 200 V: +11 % thrust at the same current, η 0.73 → 0.90. Mission numbers always use κ = 1 (since 2026-11-30). The PIC tables in this file keep the measured κ ≈ 0.81.

### 3.3 Efficiency, power, thrust-to-power

$$\eta = \frac{P_{jet}}{P} = \kappa\,\frac{V-\varphi}{V}\,f_{esc}, \qquad P = VI \ \text{(beam-supply power, body to cathode)}$$

Two efficiencies that must not be confused (`paper/SCALING_LAWS.md` §6): energy conversion η ≈ 0.68–0.79 (ion-thruster class, nearly flat in V), and impulse economy $F/P \approx c_{eff}/\sqrt{V}$ ≈ 0.15–0.3 µN/W.

Closed-form power at fixed thrust (φ ≪ V limit):

$$P\,[\text{mW}] = \frac{F\,[\text{nN}]\,\sqrt{V\,[\text{V}]}}{c_{eff}}, \qquad c_{eff} = c_F\sqrt{\kappa}$$

$c_{eff}$ = 2.934 with the PIC κ; the mission model uses κ = 1 and the ideal constant, $c_{eff} = C = \sqrt{2m_e/e}$ = 3.372 (the legacy fitted value with κ = 1 was 3.267). With $C$ and no losses this is the jet power $\tfrac12 F v_e$. Against the PIC frontier (using the PIC κ) the law is low by 3.7 / 3.8 / 5.9 / 7.0 / 2.2 % at 100 / 200 / 300 / 350 / 500 V; the error is the float tax V/(V − φ) = 1.06–1.16 (`model/results/CLOSED_FORM.md`). Each nN of drag costs about 3.0 mW at 100 V and 6.6 mW at 500 V (κ = 1, $c_{eff}$ = C).

Including the float, $P(V) = FV/(c\sqrt{V-\varphi})$ has $dP/dV = 0$ at V = 2φ for fixed φ. Because φ depends on the collected current, the self-consistent optimum is $V_{opt} = \left(2 + 1/\alpha\right)\varphi$ ≈ 3.1–3.4 φ (lower bound; the measured U-curve valley sits at V/φ ≈ 5.9 in the squat can). At fixed thrust, lower voltage means more current and less power, so the power-optimal point is the lowest voltage the emitter (and collection) can support.

### 3.4 Emission ceiling (space charge)

Planar Child–Langmuir over the 0.5 mm spot with d = 4.7 mm:

$$I_{CL} = \tfrac49 \varepsilon_0\sqrt{2e/m_e}\,\frac{V^{3/2}}{d^2}\,\pi r_{spot}^2 = 8.298\cdot10^{-5}\,V^{3/2}\ \text{mA}$$

(0.083 / 0.235 / 0.431 / 0.928 mA at 100 / 200 / 300 / 500 V). This is a scale, not a bound. Lau's 2D circular-patch limit is $J_{2D}/J_{1D} \approx 1 + d/(4R)$ = 3.35 for this gun.

- All full-device runs were driven at I = 1.46 I_CL (the "frontier" path: fixed perveance, thrust ∝ V²; $F_{max}$ = 3.554·10⁻⁴ V² nN at κ = 0.81, 3.959·10⁻⁴ V² nN at κ = 1, i.e. ~99 nN at 500 V).
- `simple_model.py` (the mission model) uses the 1.5 mm-gap gun of `gun_short_gap`: $K_{EMIT}$ = 9.692·10⁻⁴ mA/V^1.5 and a 30 V floor. The shorter gap multiplies planar I_CL by (4.7/1.5)² = 9.82; K is 1.19× planar at 1.5 mm (68 % of Lau's 1.75× for that gap) and 4× the 4.7 mm gun's 2.92× (2.423·10⁻⁴, the model's value 2026-12-03 to 12-05, measured in `gun_floor_ceiling` with a 50 V floor). Vacuum-gun evidence only.
- The legacy `mission_model.py` uses $I_{max}$ = 1.46 I_CL and a 100 V floor.

Emitter current density the cathode must supply (gun-spoke READMEs): 0.35 A/cm² at 2.92× and 500 V; for the mission gun, 20 mA/cm² at 4× and 30 V, 0.2–0.3 A/cm² at the 400–450 km solar-max medians, 1.38 A/cm² at the 4×, 500 V corner (the bare slender can's max at 4× is 2.19 mA, 0.28 A/cm²).

### 3.5 Return-current collection

One-sided thermal electron flux (exact for any convex absorber at plasma potential; validated to ±1 % at ladder step 4):

$$j_{th} = e\,n_e\sqrt{\frac{kT_e}{2\pi m_e}}, \qquad I_{th} = A\,j_{th}$$

Collection at positive bias, parametrized as

$$I = \beta A\,j_{th}\,(1+\chi)^{\alpha}, \qquad \chi = \frac{e\varphi}{kT_e}$$

- α = 1 for a sphere in the orbit-motion-limited (OML) regime, α = 0.5 for an infinite cylinder (OML) and for thin-sheath square-root behavior. βA is an effective collecting area.
- The controlling dimensionless size is r/λ_D. The PIC bodies sit at r/λ_D ≈ 1.6–5.1 (intermediate regime). CubeSat radii are 25–60 λ_D (thin sheath, where OML does not apply; enhancement becomes an area ratio $(r_s/r)^2$ with $r_s - r \sim \lambda_D(2\chi)^{3/4}$).
- Measured: squat body α = 0.8931 (800 ns, βA = 2.51 cm²); slender settled α = 0.704 at r/λ_D 2.54 rising to 0.773 at 1.60; Ø15 × 90 mm α = 0.581; Ø20 × 120 mm α = 0.556 ([§9](#9-the-settled-current-collection-model)).
- Why the slender body did not slide to the cylinder limit: the reach of the collection fan is $b_{max} \approx r\sqrt{1+\chi}$ (~31 mm at χ ≈ 39), comparable to the 30.5 mm body length, so electrons still see a finite body with ends; the cylinder limit needs $L/r \gg \sqrt{1+\chi}$.
- Float stiffness: inverting the law, φ rises with emitted current, and the volts-per-amp stiffness goes as $1/(n_e\sqrt{T_e})$. Thin night plasma is a stiff spring, which is why collection (not emission) binds at night.
- More skin lowers the float at fixed demand: $(1+\chi) \propto A^{-1/\alpha}$. A lower float returns energy to the beam (KE = κ(V − φ)), so growing the collector is a thrust bonus.

### 3.6 Charging dynamics

The body is a capacitor: $C \approx 4\pi\varepsilon_0 r$ = 0.556 pF for a 5 mm sphere; Gauss-law measurements give 0.59–0.65 pF (squat, RZ and 3D) and 1.46 pF (slender). Electrical time constant $\tau \approx C\varphi/I_{esc} \approx 28$ ns at the anchor. The real settling is slower: the ion sheath relaxes on the ion clock. With the 400 mₑ reduced ion, the 3D settled run shows the float at 43 % of its settled value at 800 ns, 21.1 V at 2 µs and flat at 26.8 V from ~5 µs ([§8](#8-the-3d-transverse-b-branch)). Real O⁺ (≈ 29 400 mₑ) settles ~8.6× slower again. In steady state with φ > 0, repelled ions follow Boltzmann, $n_i = n_0 e^{-e\varphi/kT_i}$, which does not depend on ion mass; the mass only sets the settling speed. This is verified directly at +14 V (25/100/400 mₑ agree to 0.48 %).

### 3.7 Magnetic field

At 30 µT the beam gyroradius is ~1.44 m (≫ device), the thermal-electron gyroradius ~27 mm (comparable to the sheath), the Parker–Murphy ceiling ~0.96 m (≫ OML capture radius ~61 mm), and ions are unmagnetized. The predicted and measured outcome is a near-null at flight strength. At 10× (300 µT) the thermal-electron gyroradius drops to 2.7 mm ≈ 1.4 λ_De, cross-field collection throttles, and the float rises: +33 V (axial B, still climbing, F −11 %) or no equilibrium at all (transverse B, choke). Craft-scale J×B on the collected current: I·L·B = 0.06 nN (0.4 % of thrust) at 1×.

### 3.8 Scale invariance

Drag scales with the drag area $S_{ref} = \pi r^2 + (C_{d,side}/C_d)\,2\pi r h$. Required current and power scale with $S_{ref}$. Collection and any body-mounted power scale with skin area. Size cancels; the feasibility margin depends on the shape ratio $A_{skin}/S_{ref}$ and altitude. A 3U CubeSat end-on (10 × 10 × 30 cm) has the same ratio (10.2) as the slender can. Mass never enters the thrust demand; it only sets how fast the craft sinks when thrust falls short ($da/dt = 2a(F_T - F_D)/(mv)$): at 500 km the 10 g can sinks ~154 m/day with the thruster off, a 4 kg 3U ~49 m/day (`paper/SCALING_LAWS.md` §8c, `model/results/SCALE_ANALYSIS.md`).

### 3.9 Plasma states used

| state | n₀ (m⁻³) | Tₑ (K) | Tᵢ (K) | λ_D (mm) | r/λ_D (r = 5 mm) | where |
|---|---|---|---|---|---|---|
| capstone / anchor row (dense dayside, 400 km-like) | 1.627·10¹² | 1318.8 (113.6 meV) | 936.2 | 1.965 | 2.54 | every ladder rung, most spokes, `slender_curve` |
| 450 km 2024 day median (06–18 h LST) | 1.433·10¹² | 1678 (144.6 meV) | 1289 | 2.36 | 2.12 | `slender_450km_day_curve` (+ unrun thruster spoke) |
| 450 km 2024 night median (18–06 h LST) | 5.918·10¹¹ | 1220 (105.1 meV) | 1086 | 3.13 | 1.60 | `slender_450km_night_curve` (+ unrun thruster spoke) |
| thin plasma (n₀/3, Tₑ held) | 5.42·10¹¹ | 1318.8 | 936.2 | 3.40 | 1.47 | `thin_plasma` (squat body) |

The 2024 orbit rows span n_e ≈ 3·10¹⁰ – 3.4·10¹² m⁻³ and Tₑ ≈ 845–3500 K, about 100× in density.

---

## 4. Simulation method (WarpX) and the evidence contract

### 4.1 Code and hardware

WarpX 26.05 on AMReX, electrostatic, RZ (most stages) and Cartesian 3D (transverse-B branch), multigrid Poisson every step, embedded boundaries (EB) for the conductors, double precision, CUDA build on one NVIDIA RTX 3060 (12 GB), single MPI rank, seed 42. Python/pywarpx decks. Two conda environments: `warpx-cpu-mpich-dev` (a CUDA build despite the name) for PIC, `tudat-sk` for orbits (`SETUP.md`).

### 4.2 The gun-in-can deck (`capstone.floating_body`)

`pic_sims/ladder/capstone/2_chipsat_thruster/` (README, `config.yaml`):

- **Grid.** dx = dr = dz = 0.15 mm (13.1 cells per λ_De), squat 200 × 440 cells (rmax 30 mm, z margins 25 mm below, 35 mm above), slender 200 × 608. CFL-derived dt ≈ 5.0 ps at 200 V (3.25 ps at 500 V); 800 ns = 159 160 steps at 200 V, ~3 M macroparticles, ~6 GPU-h.
- **Ambient plasma.** Maxwellian bulk fill at t = 0 plus one-sided Maxwellian flux injection from the three open faces every step (infinite-ionosphere boundary). ppc = 16 per species. Reduced ion mass 400 mₑ.
- **Reservoir recycle.** Every EB-collected ambient particle is banked and re-injected as fresh Maxwellian weight into the outer radial shell (r > 22.5 mm) every 25 steps, so the finite box is not depleted by the current balance.
- **Two-node EB.** BODY (wall, lid, floor annulus) and CATHODE (central disk), separated by ≥ 2 insulating cells, both rewritten every step with `set_potential_on_eb`.
- **Charge pump (floating body).** At init the EB is set to 1 V with no particles; Gauss's law on the domain faces gives the self-capacitance $C = -\int\rho\,dV - \varepsilon_0\oint\nabla\varphi\cdot d\mathbf{A}$ (measured once). Each step $dQ = e(\Delta W_{beam} + w_{esc}) - e\,w_{amb,e} + e\,w_{amb,i}$, $\varphi_{body} = \varphi_0 + Q/C$, $V_{cathode} = \varphi_{body} - V$ once the supply is on (t ≥ 100 ns). Beam on at 150 ns.
- **Beam.** Prescribed current (not space-charge-limited emission, no thermionic model), flux-Maxwellian from a disk spot launched 2 cells above the cathode, ppc_beam = 16.
- **Thrust.** $F_{beam} = \sum_{escaped} m_e w u_z$ over beam macroparticles crossing $z_{hi}$ and $r_{hi}$; $F_{net}$ from impacts; ledger logged every 100 steps; ledger totals are gated against openPMD scrape dumps.
- **Watchdogs.** Non-finite φ → FAILED; φ > 100 V sustained 50 ns → FAILED (choke; raised to 150–180 V in specific studies).

### 4.3 The settled closed-cylinder collection deck (`collection.fixed_bias_can`)

A closed EB cylinder at fixed positive bias (no gun, no aperture) in an open box sized so that collected current stays below half the injected supply ($S = I_{body}/I_{inj} \le 0.5$), no reservoir, empty start (avoids artificial bound electrons born in the sheath), midplane mirror symmetry, Δr = Δz = 0.5 mm (λ_De/Δx = 3.93; 1.0 mm for the larger cans), ppc 16, 25 mₑ ions, 23 µs, pause/resume epoch chains. Weak binary e–e Coulomb collisions with an artificially large Coulomb log (ln Λ = 8090 at the anchor row, giving ν_ee ≈ 10⁶ s⁻¹) and per-cell energy/momentum correction, so trapped-electron orbits saturate within 23 µs instead of physical milliseconds. ~3.6 GPU-h for the +14 V anchor.

### 4.4 The 3D transverse deck

Cartesian, 1.0 mm cells (λ_D/dx = 1.97), the squat body as a **solid** single-node EB, the gun not modeled: the escaped exhaust is prescribed on the lid at 0.342 mA and KE_lid = 164.5 eV (anchor exhaust 147.5 eV + anchor float 17.0 V), r < 1.5 mm, anchor thermal spread. Box ±32 mm first, then ±60 mm × [−60, 68] mm (120 × 120 × 128). Thrust ledger adds $F_{Lorentz} = \sum q\,\mathbf{v}\times\mathbf{B}$ over every in-box particle each step (GPU sum); $F_{thrust} = F_{beam} - F_{L,z}$. Up to 6 µs (163 440 steps, ~20 GPU-h per scenario).

### 4.5 The evidence contract (`pic_sims/ARCHITECTURE.md`)

- **Ladder rungs** are self-contained folders (`simulation.py`, `helpers.py`, `analyze.py`, `config.yaml`, `acceptance.yaml`, `tests/`, `reference_results/`). Physics duplication between rungs is deliberate so each rung reads alone.
- **Characterization spokes** are parameter-only: they run the exact code of one rung (`code_stage`) with only `config.yaml` and `acceptance.yaml` changed. Private physics files are forbidden and checked by `run_ladder.py --check` and `pic_sims/tests/test_characterization.py`. New physics must go in `ladder/`.
- **Immutable runs.** Run id = UTC stamp + 8 hex of the SHA-256 of the canonical config. States NEW → RUNNING → COMPLETE | FAILED | INVALID; COMPLETE is written atomically and never overwritten. Manifests record config hash, git commit and dirty flag, versions, seed, artifact sizes; the simulation sources are copied into `sources_used/`. Analyses are immutable too (own id, `acceptance_used.yaml`, `metrics.json`, `verdict.json`).
- **Gates.** PASS/FAIL/ERROR/SKIP; a stage passes only if every required gate passes; empty or non-finite evidence is ERROR, never PASS.
- **Policy discipline.** Changing a tolerance needs a new `policy_id`; verdicts record policy id and hash; old verdicts are never reinterpreted; **a tolerance tuned after seeing a run makes that run calibration, not validation.** Evidence kinds are labeled (an OML upper bound is a sanity check, not an analytic validation).
- **Pre-registration.** Most studies record predictions with competing hypotheses before running; refutations are kept (e.g. `voltage_bracket` v1, `slender_body` hypothesis B, `thin_plasma` α predictions, the 3D wide-control band).
- **Post-hoc policy changes on record** (disclosed as calibration): `emitter.voltage_bracket` v1 → v2; `characterization.500V_slender` current balance ≤ 5 % → ≤ 5.5 % (measured 5.064 %); `collection.can_15x90_curve` and `can_20x120_curve` settledness 0.03 → 0.07 per crossing (40 V sheath oscillation).
- **Open methodology items** (Milestone B): no formal stationarity gate for 800 ns runs (C6); planar Child–Langmuir is only a rough scale for the holed gun (C8); energy-ensemble consistency in gun comparisons (C9); wording (C10); convergence (C12): each number is one grid, one ppc, one domain, one seed unless stated.

---

## 5. The verification ladder (11 stages)

Source: `pic_sims/ladder/LADDER_SUMMARY.md`. All stages PASS under their policies. The DAG ends at `capstone.floating_body`, which requires `emitter.holed_anode`, `collector.biased_10v`, `collector.floating` and `capstone.two_node_laplace`.

### Emitter branch (vacuum)

| # | stage | test | key results |
|---|---|---|---|
| 1 | `emitter.negative_cathode` | −100 V plane cathode, 10 µA, 6 mm gap, no EB | vacuum potential vs Laplace ramp: max error 35 µV on 100 V; collected/emitted 1.0002; arrival KE error 0.028 eV; budget closure 0.00075 % |
| 2 | `emitter.holed_anode` | beam through a grounded plate with a hole, 3 scenarios | A (10 µA, r_hole 0.7 mm): 0.973 transmitted; B (400 µA): 0.900 (space-charge blow-up, −7.3 pts); C (400 µA, r_hole 1.4 mm): 1.000. KE error ≤ 0.025 eV |
| 3 | `emitter.voltage_bracket` | same gun at 200 V and 300 V (23.9 % of planar I_CL) and 92.4 V (133.5 %) | transmission 0.99999 / 1.00005; spread 0.006 pp; 92.4 V: 0.99988. v1 policy predicted ≥ 3 pp space-charge loss at 92.4 V and was refuted; holed-anode B's loss was aperture clipping. Consequence: the can's low-voltage escape collapse is a can phenomenon, not gun optics |

### Collector branch (sphere a = 0.75 mm, a/λ_De = 0.38, capstone plasma, dx 0.15 mm, ppc 16)

| # | stage | test | key results |
|---|---|---|---|
| 4 | `collector.thermal` | sphere at 0 V: exact thermal flux | electron current 0.9921 of exact (I_th,e = 0.10393 µA); ion 1.0096 (4.379 nA); I_e/I_i 0.983 of 23.74; far-shell density 0.997 |
| 5 | `collector.biased_3v` | +3 V, χ = 26.4, I_OML = 2.847 µA | I_e/I_OML = 0.8526 (finite-sphere barrier, Laframboise); sheath radius 4.12 mm |
| 6 | `collector.biased_10v` | +10 V, χ = 88 | I_e/I_OML = 0.8090; sheath 6.89 mm; edge φ 0.003 V (contained in 11 λ_De) |
| 7 | `collector.floating` | the capstone charge pump on the sphere | φ_f = −0.251 V inside the thermal-ion (−0.360 V) / OML-ion (−0.213 V) bracket; balance 0.9 %; Gauss C / 4πε₀a = 1.068 (grounded-box correction); ledger vs dumps 5·10⁻⁹ |

### Capstone

| # | stage | test | key results |
|---|---|---|---|
| 8 | `capstone.two_node_laplace` | the capstone's exact two-node can in vacuum, +16 V / −184 V | cathode error 0.0 V; body 0.22 V (cut cells); maximum-principle violation 0.0 V; vs independent sparse-direct stair-step solve 1.86 V at ≥ 20 cells (gate 4 V); rewrite bit-exact |
| 9 | `capstone.floating_body` | **the full squat thruster, 200 V / 0.342 mA, 800 ns** (run `20260801T142601Z_2f822a95`) | escape 98.44 %; F_beam 13.65 nN; φ_body +16.98 V; exhaust 147.5 eV (−φ at injection plane predicts 148.1); current balance 3.2 %; $\lvert F_{net}\rvert/F_{beam}$ 0.0035; edge φ 38 mV; ledger vs dumps 3·10⁻⁹ / 5·10⁻⁹ |

Evidence kind for step 9 is **system-integration regression**: the escape, thrust and φ gates were read off the earlier "float200" run (disclosed calibration). The theory-anchored gates are current balance, the momentum bound and containment.

### 3D branch (`ladder/magnetized_3d/`)

| # | stage | test | key results |
|---|---|---|---|
| 10 | `characterization.transverse_b_numerics` | single electrons on the 3D grid (1.0 mm, 36.7 ps) vs closed-form gyration and E×B drift | ω/ω_c = 0.99968; r_g exact to 10⁻⁶; v_d/(E/B) = 1.000000; 8/8 gates |
| 11 | `characterization.magnetized_transverse` | 3D floating body, B_x = 0 / 30 / 300 µT | see [§8](#8-the-3d-transverse-b-branch) |

### Cross-stage checks (all green)

Collector fraction trend 0.992 ≥ 0.853 ≥ 0.809; sheath ordering 4.12 ≤ 6.89 mm; shared plasma hash across collector steps; emitter transmission consistency; capstone config hash-matches `collector.thermal`; floating step shares thermal's config; two-node step solves the capstone's geometry.

### Gaps the ladder states it does not close (`VALIDATION_GAPS.md`)

- G3: the capstone gun differs from the emitter rungs (4.7 mm gap in a can vs 1.9 mm planar; 0.39 vs 0.25 eV launch spread; ppc_beam 16 vs 128). Voltage row closed by step 3; geometry class not.
- G4: reservoir re-injection is not gated below the capstone.
- G6: beam and ambient plasma first coexist at the capstone; no cheaper step can close it.
- G7: sheath containment at the capstone is an extrapolation of step 6 (gated at the capstone itself).
- G8: steady states are finite-time on the ion clock.
- G9: capstone gates are self-referential regression values.
- G10: reduced ion mass everywhere; dt regime differs per step; single grid/ppc/seed.

---

## 6. Thruster characterization (parameter-only spokes)

All execute `ladder/capstone/2_chipsat_thruster/{simulation,analyze}.py` verbatim. 800 ns unless stated. Sources: `pic_sims/characterization/README.md`, each spoke's README and `REFERENCE.md`, top-level README.

| spoke (stage id) | parameter changed from 200 V squat anchor | φ (V) | F (nN) | escape | KE (eV) | P = VI (mW) | notes |
|---|---|---|---|---|---|---|---|
| `low_power` (`capstone.low_power`) | 100 V, 0.121 mA | 5.40 | 3.42 | 96.12 % | 77.2 | 12.1 | F/P 0.283 µN/W |
| anchor (`capstone.floating_body`) | — | 16.98 | 13.65 | 98.44 % | 147.5 | 68.4 | F/P 0.200 µN/W |
| `high_thrust` (`capstone.high_thrust`) | 300 V, 0.630 mA | 36.30 | 30.13 | 98.99 % | 210.1 | 189 | F/P 0.159 µN/W; balance 3.5 % |
| `350V_400km` | 350 V, 0.793 mA | 48.29 | 40.48 | 99.11 % | 239.0 | 278 | float still rising at 800 ns; pre-registered 47 V / 40.5 nN |
| `slender_body` | L/r = 6 body (z_bot −30 mm, standoff 4.7 mm) | 4.38 | 14.22 | 98.42 % | 159.7 | 68.4 | hypothesis A (α holds, 4–5 V) confirmed; B (cylinder limit, tens of V) refuted ~10× |
| `350V_400km_slender` | 350 V + slender (2×2 factorial corner) | 14.00 | 43.33 | 99.14 % | 272.7 | 278 | pre-registered 11–17 V / 42–43 nN: laws compose |
| `500V_slender` | 500 V, 1.355 mA, slender | 33.67 | 86.93 | 99.33 % | 375.6 | 678 | PASS under v2 (balance 5.064 % vs ≤ 5.5 %; v1 ≤ 5 % FAIL); κ = 0.8055; c_F 3.310; 0.000 % cathode return |
| `thin_plasma` | n₀/3, rmax 40.8 mm; 2.4 µs continuation | 42.5 (settled) | 12.39 | 99.13 % | 122.0 | 68.4 | first settled float; 800 ns read 29.5 V; every fixed α ≤ 1 over-predicted (53–68 V): the law is conservative along density, secant α_eff = 1.26 |
| `magnetized_1x` | axial B_z = 30 µT | 17.22 | 13.64 | 98.44 % | 147.3 | 68.4 | null on all bounds |
| `magnetized_10x` | axial B_z = 300 µT | 48.63 (still climbing) | 12.06 (−11 %) | 98.32 % | 115.9 | 68.4 | tax enters only through φ; F law reproduces both M1 runs; +33 V is a lower bound |
| `slender_450km_day` | slender, 450 km day plasma, 2.4 µs | — | — | — | — | — | **not run**; pre-registered settled φ 12–15 V, F 13.8–14.0 nN |
| `slender_450km_night` | slender, 450 km night plasma, 2.4 µs | — | — | — | — | — | **not run** (first attempt stopped at step 4 113, not evidence); pre-registered φ 23–47 V, F 12.6–13.5 nN |

η for these runs: 0.73 (anchor), 0.68–0.74 (squat 100–350 V), 0.79 / 0.77 / 0.75 (slender 200 / 350 / 500 V).

**Two-constant law.** Every run 100–500 V fits $F = 3.2675\,I\sqrt{KE}$ and $KE = 0.8063(V-\varphi)$ to ~1.5 %. The 350 V point landed 0.15 % off the thrust law and 1.3 V off the collection-law float prediction.

**2×2 factorial (voltage × geometry):**

| | squat (L/r ≈ 1.1) | slender (L/r = 6) |
|---|---|---|
| 200 V | φ 16.98 V, F 13.65 nN | φ 4.38 V, F 14.22 nN |
| 350 V | φ 48.29 V, F 40.48 nN | φ 14.00 V, F 43.33 nN |

Lengthening the body 3.48× in skin dropped the float 3.9× and raised thrust 4–7 % at the same current (KE returned by the lower float). The fitted effective area of the slender body (800 ns) is 3.14× the squat's against 3.48× geometric.

**Numerical convergence (200 V anchor only).** ppc 16 → 32: ≤ 0.05 % (closed). dx 0.15 → 0.10 mm: F +4.0 %, KE +7.4 %, φ −1.8 %; mostly the launch artifact (offset 0.3 → 0.2 mm); with the skipped potential added back KE agrees to ~1 %. Conservative in sign. No seed or domain repeat.

**Fixed-thrust U-curve (future work, `future_work/ucurve_pic_stages/`, pre-registered 2026-08-07).** Fixed 13.65 nN demand on the squat can at lower voltages, i.e. far above the emission ceiling (2.7× / 5.6× / 10.1× over 1.46 I_CL):

| V | I/I_CL | escape | delivered F (nN) | P/F (mW/nN) |
|---|---|---|---|---|
| 78 | 14.7 | 57.4 % | 10.38 (−24 %) | 6.31 |
| 92.4 | 8.2 | 79.9 % | 11.59 (−15 %) | 4.79 |
| 125 | 4.0 | 93.8 % | 13.09 (−4 %) | 4.43 (valley) |
| 200 | 1.46 | 98.4 % | 13.65 | 5.01 |

Below ~100 V the beam self-scrapes inside the can (from 92.4 to 78 V emitted current rose ~40 % while escaped current stayed ≈ 0.48 mA). The same 92.4 V command transmitted 99.99 % in the isolated gun, so this is a can/gap/lid loss. These runs motivated the old 100 V floor; `gun_floor_ceiling` later showed the floor came from the extreme perveance, not from low voltage itself.

---

## 7. Gun-only spokes: emission from rest, floor and ceiling, short gap

All run the vacuum-gun code of `emitter.voltage_bracket` at the thruster gun's geometry (planar cathode, grounded drift region, no plasma, no can, no B), launch 0.05 mm above the cathode, dt 1 ps, 10 ns, ppc 128.

| spoke | gap | scenarios | result |
|---|---|---|---|
| `gun_from_rest` (2026-11-30, 10/10 gates) | 4.7 mm | A 200 V 0.342 mA (1.46× planar); B 500 V 1.355 mA (1.46×); C 200 V 0.684 mA (2.92×, reported) | collector 99.998 / 99.999 / 99.993 %; zero cathode return in all. The gun draws its commanded current from rest with ≥ 2× headroom, so κ ≈ 1 applies at the commanded current |
| `gun_floor_ceiling` (2026-12-03, 8/8 gates) | 4.7 mm | A 50 V 0.0857 mA (2.92×); B 500 V 2.71 mA (2.92×) | A: collector 98.26 %, lid 1.74 %, no cathode return; B: 99.999 %. Supported `V_FLOOR` = 50 V, `K_EMIT` = 2.423·10⁻⁴ in `simple_model.py` until 2026-12-05. Exploratory pass (deleted, ~60 runs) found 4.38× fails at 50 V (92.8 %) but passes at 100 V (97.1 %); predictions not blind |
| `gun_short_gap` (2026-12-05, 10/10 + 2/2; committed in `567b98e`, registered in `stages.py`; the mission gun since 2026-12-05) | 1.5 mm | A 30 V 0.1593 mA (4× K_EMIT, 1.19× planar at 1.5 mm); B 500 V 10.836 mA (4×); C 30 V 0.1991 mA (5×, reported) | collector 100.007 / 99.998 / 99.996 %, lid 0, cathode return 0, KE error ≤ 1.14 eV. Removes the 50 V lid scrape and carries 4× from 30 to 500 V. Aperture half-angle widens 18° → 38° |

Why `gun_short_gap` matters (its README, model sweep, counts corrected 2026-12-05): with the 4.7 mm gun at 2.92× / 50 V, 65–74 % of 2024 rows sat on the K_EMIT ceiling, and the 50 V floor bound 23 % / 74 % / 85 % of 2019 rows at 450 / 500 / 550 km (23.5 % of all rows pooled). 4× K_EMIT with a 30 V floor comes within 0.04 % of the unconstrained optimum ($V_{opt}/\varphi \approx 2 + 1/\alpha \approx 3.4$) on six of eight bare-can missions (+1.3 % at 500 km and +9 % at 550 km in 2019, where the 30 V floor still binds). Bare-can power falls 1.9 % (400 km 2024) to 16.1 % (550 km 2019) against 2.92× / 50 V; the README's sweep reports −20 to −21 % for the conductive-wing 10×30 can with $F_{cap}$ 193 → 463 nN at 450 km (not reproduced here).

Common limitation: vacuum deck transmits ~1.5 % more than the full can at the same command (99.998 % vs 98.44 % at 200 V); the can has never been run below 200 V at the commanded ratio, nor at 2.92× or 4×, nor with the 1.5 mm gap (a config-only change, `geometry.cathode_standoff = 1.5e-3`; at 0.15 mm cells the gap spans 10 cells and the launch plane sits at 20 % of it).

---

## 8. The 3D transverse-B branch

`pic_sims/ladder/magnetized_3d/2_transverse_thruster/README.md`. Pre-registered 2026-09-01.

**First cohort (800 ns, ±32 mm box, `joint_21e03d1d`)**: 22/24 gates; both failures in the 10× scenario.

| | B = 0 control | 30 µT ⊥ | 300 µT ⊥ |
|---|---|---|---|
| φ (V) | 13.37 | 13.66 | 66.51 (rising, box-limited) |
| F_thrust (nN) | 14.42 | 14.40 | 12.36 |
| Lorentz correction | 0.00 % | −0.04 % | +3.59 % |
| escape | 99.06 % | 99.06 % | 98.92 % |

**Wide box, 2 µs (2026-09-02)**: the B = 0 float climbs 7.8 / 11.6 / 18.2 / 20.7 / 21.1 V at 0.4 / 0.8 / 1.2 / 1.6 / 2.0 µs (800 ns reads ~55 % of the 2 µs value; thrust moves ~−2 %). The **10× transverse run chokes**: φ 102.6 V at 800 ns, crosses 150 V at 1.156 µs, aborted at 1.23 µs (φ 160 V, exhaust 51 eV, F 8.6 nN, escape still 98.4 %). The first cohort's 66.5 V was boundary-fed. Conclusion: transverse firing at 10× is infeasible for this body and current; field-aligned firing is the amplified-field mode. The wide control fell outside its pre-registered 9–15 V band (settling under-weighted; flag kept).

**Settled pair (6 µs, ±60 mm, `joint_211b8936`, 18/18 required gates incl. settledness |dφ/dt| ≤ 0.005 V/ns)**:

| | B = 0 (settled) | 30 µT ⊥ (settled) |
|---|---|---|
| φ (V) | 26.76 | 29.35 |
| F_thrust (nN) | 13.91 | 13.81 (−0.75 %) |
| escape | 99.83 % | 99.82 % |
| exhaust KE (eV), measured (predicted) | 146.3 (145.3) | 144.4 (143.4) |
| Lorentz correction | 0.00 % | +0.03 % |
| late dφ/dt (V/ns) | 0.0019 | 0.0020 |
| C_float (pF) | 0.594 | 0.594 |

Readings: the settled control closes on the 800 ns RZ anchor within 2 % on thrust (13.91 vs 13.65 nN) even though the float is 43 % higher than the 800 ns snapshot, because the float tax is compressed twice on its way into thrust (source-plane fraction, then the square root). At flight strength the float rises +2.6 V (just outside the pre-registered ±2 V band; flagged), thrust and escape are null. Standing caveats: 400 mₑ ions, one grid/ppc/seed, the gun not resolved (source energy inherited from the RZ anchor), ambient face momentum flux not in the ledger (0.05 nN per face).

---

## 9. The settled current-collection model

`pic_sims/collection_model/`. Why it exists: the gun-in-can runs settle thrust and escape on the electron clock (~100–200 ns) but stop at 800 ns on the 400 mₑ ion clock, so their floats are snapshots. A dedicated fixed-bias closed-cylinder deck ([§4.3](#43-the-settled-closed-cylinder-collection-deck-collectionfixed_bias_can)) isolates the return-current law. 25 mₑ, 23 µs, χ 30–380.

### 9.1 Results

| stage (cohort) | body (r/λ_D, L/r) | plasma | I at +4.4 / +14 / +40 V (mA) | α | βA (cm²) | β | max resid. | verdict |
|---|---|---|---|---|---|---|---|---|
| `fixed_bias_can` | Ø10 × 30.5 (2.54, 6.1) | anchor | — / 0.3852 ± 0.0006 / — | — | — | — | — | PASS: S 0.217, drift 0.0014/crossing, injection closure 0.9996, Boltzmann ion dev 0.061 |
| `ion_mass_equivalence` (`joint_d0306b04`) | same, +14 V | anchor | 0.3852 (25 mₑ) / 0.3854 (100) / 0.3870 (400) | — | — | — | 0.48 % spread | PASS (≤ 3 %) |
| `slender_curve` | Ø10 × 30.5 (2.54, 6.1) | anchor | 0.1758 / 0.3852 / 0.8186 ± 0.0265 | 0.7039 | 8.905 | 0.799 | 1.23 % | PASS |
| `slender_450km_day_curve` (`joint_b1371582`) | Ø10 × 30.5 (2.12) | 450 km day | 0.1674 / 0.3719 / 0.8229 | 0.7305 | 9.144 | 0.820 | 2.14 % | PASS (pre-registered v1), 13.0 GPU-h |
| `slender_450km_night_curve` (`joint_3c9ad96d`) | Ø10 × 30.5 (1.60) | 450 km night | 0.0885 / 0.2075 / 0.4797 | 0.7727 | 9.343 | 0.838 | 2.02 % | PASS (pre-registered v1), 16.8 GPU-h |
| `can_15x90_curve` (`joint_0f1397ed`) | Ø15 × 90 (3.82, 12.0), 1.0 mm cells | anchor | 0.5074 / 0.9831 / 1.8053 ± 0.0493 | 0.5809 | 40.64 | 0.885 | 0.06 % | PASS v2 (v1 settledness FAIL at 40 V) |
| `can_20x120_curve` (`joint_c1687c3d`) | Ø20 × 120 (5.09, 12.0), 1.0 mm cells | anchor | 0.7382 / 1.4010 / 2.4874 ± 0.0566 | 0.5562 | 64.93 | 0.795 | 0.45 % | PASS v2 (v1 settledness FAIL at 40 V) |

Collection boost $I/I_{th}$ at +40 V: 49.9× (Ø10, anchor), 50.5× (day), 83.6× (night), 26.7× (Ø15), 20.7× (Ø20). Supply margins S ≤ 0.29 everywhere.

### 9.2 What the curves show

- **Plasma-state trend.** At fixed body, as r/λ_D falls 2.54 → 2.12 → 1.60, α rises 0.704 → 0.731 → 0.773 while βA drifts only +4.9 %. All three pairs fit α ∝ (r/λ_D)^−0.202 to < 0.3 %. The night currents sit +37 to +60 % above the paper's fixed law (P1) and track the r/λ_D-similarity prediction (P2) within −2.5 to −7.7 %; by day +14 to +21 % above P1, within +0.9 / −3.0 / −0.7 % of P2. So the fixed law in `mission_model.py` is **conservative**: implied night floats at the 200/350/500 V slender currents drop from 47.0 / 157.1 / 337.2 V (P1) to 25.6 / 76.9 / 154.4 V; day floats from 14.6 / 48.9 / 105.2 V to 11.8 / 38.1 / 79.8 V.
- **Radius trend at fixed plasma.** α falls with radius as the sheath thins: 0.70 → 0.58 → 0.56 for r/λ_D 2.5 → 3.8 → 5.1. Including a future-work PocketQube-size Ø37.4 × 114 mm two-point fit (α 0.4994 at r/λ_D 9.51), $\alpha \approx 0.849\,(r/\lambda_D)^{-0.247}$ with mean β ≈ 0.813 (`future_work/mission_analysis/report/WINGED_CANS_REPORT.md`).
- **Settled vs 800 ns floats.** At the slender beam currents 0.337 / 0.786 / 1.346 mA the settled anchor-row law gives 11.3 / 38.1 / 81.9 V against 4.4 / 14.0 / 33.7 V in the 800 ns gun runs.

### 9.3 Disclosed systematics (~±5 %)

1. Cell size 0.5 vs 1.0 mm shifts current 5–7 % (finer grid → more current → lower float: conservative).
2. A sheath–plasma oscillation near 0.94 f_pe grows at +40 V on the anchor-row and larger cans (±0.58–0.78 mA amplitude), bounding mass sensitivity there to ±3–5 %. Absent in the day and night curves.
3. Boosted, energy-corrected e–e collisions add ~+2–4 % over the collisionless lower bound.
4. Mass independence was verified at +14 V only.

### 9.4 History of the collection law used by the mission model

1. Squat body, 800 ns: α = 0.8931, βA = 2.51 cm² (all six committed equilibria incl. U-curve: α = 0.922, residuals ≤ 9.3 %).
2. Slender body, 800 ns: effective area 3.14× the squat's at the shared α.
3. `slender_curve` settled (2026-11): α = 0.7039, βA = 8.905 cm². Used by `mission_model.py` (and by the paper and README until 2026-12-05); now the held-out test of item 4.
4. `simple_model.py` (2026-12-03; behind every mission number since 2026-12-05): α depends on r/λ_D, $\alpha(x) = 0.7375\,(\max(x, 1.60)/2)^{-0.2195}$, βA = 9.237 cm², fitted on the six day and night points (train residuals −1.3 to +2.2 %), with `slender_curve` held out (+1.5 / +2.8 / +0.5 %). One pooled (α, βA) for day+night fails by ±15 % and misses the anchor curve by 21–40 %. Below r/λ_D = 1.60 α is held at 0.775 (conservative; extrapolating the trend would lower mission power a further 2.5–3 %).

---

## 10. Orbit simulations and the GMAT cross-check

### 10.1 Setup (`orbit_sims/README.md`)

TudatPy 1.0.0, iricore 1.9.0. Station keeping: a custom acceleration equal to the drag magnitude along the wind-relative velocity ($\mathbf{v} - \boldsymbol{\omega}\times\mathbf{r}$) cancels drag exactly, so altitude is held and the per-row drag is the thrust demand; IRI-2020 (`n_e`, Tₑ, Tᵢ) is evaluated at every exported pose. Free fall: thruster off until 120 km or 5 years.

- EGM96 8×8, NRLMSISE-00 with historical F10.7/Ap (CSSI file shipped with Tudat; daily Ap), Sun/Moon point masses, cannonball SRP, J2-corrected circular injection, WGS-84.
- RKF7(8) fixed step 60 s (120 s free fall), monthly arcs, 300 s output (hourly for free fall), 1 year for station keeping.
- Drag area: $S_{ref} = \pi r^2 + (C_{d,side}/C_d)\,2\pi r h$ with $C_{d,side} = \sigma_t (v_{mp}/v_{orb})/\sqrt\pi \approx 0.068$ (σ_t = 0.9, 1000 K, 16 amu). For the slender can $S_{ref}$ = 1.08 cm² at 500 km, ballistic coefficient 42 kg/m². Broadside and tumbling poses are excluded by schema.
- 16 cases: 4 altitudes × {station keeping, free fall} × {2024, 2019}. Outputs: `station_keeping.csv` (timestamp, altitude, lat, lon, n_e, Tₑ, Tᵢ, drag_N) and `free_fall.csv`; 105 121 rows per station-keeping year.
- Also present: 48 trajectories for three winged cans (future work).

### 10.2 Results (10 g slender can, near-equatorial)

| altitude | drag mean / max, 2024 (nN) | drag mean / max, 2019 (nN) | free fall to re-entry, 2024 | 2019 |
|---|---|---|---|---|
| 400 km | 42.4 / 119.0 | 4.8 / 12.9 | 118 d | 1.6 yr |
| 450 km | 20.0 / 64.8 | 1.6 / 5.0 | 243 d | 3.5 yr |
| 500 km | 9.8 / 36.6 | 0.59 / 2.0 | 1.2 yr | 4.9 yr |
| 550 km | 5.0 / 21.1 | 0.24 / 0.8 | 4.9 yr (see caveat) | > 5 yr (−41 km) |

Demand swings 2.5–4.9× over an orbit (eclipse vs sunlit), ~8× across 400–550 km and ~10–20× across the solar cycle. Storm days (11 May and 7–11 Oct 2024) reach 2.1–2.7× the annual mean. Drag peaks by day (atmospheric bulge); what peaks at night is the voltage needed per nN, because the plasma thins and the float rises.

### 10.3 GMAT R2026a cross-check (`orbit_sims/gmat_crosscheck/`)

Same initial state, epoch, Cd, S_ref and CSSI file; independent atmosphere plugin, gravity, ephemerides (DE405), SRP, Earth orientation and a variable-step Prince–Dormand 7(8) integrator. Station keeping emulated with a 10⁹ kg vehicle.

- **Drag demand:** year means agree within 0.7 % (GMAT/Tudat 0.993–1.005); monthly means 0.985–1.012; row-by-row scatter ±10 % (p5–p95 0.88–1.12, correlation 0.988–0.995); GMAT peaks 3–13 % higher. `density_attribution.py`: most of the row scatter is GMAT's 3-hourly Ap vs the daily Ap used by orbit_sims; anomalous oxygen (`gtd7d` vs `gtd7`) adds 0.4 % at 550 km 2019. **Peak-sensitive outputs (p99 and max power, rows clipped at 500 V) are 3–13 % low on storm days.**
- **Free fall:** decay times agree within 0.6 % (e.g. 400 km 2024: 117.7 vs 117.5 d; 500 km 2024: 446.5 vs 444.0 d).
- **Finding:** the CSSI file has no Ap in its monthly forecast rows after 2025-08-14; Tudat reads the blanks as Ap = 0. The **550 km 2024 free-fall lifetime (4.88 yr) rests on a perfectly quiet field after mid-2025**; with Ap = 14 it is 3.61 yr (GMAT). Also affects the two larger winged cans at 550 km 2024 free fall. No station-keeping run is affected.
- **Drag area:** a Monte Carlo of a drifting Maxwellian on flat plates matches the grazing-friction coefficient to 0.04 %; a ram plate with diffuse re-emission at 300 K gives Cd = 2.15 vs the 2.2 used (2 % conservative). Open inputs are σ_t (0.5–0.9 in flight data) and gas temperature (±15 % on the side term over 700–1300 K).

### 10.4 Orbit choice and lower altitudes (future work, model estimates)

From `future_work/mission_analysis/README.md` (500 km, 2024, `orbit_compare.py`, validated against the committed equatorial runs within 2–3 %):

| orbit | n_e median | float median (Ø15 × 90 can) | hours beyond one 500 V gun |
|---|---|---|---|
| near-equatorial 0.5° | 7.7·10¹¹ | 36 V | 16 % |
| ISS-like 51.6° | 3.2·10¹¹ | 131 V | 45 % |
| SSO 10:30 | 2.8·10¹¹ | 161 V | 55 % |
| SSO dawn–dusk | 2.1·10¹¹ | 204 V | 67 % |

Drag barely depends on the orbit plane (within 6 %); the plane sets β and the plasma. Dawn–dusk has ~3× the solar power but thin plasma, so it trades a power problem for a collection problem. Below 400 km drag rises 2.5× (350 km), 6.9× (300 km), 21–30× (250 km); the gun's power floor of ~3.1 mW/nN (100 V, zero float) is not met by body-mounted solar at any size below 400 km.

---

## 11. Mission models and mission results

Two models exist. Since 2026-12-05 every mission number in the README, the paper and this file comes from `simple_model.py` (§11.1); `mission_model.py` (§11.2) is the legacy model. Neither feeds an acceptance gate ("fitted constants stay home, physics forms travel"). Both use beam-supply power V·I only (no emitter heater or gate power, no converter losses), both take κ = 1, and both reuse the orbit CSVs unchanged.

### 11.1 `model/simple/simple_model.py` (the mission model)

Bare slender can only. Imports nothing from `mission_model.py`; requires only numpy.

| law | form |
|---|---|
| thrust | $F = C\,I\sqrt{V-\varphi}$, $C = \sqrt{2m_e/e}$ = 3.3721 (no fit; κ = 1; full escape; 2–5 % optimistic against the PIC runs) |
| gun | $I \le K\,V^{1.5}$, K = 9.692·10⁻⁴ mA/V^1.5: the 1.5 mm-gap gun of `gun_short_gap` (1.19× its planar I_CL; 4× the 4.7 mm gun's 2.92×); floor 30 V, cap 500 V. Vacuum-gun evidence only |
| collection | $I = \beta A\,j_{th}(n,T_e)(1+\chi)^{\alpha(x)}$, $\alpha(x) = 0.7375(\max(x,1.60)/2)^{-0.2195}$, βA = 9.237 cm², x = r/λ_D |
| solver | explicit in I: φ(I) from collection, $V = \varphi + (F/(CI))^2$, P = VI, scanned on a log grid; no iteration |
| schedule | clip thrust at the row's 500 V limit; refill the clipped impulse within the same orbit (ascending node to ascending node) in proportion to spare thrust; carry any remainder to the next orbit; altitude offset from $da/dt = 2a(T-F)/(mv)$ |

**Results (`model/simple/results/SUMMARY.md`, regenerated 2026-12-05):**

| altitude, year | P mean / median / p99 / max (mW) | V median (V) | φ median / p99 (V) | rows clipped | max dip (m) | rows with collection extrapolated | P mean, 4.7 mm gun 2.92× / 50 V | `mission_model` P mean |
|---|---|---|---|---|---|---|---|---|
| 400 km, 2024 | 236 / 206 / 641 / 912 | 221 | 65.4 / 200 | 0.57 % | 3.0 | 94 % | 241 | 288 |
| 450 km, 2024 | 85.6 / 72.7 / 258 / 393 | 130 | 38.7 / 113 | 0.03 % | 0.4 | 47 % | 90.5 | 110 |
| 500 km, 2024 | 34.5 / 28.0 / 117 / 188 | 86 | 25.9 / 80 | < 0.01 % | < 0.1 | 50 % | 37.2 | 45.7 |
| 550 km, 2024 | 15.1 / 11.5 / 58.0 / 92.6 | 63 | 19.0 / 57 | 0 | 0 | 80 % | 16.2 | 20.1 |
| 400 km, 2019 | 17.6 / 16.1 / 37.6 / 55.2 | 90 | 27.2 / 303 | 2.10 % | 0.2 | 80 % | 18.1 | 22.7 |
| 450 km, 2019 | 4.48 / 3.91 / 10.9 / 17.2 | 53 | 16.0 / 118 | 0.06 % | < 0.1 | 99 % | 4.64 | 5.96 |
| 500 km, 2019 | 1.29 / 1.07 / 3.44 / 5.09 | 33 | 9.9 / 67 | 0 | 0 | 100 % | 1.42 | 1.96 |
| 550 km, 2019 | 0.444 / 0.362 / 1.19 / 1.76 | 30 | 4.4 / 42 | 0 | 0 | 100 % | 0.529 | 0.748 |

18–41 % below `mission_model.py`: −4 to −15 % from the ideal thrust law plus plasma-aware collection (about −4 % from the thrust law alone), and −9 to −17 % (solar max) / −9 to −38 % (solar min) from the gun limits (1.46× / 100 V → 4× / 30 V). Against the 4.7 mm gun at 2.92× / 50 V the 1.5 mm gun saves 2–7 % at solar max and 3–16 % at solar min. On six of eight missions the power is within 0.04 % of a gun with no ceiling and no floor; at 500 and 550 km in 2019 the 30 V floor still binds on 42 % and 74 % of rows (+1.3 % and +9 %). The rest of the power is set by collection: the body must float high enough to collect the beam current back. The schedule changes mean power by < 0.2 % versus voltage-free matching. At 400 km 2024, 500 V delivers 152 nN on the median row, above the 119 nN storm peak; that limit is set by collection, so the clipped rows and dips match the 4.7 mm gun's. Peak power at 400 km 2024 falls from 1133 mW (matched) to 912 mW; the old 1.46× ceiling left 23 orbits short and a 12.5 m dip. Rows that would need > 500 V if matched: up to 3.9 % (400 km 2019, peak 1771 V for ≤ 12.9 nN in thin night plasma).

Caveats specific to it: the rows run at 500 V float far above the calibrated χ ≤ 380 (1.5 % of 400 km 2024 rows and 3.5 % of 2019 rows, median φ 230 and 300 V); the schedule assumes each orbit's drag is known in advance (the previous orbit is a close forecast); in-orbit eccentricity from uneven thrust is not computed; the collection law is extrapolated on 47–100 % of rows; the gun is vacuum-tested only.

Body-mounted cells on the slender can (30 % efficiency, a third of the skin, 25 % orbit-average illumination) give ~37 mW orbit-averaged. That covers the year-mean demand at 500–550 km near solar max (34.5 and 15.1 mW) and at every altitude near solar min; 400–450 km near max need 86–236 mW. Riding through peaks within the budget needs storage or a power-capped schedule, which this model does not include.

**Paper headline (from this model):** a 10 g slender can at 500 km near solar max sees 9.8 nN mean drag and cancels it on an estimated 34 mW; scheduling within each orbit keeps the supply ≤ 500 V and the altitude within 3 m at every altitude from 400 to 550 km.

### 11.2 `model/mission_model.py` (legacy)

Source of the README and paper mission numbers until 2026-12-05. Kept for what `simple_model.py` does not cover: the squat body, CubeSat scaling, the winged cans and the power-capped replay. Its numbers are not the project's current mission numbers.

- Thrust: $F = c_F I\sqrt{\kappa(V-\varphi)}$, c_F = 3.2675 (fitted on gun runs), κ = 1 (launch-corrected), escape interpolated from 3 runs.
- Ceiling: I ≤ 1.46 I_CL(V); voltage grid from a 100 V floor; uncapped unless `--vmax`.
- Collection: per-body (α, βA) chosen by matching both radius and L/r of the orbit case; unmeasured shapes refused. Slender: α = 0.7039, βA = 8.91 cm² at one plasma row (settled `slender_curve`).
- Per row: the least V·I that delivers the drag with φ solved self-consistently (80 damped fixed-point iterations), V > φ required.
- Flags: V > 500 V (gun laws extrapolated), φ > 100 V (no equilibrated run), n√Tₑ outside 0.7–1.3× the PIC row.
- Companions: `altitude_hold.py` (thrust capped at 500 V or a solar budget, reactive catch-up, $da/dt = 2a(F_T - F_D)/(mv)$), `thrust_scheduling.py` (each orbit delivers its own impulse at least cost under a 500 V cap), `scale_analysis.py` (size vs shape).
- History note: before 2026-09-04 the rule was "lowest voltage where current fits", with V − φ clamped ≥ 1 V; night rows ran away. The old "φ max 2.5–2.8 kV" and "feasible 36–93 %" figures were artifacts of that rule.

**Results, bare slender can, voltage free (`model/results/MISSION_SUMMARY.md`):**

| altitude, year | P mean / median / p99 / max (mW) | closed form at mean drag (mW) | V median / p99 (V) | rows V > 500 V | φ median / p99 (V) | duty at 500 V |
|---|---|---|---|---|---|---|
| 400 km, 2024 | 288 / 256 / 757 / 1536 | 235 | 364 / 901 | 12.9 % | 54.5 / 266 | 56 % |
| 450 km, 2024 | 110 / 95.1 / 323 / 513 | 91.7 | 247 / 585 | 2.2 % | 29.7 / 174 | 29 % |
| 500 km, 2024 | 45.7 / 37.3 / 152 / 226 | 37.6 | 175 / 415 | 0.3 % | 22.0 / 120 | 17 % |
| 550 km, 2024 | 20.1 / 15.0 / 75 / 116 | 16.1 | 119 / 281 | < 0.1 % | 17.1 / 83 | 11 % |
| 400 km, 2019 | 22.7 / 20.6 / 49 / 90 | 15.3 | 154 / 1218 | 11.1 % | 34.9 / 361 | 15 % |
| 450 km, 2019 | 5.96 / 5.28 / 14 / 22 | 4.97 | 100 / 638 | 2.6 % | 15.1 / 188 | 8 % |
| 500 km, 2019 | 1.96 / 1.61 / 5.0 / 6.6 | 1.81 | 100 / 349 | 0.2 % | 5.8 / 103 | 4 % |
| 550 km, 2019 | 0.748 / 0.581 / 2.0 / 2.6 | 0.722 | 100 / 217 | 0.0 % | 2.5 / 64 | 2 % |

**Altitude hold (capped) and scheduling:**

| altitude | max dip at 500 V cap, 2024 (`altitude_hold`) | scheduled (C), 2024: P mean / max dip | at 37 mW body-cell budget, 2024 | 2019 |
|---|---|---|---|---|
| 400 km | 303 m (storms exceed the ~99 nN 1.46× ceiling at 500 V) | 286.5 mW / 300 m | not held (needs 288 mW) | holds within 1 m at 500 V, 9 m at 37 mW |
| 450 km | 3 m | 109.8 mW / 5 m | not held (needs 110 mW) | holds |
| 500 km | 1 m | 45.4 mW / 3 m | not held (needs 46 mW) | holds |
| 550 km | < 1 m | 19.9 mW / 2 m | 359 m dip, held | holds |

Body-mounted cells on the slender can (30 % efficiency, a third of the skin, 25 % orbit-average illumination) give ~37 mW orbit-averaged. Within that, the can holds 550 km near solar max and every altitude near solar min.

**Former paper headline (from this model):** a 10 g slender can at 500 km near solar max sees 9.8 nN mean drag and cancels it on an estimated 46 mW; scheduling within each orbit keeps the supply ≤ 500 V and the altitude within 10 m.

### 11.3 CubeSat scaling (estimates)

| altitude | 3U end-on power, 2024 | 3U, 2019 (scaled) | 3U margin vs body-mounted cells, 2024 |
|---|---|---|---|
| 450 km | ~7.9 W (79 mA) | ~0.5 W | 0.6× |
| 500 km | ~3.9 W (39 mA) | ~0.2 W | 1.2× |
| 550 km | ~2.0 W (20 mA) | ~80 mW | 2.4× |

Legacy `mission_model.py` / `scale_analysis.py` estimate at 100 V nominal drive, κ = 1 (`paper/SCALING_LAWS.md` §8c); not regenerated with `simple_model.py`, which covers only the slender can. Thin-sheath estimate of the 3U float: ~54 V at 500 km and ~29 V at 550 km (README; `SCALING_LAWS.md` gives ~35/64/105 V at 550/500/450 km from an earlier version). The paper adds a face-on 1U column scaled by ×104 drag area from the `simple_model.py` powers: 1.6–3.6 W at 500–550 km near solar max, 46–134 mW near min (25 W at 400 km near max). `future_work/1U_LOW_ORBIT_PLAN.md` (plan only) proposes a power-capped thruster inside the orbit loop for a 1U at 400–500 km.

### 11.4 Winged cans (future work)

Three edge-on symmetric "—o—" winged bodies (Ø10 × 30.5, Ø15 × 90, Ø20 × 120 mm; 13.6–63.3 g; zenith-facing cells giving 164–376 mW conservative) flown on one 500 V gun with their own measured collection curves. Edge-on wings still dominate drag through grazing friction (61–63 % of S_ref). All three hold 550 km at 2024 solar max within conservative solar power (0.56–3.04 km dip) and 400–550 km at 2019 solar min; none hold 400–450 km in 2024 (`future_work/mission_analysis/report/WINGED_CANS_REPORT.md`).

---

## 12. Bench experiment

`lab_experiments/electron_gun/`: a W5W bulb filament (glass removed) at −50/−62 V relative to earth (≈ −56 V midpoint), 12 V heater, a 4 × 4 cm grounded copper collector, rough vacuum 4–5 Pa (rotary-vane pump, glass tumbler on acrylic). Collector draws a steady 87 mA. It demonstrates only that a net-negative cathode emits and accelerates electrons onto a grounded electrode (the hardware analogue of ladder step 1). At 4–5 Pa the gap is collisional (mean free path ~1 mm), so part of the current is likely gas amplification. No I–V curve, no control runs yet (bias off, filament cold). No floating body, no plasma, no thrust measurement.

---

## 13. Limitations and open items

Consolidated from the README, `ARCHITECTURE.md`, `VALIDATION_GAPS.md`, `future_work/README.md` and the model READMEs; ordered roughly by how much they could move the mission answer.

1. **Collection in thin plasma and at high χ.** Settled curves exist at r/λ_D 1.60–2.54 and χ 30–380. Most mission rows sit outside (49–80 % of 2024 rows at 500–550 km and 80–100 % of 2019 rows have r/λ_D < 1.60). The rows run at 500 V float at 170–300 V (median). The measured trend says the extrapolation is conservative, but no settled curve exists below the night median or above +40 V. A +100 V point on the day and night curves is planned. A thin-plasma curve is costed at 2–8 GPU-h (1 mm cells) to 15–64 GPU-h (0.5 mm).
2. **CubeSat collection is a regime change.** Runs span r/λ_D 1.6–5.1 (9.5 for a two-point future-work body); CubeSats are 25–60 λ_D, thin sheath. CubeSat numbers are estimates.
3. **Reduced ion mass and the ion clock.** Gun-in-can runs use 400 mₑ and stop at 800 ns; floats there are snapshots (43–55 % of settled in 3D). The steady state is mass-independent for φ > 0 (verified at +14 V), and thrust moves only ~2 % with settling, but no gun-in-can run with real O⁺ or to full settling exists (gap G8). The settled slender gun-in-can day/night spokes are pre-registered but not run.
4. **κ = 1 rests on bookkeeping, not on a direct run.** No full-device run launches at the cathode; the optional ~300 ns confirmation run (~2.5 GPU-h) has not been done.
5. **The mission gun is vacuum-tested only.** The model uses the 1.5 mm gap at 4× (9.692·10⁻⁴ mA/V^1.5) and a 30 V floor, demonstrated in the isolated gun; every full-device run uses the 4.7 mm gap at 1.46×. One full-thruster run at the 30 V floor point (config-only, `cathode_standoff = 1.5e-3`, roughly 5 GPU-h) would test escape and current balance there; at 0.15 mm cells the gap spans only 10 cells.
6. **Single grid, ppc, seed and domain** for nearly every number. Convergence exists only at the 200 V anchor (ppc closed, dx −4 % mostly from the launch artifact). Collection systematics ~±5 %.
7. **Domain truncation.** The OML capture radius at the anchor (~61 mm) exceeds rmax = 30 mm in the RZ gun-in-can deck, so undisturbed plasma is injected inside the capture fan; the repo argues this over-estimates φ (thrust a floor). One rmax ≈ 60 mm run would bound it.
8. **Containment gate units.** `edge_phi_max` allows 1.0 V at the boundary, ≈ 8.8 kTₑ; the physically meaningful bound is ~0.01 V. Listed as a real defect; fixing it is expected to favour the device.
9. **Electrostatic only, no ram flow.** No mesothermal flow, wake, ram ion collection, photoemission, secondary emission or electromagnetic coupling (Alfvén wings). B handled separately (axial RZ, transverse 3D).
10. **Beam power only.** No cathode technology chosen; heater, gate and converter power excluded. Field-emitter arrays carry gate power and angular spread (double-gate collimation demonstrated only at 20 keV).
11. **No attitude control**; the axial pose is assumed. Small inertia makes this harder.
12. **Orbit inputs.** Daily Ap smooths storms (peak outputs 3–13 % low); the 550 km 2024 free-fall lifetime depends on Ap = 0 after mid-2025; σ_t and gas temperature uncertainties on the side-wall drag term.
13. **Schedule assumes known per-orbit drag**; in-orbit eccentricity not computed.
14. **Bench evidence is qualitative.**

---

## 14. Documentation drift and inconsistencies found while compiling this file

These are observations from comparing documents on 2026-12-05. None changes a PIC result. Items 1–4 and 11 were resolved the same day, when every mission number moved to `simple_model.py` with the 1.5 mm gun.

1. **Resolved: README and paper mission numbers predated `simple_model.py`.** They quoted `mission_model.py` (20–110 mW at 450–550 km 2024; 0.7–23 mW 2019). README, paper, `SCALING_LAWS.md` and this file now quote `simple_model.py`; `model/README.md` carries a legacy banner.
2. **Resolved: the 400 km storm-ceiling statement was model-generation dependent.** Paper and README said storm peaks (119 nN) exceed the ~99 nN single-gun ceiling at 500 V and the orbit dips 303 m. With the current model 500 V delivers 152 nN on the median 400 km 2024 row and the scheduled dip is 3.0 m; both documents now say so.
3. **Resolved: README headline counts and limitation #1 were stale.** README said a "5-stage" collection calibration and "only one plasma density measured for the settled collection curve"; the 450 km day and night curves (2026-12-01/02) make it 7 stages and three plasma states. It listed one gun-only spoke; there are three. README now says so and lists the day and night curves.
4. **Resolved: `gun_short_gap` was uncommitted and not registered in `pic_sims/stages.py`.** Committed in `567b98e`, registered with registry tests, and used by `simple_model.py`. Its README's motivating row counts were also wrong (25–30 % ceiling rows in 2024, 22–23 % floor rows at 500–550 km in 2019; a recount gives 65–74 % and 74–85 %) and were corrected.
5. **Spacecraft mass.** `future_work/README.md` open item 4 says the mission body is "now the slender can at 3.1 g"; `orbit_sims` defaults, the free-fall runs, README and paper all use 10 g.
6. **550 km 2024 free-fall lifetime.** README and paper quote 4.9 yr without the GMAT finding that it rests on Ap = 0 after 2025-08-14 (3.6 yr with Ap = 14).
7. **3U power figures differ by document.** README and `SCALING_LAWS.md` §8c: ~7.9 / 3.9 / 2.0 W at 450/500/550 km (κ = 1). `model/README.md` §6: ~8.8 / 4.8 / 2.4 W (likely the κ = 0.81 generation). 3U float estimates also differ (README ~54/29 V at 500/550 km; `SCALING_LAWS.md` ~64/35 V).
8. **`SCALING_LAWS.md` §2** still labels the 100 V and 300 V rows "predicted" although both were measured (3.42 nN, 30.13 nN).
9. **Capacitance wording.** The capstone README says C ≈ 1 pF; the 3D README quotes the anchor's RZ Gauss-law C as 0.645 pF; the 3D settled runs measure 0.594 pF.
10. **"Verified ion-mass-independent across 25–400 mₑ"** (paper abstract) was measured at +14 V only; at +40 V the mass sensitivity is bounded at ±3–5 % because of the sheath oscillation.
11. **Resolved: stage counts** in `ARCHITECTURE.md` and the ladder and characterization READMEs now read 14 spokes and 32 stages.
12. **The README's "1 % at 300 V" momentum cancellation** is quoted as the example; the largest measured value is 4.8 % (3D, 10× field, box-limited run) and 2.9 % (thin plasma).
13. **`paper/arxiv_submission.zip` predates the switch to `simple_model.py`**; rebuild it before submitting.

---

## 15. Suggested review questions

These are this file's suggestions for where a reviewer should push. They are not repository claims.

**Plasma physics**

1. Is the (1+χ)^α form with α(r/λ_D) the right extrapolation to χ ~ 2000–3000 (φ ≈ 300 V at night) and r/λ_D < 1.6? Would a sheath-limited or Parker–Murphy-type law give a lower or higher current there?
2. Does the boosted e–e collision rate (ν_ee ≈ 10⁶ s⁻¹ via ln Λ ≈ 8000–20 000) bias the trapped-electron population and hence the settled current more than the claimed +2–4 %?
3. Ram flow: v_orb ≈ 7.6 km/s is ~0.03 of the thermal electron mean speed (≈ 2.3·10⁵ m/s at 0.11 eV) but ~7× the O⁺ thermal speed (derived here). Does the ion wake behind an end-on body change the sheath on the aft face, where the beam exits and where most collecting area is not?
4. Positive floating at tens to hundreds of volts: what happens to solar cells and exposed interconnects on the skin (electron collection on interconnects, "snapback" at high positive bias)? The model assumes cells do not collect.
5. Beam–plasma interaction in the near and far field (two-stream, beam spreading, return-current filamentation) is outside an electrostatic 30–60 mm box. Can it feed back on the craft?
6. Is the momentum ledger complete? The 3D argument says the craft feels only sheath-scale forces; is any slow momentum exchange through the plasma (e.g. via the potential structure of the plume) missed by both the RZ and 3D ledgers?

**Electric propulsion engineering**

7. Cathode choice and system power: what emitter delivers 0.2–0.35 A/cm² from a 0.5 mm spot for years in atomic oxygen, and what heater or gate power does it need relative to tens of mW of beam power? Thermionic heater power could dominate the budget.
8. HV converter efficiency at 10–500 mW and 30–500 V output, and mass/volume at chip scale. The mission gun's 1.5 mm gap sets the emission ceiling as 1/d²: what gap tolerance can be held (±0.1 mm moves K by +15 / −12 %, derived here), and does the shorter gap change escape or plume divergence in the floating device (no run yet)?
9. Thrust estimation from electrical signals needs the escaped current and the body potential relative to the plasma. How is φ measured in flight without a reference electrode?
10. Comparison basis: the review in `paper/NANONEWTON_THRUSTER_REVIEW.md` lists flown sub-µN systems (NanoFEEP, CMNT, In-FEEP, cold gas). Is "no propellant" worth ~20–100× more beam power than FEEP at the same thrust, once FEEP heater power (~100 mW for NanoFEEP) is counted?

**Numerics and evidence**

11. Which reported numbers are calibration (gates set after seeing data) and which are independent validation? The repo labels them; a reviewer should confirm the mission-relevant ones are the latter.
12. Single-seed, single-grid: is a seed repeat of one gun-in-can run and one collection point affordable, and would it move any headline number?
13. The 0.94 f_pe oscillation at +40 V on larger cans: physical (sheath–plasma resonance) or numerical (grid heating at λ_De/Δx ≈ 2 with 1 mm cells)?

**Mission**

14. Are near-equatorial launches realistic for chip-scale or CubeSat missions? Every other orbit roughly triples the float.
15. The schedule needs each orbit's drag in advance; how much does a one-orbit-lag forecast cost in dip and power, especially on storm onsets?
16. Attitude: can a 10 g end-on body hold the axial pose against aerodynamic and gravity-gradient torques without active control?

---

## 16. Repository map and reproduction

| path | what it is |
|---|---|
| `README.md` | project overview (mission numbers from `simple_model.py`) |
| `paper/main.tex`, `main.pdf` | 3-page concept paper; long version at commit `6af0807` |
| `paper/SCALING_LAWS.md` | the physics scalings, pre-registration history, scale invariance |
| `paper/NANONEWTON_THRUSTER_REVIEW.md` | flown sub-5 µN propulsion, verified against primary sources |
| `pic_sims/ARCHITECTURE.md` | the stage contract and evidence rules |
| `pic_sims/stages.py`, `run_ladder.py`, `ladder_contract.py`, `cross_stage.py` | registry, orchestration, immutable-run plumbing, cross-stage checks |
| `pic_sims/ladder/` | 11 self-contained validation stages; `LADDER_SUMMARY.md`; `capstone/2_chipsat_thruster/VALIDATION_GAPS.md` |
| `pic_sims/characterization/` | 12 thruster spokes (10 run) + 3 gun-only spokes |
| `pic_sims/collection_model/` | settled closed-cylinder collection deck + 6 parameter-only curves |
| `orbit_sims/` | TudatPy station keeping and free fall; `validation_cases/<geometry>/<case>/`; `gmat_crosscheck/` |
| `model/simple/simple_model.py` | the mission model (plasma-aware collection, 1.5 mm gun, 500 V schedule); results in `model/simple/results/` |
| `model/mission_model.py` + `altitude_hold.py`, `thrust_scheduling.py`, `scale_analysis.py` | the legacy per-row model (squat body, CubeSat scaling, power-capped replay); results in `model/results/` |
| `future_work/` | U-curve stages, cathode-launch confirmation, optimization levers, 3D far-field design note, 1U plan, winged-can mission analysis |
| `lab_experiments/electron_gun/` | bench test |
| `SETUP.md` | environments, WarpX build flags, stage costs, GPU memory tuning |

Commands:

```bash
# PIC (warpx-cpu-mpich-dev env)
cd pic_sims
python run_ladder.py --check --group all            # contract + topology check, no WarpX needed
python run_ladder.py                                # 9-stage RZ ladder
python run_ladder.py --group ladder_3d              # 3D transverse-B branch
python run_ladder.py --group characterization       # parameter-only spokes
python run_ladder.py --group collection             # settled collection calibration
PYTHONPATH="" PYTHONNOUSERSITE=1 python -m pytest tests/ -q

# Orbits (tudat-sk env)
cd orbit_sims && python3 run_station_keeping.py slender_can/450km_station_keeping_2024

# Models (numpy only)
python model/mission_model.py --calibrate | --closed-form | --all [--vmax 500]
python model/altitude_hold.py --jobs 12
python model/simple/simple_model.py [--all] [--vcap 400]
python -m pytest model/simple/tests
```

Typical costs on the RTX 3060: ladder rungs minutes to ~2 h; a gun-in-can 800 ns run 5–11 GPU-h; a 2.4 µs run ~22 h; a 3D 6 µs scenario ~20 h; a 3-point settled collection curve 13–17 GPU-h; gun-only spokes ~30 min.

---

## 17. Symbols and glossary

| symbol / term | meaning |
|---|---|
| V | supply voltage, body to cathode |
| φ | body floating potential relative to the ambient plasma |
| I, I_esc | emitted beam current; escaping part, $f_{esc} I$ |
| KE | mean exhaust kinetic energy at the domain edge |
| κ | KE / [e(V − φ)]; 0.806 in the PIC runs (launch artifact), 1 for a real cathode |
| c_F | fitted thrust slope, nN/(mA·√eV); ideal $\sqrt{2m_e/e}$ = 3.3721 |
| c_eff | c_F √κ |
| η | jet power / beam-supply power |
| I_CL | planar Child–Langmuir current over the 0.5 mm spot, 4.7 mm gap |
| K_EMIT | emission ceiling constant in `simple_model.py`, I ≤ K V^1.5 (9.692·10⁻⁴ mA/V^1.5, the 1.5 mm-gap gun) |
| j_th, I_th | one-sided thermal electron flux density and current |
| χ | eφ/kTₑ |
| α, βA | collection exponent and effective area in $I = \beta A j_{th}(1+\chi)^\alpha$ |
| λ_D, r/λ_D | electron Debye length; body radius over λ_D |
| OML | orbit-motion-limited collection theory |
| S | supply margin in the collection deck, I_body / I_injected (≤ 0.5) |
| S_ref | drag area, ram face + scaled side-wall friction |
| squat / compact body | Ø10 × 5.5 mm can, the ladder anchor |
| slender body / slender can | Ø10 × 30.5 mm (PIC) or Ø10 × 30 mm (orbit), the mission body |
| anchor | `capstone.floating_body`, 200 V / 0.342 mA squat run |
| spoke | parameter-only characterization stage running a rung's code |
| float200 | the earlier validated 200 V run the capstone gates were calibrated on |
| frontier | runs at fixed I/I_CL = 1.46 across voltage |
| U-curve | fixed-thrust runs at decreasing voltage |
| M1 / M2 | axial-B (RZ) / transverse-B (3D) magnetized tiers |
| 1×, 10× | 30 µT and 300 µT field strength |

---

## 18. Chronology

| date (2026) | milestone |
|---|---|
| Jul 30–Aug 1 | first decks (Langmuir probe, chipsat), refactor into the stage architecture; two-node Laplace and floating-collector rungs close gaps G1/G2 |
| Aug 4–6 | 100 V and 300 V frontier; slender body (α holds, cylinder limit refuted) |
| Aug 7–8 | U-curve fixed-thrust stages; thin plasma launched |
| Aug 10 | axial-B 1× null, 10× tax |
| Aug 12 | thin plasma settled at 2.4 µs (law conservative along density) |
| Aug 17 | 350 V squat and slender: 2×2 factorial closes |
| Sep 1–4 | 3D transverse-B: 800 ns cohort, wide 2 µs pair (10× chokes), settled 6 µs pair (18/18) |
| Sep 4 | mission model operating-point rule rewritten (float as tax, not gate) |
| Sep 23 | κ = 0.81 identified as launch artifact; mission analysis moved to the slender can |
| Sep 24 | paper rewritten as a 3-page concept paper |
| Sep 25 | v1.2 release (Zenodo) |
| Nov 22 | settled closed-cylinder deck (+14 V anchor), ion-mass equivalence |
| Nov 29–30 | slender, Ø15 × 90 and Ø20 × 120 collection curves; 500 V slender run; `gun_from_rest`; κ = 1 applied to missions |
| Dec 1–2 | 450 km day and night settled collection curves (α rises with falling r/λ_D) |
| Dec 3 | `simple_model.py`; `gun_floor_ceiling` (50 V floor, 2.92× ceiling) |
| Dec 4 | GMAT cross-check |
| Dec 5 | `gun_short_gap` (1.5 mm gap, 4× ceiling, 30 V floor) committed and registered; `simple_model.py` moves to it; README, paper and docs switch to `simple_model.py` |
