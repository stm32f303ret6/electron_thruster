# Flights with ion drag and a current factor (Ø20 × 120 mm can)

**Result (2026-12-21, model estimate).** With the current and the ion drag measured in 3D with plasma flow and the
geomagnetic field, the can stays in orbit from January 1986 to August 2025, never below 499 km in a maximum. It
also stays up with 3× the measured ion drag, and with the no-flow current and the measured ion drag.

`scripts/can_20x120_ion.py` flies the craft of [`CAN_20x120.md`](CAN_20x120.md) from 450 km on 1 January 1986, ideal
converter, 450 km in quiet years and 500 km when the 81-day F10.7 is above 80, braking to come down. Each orbit
spends the solar supply on beam thrust net of the ion drag.

- **Ion drag:** the positive craft deflects the ram O⁺ ions. Drag area x × 4.45 cm² per volt of float, times
  (n / 1.627·10¹² m⁻³)^−0.65; momentum flux n m v² at 7.1 km/s. The 4.45 is the winged can's drag area from a ray
  trace through no-flow 3D potential maps, which are not in the repository.
  - x = 0.69 comes from the 3D run at 14 V ([`../wings_flow_field/`](../wings_flow_field/README.md)). There the 4.45
    cancels: the run measures the product.
  - x = 0.36 is the 2D drag area over the 2D ray trace (38 of 105 cm² at 40 V; the committed 2D run in
    [`../ion_drag/`](../ion_drag/README.md) gives 34 cm²). This estimate does depend on the 4.45.
- **Current factor f** multiplies the collected current of `can_20x120_life.py`: 1.73 is the lower of the two 3D flow-and-field
  values (40 V; 1.78 at 14 V), 1.0 the no-flow model.

| Current factor f | Ion drag x | Result | Lowest altitude in a maximum (1989–92, 2000–02, 2014, 2024) |
|---|---|---|---|
| 1.73 (measured) | 0.69 (measured) | in orbit to 2025 | 499 km |
| 1.73 | 1.38 (2× measured) | in orbit to 2025 | 498 km |
| 1.73 | 2.07 (3× measured) | in orbit to 2025 | 496 km |
| 1.0 (model) | 0.69 (measured) | in orbit to 2025 | 494 km |
| 1.0 (model) | 0.36 (2D estimate) | in orbit to 2025 | 497 km |

The other per-year minima below 500 km are the planned climbs from 450 to 500 km, not losses.

With the earlier collection law (the Ø10 × 90 mm RZ curve scaled to this can, until 2026-12-21) the same five
flights gave 499, 497, 496, 494 and 497 km in the 1989–91 maximum. The scripts of the earlier ion-drag flights
(`ionfly.py`, `ion30.py`, `ion_cur.py`, `ion_low.py`, `d30.py`, `fly_ideal.py`) flew other can sizes and the 80 % and
70 % converters; they were removed on 2026-12-21 and are in git history up to commit `0fc5c1f`.

## Run

From the repository root, in the orbit environment (`tudat-sk`); it needs the 1986–2025 orbit runs of
`scripts/solar_cycle_runs.py`:

```bash
python spacecraft/flights/scripts/can_20x120_ion.py                   # the five flights above, ~1 h on 5 cores
python spacecraft/flights/scripts/can_20x120_ion.py 1.73 0.69 1.0 0   # pairs of f and x
```

Output per flight: "in orbit" or "FALLS <date>", the beam impulse, then per year the altitude range, the mean air
and ion drag, the mean beam power and the median float.
