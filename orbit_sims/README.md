# orbit_sims: where the mission demand comes from

A small spacecraft is propagated with TudatPy while an idealised thruster fires continuously to cancel drag exactly. Altitude is therefore held, and the per-row drag force is the thrust a real station-keeping system must supply. Every exported pose is enriched with IRI-2020 electron density and electron/ion temperature, turning each orbit into the `(drag_N, n_e, Te, Ti)` timeseries consumed by `model/`.

All orbit runs of the project are here, for every can:

| folder in `validation_cases/` | thruster | what it holds |
|---|---|---|
| `held/` | cancels drag | one orbit per altitude and year, shared by every can |
| `slender_can/`, `can_10x30_winged/`, `can_10x90_winged/`, `can_20x120_winged/` | off | the free falls of each can |

**Why held orbits are shared.** With drag cancelled, the orbit does not depend on the can. Separate runs of these four cans at the same altitude and year stay within 82 m of each other, see the same plasma (typically within 0.3 %), and their drags keep a constant ratio (within 0.2 %): the ratio of their drag areas. `held.py` returns that ratio for any can. Free fall depends on mass and drag area, so it is run per can.

Every cylinder is flown **axial (end-on)**: drag always faces the end cap ($\pi r^2$, $C_d = 2.2$), while the parallel side wall ($2\pi r h$) pays free-molecular grazing shear friction ($C_{d,\mathrm{side}} \approx 0.068$). Broadside (`lateral`) and `tumbling` modes are excluded by schema.

## Environment

```bash
conda activate tudat-sk        # tudatpy 1.0.0, iricore 1.9.0
```

External data (none vendored):

| what | where | refresh |
|---|---|---|
| SPICE kernels | Tudat's bundled standard set | `spice.load_standard_kernels()`, automatic |
| Space weather (F10.7/Ap) | `~/.tudat/resource/space_weather/sw19571001.txt` | shipped with Tudat; NRLMSISE-00 reads it |
| IRI solar indices | `<iricore>/data/index/{apf107.dat, ig_rz.dat}` | `python -c "import iricore; iricore.update()"` (needs internet) |

The runner refuses to start if the IRI index does not cover the full mission span.

## Usage

```bash
conda activate tudat-sk
cd orbit_sims
python3 run_station_keeping.py --list
python3 run_station_keeping.py --list --geometry held
python3 run_station_keeping.py held/450km_station_keeping_2024
python3 run_station_keeping.py held/450km_station_keeping_2024 --days 1   # 1-day smoke test; overwrites the committed CSV: git restore it after
```

Output lands in `validation_cases/<folder>/<case>/results/`:

- `station_keeping.csv` (or `free_fall.csv` when `mission.thruster: off`)
- `config_used.yaml`, the fully merged config that produced the run

The held runs of 1986–2025 (122 runs, ~700 MB) are committed, because `model/simple_model.py --all` and the flights
in `spacecraft/flights/` read them. Free falls and all other results stay out of git. Commit a held run again only
when its physics changes: git keeps every version.

Unit tests:

```bash
PYTHONPATH="" PYTHONNOUSERSITE=1 python -m pytest tests/ -q
```

## The chipsat cases (`slender_can`)

**Why 16 cases (`4 × 2 × 2 = 16`):**

- **4 altitudes:** `400, 450, 500, 550 km`
- **2 modes:** `station_keeping` (thruster on, 1 yr, 300 s step) and `free_fall` (thruster off, up to 5 yr / 120 km floor, 3600 s step) → 8 cases per solar epoch
- **2 solar epochs:** `2024` (solar maximum) and `2019` (solar minimum) → **16 cases total**

All 16 simulate the bare slender cylinder ($r = 5\text{ mm}$, $h = 30\text{ mm}$, volume $2.36\ \mathrm{cm}^3$, $m = 10\text{ g}$, no deployed solar wings, flown axial) in the **near-equatorial (`0.5°`)** orbit — the most favorable orbit for an electron thruster (densest equatorial ionosphere, ~3× lower floating potential than SSO, weakest geomagnetic field ~30 µT matching the 3D transverse-B PIC validation):

| geometry | altitudes (4) | modes (2) | epochs (2) | total |
|---|---|---|---|---:|
| `slender_can` | 400, 450, 500, 550 km | `station_keeping`, `free_fall` | `2024` (solar max), `2019` (solar min) | **16** |

Naming: `held/<alt>km_station_keeping_<year>/` and `slender_can/<alt>km_free_fall_<year>/`. The held runs of the other years of 1986–2025 (400, 450 and 500 km) come from `spacecraft/flights/scripts/solar_cycle_runs.py` and are not committed. Note: deployed solar wings are intentionally excluded from this bare-body benchmark; adding wings would add both wing mass and wing drag area (free-molecular grazing shear if edge-on, ram area if face-on).

## Physics summary

1. **Drag cancel (`mission.thruster: cancel`)**: `drag_N` ≡ thrust demand. A custom acceleration of magnitude `|a_drag|` is applied along the wind-free airspeed direction (`v − ω × r`). Exported `drag_N` comes from the independently saved aerodynamic acceleration norm.
2. **Free fall (`mission.thruster: off`)**: cancelling thrust omitted; propagates until `orbit.decay_floor_km` (120 km re-entry) or 5 years (`1826` days) at 120 s RKF7(8) step with hourly output and no IRI calls.
3. **Axial drag area (`spacecraft.py`)**: drag always faces the end cap ($\pi r^2$, $C_d = 2.2$), plus free-molecular grazing shear on the parallel side wall ($C_{d,\mathrm{side}} = \sigma_t (v_{\mathrm{mp}}/v_{\mathrm{orb}})/\sqrt{\pi} \approx 0.068$):
   $$S_{\mathrm{ref}} = \pi r^2 + \frac{C_{d,\mathrm{side}}}{C_d}\,(2\pi r h)$$
   On the $L/r = 6$ slender can, the side wall has $12\times$ the cap area and adds $+37\,\%$ to $S_{\mathrm{ref}}$.
4. **Dynamics**: EGM96 8×8 spherical harmonics, NRLMSISE-00 aerodynamics (historical F10.7/Ap), Sun/Moon point-mass, cannonball SRP, J2-corrected circular injection, monthly arcs, 60 s RKF7(8) (120 s for free fall), WGS-84 oblate Earth shape.
5. **Ionosphere**: IRI-2020 (`jf` preset `"default"`, providing `n_e`, `Te`, `Ti`) evaluated at every exported station-keeping pose; non-finite or non-positive values raise immediately.

## CSV schema

| column | units | source |
|---|---|---|
| `timestamp_utc` | ISO-8601 UTC | propagation epoch |
| `altitude_km` | km, ellipsoidal WGS-84 | dependent variable |
| `latitude_deg` | deg, geodetic | dependent variable |
| `longitude_deg` | deg east, wrapped to [−180, 180) | dependent variable |
| `electron_density_m3` | m⁻³ | IRI-2020 (`station_keeping.csv` only) |
| `electron_temperature_K` | K | IRI-2020 (`station_keeping.csv` only) |
| `ion_temperature_K` | K | IRI-2020 (`station_keeping.csv` only) |
| `drag_N` | N | mass × aerodynamic acceleration norm |

## Config schema

Overrides in `validation_cases/<folder>/<case>/inputs/config.yaml` merge strictly over `config.py:DEFAULTS` (unknown keys such as `rotation` abort immediately):

| key | default | meaning |
|---|---|---|
| `mission.start_utc` | `2024-01-01T12:00:00` | historical F10.7/Ap start epoch |
| `mission.duration_days` | `365.0` | 365 d for station keeping, 1826 d for free fall |
| `mission.arc_days` | `30.0` | propagation arc length |
| `mission.output_step_s` | `300.0` | CSV cadence (integer multiple of integration step) |
| `mission.integration_step_s` | `60.0` | fixed RKF7(8) step |
| `mission.thruster` | `cancel` | `cancel` (held altitude) or `off` (free fall) |
| `orbit.initial_altitude_km` | `400.0` | nominal altitude |
| `orbit.inclination_deg` | `0.5` | near-equatorial |
| `orbit.eccentricity` / `raan_deg` / `argp_deg` / `true_anomaly_deg` | `0.0` | orbital elements |
| `orbit.decay_floor_km` | `120.0` | re-entry & IRI temperature floor |
| `spacecraft.mass_kg` | `0.010` | 10 g slender can |
| `spacecraft.cylinder_radius_m` / `cylinder_height_m` | `0.005` / `0.030` | Ø10 × 30 mm axial cylinder |
| `spacecraft.cd` / `cr` | `2.2` / `1.2` | end-cap drag & SRP coefficients |
| `spacecraft.sigma_t` | `0.9` | parallel-wall tangential accommodation |
| `spacecraft.exospheric_T_K` / `mean_mass_amu` | `1000.0` / `16.0` | neutral thermal speed for `Cd_side` |
| `gravity.sh_degree` / `sh_order` | `8` / `8` | EGM96 spherical harmonics |
