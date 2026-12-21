# The Ø20 × 120 mm winged can: geometry, mass, power and parts

The one craft of `spacecraft/`. Every flight in [`../flights/`](../flights/README.md) and every 3D run in
[`../wings_3d/`](../wings_3d/README.md) and [`../wings_flow_field/`](../wings_flow_field/README.md) uses this body.
Its TudatPy body is `orbit_sims/validation_cases/can_20x120_winged/`; its CAD model is
[`cad/winged_can.scad`](cad/winged_can.scad).

![The can, cells up](cad/imgs/winged_can_front.png)

## Layout and flight pose

- **A closed metal can with two flat solar wings on its sides (`—o—`).** The wings run the full length of the
  can, so their trailing edges are flush with the aft cap and nothing sits in the beam.
- **Edge-on flight.** The can's axis points along the velocity, the wings stick out along the orbit normal
  and the cells face zenith. Near-equatorial orbit (0.5°).
- **The thruster is the 1.5 mm gun of `capstone.emission`**, inside the aft cap: exit hole Ø4 mm, 2.3 mm long
  ([`cad/imgs/winged_can_thruster.png`](cad/imgs/winged_can_thruster.png)).
- **Bare-metal wing backs.** The cells face up under cover glass and are insulated. The back of each wing is
  bare metal at the can's potential, so the can and both backs collect electrons
  ([`cad/imgs/winged_can_back.png`](cad/imgs/winged_can_back.png)). Insulated backs were not simulated on this can.

## Numbers

| | |
|---|---|
| Can `ØD × L` | Ø20 × 120 mm (radius 10 mm, `L/r` = 12) |
| `r / λ_D` at the plasma of the collection runs (`λ_D` = 1.965 mm) | 5.09 |
| Wings, each | 60 mm span × 120 mm chord × 0.45 mm; 140 mm tip to tip |
| Wing area / cells | 144 cm² / 130 cm² (90 % packing) |
| Bare metal | can 81.7 cm², wing backs 144 cm² |
| Mass | **77 g: 55 g body (assumed) + 22 g wings (0.15 g/cm²)** |
| Drag area `S_ref` (edge-on, `C_d` 2.2) | 14.8 cm²; `C_d S_ref` = 32.6 cm² |
| Ballistic coefficient `m / (C_d S_ref)` | 23.6 kg/m² |
| Beam power, orbit average | **1594 mW**: 136.1 mW/cm² × 30 % cells × 0.305 sun factor × 90 % packing × 144 cm², minus 20 mW housekeeping (assumed), ideal converter |

`S_ref` = `π r²` + wing leading edges + (0.0675 / 2.2) × (can side + both wing faces), as in `orbit_sims/spacecraft.py`.
The sun factor is the year mean of a flat zenith wing in the near-equatorial orbit
([`../flights/scripts/beta_by_orbit.py`](../flights/scripts/beta_by_orbit.py)).

## Wings

Triple-junction GaAs cells, 30 % at end of life: 140 µm cell + 100 µm cover glass + 210 µm polyimide/FR-4 backing
= 0.45 mm and 0.15 g/cm². The bare metal of the back is taken out of that backing.

## Parts (paper fit, nothing built)

From the parts study of the earlier `can_20x120_winged` (git history, commit `b864664`, made with the 4.7 mm gun):

- Inside: Ø19.4 mm (0.3 mm Al shell).
- One 14500 Li-ion cell (Ø14 × 50 mm, ~3 Wh, ~20 g).
- A 16 × 55 mm board for the avionics and magnetorquer driver.
- The HV supply: [`ELECTRONICS.md`](ELECTRONICS.md) (LT8304-1 flyback, out of scope since 2026-12-10).
- The cold-cathode emitter and its gun. The holes are 4 mm wide, so two emitters fit the aft cap
  ([`../flights/CAN_20x120_ATTITUDE.md`](../flights/CAN_20x120_ATTITUDE.md)).

Standard PocketQube boards (~42 mm) do not fit.

## Evidence for this body

| What | Where |
|---|---|
| Settled RZ collection curve, can alone, 4.4/14/40 V | `concept/collection_model/can_20x120_curve/` |
| Collection with the wings, 3D, 14/40/80 V | [`../wings_3d/`](../wings_3d/README.md) |
| Collection and ion drag with plasma flow and magnetic field, 3D, 14/40 V | [`../wings_flow_field/`](../wings_flow_field/README.md) |
| Ion drag of the can, 2D | [`../ion_drag/`](../ion_drag/README.md) |
| Free falls from 450 and 500 km, 2019 and 2024 | `orbit_sims/validation_cases/can_20x120_winged/` |
