# gmat_crosscheck: the orbit sims re-run in NASA GMAT

An independent re-run of the `slender_can` cases (the held orbits of 2019 and 2024, and its free falls) in NASA's General Mission Analysis Tool (GMAT R2026a), to check the Tudat drag demand and decay times in `../validation_cases/`.

## What is shared and what is independent

GMAT gets the same inputs, so any difference comes from the two codes:

| shared input | value |
|---|---|
| initial Cartesian state | `propagate.initial_state()` (ascending node, J2-corrected circular speed) |
| epoch | start date read as TDB, as Tudat does |
| `Cd`, `S_ref` | from `spacecraft.py` (2.2; end cap + grazing friction on the side wall) |
| space weather (F10.7, Ap) | Tudat's CSSI file `~/.tudat/resource/space_weather/sw19571001.txt` |

| independent in GMAT | |
|---|---|
| atmosphere | GMAT's own NRLMSISE-00 plugin and its F10.7/Ap feeding |
| gravity | EGM96 8×8 (GMAT's coefficient file) |
| third bodies, SRP | Sun and Moon from DE405, GMAT's SRP model |
| Earth orientation, geodetic altitude | GMAT's |
| integrator | Prince–Dormand 7(8), variable step, accuracy 1e-11 |

GMAT's drag model takes one `Cd × area` product, like Tudat's constant-coefficient model, so **GMAT cannot test `S_ref` itself**. `fmf_plate_check.py` checks the friction term by Monte Carlo instead.

Station keeping: Tudat cancels drag exactly, so the orbit holds. GMAT emulates this with a 1e9 kg vehicle (drag is evaluated but cannot move the orbit) and reports density and Earth-relative speed every 300 s; the drag on the real vehicle is `0.5 ρ v² Cd S_ref`.

Free fall: the real 10 g vehicle, hourly output, until 120 km or the end of the run.

## Running

GMAT is not vendored. Download the Ubuntu build from SourceForge (`GMAT-R2026a/gmat-ubuntu-x64-R2026a.tar.gz`) and unpack it, e.g. to `~/opt/gmat`.

```bash
GMAT_BIN=~/opt/gmat/GMAT/R2026a/bin ./run_all.sh slender_can     # ~8 min on 16 cores
python3 compare.py slender_can                                    # -> results/slender_can/COMPARISON.md
conda activate tudat-sk
python3 density_attribution.py held/450km_station_keeping_2024   # input-option attribution
python3 fmf_plate_check.py                                        # Monte Carlo friction check
```

`results/` is gitignored (regenerable).

## Results (2026-12-04, GMAT R2026a, `slender_can`)

### Station keeping: drag demand agrees within 0.7 % on the year mean

| case | Tudat mean (nN) | GMAT mean (nN) | GMAT / Tudat | monthly-mean ratio | row ratio p5–p95 | peak Tudat / GMAT (nN) |
|---|---|---|---|---|---|---|
| 400 km 2019 | 4.767 | 4.757 | 0.998 | 0.993–1.003 | 0.91–1.09 | 12.9 / 13.2 |
| 400 km 2024 | 42.44 | 42.66 | 1.005 | 0.993–1.012 | 0.92–1.09 | 119.0 / 134.8 |
| 450 km 2019 | 1.623 | 1.618 | 0.997 | 0.991–1.002 | 0.90–1.10 | 5.0 / 5.1 |
| 450 km 2024 | 19.99 | 20.08 | 1.005 | 0.992–1.012 | 0.91–1.10 | 64.8 / 72.4 |
| 500 km 2019 | 0.592 | 0.590 | 0.995 | 0.989–1.000 | 0.89–1.10 | 2.0 / 2.1 |
| 500 km 2024 | 9.804 | 9.841 | 1.004 | 0.990–1.011 | 0.90–1.11 | 36.6 / 40.2 |
| 550 km 2019 | 0.236 | 0.234 | 0.993 | 0.985–0.998 | 0.89–1.09 | 0.8 / 0.9 |
| 550 km 2024 | 4.970 | 4.985 | 1.003 | 0.989–1.011 | 0.88–1.12 | 21.1 / 23.0 |

The orbits are the same (mean altitude difference 1 m). Row by row the two drag series scatter by about ±10 % (correlation 0.988–0.995), and GMAT's peaks are 3–13 % higher. `density_attribution.py` evaluates Tudat's NRLMSISE-00 at GMAT's exact positions and finds where this comes from:

| Tudat option, at GMAT's positions | 450 km 2024: mean / p5–p95 of Tudat ÷ GMAT density | 550 km 2019 |
|---|---|---|
| as used by orbit_sims (`gtd7d`, daily Ap) | 0.996 / 0.90–1.11 | 1.008 / 0.91–1.14 |
| without anomalous oxygen (`gtd7`, as GMAT) | 0.996 / 0.90–1.11 | 1.004 / 0.90–1.13 |
| `gtd7` + 3-hourly Ap (`use_storm_conditions=True`) | 0.996 / 0.93–1.07 | 0.998 / 0.93–1.06 |

- Anomalous oxygen (Tudat uses `gtd7d`, GMAT calls `gtd7`, checked by disassembly) adds 0.4 % at 550 km in 2019 and nothing at 450 km.
- GMAT feeds 3-hourly Ap; orbit_sims uses the daily Ap (`use_storm_conditions=False`). That is most of the row scatter, and it is why GMAT's storm peaks are higher: the daily average smooths a storm that lasts a few hours. The year means do not move. Peak-sensitive outputs (p99 and max power, rows clipped at 500 V) are 3–13 % low on storm days for this reason.

### Free fall: decay times agree within 0.6 %

| case | Tudat → 150 km | GMAT → 150 km |
|---|---|---|
| 400 km 2019 | 594.3 d | 595.8 d |
| 400 km 2024 | 117.7 d | 117.5 d |
| 450 km 2019 | 3.49 yr | 3.50 yr |
| 450 km 2024 | 243.3 d | 242.8 d |
| 500 km 2019 | 4.87 yr | 4.87 yr |
| 500 km 2024 | 446.5 d | 444.0 d |
| 550 km 2019 | 508.8 km after 5 yr | 509.5 km after 5 yr |
| 550 km 2024 | 4.88 yr | 4.90 yr (same inputs; see below) |

### Finding: the 550 km 2024 free-fall lifetime rests on Ap = 0 after mid-2025

The CSSI file ends its observed data on 2025-07-02 and its daily forecast on 2025-08-14. Its monthly forecast rows give F10.7 but leave the Kp/Ap columns blank. Tudat reads the blanks as Ap = 0 (checked: identical density to a copy with zeros written in), i.e. a perfectly quiet field for the rest of the run. Fed the raw file, GMAT misparses the blank columns and gets storm-level Ap (2.12 yr lifetime); fed copies with the blanks filled (`results/space_weather/`):

| monthly-forecast Ap | 550 km 2024 → 150 km |
|---|---|
| 0 (what Tudat used), GMAT | 4.90 yr (Tudat: 4.88 yr) |
| 14 (GMAT's own file's forecast value), GMAT | 3.61 yr |

Runs reaching past 2025-08-14: `slender_can` at 550 km 2024 free fall (and the same case of two larger winged cans, removed 2026-12-06). No station-keeping run is affected (all end in 2019 or 2024).

### Drag area: Monte Carlo agrees with the grazing-friction formula

GMAT cannot test `S_ref`. `fmf_plate_check.py` samples a drifting Maxwellian (1000 K, 16 amu) onto flat plates: the parallel-plate coefficient matches `spacecraft.grazing_cd` to 0.04 % (sampling noise) at 400–550 km, and a ram plate with full diffuse re-emission at 300 K gives Cd = 2.15 against the 2.2 used (2 % conservative). The formula is exact for a Maxwellian gas; the open inputs are σ_t (0.5–0.9 from flight data) and the gas temperature (±15 % on Cd_parallel between 700 and 1300 K), not the formula.
