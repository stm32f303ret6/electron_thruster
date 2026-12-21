# Thruster electronics for the Ø20 × 120 mm can

**Out of scope (2026-12-10).** The mission model now takes the HV converter as ideal (efficiency 1.0) in every
result; converter efficiency is outside this project. This study, done with the earlier 80 % assumption, is kept
as background for a later hardware design. Its numbers also predate the can's own collection curve (2026-12-21):
the current figures are in [`CAN_20x120.md`](../flights/CAN_20x120.md).

**Proposal (2026-12-08, paper design, nothing built).** Make the −500 V with a flyback converter:
**LT8304-1 chip + Sumida 13324-T087 transformer**, straight from one Li-ion cell. With its datasheet
efficiency the can survives the 1989–92 solar maximum, with about 5 % of power to spare. Two XP Power
A05N-12 modules, the first idea, fall in October 1989.

## What the can needs

From the model of [`CAN_20x120.md`](../flights/CAN_20x120.md), cancelling all the drag:

| | Voltage, median | Current, median / 99 % | Beam power, mean / 99 % / max |
|---|---|---|---|
| 1989, 500 km | 296 V | 3.5 / 7.1 mA | 1.14 / 2.9 / 5.4 W |
| 2024, 500 km | 261 V | 2.6 / 6.5 mA | 0.80 / 2.7 / 4.3 W |
| 2019, 450 km | 147 V | 0.56 / 1.6 mA | 0.10 / 0.25 / 0.38 W |

- Voltage adjustable from about 90 to 500 V. Solar power at the converter input: 1594 mW, orbit average.
- Limiting the beam to 2.4 W costs nothing: the thrust moves to other parts of the orbit.
- Inside diameter 19.4 mm (0.3 mm shell).

## Options

| Option | Output | Efficiency | Size (mm) | Fits? |
|---|---|---|---|---|
| **LT8304-1 + 13324-T087** | 400 V circuit: 6 mA from 4 V, 20 mA from 12 V | 72 % peak from 4 V, 85 % from 12 V | transformer 18 × 13.5 × 12.5 | **yes** |
| XP Power A05N-12 [2] | 2 mA at 500 V, less below | ≥ 45 % at full load | 23.4 × 11.4 × 6.4 | yes, but too weak |
| Pico 5VV500S [3] | 8 mA, 220–500 V | 81 % at full load | 36.3 × 31.5 × 10.2, 25 g | no |
| Bellnix PHV12-0.5K10000N [4] | 10 mA, −500 V | 72 % | 60 × 40 × 20 | no |

## Circuit

```text
 Li-ion cell ──► LT8304-1 + T1 (1:10) ──► D1, C1 ──┬─ OUT+ ──[shunt]──► can skin
 3.0–4.2 V          ▲                              │
                    │ DAC sets the voltage         └─ OUT− ──[R, arc limit]──► cathode (−90 to −500 V)
                    └── microcontroller ◄── shunt (beam current), divider (voltage)
```

The output is isolated, so tying OUT+ to the skin makes the cathode negative. Start from the 400 V circuit
on page 24 of the datasheet [1] and change:

| Part | 400 V circuit | Here | Why |
|---|---|---|---|
| R_FB | 392 kΩ | ~487 kΩ | 500 V full scale |
| D1 | 600 V | 1 kV, fast | it sees 500 V + 10 × 4.2 V, plus ringing |
| C1 | 0.15 µF, 600 V | 0.15 µF, 1 kV | margin |
| R_REF | 10 kΩ | 10 kΩ + DAC current | more DAC current, lower voltage |

**Fit.** The transformer's 13.5 × 12.5 mm section has an 18.4 mm diagonal, so it needs a cutout in the
board and insulating film against the shell. On top of a 1 mm board, the board can be only 13.9 mm wide there.

## Flight check, 1986–1992

450 km on 1 January 1986, moving between 450 and 500 km. Later maxima are weaker and were not flown.

| Converter | Lowest altitude, 1989–92 |
|---|---|
| 80 % at any load (the assumption so far) | 495 km |
| **LT8304-1 from one cell** | **490 km** |
| LT8304-1 at 12 V behind a 93 % boost | 484 km |
| 68 % at any load | 488 km |
| 64 % at any load | falls May 1991 |
| Two A05N-12, datasheet maximum input current | falls October 1989 |

Margin left with the LT8304-1 from one cell:

| What it loses | Outcome |
|---|---|
| 5 % of the solar power (80 mW) | in orbit, 476 km |
| 7 % of the solar power | falls October 1991 |
| 10 % of the electron current | in orbit, 482 km |
| 20 % of the electron current | falls April 1991 |

**So the emitter's gate or heater must use less than about 80 mW.** A small filament heater would take far more.

## Still needed around the converter

1. **Emitter drive, the main open item.** 500 V across the 1.5 mm gap is 0.33 V/µm, usually too little for a
   cold cathode. It needs a gate supply of its own, floating at cathode potential.
2. **Emitter current limit.** Left free, the gun draws up to 10.8 mA at 500 V (5.4 W), over the 2.4 W limit.
3. **Overvoltage clamp.** The converter needs a minimum load (0.4 mA at 400 V). If the beam stops, switch it off.
   In quiet years the beam needs less than that, so it runs in pulses.
4. **Heat path.** About 0.5 W of loss at 1.1 W of beam, conducted to the shell.

## Limits

- The efficiency is read off a plot for 400 V output and used at equal power for every voltage.
- The lowest input measured there is 4 V. A cell spends most of its time at 3.3–4.0 V; the chip runs from 3 V,
  but efficiency and maximum power will be somewhat lower.
- The chip's feedback accuracy is specified only for about 375–625 V here. Below that, the microcontroller
  must correct the voltage from the divider.
- Not checked: transformer insulation at 500 V DC, stock, outgassing, radiation (the chip and the cell are commercial parts).

## Bench test, in this order

1. Build the circuit and measure efficiency at 150, 260, 300 and 500 V, 0.5 to 2.4 W, from 3.3, 3.7 and 4.2 V.
   **Pass: 70 % or more at 300 V and 1.1 W from 3.7 V.** Below 68 % the can has almost no margin.
2. Throttle from 90 to 500 V with the DAC.
3. Short the output, then open it.
4. If efficiency is short, try a transformer wound for 1–2 W before changing the chip.

**500 V at several mA can kill.** Discharge C1 before touching the board.

## Reproduce

```bash
# tudat-sk environment, from the repository root; needs the orbit runs listed in CAN_20x120.md; ~3 min each
python spacecraft/flights/scripts/can_20x120_converter.py lt8304
python spacecraft/flights/scripts/can_20x120_converter.py lt8304 --power 0.95
python spacecraft/flights/scripts/can_20x120_converter.py a05n      # or lt8304-12v, 80, 68, 64
```

The tables above ran on 2026-12-08, with the 80 % converter of the time. From 2026-12-10, when the supply became
ideal, the script divided it by a fixed 0.80 and gave the converter 25 % more input power than the wings make;
fixed on 2026-12-21 (it now divides by `CONV`). No result in this file used the faulty version.

## Sources

1. [LT8304/LT8304-1 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/lt8304.pdf), read as revision 8304fa: Table 1 (transformers) and page 24.
2. [XP Power A series datasheet](https://www.xppower.com/portals/0/pdfs/SF_A_Series.pdf), June 2026.
3. [Pico VV & SVV series, 100–500 V](https://www.picoelectronics.com/series/vv-svv-100-500v/), 2026 rev 1.
4. [Bellnix PHV12-0.5K10000N at DigiKey](https://www.digikey.com/en/products/detail/bellnix-co-ltd/PHV12-0-5K10000N/11205554), distributor data.
