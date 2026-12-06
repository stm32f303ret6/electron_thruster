# Winged Cylindrical Small-Satellite Sizing Spec (`—o—` Mid-Wing Family)

Frozen hardware, geometry, mass, and power specification for the three edge-on mid-wing (`—o—`) cylindrical spacecraft evaluated across `pic_sims/collection_model/` and `orbit_sims/validation_cases/`.

---

## Geometry & Flight Pose

```text
Front view (ram flow enters page, +z):         Top view (+z flow / thrust aft):

                                                    +---------------------+
                                                    |   Solar Wing (-x)   |
  [==== Wing (-x) ====]( O )[==== Wing (+x) ====]   +---===============---+
                     metal can                      |   Metal Bundle      |==> e- beam (+z)
                     (ØD x L)                       +---===============---+
                                                    |   Solar Wing (+x)   |
                                                    +---------------------+
```

- **Mid-wing symmetry (`—o—`):** two equal flat solar wings extend along `±x` from the metal bundle's vertical centerline (`y = 0`), eliminating the aerodynamic pitch-up torque of an asymmetric `T` and enabling passive weathervane stability when mounted slightly aft of center of mass.
- **No aft overhang:** wing chord `L_p ≤ L` terminates forward of or flush with the aft thruster cap so the wing does not physically obstruct the escaping electron plume.
- **Insulated wings, bare metal bundle:** solar panels are electrically isolated from the closed conducting metal cylinder (`ØD × L`), which encloses the electronics and serves as the sole ambient electron collector.
- **Edge-on aerodynamic model (`orbit_sims/spacecraft.py`):**
  - `A_ram = π r² + W_exp · t_p` (cylinder end cap + wing leading edge, broadside `C_d = 2.2`).
  - `A_parallel = 2 π r L + 2 W_exp · L_p` (cylinder lateral skin + both flat faces of the exposed wings; outer wingtip edges `+2 t_p L_p` exactly cancel the `-2 t_p L_p` wing-root seam on the cylinder, paying grazing shear `C_d,side ≈ 0.068`).
  - `S_ref = A_ram + (C_d,side / C_d) · A_parallel`.

---

## Frozen Spacecraft Table (All Three Sizes)

| Parameter | `can_10x30_winged` | `can_15x90_winged` | `can_20x120_winged` |
|---|---|---|---|
| Metal bundle `ØD × L` | `Ø10.0 × 30.5 mm` | `Ø15.0 × 90.0 mm` | `Ø20.0 × 120.0 mm` |
| Radius `r` / aspect `L/r` | `5.0 mm` / `6.1` | `7.5 mm` / `12.0` | `10.0 mm` / `12.0` |
| `r / λ_D` (`λ_D = 1.965 mm`) | `2.54` | `3.82` | `5.09` |
| Bare collector skin `A_skin` | `11.15 cm²` | `45.95 cm²` | `81.68 cm²` |
| Exposed wing span `W_exp` (total tip-to-tip) | `80.0 mm` (`90.0 mm`) | `40.0 mm` (`55.0 mm`) | `50.0 mm` (`70.0 mm`) |
| Wing chord `L_p` × thickness `t_p` | `30.0 × 0.45 mm` | `80.0 × 0.45 mm` | `110.0 × 0.45 mm` |
| Active wing planform `A_wing = W_exp · L_p` | `24.0 cm²` | `32.0 cm²` | `55.0 cm²` |
| Body mass + wing mass (`0.15 g/cm²`) | `10.0 + 3.6 = 13.6 g` | `28.0 + 4.8 = 32.8 g` | `55.0 + 8.3 = 63.3 g` |
| Effective drag area `S_ref` @ `500 km` | `2.93 cm²` | `5.24 cm²` | `9.10 cm²` |
| Ballistic coefficient `m/(C_d S_ref)` @ `500 km` | `21.1 kg/m²` | `28.5 kg/m²` | `31.6 kg/m²` |
| Raw orbit-avg solar (`10.21 mW/cm²`, `1361 × 0.30 × 0.25` basis) | `245 mW` | `327 mW` | `561 mW` |
| Housekeeping `P_hk` (MCU + low-duty RF) | `15 mW` | `25 mW` | `35 mW` |
| **Net beam power cap (conservative: `0.25` duty, `90%` pack, `80%` HV conv)** | **`164 mW`** | **`215 mW`** | **`376 mW`** |
| **Net beam power cap (eq. zenith `1/π`, `90%` pack, `80%` HV conv)** | **`213 mW`** | **`279 mW`** | **`487 mW`** |
| PIC collection calibration stage | `collection.slender_curve` | `collection.can_15x90_curve` | `collection.can_20x120_curve` |

---

## Internal Hardware Fit Summary (COTS Reference Parts)

1. **`can_10x30_winged` (`Ø9.7 × 25.5 mm` internal bay + `4.7 mm` gun gap, `10.0 g` body):**
   - Custom narrow strip PCB (`8.5 × 24 mm`, QFN MCU/RF transceiver like CC1310 `4×4 mm` + passives), `1×` or `2×` pin Li-ion cells (Panasonic CG-320B `Ø3.65 × 20.0 mm`, `56 mWh` each, `0.55 g`), MEMS cold-cathode die (`< 5 × 5 mm`), discrete SMD Cockcroft–Walton HV boost (`3.7 → 350 V`, `< 1 mA`), `0.15 mm` Al/Ti shell.
   - Tight custom packaging (ChipSat-in-a-can class).
2. **`can_15x90_winged` (`Ø14.5 × 84 mm` internal bay + `4.7 mm` gun gap, `28.0 g` body):**
   - Standard `10440` cylindrical Li-ion cell (`Ø10 × 44 mm`, `~1.2 Wh`, `~9 g`), `12 × 36 mm` COTS avionics/comms/ADCS PCB, miniature HV boost module (`≤ 12.7 mm`), MEMS cold cathode (`< 5 × 5 mm`), `0.25 mm` Al shell.
   - Comfortably accommodates off-the-shelf components while staying near the 1-gun regime.
3. **`can_20x120_winged` (`Ø19.4 × 114 mm` internal bay + `4.7 mm` gun gap, `55.0 g` body):**
   - Standard `14500` cylindrical Li-ion cell (`Ø14 × 50 mm`, `~3 Wh`, `~20 g`), `16 × 55 mm` avionics + magnetorquer PCB, COTS HV boost module, MEMS cold cathode (with room for multi-tip array if 2+ guns are desired), `0.3 mm` Al shell.
4. **Solar wings (all three):**
   - Triple-junction GaAs (`30%` EOL, `140 µm` cell + `100 µm` CMG coverglass + `210 µm` polyimide/FR-4 backing = `0.45 mm` total, `0.15 g/cm²`).
   - Conservative orbit-average solar flux is the README's body-mounted worked example (`1361 × 0.30 × 0.25 = 102.1 W/m²`), reduced by `0.90` packing factor and `0.80` HV converter efficiency after subtracting `P_hk`; exact equatorial zenith-pointing geometry (`<cos θ> = 1/π = 0.3183`, `0.90` packing, `0.80` conv) is tracked alongside as the nominal equatorial supply.

---

## PIC Calibration Matrix (4 Measured Diameters)

| Stage | Geometry `ØD × L` | `r / λ_D` | `L / r` | Cell | Biases | Status |
|---|---|---:|---:|---|---|---|
| `collection.slender_curve` | `Ø10.0 × 30.5 mm` | `2.54` | `6.1` | `0.5 mm` | `+4.4, +14, +40 V` | Committed (PASS) |
| `collection.can_15x90_curve` | `Ø15.0 × 90.0 mm` | `3.82` | `12.0` | `1.0 mm` | `+4.4, +14, +40 V` | Planned (Step 2) |
| `collection.can_20x120_curve` | `Ø20.0 × 120.0 mm` | `5.09` | `12.0` | `1.0 mm` | `+4.4, +14, +40 V` | Planned (Step 3) |
| `pocketqube.fixed_bias_can` (`big`) | `Ø37.4 × 114.0 mm` | `9.51` | `6.1` | `1.0 mm` | `+4.4, +40, +100 V` | Completed in `future_work/` |
