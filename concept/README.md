# Concept: does the thruster work?

The evidence that a body which emits electrons and collects them back from the ionosphere makes thrust, and that this
thrust cancels the drag of a bare can without wings. The chipsat simulated here is the validation of the concept. The
winged can in [`../spacecraft/`](../spacecraft/README.md) shows what the concept could do; it is not a full mission analysis.

| Folder or file | What it is |
|---|---|
| [`ladder/`](ladder/README.md) | 11 simulations that check each piece of physics against theory, up to the thrust of the whole chipsat |
| [`collection_model/`](collection_model/README.md) | the current a bare can collects, for several sizes and plasmas |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | the rules every simulation stage follows; `run_ladder.py` runs and checks them |

- The collection curves of the Ø10 × 90, Ø15 × 90 and Ø20 × 120 mm cans are here because those runs have no wings. The
  spacecraft studies read them.
- Nothing in this folder may depend on `spacecraft/`.
- The earlier gun, with 4.7 mm between cathode and lid, and everything simulated with it are at the git tag
  `old-gun-4.7mm`. The thruster's gun now has a 1.5 mm gap.
- This folder was called `pic_sims/` until 2026-12-12, and some comments in the code still use that name.

The results follow: [how it works](#how-it-works) · [theory](#theory) ·
[measured numbers](#measured-numbers) · [drag](#does-it-cancel-drag) · [CubeSats](#does-it-scale-to-cubesats) ·
[all simulations](#simulations) · [limitations](#limitations-and-open-items)

## Summary

I validated the concept with PIC simulations (WarpX): an 11-stage ladder (9 RZ + 2 in 3D with a magnetic field across the beam), which ends with the thrust of a whole chipsat, and an 8-stage calibration of the current a can collects, on three cylinder sizes and three plasma states (`concept/collection_model/`).

**The chipsat makes 15.73 nN at 200 V and 0.342 mA, 0.6 % below $F = \sqrt{2m_e/e}\; I\sqrt{V-\varphi}$, and 99.996 % of its beam escapes.** The small deficit is the sideways spread of the beam, which depends on how the gun is built, not on the concept. The flight estimates therefore use the equation as it is.

With that equation, the mission model shows that a 10 g slender body, which re-enters in 118–243 days at 400–450 km (and 1.2–4.9 yr at 500–550 km) without propulsion, holds 400–550 km in near-equatorial orbit on 15–236 mW near solar maximum and 0.44–18 mW near solar minimum (within 3 m of altitude, with the supply at or below 500 V).

The long version of the [paper](../paper/main.tex), with the CubeSat scaling and the earlier gun's runs, is in git history at commit `6af0807`.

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

![Concept, step by step](../paper/imgs/concept_steps_mpl.png)

### How does the current return?

The escaping beam leaves the spacecraft positively charged.
That positive potential attracts electrons from the ambient ionospheric plasma onto the spacecraft's outer surface.
Collection grows until it exactly balances the emitted beam current, at which point the body floats at a steady potential φ.

No wire, no neutralizer, no propellant exchange: the ionosphere closes the circuit.
The floating potential φ reduces the voltage available to the escaping beam by the fraction $\varphi/V$.

### Why doesn't the beam come back?

The body charges positive, so why does it not recapture its own beam?
Energy asymmetry: the beam electrons leave with $V-\varphi$, 189 eV in the chipsat run, while the body is only 11.5 V positive.
They are too fast to recapture.
The ambient ionospheric electrons are thermal (~0.1 eV), so the same float potential easily collects them.

This asymmetry makes the circuit work: slow electrons get captured, fast electrons escape.
The [chipsat simulation](ladder/capstone/2_emission/README.md) measures this directly: 99.996 % of the beam electrons escape, and none returns to the body or to the cathode.

### Does the returning current cancel the thrust?

The collected electrons do land on the spacecraft and deposit momentum, so the question is quantitative, and the simulations measure it.
The per-step ledger separates the beam's reaction thrust $F_{\mathrm{beam}}$ from the net momentum deposited by everything landing on the craft ($F_{\mathrm{net}}$). In the chipsat run the measured ratio is 2 % ($|F_{\mathrm{net}}|/F_{\mathrm{beam}}$ = 0.020).
There is also a physics ceiling. At current balance the arriving electrons carry only ~$e\varphi$ of energy against the beam's exhaust energy, so even if every collected electron arrived directly astern the cancellation could not exceed $\sqrt{\varphi/\mathrm{KE}} \approx 25\,\%$. Isotropic arrival, the objection's own premise, brings it down to the measured percent level.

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
| $\kappa$ | exhaust energy over the drop, $\mathrm{KE}/[e(V-\varphi)]$ | where the electrons start; emission at cathode potential gives $\kappa = 1$ |
| $\varphi$ | float potential | collecting area, body shape, plasma density |
| $\varphi/V$ | fractional voltage loss from the floating potential | fraction of supply voltage spent overcoming the body's positive potential |
| $f_{\mathrm{esc}}$ | beam fraction that clears the body | exit-aperture geometry |

### Control

1. The device can estimate its thrust from electrical measurements: current, supply voltage and body potential relative to the plasma, with calibrated escape and divergence corrections.
   No in-flight thrust stand is needed.
2. Feedback adjusts voltage to track the thrust command using measured current and floating potential. No explicit ionosphere model or lookup table is needed.
   Density, temperature and day/night changes enter through those signals ([adaptive controller](../docs/plans/README.md#the-adaptive-controller-distilled-from-the-2026-08-08-control-review)).

This control principle is suitable for a microcontroller such as an STM32; flight implementation still requires current and plasma-potential sensing and calibration of the thrust estimate.

## Measured numbers

One run of the whole thruster puts numbers to the symbols: the chipsat, Ø10 × 30.5 mm, 1.5 mm gun gap, 200 V and 0.342 mA, in the dayside ionosphere of the ladder ([`capstone.emission`](ladder/capstone/2_emission/README.md)).

| | simulation | ideal relation |
|---|---|---|
| thrust | **15.73 nN** | 15.83 nN |
| beam that escapes, $f_{\mathrm{esc}}$ | 99.996 % | 100 % |
| exhaust energy | 189.2 eV | 188.5 eV |
| efficiency $\eta$ | 0.95 | 0.94 |
| thrust per beam power | 0.230 µN/W | 0.231 µN/W |

### Reading these numbers

- **The body is held at +11.5 V**, where it collects the beam's current. Thrust settles in nanoseconds and the plasma sheath in microseconds, so the two are simulated separately. The collection runs give the voltage, and a 3D run with the body free to charge confirms the method ([why the halves can be separated](ladder/capstone/2_emission/README.md#why-the-halves-can-be-separated)).
- **The electrons start with 39.1 eV.** They are introduced two cells (0.3 mm) above the cathode and would otherwise miss the first part of the voltage. With that energy they behave as if emitted from rest at the cathode, which gives $\kappa = 1$. The gun itself also carries its full current when the electrons start almost at rest ([`emitter.short_gap`](ladder/electron_gun/3_short_gap/README.md)).
- **The ratio 0.994 belongs to this gun at this current.** A beam spreads more when the gun is driven harder. Two further runs, at 2.6 mA and 261 V and at the gun's limit of 10.8 mA and 500 V, gave 0.974 and 0.940. This depends on the gun's optics, which have not been optimized, so the flight model keeps the ideal relation.
- The earlier thruster with the 4.7 mm gap gave 13.65 nN at 200 V, with an exhaust energy of only $0.81\,(V-\varphi)$. That loss came from the start position of the simulated electrons, not from the device.

Beam current is prescribed; $\eta$ is the conversion of beam-supply power into jet power.

## Does it cancel drag?

Yes, at 400–550 km near both solar maximum and solar minimum, and the smaller the spacecraft the more it matters.
Without the thruster, a 10 g chip-scale body in near-equatorial orbit re-enters from 400 km in 118 days, from 450 km in 243 days, from 500 km in 1.2 years, and from 550 km in 4.9 years near solar maximum.
With it, the same body holds 400–550 km all year on 15–236 mW near solar maximum and 0.44–18 mW near solar minimum, within 3 m of altitude with the supply at or below 500 V.
These mission figures come from [`model/simple_model.py`](../model/README.md). They take a cathode emitting at cathode potential (κ = 1, [Reading these numbers](#reading-these-numbers)), all of the beam escaping (the PIC run measures 99.996 %), and the 1.5 mm gun of [`emitter.short_gap`](ladder/electron_gun/3_short_gap/README.md).

Mission body and orbit:

- test body: a Ø10 mm × 30 mm approximation of the 30.5 mm slender PIC body (`slender_can` in `orbit_sims/`); 10 g, Cd = 2.2, flown **axial only**: drag always faces the end cap ($\pi r^2$), with free-molecular grazing shear on the parallel side wall (+37 %)
- return-current law: $I = \beta A\, j_{th}(1+\chi)^{\alpha}$ with $\alpha$ depending on $r/\lambda_D$ ($\alpha = 0.7375\,(\max(r/\lambda_D, 1.60)/2)^{-0.2195}$, $\beta A = 9.237\ \text{cm}^2$), fitted on the settled 23 µs closed-cylinder curves at the 450 km day and night plasma ([`slender_450km_day_curve`](collection_model/slender_450km_day_curve/README.md), [`slender_450km_night_curve`](collection_model/slender_450km_night_curve/README.md)) and tested on the held-out [`slender_curve`](collection_model/slender_curve/README.md) (within 2.8 %)
- thrust and gun: $F = C\, I \sqrt{V-\varphi}$ with $C = \sqrt{2m_e/e}$; supply 30–500 V; current up to $9.692\cdot10^{-4}\,V^{1.5}$ mA, the limit of the 1.5 mm gun, simulated in vacuum at 30 and 500 V
- orbit: circular near-equatorial (0.5°) at **400, 450, 500, 550 km** — the most favorable orbit for an electron thruster (densest equatorial ionosphere → ~3× lower floating potential than polar SSO, and weakest geomagnetic field ~30 µT matching the 3D transverse-B PIC validation)
- solar activity: a year near solar maximum (2024) and a year near minimum (2019), NRLMSISE-00 with real F10.7/Ap, IRI-2020 plasma along the orbit
- two modes: station keeping (drag cancelled, so drag = thrust demand) and free fall (thruster off, until re-entry at 120 km or 5 years)

![Free fall vs station keeping, and the power to hold altitude](../paper/imgs/missions.png)

### Without the thruster

| altitude | drag mean, 2024 | drag mean, 2019 | free fall 10 g, 2024 | free fall 10 g, 2019 |
|---|---|---|---|---|
| 400 km | 42.4 nN | 4.8 nN | **118 days** | 1.6 yr |
| 450 km | 20.0 nN | 1.6 nN | **243 days** | 3.5 yr |
| 500 km | 9.8 nN | 0.59 nN | **1.2 yr** | 4.9 yr |
| 550 km | 5.0 nN | 0.24 nN | **4.9 yr** | > 5 yr (−41 km) |

Solar activity moves drag ~10–20× across the cycle.

### With the thruster: voltage-following mode

In flight the voltage can follow the drag. For every 5-minute point along the orbit, the model ([`model/`](../model/README.md)) picks the operating point that delivers the thrust for the least beam power: supply 30–500 V, current under the gun's ceiling, and the floating potential solved from the plasma the orbit sees at that moment.
The thrust follows the drag, except where the drag is more than 500 V can deliver at that point. There the thrust is clipped and the missing impulse is added to the rest of the same orbit, in proportion to each point's spare thrust. The max dip is the altitude drift this leaves.

| altitude | mean power, 2024 | worst 5 min, 2024 | points clipped at 500 V | float, median / 99th | max dip | mean power, 2019 |
|---|---|---|---|---|---|---|
| 400 km | 236 mW | 912 mW | 0.57 % | 65 / 200 V | 3.0 m | 17.6 mW |
| 450 km | 85.6 mW | 393 mW | 0.03 % | 39 / 113 V | 0.4 m | 4.5 mW |
| 500 km | 34.5 mW | 188 mW | < 0.01 % | 26 / 80 V | < 0.1 m | 1.3 mW |
| 550 km | 15.1 mW | 93 mW | 0 | 19 / 57 V | 0 | 0.44 mW |

No orbit ends short of its impulse. Matching drag at every point with the voltage free would need more than 500 V on 1.8 % of the points at 400 km near maximum (3.9 % near minimum) and on fewer above, because a thin night-side plasma raises the float the body needs to collect its return current. 500 V is the highest voltage at which the gun was simulated, not a physical limit. Neutral and plasma density fall together at night, so the demand drops where collection is weakest. Collection is calibrated on **settled 23 µs closed-cylinder runs** ($\chi$ 30–380, $r/\lambda_D$ 1.60–2.54). Most points lie outside that range (47–94 % near maximum, 80–100 % near minimum), mostly in thinner plasma, where $\alpha$ is held at its night value; the measured trend says it keeps rising there, so holding it is the conservative side. The points the 500 V cap binds float at 170–300 V (median), far beyond the calibrated $\chi$. Full table: [`model/results/SUMMARY.md`](../model/results/SUMMARY.md).

### Power demand

Power is the thruster's interface to the spacecraft: 15–236 mW at 400–550 km near solar maximum, 0.44–18 mW near minimum.
Where that power comes from is mission design, not part of the thruster, same as the cathode technology.
As a worked example, body-mounted cells on the slender can (30 % efficient, a third of the skin, 25 % illumination) supply about 37 mW orbit-averaged. On the year mean that covers 500–550 km near solar maximum (34.5 and 15.1 mW) and every altitude near solar minimum; 400–450 km near maximum need 86–236 mW. These are means: riding through the peaks within that budget needs storage or a power-capped schedule, which `simple_model.py` does not model.

### 400 km note

Near solar minimum 400 km is held for 17.6 mW (0.2 m dip). Near solar maximum the mean drag is 42.4 nN and storm peaks reach 119 nN, while 500 V delivers 152 nN on the median point, so storms no longer outrun the gun. The limit at 500 V is set by collection, not by the gun's current ceiling. The schedule clips 0.57 % of the points and the altitude swings by up to 3.0 m within an orbit, at 236 mW mean and 912 mW peak. At 450 km near solar maximum the mean drag drops to 20.0 nN and the altitude moves by under half a metre.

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

- `orbit_sims/` computes what the mission demands (drag, plasma conditions), with one held orbit per altitude and year in `orbit_sims/validation_cases/held/` and free falls in `orbit_sims/validation_cases/<craft>/`.
- `concept/` answers whether the device delivers it (full PIC, WarpX): `ladder/` validates every distinct physics mechanism against theory (RZ capstone + 3D transverse-B branch); `collection_model/` calibrates the settled closed-cylinder return-current law (mass-independence proof + 3-point bias sweeps on Ø10, Ø15 and Ø20 mm cylinders).

![The simulation ladder](../paper/imgs/ladder.png)

### PIC simulations: the ladder

The ladder builds from a vacuum electron gun up to the whole chipsat thruster (RZ capstone) and the 3D transverse-field branch (`ladder/magnetized_3d/`).
Each stage is self-contained and gates one piece of physics against theory or a disclosed anchor.

| # | stage | validates | result |
|---|---|---|---|
| 1 | [`emitter.negative_cathode`](ladder/electron_gun/1_negative_cathode) | negative cathode emits and accelerates electrons toward a grounded body | 35 µV error on 100 V |
| 2 | [`emitter.holed_anode`](ladder/electron_gun/2_electron_gun) | aperture controls transmission | transmitted fraction 0.97, 0.90, 1.00 as predicted |
| 3 | [`emitter.short_gap`](ladder/electron_gun/3_short_gap) | the thruster's 1.5 mm gun at its current limit | 100.0 % gets through at 30 and 500 V, nothing returns |
| 4 | [`collector.thermal`](ladder/current_collection/1_thermal) | PIC thermal current vs theory | within 1 % |
| 5 | [`collector.biased_3v`](ladder/current_collection/2_biased_3v) | OML collection at +3 V bias | 0.85 of ceiling (Laframboise) |
| 6 | [`collector.biased_10v`](ladder/current_collection/3_biased_10v) | larger sheath collects more current | 0.81 of ceiling, sheath 4.1 → 6.9 mm |
| 7 | [`collector.floating`](ladder/current_collection/4_floating) | unbiased body floats to theory | −0.251 V, inside two-model bracket |
| 8 | [`capstone.two_node_laplace`](ladder/capstone/1_two_node_laplace) | two potentials on one conductor | exact Laplace, 0.0 V violation |
| 9 | [`capstone.emission`](ladder/capstone/2_emission) | **the whole chipsat against the thrust equation** | **F = 15.73 nN** at 200 V, 0.6 % below the equation |
| 10 | [`1_boris_numerics`](ladder/magnetized_3d/1_boris_numerics) | 3D Boris gyration & E×B drift vs closed forms | $\omega$ to $3\times 10^{-4}$, $r_g$ and $v_d$ exact |
| 11 | [`2_transverse_thruster`](ladder/magnetized_3d/2_transverse_thruster) | **3D transverse B ⊥ beam (0 / 30 / 300 µT)** | settled 6 µs 1× null ($\Delta F$ −0.8 %, $\Delta\varphi$ +2.6 V); 10× chokes |

Full digest with every gate: [`concept/ladder/LADDER_SUMMARY.md`](ladder/LADDER_SUMMARY.md).

### PIC simulations: the transverse field (3D ladder branch)

The RZ decks can only hold an axial field, so the flight orientation, B
perpendicular to the beam, lives inside the ladder as a Cartesian 3D branch
([`concept/ladder/magnetized_3d/`](ladder/magnetized_3d/)): the same
body resolved at 1 mm cells in a ±60 mm box, the escaped beam prescribed at
the lid with the exhaust energy of the earlier 200 V thruster (4.7 mm gap, 13.65 nN), and a thrust ledger that adds the
Lorentz force on every particle in flight (the exit flux alone under-reads
the emission reaction once the beam curls).

| run | B | settled $\varphi$ | $F$ | $f_{\mathrm{esc}}$ | outcome |
|---|---|---|---|---|---|
| control (3D, 6 µs) | 0 | 26.8 V | 13.91 nN | 99.8 % | within 2 % of the earlier RZ thruster |
| flight strength | 30 µT ⊥ | 29.4 V | 13.81 nN | 99.8 % | null: ΔF −0.8 %, Δφ +2.6 V |
| 10× flight | 300 µT ⊥ | no equilibrium | - | 98 % until abort | chokes through the 150 V ceiling |

Three results. The flight-orientation field leaves the operating point
alone: thrust and escape nearly unchanged, a 2.6 V increase in floating potential, about 1 % of the
200 V drive. At 10× the return circuit cannot close and the device must fire
along the field: in the earlier RZ runs a field along the beam changed nothing at 30 µT, and cost 33 V of
float and 11 % of the thrust at 300 µT. And the float needs about 5 µs to settle, while the thrust
moves under 2 % after the first nanoseconds.
Pre-registrations, gates and evidence:
[`concept/ladder/magnetized_3d/2_transverse_thruster/`](ladder/magnetized_3d/2_transverse_thruster/).

### PIC simulations: settled current-collection calibration (`collection_model/`)

The thrust settles on the electron timescale (nanoseconds), the surrounding sheath on the much slower ion clock (microseconds). [`concept/collection_model/`](collection_model/README.md) isolates the outer closed slender cylinder (`Ø10 × 30.5 mm`, $L/r = 6.1$) in supply-sized open domains (no reservoir, empty start, midplane mirror, energy-corrected weak e–e collisions at $\nu_{ee} \approx 10^6\ \text{s}^{-1}$, settled over 23 µs):

| stage | what it tests | result |
|---|---|---|
| [`fixed_bias_can`](collection_model/fixed_bias_can/README.md) | closed-cylinder RZ deck (`+14 V, 25 mₑ` anchor) | **PASS** — $0.3852 \pm 0.0006\ \mathrm{mA}$, $S = 0.217$ |
| [`ion_mass_equivalence`](collection_model/ion_mass_equivalence/README.md) | parameter-only: `25 / 100 / 400 mₑ` at `+14 V` | **PASS** — **0.48 %** max spread (`joint_d0306b04`) |
| [`slender_curve`](collection_model/slender_curve/README.md) | parameter-only: `+4.4 / +14 / +40 V` at `25 mₑ` | **PASS** — `0.1758 / 0.3852 / 0.8186 mA` → $\alpha = 0.704$, $\beta A = 8.91\ \mathrm{cm}^2$ ($\le 1.2\,\%$ resid.); held-out test of the mission law |
| [`slender_450km_day_curve`](collection_model/slender_450km_day_curve/README.md) | parameter-only: same biases, 450 km 2024 day median plasma ($r/\lambda_D = 2.12$) | **PASS** — `0.1674 / 0.3719 / 0.8229 mA` → $\alpha = 0.731$, $\beta A = 9.14\ \mathrm{cm}^2$; fits the mission law |
| [`slender_450km_night_curve`](collection_model/slender_450km_night_curve/README.md) | parameter-only: same biases, 450 km 2024 night median plasma ($r/\lambda_D = 1.60$) | **PASS** — `0.0885 / 0.2075 / 0.4797 mA` → $\alpha = 0.773$, $\beta A = 9.34\ \mathrm{cm}^2$; fits the mission law |
| [`can_10x90_curve`](collection_model/can_10x90_curve/README.md) | parameter-only: `Ø10 × 90 mm` ($r/\lambda_D = 2.5$, $L/r = 18$), same biases | **PASS** — `0.3090 / 0.6542 / 1.3017 mA` → $\alpha = 0.658$, $\beta A = 18.6\ \mathrm{cm}^2$ |
| [`can_15x90_curve`](collection_model/can_15x90_curve/README.md) | parameter-only: `Ø15 × 90 mm` ($r/\lambda_D = 3.8$), same biases | **PASS** (v2) — `0.5074 / 0.9831 / 1.8053 mA` → $\alpha = 0.581$, $\beta A = 40.6\ \mathrm{cm}^2$ |
| [`can_20x120_curve`](collection_model/can_20x120_curve/README.md) | parameter-only: `Ø20 × 120 mm` ($r/\lambda_D = 5.1$), same biases | **PASS** (v2) — `0.7382 / 1.4010 / 2.4874 mA` → $\alpha = 0.556$, $\beta A = 64.9\ \mathrm{cm}^2$ |

The exponent falls with radius as the sheath thins (0.70 → 0.58 → 0.56 from $r/\lambda_D$ 2.5 → 5.1). The two larger cylinders measure the radius trend at the sizes of two earlier winged cans (future work, orbit cases since removed), which the mission model does not cover; their v2 settledness bound was set after the runs, so those runs are calibration for that gate.

### Numerical convergence

Measured on the earlier 200 V thruster (tag `old-gun-4.7mm`): doubling the particles changed the results by at most 0.05 %. Refining the grid from 0.15 to 0.10 mm raised the thrust by 4 %, mostly because the electrons then started closer to the cathode and missed less of the voltage. The chipsat run corrects for that start position, but its own grid convergence has not been tested.

### Orbit simulations

- TudatPy propagation with NRLMSISE-00 drag (real F10.7/Ap) and IRI-2020 plasma along the orbit.
- Station keeping: drag is cancelled exactly, so the per-row drag force is the thrust demand.
- Free fall: the same orbit with the thruster off, until re-entry (120 km) or 5 years.
- Cases under `orbit_sims/validation_cases/` (`held/` with the thruster on, `slender_can/` in free fall): the bare 10 g slender can (no deployed solar wings) flown **axial only** (end-cap ram + parallel-wall grazing shear) across **4 altitudes (`400, 450, 500, 550 km`) × 2 modes (`station_keeping`, `free_fall`) × 2 solar epochs (`2024` max, `2019` min) = 16 cases** in near-equatorial (0.5°) orbit.
- Deliverables: `station_keeping.csv` per case, every row carrying drag and `(n_e, Te, Ti)`; `free_fall.csv` per free-fall case.

This is a research repository with a working physics model, not a product.

## Limitations and open items

Ordered by how much they could change the answer.

1. The collection law is extrapolated on most mission points. It is fitted on settled curves at three plasma rows ($r/\lambda_D$ 1.60–2.54, $\chi$ ≤ 380); 47–100 % of mission points lie outside, mostly in thinner plasma, and the points the 500 V cap binds float at 170–300 V. A +100 V point on the day and night curves would test the high-$\chi$ side directly.
2. The thrust equation is tested at one operating point, 200 V and 0.342 mA. At higher currents the beam spreads more: two further runs gave 2.6 % and 6.0 % less thrust than the equation. The optics of this gun have not been improved for that.
3. CubeSat collection is a regime change. Committed collection runs span $r/\lambda_D \approx 2.5$–5.1, with $\alpha$ already falling from 0.70 to 0.56 across them; a CubeSat is tens of Debye lengths across, beyond the measured range, where OML does not apply.
4. Collection-curve numerical systematics (~±5 %). Settled closed-cylinder collection at 23 µs retired the old 800 ns ion-clock bias (and `25–400 mₑ` mass independence is verified to 0.48 % at 14 V), leaving smaller disclosed systematics: `0.5 vs 1.0 mm` cell resolution (~5–7 %, conservative), a 40 V sheath oscillation near $0.94 f_{pe}$ (~±3–5 % mass systematic), and boosted weak e–e collisions (~+2–4 %).
5. No attitude control in this repository, yet the mission cases assume a held axial pose.
6. The solar-cycle result rests on wing collection measured in 3D at 14 and 40 V only, without a magnetic field or plasma flow. With insulated wings the craft still survives 1986–2025, but with about 10 % of power margin instead of a third.
