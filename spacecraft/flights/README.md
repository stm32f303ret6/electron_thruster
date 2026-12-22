# Flights: does the Ø20 × 120 mm can stay in orbit?

> **One craft (2026-12-21).** Everything here is the Ø20 × 120 mm can with two 60 mm wings
> ([`../design/CAN_20x120_SPEC.md`](../design/CAN_20x120_SPEC.md)). The earlier Ø10 × 90 mm can, its
> 1986–2025 flight (`SOLAR_CYCLES.md`) and the any-size sizing scripts were removed; they are in git history
> up to commit `0fc5c1f`.
>
> **Collection law (2026-12-21).** The settled RZ curve of this can (`concept/collection_model/can_20x120_curve`)
> times the 3D gain of its wings. Until then the flights used the Ø10 × 90 mm curve scaled to this can at 14 V.
> Every flight, table and power figure in this folder was rerun with the new law, except where marked
> (the converter study in [`../design/ELECTRONICS.md`](../design/ELECTRONICS.md) and the 80 % and 70 %
> converter tables in [`../wings_flow_field/`](../wings_flow_field/README.md)).
>
> **Converter (2026-12-10): ideal.** `CONV = 1` in `scripts/flight.py` sets every supply; converter losses are out
> of scope.
>
> **Status: exploratory; one flight is in the paper.** The paper (`docs/paper/main.tex`) reports the thruster's
> power to hold for the 10 g slender can, a property of the thruster alone, and its section "Survival over solar
> cycles" is the 1986–2025 flight of [`CAN_20x120.md`](CAN_20x120.md). Everything here asks the next,
> spacecraft-level questions: does a real craft with its own solar power stay up, how does it steer, how does
> it come down. The results are model estimates built on the repository's own laws and committed runs.

---

## Contents

| Path | What it is |
|---|---|
| **[`CAN_20x120.md`](CAN_20x120.md)** | **Main result: the can stays in orbit 1986–2025 on its own solar power** |
| [`CAN_20x120_ATTITUDE.md`](CAN_20x120_ATTITUDE.md) | Several emitters: braking without a turn, attitude control, deorbit |
| [`ION_DRAG_FLIGHTS.md`](ION_DRAG_FLIGHTS.md) | Flights with ion drag and the measured current factor |
| [`reference_results/can_20x120/`](reference_results/can_20x120/) | Altitude tracks of the flights, the 81-day F10.7 of the altitude rule (both drawn in the paper's figure) and the TudatPy config of the body |
| [`scripts/flight.py`](scripts/flight.py) | The flight method: orbits, plasma, collection law, one step per orbit |
| [`scripts/can_20x120_life.py`](scripts/can_20x120_life.py) | Power to cancel the drag, and lifetime |
| [`scripts/can_20x120_attitude.py`](scripts/can_20x120_attitude.py) | Torques, turn times and deorbit times |
| [`scripts/can_20x120_ion.py`](scripts/can_20x120_ion.py) | Flights with ion drag and a current factor |
| [`scripts/can_20x120_converter.py`](scripts/can_20x120_converter.py) | The can through the 1989–92 maximum on a real HV converter ([`ELECTRONICS.md`](../design/ELECTRONICS.md)); out of scope since 2026-12-10 |
| [`scripts/solar_cycle_runs.py`](scripts/solar_cycle_runs.py) | Recreates the committed 1986–2025 orbit runs the flights need |
| [`scripts/low_altitude_drag.py`](scripts/low_altitude_drag.py) | Drag multipliers below 400 km from the committed free-fall runs |
| [`scripts/sun_factor.py`](scripts/sun_factor.py) | Orbit-averaged sun factor of edge-on panel layouts vs β |
| [`scripts/beta_by_orbit.py`](scripts/beta_by_orbit.py) | Yearly β range and mean sun factor per orbit |

**Committed evidence for this body, outside this folder:**

- `orbit_sims/validation_cases/held/`: the held orbits, one per altitude and year (400–550 km in 2019 and 2024;
  400–500 km in the other years of 1986–2025, written by `solar_cycle_runs.py`). `orbit_sims/held.py` scales
  their drag to this body.
- `orbit_sims/validation_cases/can_20x120_winged/`: the body's free falls from 450 and 500 km, 2019 and 2024
- `orbit_sims/validation_cases/slender_can/`: the 400 km free falls that give the drag multipliers below 400 km
- `concept/collection_model/can_20x120_curve/`: the settled collection curve of the can alone (4.4/14/40 V)
- `spacecraft/wings_3d/`, `spacecraft/wings_flow_field/`, `spacecraft/ion_drag/`: the can with its wings in 3D,
  with flow and field, and its ion drag
- `orbit_sims/spacecraft.py`: the edge-on wing drag model (`S_ref`)

---

## 1. Below 400 km

`scripts/low_altitude_drag.py` bins the committed `slender_can` free-fall runs
(which fall from 400 km through the whole band) by altitude. The multipliers are
ratios, so they hold for this can too:

| Altitude | Drag vs 400 km, 2024 | 2019 | Free fall left from there, 2024 / 2019 |
|---|---|---|---|
| 350 km | 2.5× | 2.6× | 42 d / 183 d |
| 300 km | 6.9× | 6.9× | 13 d / 58 d |
| 250 km | 21× | 30× | 4 d / 11 d |
| 200 km | 72× | 170× | ~1 d / 1.6 d |

At the mission model's 30 V floor with zero float the gun costs at least
√30 / C = 1.6 mW per nN (`model/simple_model.py`); real operation costs more,
because the body must float to collect its return current. Caveat: each bin is
sampled on the date the free fall crossed it, so the multipliers mix altitude
with season. The flights use them for the drag below 400 km, with the plasma of 400 km.

---

## 2. Sun geometry (β) and edge-on panels

An edge-on panel must keep the velocity vector in its plane, but it may roll
freely about it. The only sunlight it can never catch is the along-track
component (Sun straight ahead or behind). β is the Sun's elevation above the
orbit plane; it is set by the orbit (inclination and node local time).

**Sun factor** (`scripts/sun_factor.py`, 500 km, eclipses included, per unit
cell area; 1.0 = a panel square to the Sun all orbit):

| β | Sunlit | Cube, 6 faces | Barrel wrapped | Flat wing up (current) | Vertical fin | Sun-tracking roll | Fixed "+" wings | 120° body strip |
|---|---|---|---|---|---|---|---|---|
| 0° | 62 % | 0.13 | 0.11 | **0.32** | 0.00 | 0.34 | 0.16 | 0.26 |
| 24° | 63 % | 0.16 | 0.14 | **0.29** | 0.26 | 0.43 | 0.27 | 0.25 |
| 45° | 68 % | 0.18 | 0.18 | 0.23 | 0.48 | 0.56 | 0.35 | 0.23 |
| 60° | 77 % | 0.19 | 0.23 | 0.16 | **0.67** | 0.71 | 0.41 | 0.22 |
| 75° | 100 % | 0.22 | 0.31 | 0.08 | **0.97** | 0.98 | 0.52 | 0.24 |
| 90° | 100 % | 0.17 | 0.32 | 0.00 | **1.00** | 1.00 | 0.50 | 0.24 |

- **The supply assumption holds for the simulated orbit.** The near-equatorial orbit keeps |β| ≤ 24°, and the
  flat zenith wing gets 0.29–0.32; the flights use the year mean, 0.305. The supply is always an orbit average
  including night, never "always in sunlight".
- **β can raise or lower the supply.** The flat wing peaks at β = 0; a
  vertical fin and a Sun-tracking roll gain with β, and eclipses vanish above
  ~68°.
- **"Cube-like" robustness** for edge-on craft: fixed "+" wings never drop to
  zero (0.16–0.52), for orbits whose β drifts (e.g. ISS-like, ±75° over ~2 months).

**Per orbit, year mean** (`scripts/beta_by_orbit.py`):

| Orbit | β over the year | Flat wing up | Vertical fin | Sun-tracking roll |
|---|---|---|---|---|
| Near-equatorial 0.5° (simulated) | 0–23° | **0.305** | 0.16 | 0.39 |
| SSO 10:30 | 17–24° | 0.296 | 0.23 | 0.42 |
| SSO dawn–dusk 06:00 | 59–90° | 0.085 | **0.902** | 0.92 |

A vertical fin in a dawn–dusk orbit collects **2.96×** the yearly energy of the
flat equatorial wing (worst month 2.16×, best 3.27×; eclipses on ~104 days a
year). That is 90 % of the physical maximum, so no orbit or layout can do much
better. Net beam power of this can (ideal converter): 1594 → 4753 mW. Collection in that orbit's
thinner plasma is not known (section 3).

**Battery (not modeled anywhere).** The supplies above are orbit averages,
i.e. a perfect battery. Eclipse at 500 km lasts ~36 min of a 95 min orbit. Running at the full 1594 mW through
one eclipse takes ~960 mWh, about a third of the one 14500 cell (~3 Wh) in the parts list, about 5,500 times a
year. Battery life is not modeled.

---

## 3. Open questions and next steps

**Collection in thin plasma decides most of what is left.** The night side, the quiet years and any
non-equatorial orbit have thinner plasma than the collection runs (λ_D = 1.965 mm). The can's exponent comes from
its own curve at r/λ_D = 5.09; how it changes with r/λ_D comes from the slender curves (r/λ_D 1.60–2.54), and it is
held at its r/λ_D = 1.60 value below that, which on this can means λ_D above 6.25 mm. No settled curve of this can
exists in thinner plasma.

Next steps, in order:

1. **Power model with the Sun (model only).** Replace the orbit-average supply with a per-row supply from β,
   eclipse and layout, and a battery with capacity and depth-of-discharge limits.
2. **Thin-plasma collection curve of this can (GPU).** Pre-register the predictions (extrapolated law vs
   thin-sheath alternative), then feed the curve into step 1.
3. **Real orbit runs.** TudatPy station keeping with this body at 500 km (2024/2019) with IRI along the track.
4. **Design checks:** emitter area if one gun limits; attitude stability (gravity gradient vs drag torque,
   [`CAN_20x120_ATTITUDE.md`](CAN_20x120_ATTITUDE.md)).

Non-technical check first: which rideshare orbits are actually available
(near-equatorial vs dawn–dusk). An unreachable orbit has no practical value.

---

## 4. Reproduce

```bash
conda activate tudat-sk                     # tudatpy 1.0, iricore (orbit_sims/README.md)
python spacecraft/flights/scripts/sun_factor.py           # seconds
python spacecraft/flights/scripts/beta_by_orbit.py        # ~30 s
python spacecraft/flights/scripts/low_altitude_drag.py    # seconds
python spacecraft/flights/scripts/can_20x120_life.py power 2024 500    # ~1 min
```

The flights are listed in [`CAN_20x120.md`](CAN_20x120.md), [`CAN_20x120_ATTITUDE.md`](CAN_20x120_ATTITUDE.md)
and [`ION_DRAG_FLIGHTS.md`](ION_DRAG_FLIGHTS.md).

**Caveats common to this folder:** κ = 1 throughout (confirmed by the 1.5 mm
gun chipsat run); collection extrapolated in density as noted; the sun
factors use the 500 km eclipse geometry.
