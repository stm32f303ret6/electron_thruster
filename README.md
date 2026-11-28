# Electron thruster

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22115923.svg)](https://doi.org/10.5281/zenodo.22115923)

The idea is an electron thruster for LEO station keeping on small spacecraft.
It emits electrons from a cathode and lets the ionosphere return the current to the spacecraft body.

I validated the concept with full PIC simulations (WarpX) across an 11-stage ladder (9 RZ + 2 3D transverse-B), 8 parameter-only RZ thruster characterizations, and a 3-stage settled closed-cylinder current-collection calibration (`pic_sims/collection_model/`).
The simulations and coupled mission model demonstrate feasibility for chip-scale spacecraft: a 10 g slender body that re-enters in 118–243 days at 400–450 km (and 1.2–4.9 yr at 500–550 km) without propulsion holds 450–550 km in near-equatorial orbit with this thruster on 23–127 mW near solar maximum and 0.8–6.8 mW near solar minimum (and holds 400 km near solar minimum on 26 mW), producing nanonewtons of thrust and refueling from the ionosphere.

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

LEO drag at 400–550 km on a small spacecraft is nanonewtons, and at that scale the arithmetic changes: an electron beam needs 10–127 mW where an ion thruster would need ~1 mW. The power difference is negligible. What matters is that the electron version needs no tank, no neutralizer, no propellant, only two electrodes and an HV supply.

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
The [capstone simulation](pic_sims/ladder/capstone/2_chipsat_thruster) measures this directly: 98.4 % of beam electrons escape at the 200 V anchor ($\varphi$ = 17 V), and across the full [characterization campaign](pic_sims/characterization) the escape fraction $f_{\mathrm{esc}}$ stays at 96–99 %.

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

Beam-supply power is $P = VI$, with $V$ measured between body and cathode. Total spacecraft power also depends on emitter technology and converter efficiency.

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

Two constants describe every run across 100–350 V to ~1 %:

$$
F\,[\mathrm{nN}] = 3.2675 \cdot I\,[\mathrm{mA}] \cdot \sqrt{\mathrm{KE}\,[\mathrm{eV}]}
$$

$$
\mathrm{KE}\,[\mathrm{eV}] = 0.8063 \, (V - \varphi)\,[\mathrm{V}]
$$

| run | $\varphi$ | $f_{\mathrm{esc}}$ | $\eta$ | $v_e$ (m/s) |
|---|---|---|---|---|
| 200 V anchor | 17.0 V | 98.4 % | **0.73** | $7.2 \times 10^6$ |
| slender ($L/r = 6$), 350 V | 14.0 V | 99.1 % | **0.77** | $9.8 \times 10^6$ |
| squat, 100–350 V | 5.4–48.3 V | 96–99 % | 0.68–0.74 | $5.2$–$9.2 \times 10^6$ |

Divergence factor: 0.97 (measured thrust slope vs ideal).

### Reading these numbers

These numbers characterize the simulated design, not the concept.
Each traces to a design parameter (see the theory table above); moving the parameter moves the number.

For example, the fitted $\kappa \approx 0.81$ reflects where the simulated beam is born. It is launched 2 cells (0.3 mm) above the cathode, where a vacuum field solve puts the potential 19 % of V above the cathode, so every electron misses that part of the drop. In every run at this loading the missing energy is 17–18 % of V, whatever the float, plasma density or field; the beam's own space charge lowers it slightly, and at higher loading (the U-curve runs) the deficit shrinks to 12 %. Emission at cathode potential is expected to increase $\kappa$ toward the ideal limit of one. At the 200 V baseline, that limit would imply about 11 % more thrust at fixed current and floating potential, and $\eta \approx 0.90$ instead of 0.73. This is an expected improvement requiring direct PIC confirmation, not a correction applied to the results. All performance and mission estimates retain the existing calibration ([confirmation plan](future_work/CATHODE_LAUNCH_PLAN.md)).
Similarly, the slender body already shows $\varphi$ dropping from 17 V to 4.4 V by changing geometry alone.

Outside the measured envelope (other gun loadings, geometries, plasmas), new runs are needed; `model/README.md` is the only sanctioned extrapolation and labels its outputs estimates.

The simulations prescribe beam current; $\eta$ characterizes conversion of beam-supply power into jet power.

## Does it cancel drag?

Yes, from 450 km up near solar maximum (and from 400 km up near solar minimum), and the smaller the spacecraft the more it matters.
Without the thruster, a 10 g chip-scale body in near-equatorial orbit re-enters from 400 km in 118 days, from 450 km in 243 days, from 500 km in 1.2 years, and from 550 km in 4.9 years near solar maximum.
With it, the same body holds 450–550 km all year on 23–127 mW near solar maximum (≤2 m dip at 500–550 km; 562 m peak storm dip at 450 km under a 350 V cap) and holds 400–550 km on 0.8–26 mW near solar minimum.

Mission body and orbit:

- test body: a Ø10 mm × 30 mm approximation of the 30.5 mm slender PIC body (`orbit_sims/validation_cases/slender_can/`), with its return-current law calibrated to the settled 23 µs closed-cylinder sweep ([`pic_sims/collection_model/slender_curve/`](pic_sims/collection_model/slender_curve/README.md), $\alpha = 0.704$, $\beta A = 8.91\ \text{cm}^2$); 10 g, Cd = 2.2, flown **axial only**: drag always faces the end cap ($\pi r^2$), with free-molecular grazing shear on the parallel side wall (+37 %)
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

In flight the voltage can follow the drag. For every 5-minute point along the orbit, the model (`model/README.md` §3 and §4) picks the supply voltage that cancels that point's drag for the least beam power, with the floating potential solved from the plasma the orbit sees at that moment.
The max dip replays the same year with thrust capped at what the thruster delivers at 350 V (`model/altitude_hold.py`): whenever the craft falls behind it fires at full capability to climb back.

| altitude | mean power, 2024 | worst 5 min, 2024 | points above 350 V | float, median / 99th | max dip @ 350 V | mean power, 2019 |
|---|---|---|---|---|---|---|
| 400 km | 333 mW | 1.79 W | 65.5 % | 61.5 / 292 V | not held | 26.3 mW |
| 450 km | 127 mW | 597 mW | 14.7 % | 33.6 / 190 V | 562 m | 6.8 mW |
| 500 km | 53 mW | 260 mW | 2.7 % | 24.9 / 132 V | 2 m | 2.2 mW |
| 550 km | 23 mW | 136 mW | 0.5 % | 19.7 / 91 V | 1 m | 0.84 mW |

No voltage and no float value is a design limit in this model. The float costs drive voltage through KE = κ(V − φ), so a high float on a thin night-side plasma means more supply voltage and more power at that point, and every point of both years has an operating point. What 350 V marks is the end of the simulated envelope: above it the gun laws are extrapolated, and above a float of about 100 V no committed run has equilibrated. Neutral and plasma density fall together at night, so the demand drops where collection is weakest. Collection is now calibrated on **settled 23 µs closed-cylinder runs** (`pic_sims/collection_model/slender_curve/`, $\chi = 39\text{--}352$), retiring the old 800 ns ion-clock collection bias; the main remaining extrapolation on the collection side is plasma density below ~0.7× the PIC row (flagged per row; the one off-density PIC run found the law conservative).

### Power demand

Power is the thruster's interface to the spacecraft: 23–127 mW at 450–550 km near solar maximum, 0.8–26 mW at 400–550 km near minimum.
Where that power comes from is mission design, not part of the thruster, same as the cathode technology.
As a worked example, body-mounted cells on the slender can (30 % efficient, a third of the skin, 25 % illumination) supply about 37 mW orbit-averaged. Within that budget the orbit holds at 550 km near solar maximum (576 m peak dip) and at every altitude, 400 km included, near solar minimum (≤ 84 m dip); at 450–500 km near solar maximum the 53–127 mW demand exceeds it (`model/results/ALTITUDE_HOLD.md`).

### 400 km note

Near solar minimum 400 km is held for 26 mW (1 m dip @ 350 V). Near solar maximum it is not held inside the simulated 350 V envelope: the 42.4 nN mean drag approaches the 43.3 nN simulated at 350 V (119 % duty under the settled collection law), and 66 % of the year needs voltages above 350 V. At 450 km near solar maximum, mean drag drops to 20.0 nN (60 % duty @ 350 V) and the orbit holds all year within 562 m.

## Does it scale to cubesats?

The feasibility condition is scale-free: drag grows with the drag area, collection and body-mounted power grow with the skin area, and size cancels.
What remains is the shape, and a 3U flown end-on has the slender can's shape ratio.
Bigger bodies need proportionally more current and power (at 100 V nominal drive from `model/scale_analysis.py`):

| altitude | 3U power, 2024 (solar max) | 3U power, 2019 (solar min, scaled) | 3U margin vs body-mounted cells, 2024 |
|---|---|---|---|
| 450 km | ~8.8 W | ~0.6 W | 0.5× |
| 500 km | ~4.3 W | ~0.2 W | 1.1× |
| 550 km | ~2.2 W | ~90 mW | 2.2× |

That is the watt class where electrospray and FEEP already fly, and above 500 km a 3U's free-fall sink rate is already tens of metres per day.
For a cubesat this is a propellantless option for altitude control; for a chip-scale body it decides whether the mission survives.
Mass never enters the thrust demand, only how fast a craft sinks while thrust falls short: at 500 km a 4 kg 3U sinks ~49 m/day with the thruster off, the 10 g slender can ~154 m/day.

These are estimates from an extrapolated collection law, not measurements, and the extrapolation crosses a regime boundary (limitation 2 below): a thin-sheath estimate puts the 3U float near 59 V at 500 km and 32 V at 550 km near solar maximum.
Details: `paper/SCALING_LAWS.md` §8c and `model/results/SCALE_ANALYSIS.md`.

## Simulations

Two simulation trees, one direction of flow:

- `orbit_sims/` computes what the mission demands (drag, plasma conditions), grouped by geometry under `validation_cases/<geometry>/`.
- `pic_sims/` answers whether the device delivers it (full PIC, WarpX): `ladder/` validates every distinct physics mechanism against theory (RZ capstone + 3D transverse-B branch); `characterization/` runs the exact ladder capstone code with parameter changes only; `collection_model/` calibrates the settled closed-cylinder return-current law (mass-independence proof + 3-point slender bias sweep).

![Ladder and characterization](paper/imgs/ladder_characterization.png)

### PIC simulations: the ladder

The ladder builds from a vacuum electron gun up to the full floating thruster (RZ capstone) and the 3D transverse-field branch (`ladder/magnetized_3d/`).
Each stage is self-contained and gates one piece of physics against theory or a disclosed anchor.

| # | stage | validates | result |
|---|---|---|---|
| 1 | [`emitter.negative_cathode`](pic_sims/ladder/electron_gun/1_negative_cathode) | negative cathode emits and accelerates electrons toward a grounded body | 35 µV error on 100 V |
| 2 | [`emitter.holed_anode`](pic_sims/ladder/electron_gun/2_electron_gun) | aperture controls transmission | transmitted fraction 0.97, 0.90, 1.00 as predicted |
| 3 | [`emitter.voltage_bracket`](pic_sims/ladder/electron_gun/3_voltage_bracket) | transmission is voltage-independent | 0.006 pp spread over 200–300 V |
| 4 | [`collector.thermal`](pic_sims/ladder/current_collection/1_thermal) | PIC thermal current vs theory | within 1 % |
| 5 | [`collector.biased_3v`](pic_sims/ladder/current_collection/2_biased_3v) | OML collection at +3 V bias | 0.85 of ceiling (Laframboise) |
| 6 | [`collector.biased_10v`](pic_sims/ladder/current_collection/3_biased_10v) | larger sheath collects more current | 0.81 of ceiling, sheath 4.1 → 6.9 mm |
| 7 | [`collector.floating`](pic_sims/ladder/current_collection/4_floating) | unbiased body floats to theory | −0.251 V, inside two-model bracket |
| 8 | [`capstone.two_node_laplace`](pic_sims/ladder/capstone/1_two_node_laplace) | two potentials on one conductor | exact Laplace, 0.0 V violation |
| 9 | [`capstone.floating_body`](pic_sims/ladder/capstone/2_chipsat_thruster) | **RZ thruster concept demonstration (200 V anchor)** | φ = 17.0 V, $f_{\mathrm{esc}}$ = 98.4 %, **F = 13.65 nN** |
| 10 | [`1_boris_numerics`](pic_sims/ladder/magnetized_3d/1_boris_numerics) | 3D Boris gyration & E×B drift vs closed forms | $\omega$ to $3\times 10^{-4}$, $r_g$ and $v_d$ exact |
| 11 | [`2_transverse_thruster`](pic_sims/ladder/magnetized_3d/2_transverse_thruster) | **3D transverse B ⊥ beam (0 / 30 / 300 µT)** | settled 6 µs 1× null ($\Delta F$ −0.8 %, $\Delta\varphi$ +2.6 V); 10× chokes |

Full digest with every gate: [`pic_sims/ladder/LADDER_SUMMARY.md`](pic_sims/ladder/LADDER_SUMMARY.md).

### PIC simulations: parameter-only characterization

Eight RZ spokes off the 200 V capstone anchor. Every spoke executes [`ladder/capstone/2_chipsat_thruster`](pic_sims/ladder/capstone/2_chipsat_thruster) verbatim with only `config.yaml` and `acceptance.yaml` changed — zero private physics code (enforced by tests). All eight PASS their gates.

| spoke | parameter changed | $\varphi$ | $F$ | $f_{\mathrm{esc}}$ | KE (eV) | note |
|---|---|---|---|---|---|---|
| [`low_power`](pic_sims/characterization/low_power) | 100 V | 5.4 V | 3.42 nN | 96.12 % | 77.2 | |
| [`high_thrust`](pic_sims/characterization/high_thrust) | 300 V | 36.3 V | **30.13 nN** | 98.99 % | 210.1 | |
| [`350V_400km`](pic_sims/characterization/350V_400km) | 350 V | 48.3 V | **40.48 nN** | 99.11 % | 239.0 | 14 % voltage loss from body potential at 800 ns, still rising |
| [`350V_400km_slender`](pic_sims/characterization/350V_400km_slender) | 350 V + slender body | 14.0 V | **43.33 nN** | 99.14 % | 272.7 | voltage × geometry compose |
| [`slender_body`](pic_sims/characterization/slender_body) | L/r = 6 body | 4.4 V | 14.22 nN | 98.42 % | 159.7 | |
| [`thin_plasma`](pic_sims/characterization/thin_plasma) | density n₀/3 | 42.5 V | 12.39 nN | 99.13 % | 122.0 | settled at 2.4 µs; law conservative along density |
| [`magnetized_1x`](pic_sims/characterization/magnetized_1x) | axial B = 30 µT (1× LEO) | 17.2 V | 13.64 nN | 98.44 % | 147.3 | null: anchor unchanged |
| [`magnetized_10x`](pic_sims/characterization/magnetized_10x) | axial B = 300 µT | +33 V | −11 % | 98.32 % | 115.9 | collection tax from B field |

Details: [`pic_sims/characterization/README.md`](pic_sims/characterization/README.md).

### PIC simulations: the transverse field (3D ladder branch)

The RZ decks can only hold an axial field, so the flight orientation, B
perpendicular to the beam, lives inside the ladder as a Cartesian 3D branch
([`pic_sims/ladder/magnetized_3d/`](pic_sims/ladder/magnetized_3d/)): the same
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
[`pic_sims/ladder/magnetized_3d/2_transverse_thruster/`](pic_sims/ladder/magnetized_3d/2_transverse_thruster/).

### PIC simulations: settled current-collection calibration (`collection_model/`)

The full gun-in-can runs settle thrust, beam optics, and escape (`96–99 %`) on the electron timescale (~100–200 ns), whereas the surrounding ion sheath settles on the much slower ion clock. [`pic_sims/collection_model/`](pic_sims/collection_model/README.md) isolates the outer closed slender cylinder (`Ø10 × 30.5 mm`, $L/r = 6.1$) in supply-sized open domains (no reservoir, empty start, midplane mirror, energy-corrected weak e–e collisions at $\nu_{ee} \approx 10^6\ \text{s}^{-1}$, settled over 23 µs):

| stage | what it tests | result |
|---|---|---|
| [`fixed_bias_can`](pic_sims/collection_model/fixed_bias_can/README.md) | closed-cylinder RZ deck (`+14 V, 25 mₑ` anchor) | **PASS** — $0.3852 \pm 0.0006\ \mathrm{mA}$, $S = 0.217$ |
| [`ion_mass_equivalence`](pic_sims/collection_model/ion_mass_equivalence/README.md) | parameter-only: `25 / 100 / 400 mₑ` at `+14 V` | **PASS** — **0.48 %** max spread (`joint_d0306b04`) |
| [`slender_curve`](pic_sims/collection_model/slender_curve/README.md) | parameter-only: `+4.4 / +14 / +40 V` at `25 mₑ` | **PASS** — `0.1758 / 0.3852 / 0.8186 mA` → $\alpha = 0.704$, $\beta A = 8.91\ \mathrm{cm}^2$ ($\le 1.2\,\%$ resid.) |

### Numerical convergence (200 V anchor)

| axis | change | effect |
|---|---|---|
| particle count | ppc 16 → 32 | ≤ 0.05 % - **closed** |
| grid | dx 0.15 → 0.10 mm | F +4.0 %, KE +7.4 %, φ −1.8 % - **leading uncertainty, conservative in sign** |

### Orbit simulations

- TudatPy propagation with NRLMSISE-00 drag (real F10.7/Ap) and IRI-2020 plasma along the orbit.
- Station keeping: drag is cancelled exactly, so the per-row drag force is the thrust demand.
- Free fall: the same orbit with the thruster off, until re-entry (120 km) or 5 years.
- Geometry-grouped cases under `orbit_sims/validation_cases/slender_can/`: the bare 10 g slender can (no deployed solar wings) flown **axial only** (end-cap ram + parallel-wall grazing shear) across **4 altitudes (`400, 450, 500, 550 km`) × 2 modes (`station_keeping`, `free_fall`) × 2 solar epochs (`2024` max, `2019` min) = 16 cases** in near-equatorial (0.5°) orbit.
- Deliverables: `station_keeping.csv` per case, every row carrying drag and `(n_e, Te, Ti)`; `free_fall.csv` per free-fall case.

This is a research repository with a working physics model, not a product.

## Limitations and open items

Ordered by how much they could change the answer.

1. Only one plasma density measured for the settled collection curve. Every committed collection point uses the same dayside row; the density axis is theory-only (`thin_plasma` at $n_0/3$ in the gun-in-can deck found the law conservative).
2. CubeSat collection is a regime change. Committed runs sit at $r/\lambda_D \approx 2.5$ (orbit-motion-limited); a CubeSat is tens of Debye lengths across, where OML does not apply.
3. Collection-curve numerical systematics (~±5 %). Settled closed-cylinder collection at 23 µs retired the old 800 ns ion-clock bias (and `25–400 mₑ` mass independence is verified to 0.48 % at 14 V), leaving smaller disclosed systematics: `0.5 vs 1.0 mm` cell resolution (~5–7 %, conservative), a 40 V sheath oscillation near $0.94 f_{pe}$ (~±3–5 % mass systematic), and boosted weak e–e collisions (~+2–4 %). Full gun-in-can floats remain 800 ns snapshots; gun thrust and escape settle on the electron clock.
4. No attitude control in this repository, yet the mission cases assume a held axial pose.

## Repository map

| document | what it is |
|---|---|
| `paper/SCALING_LAWS.md` | the physics laws, measured constants, scaling to larger vehicles |
| `model/README.md` | the executable model, per-row operating point, mission table |
| `paper/NANONEWTON_THRUSTER_REVIEW.md` | the flight-proven sub-µN propulsion options, verified against primary sources |
| `future_work/README.md` | scope decision, deferred optimization work, open items |
| `pic_sims/ladder/LADDER_SUMMARY.md` | stage-by-stage verdicts |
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
| `pic_sims/` | `warpx-cpu-mpich-dev` |

```bash
# orbit demand
conda activate tudat-sk
cd orbit_sims && python3 run_station_keeping.py slender_can/500km_station_keeping_2024

# PIC evidence
conda activate warpx-cpu-mpich-dev
cd pic_sims && python run_ladder.py --check --group all
```

Tests in the warpx env need `PYTHONNOUSERSITE=1`.
