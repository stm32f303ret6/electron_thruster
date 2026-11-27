# orbit_sims: where the mission demand comes from

A small satellite is propagated with TudatPy while an idealised thruster
fires continuously to cancel drag exactly. Altitude is therefore held, and the
per-row drag force is the thrust a real station-keeping system would have to
supply. Every exported pose is enriched with IRI-2020 electron density and
electron/ion temperature, so the ionosphere the vehicle flies through comes
out alongside the demand it creates.

The deliverable is the CSV. Nothing here knows about thrusters, voltages or
particles. Picking scenario conditions from this CSV and validating them with
particles is the job of `pic_sims/`.

## Environment

```bash
conda activate tudat-sk        # tudatpy 1.0.0, iricore 1.9.0
```

External data this needs, none of it vendored:

| what | where | refresh |
|---|---|---|
| SPICE kernels | Tudat's bundled standard set | `spice.load_standard_kernels()`, automatic |
| Space weather (F10.7/Ap) | `space_weather/sw19571001_extended.txt` | CelesTrak file of 2026-11-27, monthly predictions made daily (see "Space weather" below); NRLMSISE-00 and the capped thruster read it |
| IRI solar indices | `<iricore>/data/index/{apf107.dat, ig_rz.dat}` | `python -c "import iricore; iricore.update()"` (needs internet) |

The run refuses to start if the IRI index does not cover the whole mission
span. A year-long propagation that discovers on day 300 that its index file
stopped in month 9 has wasted the whole run.

## Usage

```bash
cd orbit_sims
python3 run_station_keeping.py --list
python3 run_station_keeping.py 400km_station_keeping_chipsat            # full year, ~13 min CPU
python3 run_station_keeping.py 400km_station_keeping_chipsat --days 1   # smoke test, ~2 s
```

Output lands in `validation_cases/<case>/results/`:

- `station_keeping.csv`, the artifact (gitignored; ~10 MB for a year)
- `config_used.yaml`, the fully merged config that produced it (tracked)

`--days N` overrides the duration in both the live config and the raw dict,
so `config_used.yaml` records what actually ran rather than what the file said.

Stopping and resuming:
- After every arc the run saves `results/checkpoint.pkl`: the orbit state,
  the CSV size, the running statistics and the capped thruster's controller.
- `--resume` cuts the CSV back to that size and goes on from the next arc.
  A resumed run writes the same CSV, byte for byte, as an uninterrupted one
  (tested on a capped case stopped mid-arc).
- The checkpoint is removed when the run ends. Without `--resume`, a run
  starts from the beginning.
- `bash rerun_queue.sh [JOBS]` runs every case listed in `rerun_pending.txt`
  with `--resume` (logs in `rerun_logs/`).
- `bash stop_runs.sh` stops it, together with
  `future_work/pocketqube_pic_stages/mission_cycle/run_cases.sh`. Starting
  either queue again resumes each case.

### Free fall (`mission.thruster: off`)

The same runner flies a case with no thruster: the drag-cancelling
acceleration is left out, the orbit decays, and the run stops at
`orbit.decay_floor_km` (re-entry) or the end of the mission. The output is
`free_fall.csv` (same columns minus the three IRI ones: a lifetime needs no
plasma, and multi-year runs would outrun IRI's solar index), and the summary
prints the re-entry date or the final altitude. This is the baseline the
station-keeping result is compared against. Unlike the thrust demand, the
decay rate depends on mass through the ballistic coefficient m / (Cd·S_ref).

The `*_free_fall_*` cases run 5 years at a 120 s step (the lifetime is set by
the atmosphere model, not by integrator error; 60 s and 120 s re-enter the
3.1 g slender can from 400 km at the same minute) with hourly output.

### Case families

Names read `<altitude>km_<mode>_<body>[_<orbit>][_2019]`; no orbit suffix
means near-equatorial (0.5°), no year suffix means 2024 (near solar
maximum), `_2019` is the solar-minimum year.

| family | body | orbits | years | altitudes |
|---|---|---|---|---|
| `*_station_keeping_slender*` (the mission body) | slender can, r 5 mm × h 30 mm, 3.1 g, axial | eq, `_iss` (51.6°), `_sso` (J2 sun-synchronous inclination, ascending node 10:30 local time at the start epoch) | 2024, 2019 | 400, 500, 550 km |
| `*_free_fall_slender*` | the same, thruster off | eq, iss, sso | 2024, 2019 | 400, 500, 550 km |
| `*_station_keeping_chipsat` / `*_lateral_*_chipsat` (earlier) | squat can, r = h = 5 mm, axial / broadside | eq | 2024 | 400, 500, 550 km |

On an inclined orbit the ellipsoidal altitude swings ±10–20 km with latitude
(a circular radius over an oblate Earth) and averages 10–15 km above the
nominal value; the nominal altitude is the semi-major axis minus the
equatorial radius, the usual convention.

## Physics summary

1. Drag cancel (`mission.thruster: cancel`) ⇒ `drag_N` ≡ thruster demand. A custom acceleration of
   magnitude `|a_drag|` is applied along the wind-free airspeed direction
   (`v − ω × r`). The exported drag comes from the independently saved
   aerodynamic acceleration norm, not from the cancelling acceleration, so the
   number does not depend on the cancel direction being perfect.
2. Dynamics: EGM96 spherical harmonics (8×8), NRLMSISE-00 aerodynamics,
   Sun/Moon point-mass, cannonball SRP. Sun/Moon and SRP are kept; this port
   dropped the solar power ledger, not the physics.
3. Near-circular setup: a two-body circular speed inserted into the real J2
   field is ~0.07 % too slow at the equator, which would excite a spurious
   ~10 km once-per-orbit altitude breathing and contaminate the drag
   statistics. The initial tangential speed is boosted by the J2 equatorial
   factor.
4. Arcs: monthly arcs chained state-to-state (bounded memory), 60 s fixed
   RKF7(8), decimated to the 300 s CSV grid, seam rows deduplicated.
5. IRI preset `"default"`: the full switch set, which is what enables Te and
   Ti. (The predecessor used `"default_edens"`, which zeroes `jf[1]` and
   returns electron density only.) iricore maps IRI's internal sentinels to
   NaN, so the validity check is `np.isfinite(x) and x > 0`, and a bad value
   raises with the offending pose rather than writing a silent NaN.
6. 120 km floor: the propagation terminates below `orbit.decay_floor_km`,
   which defaults to 120 km. That is also the bottom of IRI's Te/Ti validity
   range, so one guard covers both.

## CSV schema

| column | units | source |
|---|---|---|
| `timestamp_utc` | ISO-8601 UTC | propagation epoch |
| `altitude_km` | km, ellipsoidal WGS-84 | dependent variable |
| `latitude_deg` | deg, geodetic | dependent variable |
| `longitude_deg` | deg east, wrapped to [−180, 180) | dependent variable |
| `electron_density_m3` | m⁻³ | IRI-2020 |
| `electron_temperature_K` | K | IRI-2020 |
| `ion_temperature_K` | K | IRI-2020 |
| `drag_N` | N | mass × aerodynamic acceleration norm |

The environment columns are spacecraft-independent. Because drag is cancelled
the altitude holds, so ρ(t), n_e(t), Te(t) and Ti(t) do not depend on the
vehicle that flew through them. Only `drag_N` carries the geometry. One
13-minute run per altitude therefore serves a whole design space.

The 300 s cadence gives ~19 samples per orbit, which resolves the diurnal
n_e/Te/Ti swing, so day-vs-night design points can be read straight off the
CSV.

## Config schema

Overrides live in `validation_cases/<case>/inputs/config.yaml` and are merged
strictly over `config.py:DEFAULTS`: an unknown key aborts the run instead of
silently doing nothing.

| key | default | meaning |
|---|---|---|
| `mission.start_utc` | `2024-01-01T12:00:00` | 2024 is fully observed → real historical F10.7/Ap, near solar max |
| `mission.duration_days` | 365.0 | |
| `mission.arc_days` | 30.0 | propagation arc length (memory bound) |
| `mission.output_step_s` | 300.0 | CSV cadence; must be an integer multiple of the integration step |
| `mission.integration_step_s` | 60.0 | fixed RKF7(8) step |
| `mission.thruster` | `cancel` | `cancel` holds altitude (drag = thrust demand); `off` flies the orbit with no thruster until re-entry, see below; `capped` flies a power-limited thruster with altitude feedback (`thruster.py`, the `thruster` group: `power_W`, `target_altitude_km`, `capability` table/iri, `collecting`, `update_s`, `mean_tau_s`), written to `capped.csv` with a `thrust_N` column |
| `spacecraft.drag_scale` | 1.0 | multiplies Cd in either drag model (uncertainty bands) |
| `orbit.initial_altitude_km` | 400.0 | |
| `orbit.inclination_deg` | 0.5 | near-equatorial |
| `orbit.eccentricity` / `raan_deg` / `argp_deg` / `true_anomaly_deg` | 0.0 | |
| `orbit.decay_floor_km` | 120.0 | terminate below this; also the IRI Te/Ti floor |
| `orbit.space_weather_file` | `space_weather/sw19571001_extended.txt` | CSSI file for NRLMSISE-00 (relative to `orbit_sims/` or absolute); `null` = Tudat's bundled `sw19571001.txt` (the runs before 2026-11-27) |
| `spacecraft.mass_kg` | 0.1 | |
| `spacecraft.cylinder_radius_m` / `cylinder_height_m` | 0.005 / 0.005 | |
| `spacecraft.cd` / `cr` | 2.2 / 1.2 | broadside drag, radiation-pressure coefficient |
| `spacecraft.rotation` | `axial` | `axial` \| `lateral` \| `tumbling` — see below |
| `spacecraft.drag_model` | `dria_shape` | `dria_shape` (default since 2026-11-27, `gsi.py`) \| `legacy` (the folded constant area below; the runs before 2026-11-27) |
| `spacecraft.dria_alpha` | 1.0 | energy accommodation, Koppenwallner convention (`dria_shape`) |
| `spacecraft.dria_sigma_t` | 1.0 | side-wall tangential accommodation (`dria_shape`; DRIA is fully diffuse) |
| `spacecraft.dria_wall_T_K` | 300.0 | wall temperature (`dria_shape`) |
| `spacecraft.sigma_t` | 0.9 | tangential momentum accommodation (`legacy`, held poses only) |
| `spacecraft.exospheric_T_K` | 1000.0 | FIXED neutral temperature for `Cd_side` (`legacy`) |
| `spacecraft.mean_mass_amu` | 16.0 | FIXED neutral mass for `Cd_side` (`legacy`) |
| `gravity.sh_degree` / `sh_order` | 8 / 8 | EGM96 |

### Rotation semantics

`rotation` sets the drag reference area and is the biggest single lever in the
config.

| rotation | ram silhouette | parallel surface | S_ref @ r = h = 5 mm |
|---|---|---|---|
| `axial` | end cap, πr² | side wall, 2πrh | **8.34e-5 m²** |
| `lateral` | side rectangle, 2rh | both caps, 2πr² | **5.48e-5 m²** |
| `tumbling` | Cauchy mean A_ext/4 | — | **7.85e-5 m²** |

Both held poses fold two drag coefficients into one effective area, because
TudatPy's constant-coefficient aero interface takes a single scalar:

```
rho v²/2 · (Cd·A_ram + Cd_side·A_parallel) = rho v²/2 · Cd · [A_ram + (Cd_side/Cd)·A_parallel]
```

`Cd_side = sigma_t · (v_mp/v_orbit) / sqrt(pi)` ≈ 0.068 for this body at
400 km. A surface edge-on to a hyperthermal flow sees molecules only through
their thermal spread, so the coefficient collapses from ~2.2 broadside to
~0.07. Dropping that term from `lateral` while keeping it in `axial` would
make the two poses an apples-to-oranges comparison (~10 % on this squat body).

A point that surprises people: at r = h the cap disc πr² is larger than the
side rectangle 2rh, so for the squat anchor body broadside is the low-drag
pose. A slender body (h > 1.571·r) reverses it.

### Drag model (`spacecraft.drag_model`)

The section above describes the `legacy` model. Its form is right: the
side-wall term is exactly Sentman's (1961, LMSC-448514) cylinder at zero angle
of attack. Its inputs are not: a fixed 1000 K and 16 amu and the inertial
speed. Near solar maximum that understates drag by about 10 %. At high
altitude near solar minimum, where helium matters, it understates it more
(`future_work/pocketqube_pic_stages/mission_rough/DRAG_GSI_LITERATURE.md`).

`dria_shape` (`gsi.py`, the default) follows current practice:
- DRIA, i.e. Sentman's flat-plate equations with an energy accommodation
  coefficient (Koppenwallner convention, as in ADBSat).
- At every step, the speed ratio is computed per species (He, O, N₂, O₂,
  Ar, H, N, anomalous O) from the airspeed relative to the rotating
  atmosphere and the local NRLMSISE-00 temperature and number densities.
  The species are weighted by mass.
  - Airspeed and temperature come from Tudat's flight conditions through
    `custom_aerodynamic_force_coefficients`.
  - The number densities come from `msis.py`, the same NRLMSISE-00 C library
    called with Tudat's inputs at the vehicle's altitude, latitude, longitude
    and time.
  - Tudat's own number-density inputs are not used. In tudatpy 1.0
    `getCurrentNumberDensity` caches the first step's values and never
    refreshes them (`flightConditions.h`).
  - Before 2026-11-27 they were used, so composition stayed at the first
    step. Against live composition that understated drag at the 2030
    minimum, for a run started in 2024: by 3 % at 500 km, 8 % at 600 km and
    14 % at 700 km.
- The result is carried over to the density model's convention, a sphere
  with Cd ≈ 2.2:

  ```
  Cd_body = spacecraft.cd · C_body(DRIA) / C_sphere(DRIA)      on the ram area
  ```

  - `axial`: front cap + side wall + rear cap, on πr².
  - `lateral`: Sentman's crossflow cylinder (Bessel closed form) + the two
    caps, on 2rh.
  - `tumbling` keeps the legacy Cauchy model.

  Applying a physical Cd directly to NRLMSISE-00 would double-count, because
  that model was built on Cd ≈ 2.2. The ratio barely depends on alpha.

Checks:
- `gsi.py` reproduces the Sentman check (3.187 for 500 km, 1300 K, O,
  α = 1) and the literature's cylinder/sphere ratio (1.49–1.51).
- On the 500 km slender case in January 2024, the drag-weighted drag is
  ×1.081 the legacy value, against an annual literature estimate of ×1.10.
  This was measured with the frozen composition; over a few days in January
  that changes it by well under 1 %.
- `msis.py`'s total mass density matches Tudat's flight-condition density to
  5e-9 at every call along a propagation. Its inputs are the previous day's
  observed F10.7, the observed 81-day centred F10.7, the daily Ap, and the
  epoch in UTC.
- The station-keeping thrust (`drag_cancel`) reads the live coefficient, so
  altitude stays held.
- `drag_model: legacy` reproduces the earlier CSVs bit for bit.
- The legacy CSVs are archived locally in
  `validation_cases_results_legacy_20261126.tar.gz` (ignored by git).

The SRP area and the `S_ref` / ballistic coefficient printed in the run
banner remain the legacy folded values.

### Space weather (`orbit.space_weather_file`)

CelesTrak's `sw19571001.txt` has three parts:
- observed days (every field);
- NOAA's 45-day forecast (every field);
- monthly predictions to about 15 years ahead (F10.7 and sunspot number
  only, the Kp/Ap fields blank).

Tested with tudatpy 1.0 on 2026-11-27, Tudat's NRLMSISE-00:
- reads that blank as **Ap = 0**, an unusually quiet geomagnetic field. At
  500 km the density then comes out 26–37 % below the same day at Ap = 15
  (2027–2030);
- takes the nearest month's values between the monthly points, with a single
  "Julian day out of bounds" warning.

So any run that flies past the end of the daily data has too thin an
atmosphere from then on. With Tudat's bundled file that date is 2025-08-14.

`space_weather/extend_space_weather.py` turns the monthly predictions into
daily lines:
- F10.7 and sunspot number are interpolated linearly in time.
- Kp, Ap, Cp and C9 are copied from the observed day 11 years earlier (one
  solar cycle).

The default `sw19571001_extended.txt` was made from CelesTrak's file of
2026-11-27 (`sw19571001_celestrak_20261127.txt`): observed to 2026-11-26,
forecast to 2027-01-10, predictions to 2041-10-01.

Effect on the validation cases:
- Observed data before 2025 are identical in the bundled and the new file.
- CelesTrak revised 150 days of 2025.
- So runs that end before 2025 do not change. They are the 2019 cases, the
  one-year 2024 station-keeping cases, and the 2024 free falls that re-enter
  in 2024.
- The 2024 free falls that last into 2025 or beyond were re-run with the new
  file (`rerun_pending.txt`).

## What was left out of the port

Deliberately dropped from the pre-refactor orbit step: the solar power
ledger, the propulsion/calibration blocks, summary gates, plots, and the
IGRF/B-field columns. Cube and box shapes are gone too; one cylinder, three
poses.
