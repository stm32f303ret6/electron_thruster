# Electron thruster

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22115923.svg)](https://doi.org/10.5281/zenodo.22115923)

The idea is an electron thruster for LEO station keeping on small spacecraft.
It emits electrons from a cathode and lets the ionosphere return the current to the spacecraft body.

I validated the concept with full PIC simulations (WarpX) across an 11-stage ladder (9 RZ + 2 3D transverse-B), 9 parameter-only RZ thruster characterizations (100–500 V) plus three gun-only checks (emission from rest, the voltage floor and current ceiling, and a 1.5 mm gap), and a 7-stage settled closed-cylinder current-collection calibration on three cylinder sizes and three plasma states (`concept/pic_sims/collection_model/`).
The simulations and coupled mission model demonstrate feasibility for chip-scale spacecraft: a 10 g slender body that re-enters in 118–243 days at 400–450 km (and 1.2–4.9 yr at 500–550 km) without propulsion holds 400–550 km in near-equatorial orbit with this thruster on 15–236 mW near solar maximum and 0.44–18 mW near solar minimum (within 3 m of altitude under the tested 500 V supply cap), producing nanonewtons of thrust and refueling from the ionosphere.

**It also survives the solar cycle on its own solar power (model estimate).** A 39 g can with solar wings, flown through the observed solar activity of 1986–2025 (solar cycles 22–24 and the rise and maximum of cycle 25), stays in orbit for all 39.6 years by moving between 450 km in quiet years and 500 km in active ones. Without thrust it re-enters after 2.3 years. [Details below](#does-it-survive-the-solar-cycle).

The power tradeoff is ~200× worse than an ion thruster because electrons are much lighter, but at nanonewton scale the difference is 1 mW for an ion thruster vs 10–100 mW for this electron thruster.
The device is simple and cheap: a cathode, an aperture, and a high-voltage supply. It would enable station keeping for chip-scale spacecraft, where no other thruster fits, and it scales to cubesats at about a watt.

![200 V slender-body simulation: electron density, beam fates, thrust and beam-supply power](paper/imgs/dashboard_200v.gif)

[Paper: concept and simulation results](paper/main.tex) ([PDF](paper/main.pdf)). The long version, with the full ladder, characterization and CubeSat scaling, is in git history at commit `6af0807`; this README carries the same material.

## Motivation

Ion thrusters dominate electric propulsion, but they carry a tank, a feed system, a neutralizer, and a pressure vessel.
This hardware is expensive, takes up space, and is rarely justified on a cubesat.
This project emits electrons instead of ions and lets the ionosphere return the current.

The tradeoff is thrust per watt.
For any thruster, $F/P = 2\eta/v_e$: higher exhaust velocity means less thrust per watt.
Electrons are light, so $v_e$ is huge, and an electron beam carries ~200x less momentum per watt than a gridded ion thruster (~0.2 µN/W vs ~40 µN/W).
That gap follows from the equation, not from an engineering shortfall, and it disqualifies the concept at millinewton scale.

LEO drag at 400–550 km on a small spacecraft is nanonewtons, and at that scale the arithmetic changes: an electron beam needs 15–236 mW near solar maximum where an ion thruster would need ~1 mW. The power difference is negligible. What matters is that the electron version needs no tank, no neutralizer, no propellant, only two electrodes and an HV supply.

The goal is the lowest barrier to actually flying a thruster, for missions like drag compensation on small spacecraft, rather than the highest performance.

## How it works

### Components

1. A negative cathode. It emits and accelerates electrons out of the spacecraft.
   The escaping beam produces the thrust.
2. The spacecraft's own structure. It collects electrons back from the ionosphere.
   The skin is the second electrode.
3. An HV supply. It holds the cathode at a fixed voltage below the body, so collected electrons are re-emitted as the beam.

### Operation

1. The spacecraft floats in the ionospheric plasma.
2. The supply connects the body to the cathode; the cathode starts emitting.
3. The escaping beam charges the body positive.
4. The positive body attracts electrons from the ambient plasma.
5. Collection grows until it exactly balances emission.

The process settles into a steady state: the body floats at the potential φ where collected current equals emitted current.
That float is the operating point. There is no cycle, only a continuous equilibrium.

![Concept, step by step](paper/imgs/concept_steps_mpl.png)

### How does the current return?

The escaping beam leaves the spacecraft positively charged.
That positive potential attracts electrons from the ambient ionospheric plasma onto the spacecraft's outer surface.
Collection grows until it exactly balances the emitted beam current, at which point the body floats at a steady potential φ.

No wire, no neutralizer, no propellant exchange: the ionosphere closes the circuit.
The floating potential φ reduces the voltage available to the escaping beam by the fraction $\varphi/V$.

### Why doesn't the beam come back?

The body charges positive, so why does it not recapture its own beam?
Energy asymmetry: the beam electrons carry 100–350 eV of kinetic energy, while the float potential is only 5–48 V.
They are too fast to recapture.
The ambient ionospheric electrons are thermal (~0.1 eV), so the same float potential easily collects them.

This asymmetry makes the circuit work: slow electrons get captured, fast electrons escape.
The [capstone simulation](concept/pic_sims/ladder/capstone/2_chipsat_thruster) measures this directly: 98.4 % of beam electrons escape at the 200 V anchor ($\varphi$ = 17 V), and across the full [characterization campaign](concept/pic_sims/characterization) the escape fraction $f_{\mathrm{esc}}$ stays at 96–99 %.

### Does the returning current cancel the thrust?

The collected electrons do land on the spacecraft and deposit momentum, so the question is quantitative, and the simulations measure it.
The per-step ledger separates the beam's reaction thrust $F_{\mathrm{beam}}$ from the net momentum deposited by everything landing on the craft ($F_{\mathrm{net}}$). At the 300 V point the measured ratio is 1 % ($|F_{\mathrm{net}}|/F_{\mathrm{beam}}$ = 0.0098), and the bound is gated in every committed run.
There is also a physics ceiling. At current balance the arriving electrons carry only ~$e\varphi$ of energy against the beam's exhaust energy, so even if every collected electron arrived directly astern the cancellation could not exceed $\sqrt{\varphi/\mathrm{KE}} \approx 40\,\%$. Isotropic arrival, the objection's own premise, brings it down to the measured percent level.

## Theory

The propulsion mechanism couples the momentum carried by the emitted beam to the current collected from the surrounding plasma.

Thrust is the momentum flux of the escaping beam:

$$
F = \frac{I_{\mathrm{esc}} \sqrt{2 m_e \, \mathrm{KE}}}{e}
$$

Here $I_{\mathrm{esc}} = f_{\mathrm{esc}} I$ is the escaping part of the emitted current; the expression assumes collimated exhaust and KE in joules.

Energy each electron leaves with:

$$
\mathrm{KE} = \kappa \, e \, (V - \varphi)
$$

Jet power / beam-supply power:

$$
\eta = \kappa \, \frac{V - \varphi}{V} \cdot f_{\mathrm{esc}}
$$

Beam-supply power is $P = VI$, with $V$ measured between body and cathode. Total spacecraft power also depends on emitter technology; the high-voltage converter is taken as ideal throughout.

Where:

| symbol | what it is | controlled by |
|---|---|---|
| $\kappa$ | exhaust energy over the drop, $\mathrm{KE}/[e(V-\varphi)]$ | where the simulated beam is launched (below); ideal emission at cathode potential gives $\kappa \approx 1$ |
| $\varphi$ | float potential | collecting area, body shape, plasma density |
| $\varphi/V$ | fractional voltage loss from the floating potential | fraction of supply voltage spent overcoming the body's positive potential |
| $f_{\mathrm{esc}}$ | beam fraction that clears the body | exit-aperture geometry |

### Control

1. The device can estimate its thrust from electrical measurements: current, supply voltage and body potential relative to the plasma, with calibrated escape and divergence corrections.
   No in-flight thrust stand is needed.
2. Feedback adjusts voltage to track the thrust command using measured current and floating potential. No explicit ionosphere model or lookup table is needed.
   Density, temperature and day/night changes enter through those signals ([adaptive controller](future_work/README.md#the-adaptive-controller-distilled-from-the-2026-08-08-control-review)).

This control principle is suitable for a microcontroller such as an STM32; flight implementation still requires current and plasma-potential sensing and calibration of the thrust estimate.

## Measured numbers

The simulations put numbers to the symbols for one design family: Ø10 mm body, gun at $I/I_{\mathrm{CL}} = 1.46$, one dayside plasma row.

The slender body (Ø10 × 30.5 mm in PIC) is the main case for the displayed simulation results and station-keeping analysis. The compact body (Ø10 × 5.5 mm) is the verification-ladder reference and geometry comparison. Both demonstrate the same propulsion mechanism, with the same 4.7 mm acceleration gap. The extra body length adds return-current collecting surface around that unchanged acceleration region. The compact body is the smallest complete electrode-and-collector geometry tested here; a minimum size has not been established, and flight packaging also includes the supply and emitter hardware.

Two constants describe every run across 100–500 V to within ~1.5 %:

$$
F\,[\mathrm{nN}] = 3.2675 \cdot I\,[\mathrm{mA}] \cdot \sqrt{\mathrm{KE}\,[\mathrm{eV}]}
$$

$$
\mathrm{KE}\,[\mathrm{eV}] = 0.8063 \, (V - \varphi)\,[\mathrm{V}]
$$

| run | $\varphi$ | $f_{\mathrm{esc}}$ | $\eta$ | $v_e$ (m/s) |
|---|---|---|---|---|
| 200 V anchor | 17.0 V | 98.4 % | **0.73** | $7.2 \times 10^6$ |
| slender, 500 V | 33.7 V | 99.3 % | **0.75** | $1.15 \times 10^7$ |
| slender ($L/r = 6$), 350 V | 14.0 V | 99.1 % | **0.77** | $9.8 \times 10^6$ |
| squat, 100–350 V | 5.4–48.3 V | 96–99 % | 0.68–0.74 | $5.2$–$9.2 \times 10^6$ |

Divergence factor: 0.97 (measured thrust slope vs ideal).

### Reading these numbers

These numbers characterize the simulated design, not the concept.
Each traces to a design parameter (see the theory table above); moving the parameter moves the number.

For example, the fitted $\kappa \approx 0.81$ reflects where the simulated beam is born. It is launched 2 cells (0.3 mm) above the cathode, where a vacuum field solve puts the potential 19 % of V above the cathode, so every electron misses that part of the drop. In every run at this loading the missing energy is 17–18 % of V, whatever the float, plasma density or field; the beam's own space charge lowers it slightly, and at higher loading the deficit shrinks to 12 % (three low-voltage runs, removed; commit `624317e`). Emission at cathode potential increases $\kappa$ to the ideal limit of one. At the 200 V baseline that is about 11 % more thrust at fixed current and floating potential, and $\eta \approx 0.90$ instead of 0.73. The committed runs confirm this bookkeeping: in all 13 runs with saved field maps (100–500 V, both grid resolutions), the potential at the launch plane, read from the run's own field, accounts for the measured deficit to within 0.5–3 V, so no other exhaust-energy loss above ~1 % of V is present ([`launch_deficit_check.py`](concept/launch_deficit_check.py)). The same artifact explains most of the grid-convergence shift below: the launch sits 2 cells above the cathode, so a finer grid shortens that offset (0.3 → 0.2 mm) and the beam skips less of the drop. A real cathode emits from rest, which is harder on space charge than a launch with 19 % of V in hand; the same gun emitting from 0.05 mm above the cathode ([`gun_from_rest`](concept/pic_sims/characterization/gun_from_rest/README.md)) transmits its full commanded current at 200 and 500 V, and twice that current, with no electron turned back. The mission estimates below therefore use κ = 1; the PIC numbers in this section stay as measured, with κ ≈ 0.81 ([confirmation](concept/CATHODE_LAUNCH_PLAN.md)).
Similarly, the slender body already shows $\varphi$ dropping from 17 V to 4.4 V by changing geometry alone.

Outside the measured envelope (other gun loadings, geometries, plasmas), new runs are needed; `model/README.md` is the only sanctioned extrapolation and labels its outputs estimates.

The simulations prescribe beam current; $\eta$ characterizes conversion of beam-supply power into jet power.

## Does it cancel drag?

Yes, at 400–550 km near both solar maximum and solar minimum, and the smaller the spacecraft the more it matters.
Without the thruster, a 10 g chip-scale body in near-equatorial orbit re-enters from 400 km in 118 days, from 450 km in 243 days, from 500 km in 1.2 years, and from 550 km in 4.9 years near solar maximum.
With it, the same body holds 400–550 km all year on 15–236 mW near solar maximum and 0.44–18 mW near solar minimum, within 3 m of altitude under the tested 500 V cap.
These mission figures come from [`model/simple_model.py`](model/README.md). They take a cathode emitting at cathode potential (κ = 1, [Reading these numbers](#reading-these-numbers)), all of the beam escaping (the PIC runs measure 96–99.3 %), and the 1.5 mm-gap gun of [`gun_short_gap`](concept/pic_sims/characterization/gun_short_gap/README.md).

Mission body and orbit:

- test body: a Ø10 mm × 30 mm approximation of the 30.5 mm slender PIC body (`concept/orbit_cases/slender_can/`); 10 g, Cd = 2.2, flown **axial only**: drag always faces the end cap ($\pi r^2$), with free-molecular grazing shear on the parallel side wall (+37 %)
- return-current law: $I = \beta A\, j_{th}(1+\chi)^{\alpha}$ with $\alpha$ depending on $r/\lambda_D$ ($\alpha = 0.7375\,(\max(r/\lambda_D, 1.60)/2)^{-0.2195}$, $\beta A = 9.237\ \text{cm}^2$), fitted on the settled 23 µs closed-cylinder curves at the 450 km day and night plasma ([`slender_450km_day_curve`](concept/pic_sims/collection_model/slender_450km_day_curve/README.md), [`slender_450km_night_curve`](concept/pic_sims/collection_model/slender_450km_night_curve/README.md)) and tested on the held-out [`slender_curve`](concept/pic_sims/collection_model/slender_curve/README.md) (within 2.8 %)
- thrust and gun: $F = C\, I \sqrt{V-\varphi}$ with $C = \sqrt{2m_e/e}$; supply 30–500 V; current up to $9.692\cdot10^{-4}\,V^{1.5}$ mA, the 1.5 mm-gap gun (vacuum-gun run only; the PIC thruster runs above all use the 4.7 mm gap)
- orbit: circular near-equatorial (0.5°) at **400, 450, 500, 550 km** — the most favorable orbit for an electron thruster (densest equatorial ionosphere → ~3× lower floating potential than polar SSO, and weakest geomagnetic field ~30 µT matching the 3D transverse-B PIC validation)
- solar activity: a year near solar maximum (2024) and a year near minimum (2019), NRLMSISE-00 with real F10.7/Ap, IRI-2020 plasma along the orbit
- two modes: station keeping (drag cancelled, so drag = thrust demand) and free fall (thruster off, until re-entry at 120 km or 5 years)

![Free fall vs station keeping, and the power to hold altitude](paper/imgs/missions.png)

### Without the thruster

| altitude | drag mean, 2024 | drag mean, 2019 | free fall 10 g, 2024 | free fall 10 g, 2019 |
|---|---|---|---|---|
| 400 km | 42.4 nN | 4.8 nN | **118 days** | 1.6 yr |
| 450 km | 20.0 nN | 1.6 nN | **243 days** | 3.5 yr |
| 500 km | 9.8 nN | 0.59 nN | **1.2 yr** | 4.9 yr |
| 550 km | 5.0 nN | 0.24 nN | **4.9 yr** | > 5 yr (−41 km) |

Solar activity moves drag ~10–20× across the cycle.

### With the thruster: voltage-following mode

In flight the voltage can follow the drag. For every 5-minute point along the orbit, the model ([`model/`](model/README.md)) picks the operating point that delivers the thrust for the least beam power: supply 30–500 V, current under the gun's ceiling, and the floating potential solved from the plasma the orbit sees at that moment.
The thrust follows the drag, except where the drag is more than 500 V can deliver at that point. There the thrust is clipped and the missing impulse is added to the rest of the same orbit, in proportion to each point's spare thrust. The max dip is the altitude drift this leaves.

| altitude | mean power, 2024 | worst 5 min, 2024 | points clipped at 500 V | float, median / 99th | max dip | mean power, 2019 |
|---|---|---|---|---|---|---|
| 400 km | 236 mW | 912 mW | 0.57 % | 65 / 200 V | 3.0 m | 17.6 mW |
| 450 km | 85.6 mW | 393 mW | 0.03 % | 39 / 113 V | 0.4 m | 4.5 mW |
| 500 km | 34.5 mW | 188 mW | < 0.01 % | 26 / 80 V | < 0.1 m | 1.3 mW |
| 550 km | 15.1 mW | 93 mW | 0 | 19 / 57 V | 0 | 0.44 mW |

No orbit ends short of its impulse. Matching drag at every point with the voltage free would need more than 500 V on 1.8 % of the points at 400 km near maximum (3.9 % near minimum) and on fewer above, because a thin night-side plasma raises the float the body needs to collect its return current. 500 V is the end of the simulated envelope (`characterization.500V_slender`), not a physical limit. Neutral and plasma density fall together at night, so the demand drops where collection is weakest. Collection is calibrated on **settled 23 µs closed-cylinder runs** ($\chi$ 30–380, $r/\lambda_D$ 1.60–2.54). Most points lie outside that range (47–94 % near maximum, 80–100 % near minimum), mostly in thinner plasma, where $\alpha$ is held at its night value; the measured trend says it keeps rising there, so holding it is the conservative side. The points the 500 V cap binds float at 170–300 V (median), far beyond the calibrated $\chi$. Full table: [`model/results/SUMMARY.md`](model/results/SUMMARY.md).

### Power demand

Power is the thruster's interface to the spacecraft: 15–236 mW at 400–550 km near solar maximum, 0.44–18 mW near minimum.
Where that power comes from is mission design, not part of the thruster, same as the cathode technology.
As a worked example, body-mounted cells on the slender can (30 % efficient, a third of the skin, 25 % illumination) supply about 37 mW orbit-averaged. On the year mean that covers 500–550 km near solar maximum (34.5 and 15.1 mW) and every altitude near solar minimum; 400–450 km near maximum need 86–236 mW. These are means: riding through the peaks within that budget needs storage or a power-capped schedule, which `simple_model.py` does not model.

### 400 km note

Near solar minimum 400 km is held for 17.6 mW (0.2 m dip). Near solar maximum the mean drag is 42.4 nN and storm peaks reach 119 nN, while 500 V delivers 152 nN on the median point, so storms no longer outrun the gun. The limit at 500 V is set by collection, not by the gun's current ceiling. The schedule clips 0.57 % of the points and the altitude swings by up to 3.0 m within an orbit, at 236 mW mean and 912 mW peak. At 450 km near solar maximum the mean drag drops to 20.0 nN and the altitude moves by under half a metre.

## Does it survive the solar cycle?

Yes, in the model, if it is at 500 km before the solar maximum.
This craft lives on its own cells: a Ø10 × 90 mm can with two edge-on solar wings (39 g, 60 cm² of 30 % cells, 652 mW of beam power with an ideal converter) whose bare-metal back faces also collect electrons.
It moves between 450 km when the Sun is quiet and 500 km when it is active, using only the last 81 days of solar activity.

![Altitude of the winged can, 2019–2024](paper/imgs/solar_cycle.png)

| flight from 450 km, January 1986 | outcome |
|---|---|
| thruster off | re-enters April 1988 (2.3 yr) |
| thruster off, can without wings | re-enters February 1989 (3.2 yr) |
| thruster on, held at 450 km | re-enters August 1989 (3.6 yr) |
| **thruster on, moves between 450 and 500 km** | **still in orbit in August 2025 (39.6 yr, end of the data)** |
| thruster on, climbs once and holds 500 km | still in orbit in August 2025 |

It stays at 500 km through the maxima of 1989–91, 2000–02, 2014 and 2024.
The 3D runs behind the wing collection have no magnetic field, and emitter life, cell ageing and attitude control are not modeled.
Method, all flights, margins and limits: [`SOLAR_CYCLES.md`](spacecraft/flights/SOLAR_CYCLES.md).

## Does it scale to cubesats?

The feasibility condition is scale-free: drag grows with the drag area, collection and body-mounted power grow with the skin area, and size cancels.
What remains is the shape, and a 3U flown end-on has the slender can's shape ratio.
Bigger bodies need proportionally more current and power. The mission model covers the slender can only, so for larger bodies the paper scales its power by drag area: a face-on 1U CubeSat has 104× the slender can's effective drag area, which gives 1.6–3.6 W at 500–550 km near solar maximum and 46–134 mW near minimum.
That is the watt class where electrospray and FEEP already fly.
For a cubesat this is a propellantless option for altitude control; for a chip-scale body it decides whether the mission survives.
Mass never enters the thrust demand, only how fast a craft sinks while thrust falls short.

These are first-order estimates, not model runs: collection at CubeSat size crosses a regime boundary (limitation 3 below) and needs its own calibration.
Details: `paper/SCALING_LAWS.md` §8c.

## Simulations

Two simulation trees, one direction of flow:

- `orbit_sims/` computes what the mission demands (drag, plasma conditions), with the cases in `concept/orbit_cases/` (bare can) and `spacecraft/orbit_cases/` (winged cans).
- `concept/pic_sims/` answers whether the device delivers it (full PIC, WarpX): `ladder/` validates every distinct physics mechanism against theory (RZ capstone + 3D transverse-B branch); `characterization/` runs the exact code of a ladder rung (the capstone, or the vacuum gun for the emission-from-rest check) with parameter changes only; `collection_model/` calibrates the settled closed-cylinder return-current law (mass-independence proof + 3-point bias sweeps on Ø10, Ø15 and Ø20 mm cylinders).

![Ladder and characterization](paper/imgs/ladder_characterization.png)

### PIC simulations: the ladder

The ladder builds from a vacuum electron gun up to the full floating thruster (RZ capstone) and the 3D transverse-field branch (`ladder/magnetized_3d/`).
Each stage is self-contained and gates one piece of physics against theory or a disclosed anchor.

| # | stage | validates | result |
|---|---|---|---|
| 1 | [`emitter.negative_cathode`](concept/pic_sims/ladder/electron_gun/1_negative_cathode) | negative cathode emits and accelerates electrons toward a grounded body | 35 µV error on 100 V |
| 2 | [`emitter.holed_anode`](concept/pic_sims/ladder/electron_gun/2_electron_gun) | aperture controls transmission | transmitted fraction 0.97, 0.90, 1.00 as predicted |
| 3 | [`emitter.voltage_bracket`](concept/pic_sims/ladder/electron_gun/3_voltage_bracket) | transmission is voltage-independent | 0.006 pp spread over 200–300 V |
| 4 | [`collector.thermal`](concept/pic_sims/ladder/current_collection/1_thermal) | PIC thermal current vs theory | within 1 % |
| 5 | [`collector.biased_3v`](concept/pic_sims/ladder/current_collection/2_biased_3v) | OML collection at +3 V bias | 0.85 of ceiling (Laframboise) |
| 6 | [`collector.biased_10v`](concept/pic_sims/ladder/current_collection/3_biased_10v) | larger sheath collects more current | 0.81 of ceiling, sheath 4.1 → 6.9 mm |
| 7 | [`collector.floating`](concept/pic_sims/ladder/current_collection/4_floating) | unbiased body floats to theory | −0.251 V, inside two-model bracket |
| 8 | [`capstone.two_node_laplace`](concept/pic_sims/ladder/capstone/1_two_node_laplace) | two potentials on one conductor | exact Laplace, 0.0 V violation |
| 9 | [`capstone.floating_body`](concept/pic_sims/ladder/capstone/2_chipsat_thruster) | **RZ thruster concept demonstration (200 V anchor)** | φ = 17.0 V, $f_{\mathrm{esc}}$ = 98.4 %, **F = 13.65 nN** |
| 10 | [`1_boris_numerics`](concept/pic_sims/ladder/magnetized_3d/1_boris_numerics) | 3D Boris gyration & E×B drift vs closed forms | $\omega$ to $3\times 10^{-4}$, $r_g$ and $v_d$ exact |
| 11 | [`2_transverse_thruster`](concept/pic_sims/ladder/magnetized_3d/2_transverse_thruster) | **3D transverse B ⊥ beam (0 / 30 / 300 µT)** | settled 6 µs 1× null ($\Delta F$ −0.8 %, $\Delta\varphi$ +2.6 V); 10× chokes |

Full digest with every gate: [`concept/pic_sims/ladder/LADDER_SUMMARY.md`](concept/pic_sims/ladder/LADDER_SUMMARY.md).

### PIC simulations: parameter-only characterization

Nine RZ spokes off the 200 V capstone anchor, plus three gun-only spokes. Every thruster spoke executes [`ladder/capstone/2_chipsat_thruster`](concept/pic_sims/ladder/capstone/2_chipsat_thruster) verbatim with only `config.yaml` and `acceptance.yaml` changed — zero private physics code (enforced by tests). All PASS their gates.

| spoke | parameter changed | $\varphi$ | $F$ | $f_{\mathrm{esc}}$ | KE (eV) | note |
|---|---|---|---|---|---|---|
| [`low_power`](concept/pic_sims/characterization/low_power) | 100 V | 5.4 V | 3.42 nN | 96.12 % | 77.2 | |
| [`high_thrust`](concept/pic_sims/characterization/high_thrust) | 300 V | 36.3 V | **30.13 nN** | 98.99 % | 210.1 | |
| [`350V_400km`](concept/pic_sims/characterization/350V_400km) | 350 V | 48.3 V | **40.48 nN** | 99.11 % | 239.0 | 14 % voltage loss from body potential at 800 ns, still rising |
| [`350V_400km_slender`](concept/pic_sims/characterization/350V_400km_slender) | 350 V + slender body | 14.0 V | **43.33 nN** | 99.14 % | 272.7 | voltage × geometry compose |
| [`500V_slender`](concept/pic_sims/characterization/500V_slender) | 500 V + slender body | 33.7 V | **86.93 nN** | 99.33 % | 375.6 | top of the tested envelope; PASS under policy v2 (current balance 5.06 % vs ≤ 5.5 %) |
| [`slender_body`](concept/pic_sims/characterization/slender_body) | L/r = 6 body | 4.4 V | 14.22 nN | 98.42 % | 159.7 | |
| [`thin_plasma`](concept/pic_sims/characterization/thin_plasma) | density n₀/3 | 42.5 V | 12.39 nN | 99.13 % | 122.0 | settled at 2.4 µs; law conservative along density |
| [`magnetized_1x`](concept/pic_sims/characterization/magnetized_1x) | axial B = 30 µT (1× LEO) | 17.2 V | 13.64 nN | 98.44 % | 147.3 | null: anchor unchanged |
| [`magnetized_10x`](concept/pic_sims/characterization/magnetized_10x) | axial B = 300 µT | +33 V | −11 % | 98.32 % | 115.9 | collection tax from B field |

The gun-only spoke [`gun_from_rest`](concept/pic_sims/characterization/gun_from_rest/README.md) runs the vacuum-gun rung ([`ladder/electron_gun/3_voltage_bracket`](concept/pic_sims/ladder/electron_gun/3_voltage_bracket)) at the thruster gun's geometry, with electrons launched 0.05 mm above the cathode instead of the capstone's 0.3 mm. It transmits 99.998 % (200 V) and 99.999 % (500 V) of the commanded current, and 99.993 % of twice the anchor current, with no electron turned back by space charge: the gun draws its current from rest, the condition behind κ = 1 in the mission model. [`gun_floor_ceiling`](concept/pic_sims/characterization/gun_floor_ceiling/README.md) carries twice that loading (2.92× planar $I_{CL}$) at 50 V and 500 V. [`gun_short_gap`](concept/pic_sims/characterization/gun_short_gap/README.md) shortens the gap from 4.7 to 1.5 mm and carries 4× that (9.692·10⁻⁴ mA/V^1.5) at 30 V and 500 V with nothing lost (collector 100.007 % and 99.998 %); this is the gun the mission model uses. The 1.5 mm gap has not been run in the full floating thruster.

Details: [`concept/pic_sims/characterization/README.md`](concept/pic_sims/characterization/README.md).

### PIC simulations: the transverse field (3D ladder branch)

The RZ decks can only hold an axial field, so the flight orientation, B
perpendicular to the beam, lives inside the ladder as a Cartesian 3D branch
([`concept/pic_sims/ladder/magnetized_3d/`](concept/pic_sims/ladder/magnetized_3d/)): the same
body resolved at 1 mm cells in a ±60 mm box, the escaped beam prescribed at
the lid with the anchor's measured energy, and a thrust ledger that adds the
Lorentz force on every particle in flight (the exit flux alone under-reads
the emission reaction once the beam curls).

| run | B | settled $\varphi$ | $F$ | $f_{\mathrm{esc}}$ | outcome |
|---|---|---|---|---|---|
| control (3D, 6 µs) | 0 | 26.8 V | 13.91 nN | 99.8 % | closes on the anchor within 2 % |
| flight strength | 30 µT ⊥ | 29.4 V | 13.81 nN | 99.8 % | null: ΔF −0.8 %, Δφ +2.6 V |
| 10× flight | 300 µT ⊥ | no equilibrium | - | 98 % until abort | chokes through the 150 V ceiling |

Three results. The flight-orientation field leaves the operating point
alone: thrust and escape nearly unchanged, a 2.6 V increase in floating potential, about 1 % of the
200 V drive. At 10× the return circuit cannot close and the device must fire
along the field, the mode the axial spokes validate. And the 6 µs runs
measure the settling the 800 ns campaign truncates: the float reaches
about half its settled value at 800 ns while thrust moves under 2 %.
Pre-registrations, gates and evidence:
[`concept/pic_sims/ladder/magnetized_3d/2_transverse_thruster/`](concept/pic_sims/ladder/magnetized_3d/2_transverse_thruster/).

### PIC simulations: settled current-collection calibration (`collection_model/`)

The full gun-in-can runs settle thrust, beam optics, and escape (`96–99 %`) on the electron timescale (~100–200 ns), whereas the surrounding ion sheath settles on the much slower ion clock. [`concept/pic_sims/collection_model/`](concept/pic_sims/collection_model/README.md) isolates the outer closed slender cylinder (`Ø10 × 30.5 mm`, $L/r = 6.1$) in supply-sized open domains (no reservoir, empty start, midplane mirror, energy-corrected weak e–e collisions at $\nu_{ee} \approx 10^6\ \text{s}^{-1}$, settled over 23 µs):

| stage | what it tests | result |
|---|---|---|
| [`fixed_bias_can`](concept/pic_sims/collection_model/fixed_bias_can/README.md) | closed-cylinder RZ deck (`+14 V, 25 mₑ` anchor) | **PASS** — $0.3852 \pm 0.0006\ \mathrm{mA}$, $S = 0.217$ |
| [`ion_mass_equivalence`](concept/pic_sims/collection_model/ion_mass_equivalence/README.md) | parameter-only: `25 / 100 / 400 mₑ` at `+14 V` | **PASS** — **0.48 %** max spread (`joint_d0306b04`) |
| [`slender_curve`](concept/pic_sims/collection_model/slender_curve/README.md) | parameter-only: `+4.4 / +14 / +40 V` at `25 mₑ` | **PASS** — `0.1758 / 0.3852 / 0.8186 mA` → $\alpha = 0.704$, $\beta A = 8.91\ \mathrm{cm}^2$ ($\le 1.2\,\%$ resid.); held-out test of the mission law |
| [`slender_450km_day_curve`](concept/pic_sims/collection_model/slender_450km_day_curve/README.md) | parameter-only: same biases, 450 km 2024 day median plasma ($r/\lambda_D = 2.12$) | **PASS** — `0.1674 / 0.3719 / 0.8229 mA` → $\alpha = 0.731$, $\beta A = 9.14\ \mathrm{cm}^2$; fits the mission law |
| [`slender_450km_night_curve`](concept/pic_sims/collection_model/slender_450km_night_curve/README.md) | parameter-only: same biases, 450 km 2024 night median plasma ($r/\lambda_D = 1.60$) | **PASS** — `0.0885 / 0.2075 / 0.4797 mA` → $\alpha = 0.773$, $\beta A = 9.34\ \mathrm{cm}^2$; fits the mission law |
| [`can_10x90_curve`](concept/pic_sims/collection_model/can_10x90_curve/README.md) | parameter-only: `Ø10 × 90 mm` ($r/\lambda_D = 2.5$, $L/r = 18$), same biases | **PASS** — `0.3090 / 0.6542 / 1.3017 mA` → $\alpha = 0.658$, $\beta A = 18.6\ \mathrm{cm}^2$ |
| [`can_15x90_curve`](concept/pic_sims/collection_model/can_15x90_curve/README.md) | parameter-only: `Ø15 × 90 mm` ($r/\lambda_D = 3.8$), same biases | **PASS** (v2) — `0.5074 / 0.9831 / 1.8053 mA` → $\alpha = 0.581$, $\beta A = 40.6\ \mathrm{cm}^2$ |
| [`can_20x120_curve`](concept/pic_sims/collection_model/can_20x120_curve/README.md) | parameter-only: `Ø20 × 120 mm` ($r/\lambda_D = 5.1$), same biases | **PASS** (v2) — `0.7382 / 1.4010 / 2.4874 mA` → $\alpha = 0.556$, $\beta A = 64.9\ \mathrm{cm}^2$ |

The exponent falls with radius as the sheath thins (0.70 → 0.58 → 0.56 from $r/\lambda_D$ 2.5 → 5.1). The two larger cylinders measure the radius trend at the sizes of two earlier winged cans (future work, orbit cases since removed), which the mission model does not cover; their v2 settledness bound was set after the runs, so those runs are calibration for that gate.

### Numerical convergence (200 V anchor)

| axis | change | effect |
|---|---|---|
| particle count | ppc 16 → 32 | ≤ 0.05 % - **closed** |
| grid | dx 0.15 → 0.10 mm | F +4.0 %, KE +7.4 %, φ −1.8 % - mostly the launch artifact: the 2-cell launch offset shrinks 0.3 → 0.2 mm, and with the skipped potential added back KE agrees across grids to ~1 % ([confirmation](concept/CATHODE_LAUNCH_PLAN.md)) - **conservative in sign** |

### Orbit simulations

- TudatPy propagation with NRLMSISE-00 drag (real F10.7/Ap) and IRI-2020 plasma along the orbit.
- Station keeping: drag is cancelled exactly, so the per-row drag force is the thrust demand.
- Free fall: the same orbit with the thruster off, until re-entry (120 km) or 5 years.
- Geometry-grouped cases under `concept/orbit_cases/slender_can/`: the bare 10 g slender can (no deployed solar wings) flown **axial only** (end-cap ram + parallel-wall grazing shear) across **4 altitudes (`400, 450, 500, 550 km`) × 2 modes (`station_keeping`, `free_fall`) × 2 solar epochs (`2024` max, `2019` min) = 16 cases** in near-equatorial (0.5°) orbit.
- Deliverables: `station_keeping.csv` per case, every row carrying drag and `(n_e, Te, Ti)`; `free_fall.csv` per free-fall case.

This is a research repository with a working physics model, not a product.

## Limitations and open items

Ordered by how much they could change the answer.

1. The collection law is extrapolated on most mission points. It is fitted on settled curves at three plasma rows ($r/\lambda_D$ 1.60–2.54, $\chi$ ≤ 380); 47–100 % of mission points lie outside, mostly in thinner plasma, and the points the 500 V cap binds float at 170–300 V. A +100 V point on the day and night curves would test the high-$\chi$ side directly.
2. The mission gun (1.5 mm gap) is measured in the vacuum gun only. Escape past the floating body is taken from the 4.7 mm thruster runs (96–99.3 % at 100–500 V).
3. CubeSat collection is a regime change. Committed collection runs span $r/\lambda_D \approx 2.5$–5.1, with $\alpha$ already falling from 0.70 to 0.56 across them; a CubeSat is tens of Debye lengths across, beyond the measured range, where OML does not apply.
4. Collection-curve numerical systematics (~±5 %). Settled closed-cylinder collection at 23 µs retired the old 800 ns ion-clock bias (and `25–400 mₑ` mass independence is verified to 0.48 % at 14 V), leaving smaller disclosed systematics: `0.5 vs 1.0 mm` cell resolution (~5–7 %, conservative), a 40 V sheath oscillation near $0.94 f_{pe}$ (~±3–5 % mass systematic), and boosted weak e–e collisions (~+2–4 %). Full gun-in-can floats remain 800 ns snapshots; gun thrust and escape settle on the electron clock.
5. No attitude control in this repository, yet the mission cases assume a held axial pose.
6. The solar-cycle result rests on wing collection measured in 3D at 14 and 40 V only, without a magnetic field or plasma flow. With insulated wings the craft still survives 1986–2025, but with about 10 % of power margin instead of a third.

## Repository map

| folder | what it is |
|---|---|
| [`concept/`](concept/README.md) | does the thruster work? PIC simulations and the bare-can orbits |
| [`spacecraft/`](spacecraft/README.md) | does a real craft survive? The winged cans: collection, ion drag, flights (current work) |
| `orbit_sims/`, `model/` | tools both use: the orbit propagator and the mission model |
| [`future_work/`](future_work/README.md) | plans not started |
| `paper/`, `research_notes/`, `lab_experiments/` | the paper, literature notes, the bench test |

| document | what it is |
|---|---|
| `paper/SCALING_LAWS.md` | the physics laws, measured constants, scaling to larger vehicles |
| `model/README.md` | the mission model: laws, per-point operating point, 500 V schedule, mission table |
| `spacecraft/flights/SOLAR_CYCLES.md` | the winged can flown through 1986–2025 on its own solar power |
| `spacecraft/flights/CAN_20x120.md` | the same flight with a bigger Ø20 × 120 mm can |
| `paper/NANONEWTON_THRUSTER_REVIEW.md` | the flight-proven sub-µN propulsion options, verified against primary sources |
| `future_work/README.md` | scope decision, deferred optimization work, open items |
| `concept/CATHODE_LAUNCH_PLAN.md` | the κ = 0.81 launch artifact, its confirmation from committed runs, and the κ = 1 mission recalibration |
| `concept/pic_sims/ladder/LADDER_SUMMARY.md` | stage-by-stage verdicts |
| `lab_experiments/electron_gun/` | the bench experiment, with caveats |
| `SETUP.md` | reproducing everything |

## Author

Ricardo Sebastian Casimiro - [ORCID 0009-0008-5188-1326](https://orcid.org/0009-0008-5188-1326)

## License

[MIT](LICENSE)

## Citing

If you use this work, please cite:

```bibtex
@software{casimiro2026electron,
  author    = {Casimiro, Ricardo Sebastian},
  title     = {Electron thruster for LEO drag compensation},
  version   = {1.2},
  year      = {2026},
  doi       = {10.5281/zenodo.22955751},
  url       = {https://github.com/stm32f303ret6/electron_thruster},
}
```

This DOI is for version 1.2 (25 September 2026).
To cite all versions, use the concept DOI [10.5281/zenodo.22115923](https://doi.org/10.5281/zenodo.22115923), which always resolves to the latest release.

## Acknowledgements

The PIC evidence was produced with [WarpX](https://blast-warpx.github.io) 26.05 (J.-L. Vay et al., *WarpX: An advanced Particle-In-Cell code*, [DOI:10.5281/zenodo.4571577](https://doi.org/10.5281/zenodo.4571577)), built on [AMReX](https://amrex-codes.github.io) (Zhang et al., JOSS 4(37), 1370, 2019).
Orbit propagation used [TudatPy](https://docs.tudat.space).

This research used the open-source particle-in-cell code WarpX. Primary WarpX contributors are with LBNL, LLNL, CEA-LIDYL, SLAC, DESY, CERN, Helion Energy, TAE Technologies, and Realta Fusion. We acknowledge all WarpX contributors.

## How to run

| tree | conda env |
|---|---|
| `orbit_sims/` | `tudat-sk` |
| `concept/pic_sims/` | `warpx-cpu-mpich-dev` |

```bash
# orbit demand
conda activate tudat-sk
cd orbit_sims && python3 run_station_keeping.py slender_can/500km_station_keeping_2024

# PIC evidence
conda activate warpx-cpu-mpich-dev
cd concept/pic_sims && python run_ladder.py --check --group all
```

Tests in the warpx env need `PYTHONNOUSERSITE=1`.
