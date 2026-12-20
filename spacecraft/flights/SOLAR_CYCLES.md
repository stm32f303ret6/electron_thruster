# The winged can survives four solar maxima (1986–2025)

**Result (2026-12-07, model estimate).** `can_10x90_winged` with bare-metal wing backs, living on its
own solar wings, stays in orbit from January 1986 to August 2025, when the data end. That is 39.6
years: solar cycles 22, 23 and 24 complete, plus the rise and maximum of cycle 25. It moves between
450 km when the Sun is quiet and 500 km when it is active. Without thrust the same craft re-enters
after 2.3 years. (Rerun 2026-12-10 with an ideal converter: 652 mW of beam power.)

![Altitude 2019–2024](../../docs/paper/imgs/solar_cycle.png)

*The part of the flight from solar minimum (2019) to solar maximum (2024), with three comparison
cases that start at 450 km on 1 January 2019.*

## All flights

From 450 km on 1 January 1986, flat wings (cells face zenith), 30 % cells unless noted.
"Falls" means it reaches 200 km.

| Flight | Outcome | Lowest altitude in the maxima (1989–92, 2000–02, 2014, 2024) |
|---|---|---|
| Thruster off | falls April 1988 (2.3 yr) | — |
| Thruster off, can without wings (30 g) | falls February 1989 (3.2 yr) | — |
| Thruster on, held at 450 km | falls August 1989 (3.6 yr) | — |
| **Moves 450–500 km, brakes to come down** | **in orbit August 2025** | **500 km** |
| Same, 27 % cells | in orbit | 500 km |
| Same, rolling wings | in orbit | 500 km |
| Same, insulated wings | in orbit | 498 km |
| Moves, but only coasts down | in orbit; drifts down to 483–486 km in quiet years | 500 km |
| Climbs once and holds 500 km | in orbit | 500 km |

From 450 km on 1 January 2019:

| Flight | Outcome |
|---|---|
| Thruster off | falls February 2022 (3.1 yr; full TudatPy propagation: 4 February, this script: 15 February) |
| Thruster off, can without wings | falls May 2023 (4.4 yr) |
| Thruster on, held at 450 km | 450 km until August 2024, 408 km at the end of 2024, falls April 2025 |
| Moves 450–500 km | 500 km from March 2022, at 500 km after that |

## What it shows

- **Being at 500 km before the maximum is what saves it.** Drag there is about half of that at 450 km.
- **Going down to 450 km does not help it survive.** Holding 500 km works as well; go down only for the payload.
- **It must brake to come down.** At solar minimum it coasts down only ~5 km a year, so it turns around and
  thrusts against its motion.
- Wings cost 71 % of the drag, but a launch during solar maximum needs their power
  ([README, "`can_10x90_winged` from 450 km"](README.md#can_10x90_winged-from-450-km)).

| At 500 km | Mean F10.7 | Drag, mean / max | Power to hold, mean / worst month | Median float | Points above 40 V |
|---|---|---|---|---|---|
| 1989 | 213 | 71 / 216 nN | 372 / 511 mW | 56 V | 82 % |
| 1991 | 208 | 68 / 207 nN | 355 / 568 mW | 55 V | 81 % |
| 2001 | 184 | 50 / 202 nN | 251 / 495 mW | 44 V | 55 % |
| 2014 | 146 | 25 / 84 nN | 108 / 165 mW | 35 V | 38 % |
| 2024 | 191 | 51 / 180 nN | 263 / 474 mW | 50 V | 70 % |

The wings give 652 mW, more than the worst month needs (568 mW, 1991).

**Margin.** Starting at 500 km in January 1989, bare backs survive to the end of 1992 on 53 % of the
power (343 mW) and fall on 47 % (308 mW). Insulated wings survive on 72 % (470 mW) and fall on 63 % (412 mW).
The flight depends on beam power only, so these are the thresholds found earlier, as fractions of 652 mW.

## How it is computed

1. **Orbits** (`scripts/solar_cycle_runs.py`): TudatPy, near-equatorial (0.5°), NRLMSISE-00 with the
   observed F10.7 and Ap, IRI-2020 plasma, every year at 400, 450 and 500 km.
2. **Collection** (`scripts/can_10x90_power.py`): the settled RZ curve of the can, times the wing gain
   measured in 3D ([`wings_3d`](../wings_3d/README.md)): 1.61× at 14 V, exponent 0.565 up to 40 V.
3. **Supply:** 60 cm² of cells × 136.1 mW/cm² × 30 % × 0.305 (orbit-average sun factor) × 90 % packing,
   minus 20 mW for the electronics, ideal converter = 652 mW of beam power, orbit average. Converter losses are
   out of scope (2026-12-10); the earlier 80 % converter gave 522 mW.
4. **Flight** (`scripts/can_10x90_life.py history`): one step per orbit on the semi-major axis. Each orbit
   spends at most the supply, on the points where thrust is cheapest, at 30–500 V with the 1.5 mm gun.
5. **Altitude rule:** goal 500 km when the mean F10.7 of the last 81 days is above 80, 450 km when it is
   below 75, unchanged in between. No future data.

**Bad solar data.** Solar radio bursts spoiled the F10.7 readings of 2005-09-09 (708) and 2011-03-07 (939).
They crash NRLMSISE-00 or make the air hundreds of times too dense, so those two years use a corrected
copy of the file. Smaller bursts (2001, 2003, 2006, 2024) stay in and add about a day of extra drag.

## Limits

- **No magnetic field in the wing runs.** It may lower what the wings collect. The insulated-wing flight
  (41 % of the current at 14 V) also survives, and tolerates ~28 % less power.
- Wing collection is measured at 14 and 40 V only and extrapolated above; also in thin night plasma.
- The beam current reaches 4.3 mA; the chipsat run that checks the thrust relation has 0.342 mA. Two further runs, at
  2.6 mA (261 V) and 10.8 mA (500 V), gave 2.6 % and 6.0 % less thrust than the relation used here.
- Not modeled: emitter and electronics life, solar-cell ageing, attitude control (including the turn to
  brake), extra ion drag, eccentricity.
- The stronger maximum of 1957–59 was not flown. Solar data after 2025-07-02 is forecast.

## Reproduce

```bash
# tudat-sk environment, from the repository root
python spacecraft/flights/scripts/solar_cycle_runs.py {1986..2018} {2020..2023} 2025
python spacecraft/flights/scripts/can_10x90_life.py history 1986 brake 0.30 flat bare out.csv
#   start year; brake | coast | off | altitude to hold; cell efficiency; flat | rolling; bare | insulated | "no wings"
python paper/figs/make_solar_cycle.py
```

It also needs the 2019 and 2024 station-keeping runs of `orbit_sims/validation_cases/held/`, where the
other years are written too. Every can uses the same held orbits; `orbit_sims/held.py` scales the drag. Tracks, one point every 3 days:
[`reference_results/solar_cycles/`](reference_results/solar_cycles/).
