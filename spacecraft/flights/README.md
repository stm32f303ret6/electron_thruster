# Flights: mission analysis of the winged cans

> **Converter (2026-12-10): ideal.** `CONV = 1` in `scripts/can_10x90_power.py` sets every supply; converter
> losses are out of scope. The flights, tables and power caps in this file, `SOLAR_CYCLES.md`, `CAN_20x120.md` and
> `CAN_20x120_ATTITUDE.md` were rerun with it. Rough estimates here that predate it used 80 % and are on the safe side.

> **Status (2026-12-07): exploratory; only the solar-cycle flight is in the paper.** The paper
> (`paper/main.tex`) reports the thruster's *power to hold* for the 10 g slender
> can in a near-equatorial orbit, a property of the thruster alone. Everything
> here asks the next, spacecraft-level questions: which body shape, which orbit,
> which panel layout, and whether a real power system can supply that power.
> One result feeds the paper since 2026-12-07: the 1986–2025 flight of
> [`SOLAR_CYCLES.md`](SOLAR_CYCLES.md). Nothing else here does. Most results are model
> estimates built on the repository's own laws and committed runs; new orbit
> propagations or PIC runs are marked as such. The results that came from the
> earlier `mission_model.py` (altitude hold of the winged cans, the orbit
> comparison, the winged-cans report) were removed with it on 2026-12-05; they
> are in git history up to commit `26cf792`. On 2026-12-06 the orbit cases
> `can_15x90_winged` and `can_20x120_winged` were removed and `can_10x90_winged`
> (450 km only) was added; the PIC collection curves of the two removed sizes stay.

---

## Contents

| Path | What it is |
|---|---|
| **[`SOLAR_CYCLES.md`](SOLAR_CYCLES.md)** | **Main result: `can_10x90_winged` stays in orbit 1986–2025 on its own solar power** |
| [`reference_results/solar_cycles/`](reference_results/solar_cycles/) | Altitude tracks of those flights |
| [`CAN_20x120.md`](CAN_20x120.md) | A can with 5× the volume (Ø20 × 120 mm, 60 mm wings): also survives 1986–2025, with less margin |
| [`CAN_20x120_ATTITUDE.md`](CAN_20x120_ATTITUDE.md) | The same can with several emitters: braking without a turn, attitude control, deorbit |
| [`ION_DRAG_FLIGHTS.md`](ION_DRAG_FLIGHTS.md) | Flights with ion drag and a measured current factor |
| [`WINGED_CANS_SPEC.md`](../design/WINGED_CANS_SPEC.md) | Frozen geometry, mass, solar budget and parts fit of the two edge-on `—o—` winged cans |
| [`T_CHIPSAT_PLAN.md`](../../docs/plans/T_CHIPSAT_PLAN.md) | Plan for an asymmetric T-shape ChipSat (plan only, nothing run; superseded in pose by the symmetric `—o—`) |
| [`cad/spacecraft_family.scad`](../design/cad/spacecraft_family.scad) | Real-size OpenSCAD model of the three cans, flight pose, drag and beam directions |
| [`cad/imgs/`](../design/cad/imgs/) | Renders used below |
| [`scripts/sun_factor.py`](scripts/sun_factor.py) | Orbit-averaged sun factor of edge-on panel layouts vs β |
| [`scripts/beta_by_orbit.py`](scripts/beta_by_orbit.py) | Yearly β range and mean sun factor per orbit |
| [`scripts/can_10x90_power.py`](scripts/can_10x90_power.py) | Beam power `can_10x90_winged` needs at 450 km against its solar supply |
| [`scripts/can_10x90_life.py`](scripts/can_10x90_life.py) | Its altitude over time when the solar supply limits the thrust |
| [`scripts/can_20x120_life.py`](scripts/can_20x120_life.py) | Power and lifetime of the Ø20 × 120 mm can |
| [`scripts/can_20x120_converter.py`](scripts/can_20x120_converter.py) | The same can through the 1989–92 maximum on a real HV converter ([`ELECTRONICS.md`](../design/ELECTRONICS.md)); out of scope since 2026-12-10, every other result uses an ideal converter (`CONV = 1` in `can_10x90_power.py`) |
| [`scripts/can_20x120_attitude.py`](scripts/can_20x120_attitude.py) | Torques, turn times and deorbit times of that can |
| [`scripts/solar_cycle_runs.py`](scripts/solar_cycle_runs.py) | Recreates the 1986–2025 orbit runs that script needs |
| [`scripts/low_altitude_drag.py`](scripts/low_altitude_drag.py) | Drag multipliers below 400 km from the committed free-fall runs |
| [`scripts/thin_plasma_sizing.py`](scripts/thin_plasma_sizing.py) | GPU-hour estimate for a thin-plasma settled collection curve |

**Committed evidence for these bodies, outside this folder:**

- `orbit_sims/validation_cases/held/`: the held orbits, one per altitude and
  year (400–550 km in 2019 and 2024; 400–500 km in the other years of 1986–2025,
  written by `solar_cycle_runs.py`). Every can uses them: `orbit_sims/held.py`
  scales the drag by drag area
- `orbit_sims/validation_cases/can_10x30_winged/`, `can_10x90_winged/`,
  `can_20x120_winged/`: their free falls from 2019 and 2024
- `concept/collection_model/can_10x90_curve/`: settled closed-cylinder
  collection curve (4.4/14/40 V) for the `can_10x90_winged` body
- `concept/collection_model/can_15x90_curve/`, `can_20x120_curve/`: the same
  for two larger bodies
- `spacecraft/wings_3d/`: the Ø10 × 90 and Ø20 × 120 mm cans with their wings, 3D, 14 to 80 V
- `orbit_sims/spacecraft.py`: the edge-on wing drag model (`S_ref`)
- The PocketQube is a separate design: `future_work/pocketqube_pic_stages/`

---

## 1. The spacecraft family

![Top view, all to scale](../design/cad/imgs/spacecraft_top.png)

*Top view, everything to scale (100 mm bar). Blue arrows: ram flow, which is
the drag direction (−Y). Green: velocity and thrust (+Y). Orange: electron beam
leaving the aft gun (−Y). Noses are aligned at y = 0.*

![3D view from behind and above](../design/cad/imgs/spacecraft_3d.png)

*Chase view: solar cells (dark blue, 10 mm grid) face zenith; the silver can is
the bare electron collector; the dark aft band is the 4.7 mm gun section with
the emitter die on the aft face.*

![Front view: what the flow sees](../design/cad/imgs/spacecraft_front.png)

*Front view, what the ram flow sees. The wings are 0.45 mm lines edge-on, yet
they dominate the drag of the winged cans through grazing skin friction on
their faces: friction is 27 % of `S_ref` for `slender_can`, 61 % for
`can_10x30_winged` and 81 % for `can_10x90_winged`. The front view understates drag.*

| | `slender_can` | `can_10x30_winged` | `can_10x90_winged` |
|---|---|---|---|
| Body Ø × L | 10 × 30 mm | 10 × 30.5 mm | 10 × 90 mm |
| Tip-to-tip span | — | 90 mm | 76.7 mm |
| Wing chord × thickness | — | 30 × 0.45 mm | 90 × 0.45 mm |
| Cell area | ~3.7 cm² (body strip, ⅓ skin) | 24 cm² | 60 cm² |
| Collector (bare skin) | 11.2 cm² | 11.2 cm² | 29.8 cm² |
| Mass | 10 g | 13.6 g | 39 g |
| `S_ref` @ 500 km | 1.08 cm² | 2.93 cm² | 5.67 cm² |
| Ballistic coeff. `m/(C_d S_ref)` | 42 kg/m² | 21 kg/m² | 31 kg/m² |
| Net beam power: conservative / eq. zenith | 37 mW | 205 / 266 mW | 531 / 681 mW |

Frame of the model: +Y flight direction, −Y ram flow and beam, +Z zenith, X wing
span. Modeling choices where the sources are silent: wing trailing edge flush
with the aft cap (the spec allows "forward of or flush" and favours aft
mounting for weathervane stability); body cells drawn as a 120° zenith strip
(the spec only says ~⅓ of the skin); beam cone length and angle illustrative;
`slender_can` uses the orbit configs' 30 mm (the PIC body is 30.5 mm).

Regenerate the renders (OpenSCAD ≥ 2019.05; preview mode keeps colours):

```bash
cd spacecraft/design/cad
openscad -o imgs/spacecraft_top.png   --imgsize=2400,1400 --projection=o --camera=60,-27,0,0,0,0,640 --colorscheme=Tomorrow spacecraft_family.scad
openscad -o imgs/spacecraft_3d.png    --imgsize=2400,1400 --projection=p --camera=-60,-440,270,110,-30,-20 -D SHOW_LEGEND=false --colorscheme=Tomorrow spacecraft_family.scad
openscad -o imgs/spacecraft_front.png --imgsize=2400,800  --projection=o --camera=113,0,-8,90,0,180,330 -D SHOW_FLOW=false -D SHOW_LEGEND=false -D SHOW_LABELS=false -D SHOW_BEAM=false -D SHOW_FRONT_LABELS=true --colorscheme=Tomorrow spacecraft_family.scad
```

---

## 2. Below 400 km

`scripts/low_altitude_drag.py` bins the committed `slender_can` free-fall runs
(which fall from 400 km through the whole band) by altitude:

| Altitude | Drag vs 400 km, 2024 | 2019 | Free fall left from there, 2024 / 2019 |
|---|---|---|---|
| 350 km | 2.5× | 2.6× | 42 d / 183 d |
| 300 km | 6.9× | 6.9× | 13 d / 58 d |
| 250 km | 21× | 30× | 4 d / 11 d |
| 200 km | 72× | 170× | ~1 d / 1.6 d |

At the mission model's 30 V floor with zero float the gun costs at least
√30 / C = 1.6 mW per nN (`model/simple_model.py`); real operation costs more,
because the body must float to collect its return current. Whether any craft
holds below 400 km on its own supply has not been modeled. Caveat: each bin is
sampled on the date the free fall crossed it, so the multipliers mix altitude
with season.

### `can_10x90_winged` from 450 km

TudatPy, 39 g, near-equatorial (0.5°):

| | 2024 (solar max) | 2019 (solar min) |
|---|---|---|
| Drag to cancel at 450 km, mean / max | 105.0 / 340.6 nN | 8.5 / 26.1 nN |
| Free fall, thruster off, to re-entry | 194 d | 3.09 yr |

**2019: easy. 2024: it does not hold 450 km all year.** Power from
`scripts/can_10x90_power.py`, lifetime from `scripts/can_10x90_life.py`; 60 cm²
wings, 30 % cells. The need is the 2024 mean; the worst month needs 1.2–1.4 W.
In 2019 it needs only 33–44 mW.

| 2024 | Need | Flat wings (652 mW) | Rolling wings (840 mW) |
|---|---|---|---|
| Insulated wings | 916 mW (96 % of the impulse) | 71 %, falls d 378 | 92 %, falls d 458 |
| Bare-metal wing backs | 665 mW | 98 %, below 400 km d 385, falls d 482 | **126 %**, never below 400 km (450 km at the end of the data, d 589) |

Falls = reaches 200 km, against d 186 with the thruster off. Solar data after
2025-07-02 is forecast. Bare-back collection is measured at 14 and 40 V
([`wings_3d`](../wings_3d/README.md)) and extrapolated to the ~80 V
median float; insulated wings at 14 V only. Extra ion drag is not included.

**Flown from January 2019, it holds 450 km until mid-2024** (bare backs, either cell type; the mean
need grows from 33 mW in 2019 to 374 mW in 2023). Thruster off, it re-enters in early 2022
(3.1 yr); the same can without wings, thruster off, in May 2023 (4.4 yr, 30 g).
**Climbing to 500 km first changes the 2024 verdict:** the climb ends within 2019, and from 500 km all
four (flat or rolling wings, 30 or 27 % cells) stay at 500 km through August 2025
(`can_10x90_life.py cycle 500`). The table above holds
450 km and wastes the spare power of early 2024. Climbing from January 2024 instead, all four reach
500 km and stay (ideal converter; with the earlier 80 % converter flat wings stopped at 439 km).

**Flown through 1986–2025, it stays in orbit** by moving between 450 km in quiet years and 500 km in
active ones, or by simply holding 500 km: [`SOLAR_CYCLES.md`](SOLAR_CYCLES.md).

**The wings cost 71 % of the drag.** The same can without wings (30 g, 31 nN)
and without a thruster falls on d 382. A first estimate with cells on half its
skin (65–87 mW, collection assumed halved, nothing simulated) is still at
347–392 km on d 589: it lives longer but never has the power to hold 450 km.

---

## 3. Size vs shape

**Size cancels.** Drag (hence thrust, current, power) scales with `S_ref`;
body-mounted solar and electron collection scale with skin area. Grow a body
at fixed shape and demand and supply grow together. Size changes only second-order things:
the ballistic coefficient grows (better ride-through of shortfalls, longer
free fall), the collection exponent falls with radius (α 0.70 → 0.50 from
Ø10 to Ø37.4 mm, so a fat body floats higher and pays more per nN), and the
gun count grows with absolute drag.

**Shape sets two ratios:**

| Craft | Solar area ÷ `S_ref` | Collector area ÷ `S_ref` |
|---|---|---|
| `slender_can` | 3.4 | **10.3** |
| `can_10x30_winged` | 8.2 | 3.8 |
| `can_10x90_winged` | **10.6** | 5.3 |

Wings raise the first ratio and lower the second: they add drag (friction on
their faces) without adding collector, so the body floats higher. The ideal
craft has both high; with insulated wings they compete for the same surface.
Bare-metal wing back faces ease this: 2.4× the current of insulated wings at 14 V in 3D
([`wings_3d`](../wings_3d/README.md)).

**Long thin cylinders** are the right direction for skin/`S_ref`, with limits:
skin/`S_ref` saturates at ~32 (≈10 at L/r 6, 14 at 12, 19 at 24); gravity
gradient pulls a long body toward vertical, and drag restores it only if the
centre of mass sits ahead of the centre of pressure (rough estimate for
a winged Ø20 × 120 mm can with a 1 cm offset: drag wins ~8× at 500 km 2024, gravity
gradient wins ~5× at 550 km 2019, worse the longer the body); the aft face that
hosts the guns shrinks as the body thins.

**PocketQube comparison** (`future_work/pocketqube_pic_stages/`, Ø37.4 × 112 mm,
250 g): ballistic coefficient 76 kg/m² vs 42 for `slender_can`, which roughly
doubles free-fall life and halves the sink rate; with the same shape ratios its
collection per area is worse (α 0.50 against 0.70). Its rough results predate the κ = 1 default (2026-11-26); its 12-year runs need
`future_work/gmat_verification/thruster/capability_table.json`, which is no
longer in the repository.

---

## 4. Sun geometry (β) and edge-on panels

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

- **The repository's supply assumptions hold for the simulated orbit.** The
  near-equatorial orbit keeps |β| ≤ 24°. The flat zenith wing gets 0.29–0.32
  (`WINGED_CANS_SPEC.md` "eq. zenith" assumes 1/π = 0.318: −4 % year mean, −9 %
  at the solstices); the "conservative" 0.25 stays below the worst case; the
  body strip gets 0.25–0.26 (the 37 mW basis holds). The supply figures were
  always orbit averages including night, never "always in sunlight".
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
better. Net beam power (ideal converter): `can_10x30_winged` 254 → 781 mW, `can_10x90_winged`
652 → 1969 mW.

**Battery (not modeled anywhere).** The supplies above are orbit averages,
i.e. a perfect battery. Eclipse at 500 km lasts ~36 min of a 95 min orbit:

| Craft | Energy to run at full supply through one eclipse | Battery in the spec |
|---|---|---|
| `can_10x30_winged` | 205 mW × 0.6 h ≈ 123 mWh | 1–2 pin cells × 56 mWh |
| `can_10x90_winged` | 531 mW × 0.6 h ≈ 319 mWh | not specified (a Ø10 mm 10440 cell does not fit) |

With ~5,500 cycles a year at shallow depth of discharge, the smallest winged
can is short unless it thrusts mostly by day.

---

## 5. Open questions and the next steps

### The deciding unknown: collection in thin plasma

Any non-equatorial orbit, and much of the equatorial night side, rests on
the collection law below the densities it was calibrated at. Thinner plasma
means a larger sheath (λ_D 2.0 → 4–5 mm), which could collect *better* per
area than the fitted law assumes. The only existing low-density point is
`characterization.thin_plasma` at the git tag `old-gun-4.7mm` (a 2.4 µs gun-in-can run on the old
squat body at n₀/3), which found the law conservative. The thinnest *settled*
collection curve is the 450 km night median (r/λ_D = 1.60); the mission model
holds α at that value below it.

**Estimated GPU time** (`scripts/thin_plasma_sizing.py`, RTX 3060 at the
measured 1.04 µs per cell-step; the stage's own CFL and run-length rules; the
domain bracketed between supply-limited (same as committed) and sheath-limited
(grows with λ_D); e–e collisions held at ν_ee ≈ 1e6 s⁻¹ as in the committed
runs; check against committed curves: 15.4 h modeled vs 13.5 h measured for the
slender curve, per point within ~2×):

| Run | Purpose | Biases | Cell | GPU-h for the curve |
|---|---|---|---|---|
| **A.** `slender_can`, n₀ = 4e11 m⁻³ (≈ p25 of the paper's 500 km case) | Extends the *paper's* collection law in density | 4.4 / 14 / 40 V | 1.0 mm (λ_D/cell = 4) | **2–8 h** |
| | | | 0.5 mm (committed resolution) | **15–64 h** |
| **B.** Ø15 × 90 mm body (its orbit cases are removed; re-size for the chosen craft before running), n₀ = 2.5e11 m⁻³ (dawn–dusk median) | Tests a dawn–dusk orbit | 40 / 100 / 250 V | 2 mm (λ_D/cell = 2.5) | **5–69 h** |
| | | | 1 mm | **37–543 h** |

Run a cheap pilot first (the 40 V point at the coarse cell, 1.5–6 h for A) to
measure the real domain need and settle which end of the bracket applies.
Scaling ν_ee physically with density instead would lengthen every run by
n_committed/n (×4 for A, ×6.5 for B). Biases above 100 V are a new regime
(no committed equilibrium above φ = 100 V).

### Next steps

In order:

1. **Power model with the Sun (model only).** `model/simple_model.py` covers
   the bare slender can and has no power cap. Extend it to the winged bodies
   (`scripts/can_10x90_power.py` does this for one body) and add a per-row
   supply from β, eclipse and layout, plus a battery with capacity and
   depth-of-discharge limits. *Gate 1:* does equatorial + roll hold 500 km in
   2024 with a real battery?
2. **Thin-plasma collection curve (GPU, run B; in parallel).** Pre-register
   the predictions (extrapolated law vs thin-sheath alternative). *Gate 2:* feed
   it into step 1; if dawn–dusk holds 500 km on one gun, go on; if not, choose
   between collecting fin faces (new flat-plate PIC stage) and a higher-voltage
   gun (extend the gun laws to ~1 kV like `500V_slender`), or drop dawn–dusk.
3. **Real orbit runs.** TudatPy station keeping for the winner(s) at 500 km
   (2024/2019) with IRI along the track; one 12-year capped run like the
   PocketQube mission cycle to include the feedback the dip estimate ignores.
4. **Design checks as the gates require:** emitter area if one gun still
   limits (`../../docs/plans/OPTIMIZATION_LEVERS.md` lever #1); attitude stability of long
   bodies and vertical fins (gravity gradient vs drag torque).
5. **Write-up:** design rules (two shape ratios, β/orbit selection, the
   winning configuration).

Non-technical check first: which rideshare orbits are actually available
(near-equatorial vs dawn–dusk). An unreachable orbit has no practical value.

---

## 6. Reproduce

```bash
conda activate tudat-sk                     # tudatpy 1.0, iricore (orbit_sims/README.md)
python spacecraft/flights/scripts/sun_factor.py           # seconds
python spacecraft/flights/scripts/beta_by_orbit.py        # ~30 s
python spacecraft/flights/scripts/low_altitude_drag.py    # seconds
python spacecraft/flights/scripts/can_10x90_power.py      # ~1 min
python spacecraft/flights/scripts/thin_plasma_sizing.py   # seconds
```

**Caveats common to this folder:** κ = 1 throughout (the PIC-measured 0.806
adds 11–14 % power); collection extrapolated in density as noted; the sun
factors use the 500 km eclipse geometry; only 2024 is covered in section 4.
