# Ø20 × 120 mm can: several emitters, attitude control and deorbit

**Result (2026-12-08, model estimate, first look; rerun 2026-12-21 with the can's own collection curve).**

- **An emitter on each end cap** moves the craft up or down without turning it.
- **Emitters can steer pitch; coils must steer yaw and roll.** Near the equator the magnetic field lies along
  the pitch axis, so coils are weak exactly there, and a stray magnetic moment swamps the emitters on the other two.
- **Turning the wings broadside is the best way down:** 11 times the drag. From 500 km it takes 35 days in 2024
  and 9 months at solar minimum.
- **A craft that dies at 500 km and stays edge-on can take up to 6 years to fall.** That breaks a 5-year rule.

Axes in normal flight: can along the velocity, wings along the orbit normal, cells up. Craft of
[`CAN_20x120.md`](CAN_20x120.md).

## Deorbit from 500 km

Days from 1 January to 200 km:

| | Drag | 2024 (maximum) | 2019 (minimum) | 2008 (minimum) |
|---|---|---|---|---|
| Edge-on, thruster off | 1× | 270 | 1469 | 1587 |
| Edge-on, braking at full power (1594 mW, ideal converter) | 1× | 152 | 447 | 448 |
| Tumbling, off | 5.7× | 64 | 510 | 516 |
| **Broadside, off** | **11×** | **35** | **279** | **274** |
| Broadside, braking (1099 mW) | 11× | 32 | 155 | 148 |

Braking on top of broadside is worth it only at solar minimum. It needs an emitter on the side of the can.

**Dead craft, always edge-on**, one flight per start year from 1986 to 2020: 0.5 to 6.0 years. Over 5 years
when it dies in 2005, 2006, 2007, 2016 or 2017, the years before a minimum. Tumbling would be much faster,
but a mass centre ahead of the middle makes the craft fly like an arrow, edge-on.

## Torques at 500 km

Mass centre 5 mm ahead of the middle (assumed). nN·m, about the pitch axis except the last row:

| Disturbance | 2024 | 2019 |
|---|---|---|
| Air, 3° off the flow | 0.08 | < 0.01 |
| Air, wings broadside | 7.5 | 0.45 |
| Sunlight on the wings | 0.42 | 0.42 |
| Beam current (3 mA) flowing along the can, 30 µT | 0.11 | less |
| Gravity gradient, largest (at 45°) | 0.17 | 0.17 |
| **Stray magnetic moment, per mA·m² (yaw and roll)** | **30** | **30** |

| Actuator | Torque | Power |
|---|---|---|
| Two emitters on one cap, ±7 mm, sharing 100 nN of thrust | up to 0.7 | none extra while thrusting |
| Emitter on the side, 55 mm from the middle, 20 nN | 1.1 | 55–70 mW alone, 92–154 mW on top of the thrust |
| Same, 100 nN | 5.5 | 457–629 mW alone |
| Coil, 1 mA·m² | 30 in yaw and roll | ~1 mW (7 turns around the wings) to ~16 mW (100 turns in the can) |

Side emitters on all the time (92–154 mW on top of the thrust) fit inside the 1986 flight's margin with an ideal
converter (it survives losing 34 % of 1594 mW, about 540 mW). Sharing the thrust between two cap emitters costs nothing extra.

## Turns

- **To brake with one emitter: yaw 180°.** The wings stay edge-on and the cells stay up. 4 min with a 1 mA·m² coil,
  26 min with two cap emitters side by side. A 180° pitch would leave the cells facing the Earth.
- **To go broadside with emitters: pitch 90°.** ~15 min in 2019 with 20 nN on the side. In 2024, 100 nN cannot hold it
  (200 nN can), unless the mass centre is within about 1 mm of the middle.
- **To go broadside with coils: roll 90°, then yaw 90°.** The can then lies along the field, and the air torque of the
  5 mm offset falls on an axis the coils control (0.25 mA·m² in 2024). Below ~400 km in a maximum, 1 mA·m² no
  longer holds it and the last part is slower.

## Proposed layout

1. Aft cap: two emitters, 7 mm above and below the centre. Thrust and pitch trim.
2. Front cap: one emitter. Braking without a turn.
3. Three coils: around the wings, around the can, and lengthwise inside it.
4. Optional: one emitter on the top and one on the bottom of the can near the front, for pitch when the Sun is
   quiet and the thrust is too small to share.

The holes are 4 mm wide, so a pair fits the Ø20 cap. One HV supply can feed all the emitters if each has its own gate.

## Limits

- **The battery may be the biggest problem.** A 14500 cell has a steel shell (~0.5 cm³). Magnetized to 1 % of
  saturation it is ~8 mA·m², or ~250 nN·m. Measure it, or use a pouch cell. Cell wiring on the wings must cancel its own loops too.
- No PIC run has an emitter off the axis, on the front cap or on the side, or two beams at once.
- The turn times are ideal: one axis, perfect sensors, average 500 km air. There is no 3-axis simulation.
- A magnetometer cannot sense a turn about the field, so pitch needs a Sun or horizon sensor.
- Drag of the tilted craft ignores shadowing between can and wings. Edge-on it matches the flight model (32.6 cm²).
- Below 400 km the plasma is taken from 400 km and the drag from average multipliers.

## Reproduce

```bash
# tudat-sk environment, from the repository root; needs the orbit runs listed in CAN_20x120.md
python spacecraft/flights/scripts/can_20x120_attitude.py torque            # 30 s
python spacecraft/flights/scripts/can_20x120_attitude.py deorbit 2024      # or 2019, 2008
python spacecraft/flights/scripts/can_20x120_attitude.py passive 1986 2020
```
