# PocketQube over a solar cycle with a power-capped thruster (plan step 8, M5)

**Status (2026-11-27 04:15 local): trimmed to the cases the author cares
about.**
- The author's focus is 450–550 km. They kept the three threshold cases
  (450 km at 5 W, 500 km at 1 W, 550 km at 1 W) and the free falls at those
  altitudes.
- Also finished: 500 km at 2 and 5 W, 550 km at 2 W, 450 km at 10 W and
  400 km at 20 W.
- Stopped, with checkpoints kept so they can resume (`bash run_cases.sh N
  <case> ...`): 400 km at 10 W, 500 km at 0.52 W (cells), and 450 km at
  20 W, 500 km at 10/20 W and 550 km at 5/10/20 W, which had just started.
- Never started: the rest of the matrix, including the drag-band cases.
- Before that, all 33 cases ran from 02:13, 10 at a time in the order of
  `priority_all.txt` (`logs_run_cases_part1.out`).

Two fixes since the one-hour run below:
- The drag coefficient now gets live composition from `orbit_sims/msis.py`.
  Tudat kept the first step's composition (`orbit_sims/README.md`, "Drag
  model"). That understated drag by about 1–3 % at 450–550 km over the years
  flown here.
- Runs save a checkpoint after every arc, and `run_cases.sh` passes
  `--resume`. Stop with `bash ../../../orbit_sims/stop_runs.sh`, then run
  `bash run_cases.sh 10 $(cat priority_all.txt)` again to continue.

The one-hour results below predate the composition fix, and their logs are in
`logs_stopped_20261127/`.

Earlier status: partly run, stopped. The author kept the PocketQube-volume can
as a generic stand-in rather than a specific 1P/2P/3P box.
- A first start (22:58 local) was stopped after 17 minutes. Tudat read the
  blank Ap of the space-weather file's monthly predictions as Ap = 0, and the
  thruster's F10.7 reader skipped those lines and fell back to a fixed 150
  (see "Space weather" below). Its logs are in `logs_stopped_20261126/`.
- All 33 cases restarted at 23:22 local with the extended space-weather file,
  6 at a time (`logs/`, `logs_run_cases.out`).
- At 23:27 the author had one hour left on the computer. The orbit re-run was
  stopped, and the most informative cases were given 12 cores in the order of
  `priority_1h.txt` (`logs_run_cases_1h.out`). Everything stops at 00:18.
  Cases that have not re-entered by then keep their CSV up to the last
  finished 30-day arc, so they cover the years until the stop.

## Question

Which orbit-average power holds which altitude through a whole solar cycle?
The thruster has only so much power, and its thrust per watt falls as the
float rises. The runs go from 2024-01-01, near the cycle-25 maximum, through
the minimum to 2036, or until the satellite re-enters.

## What runs

`orbit_sims` (TudatPy) with `mission.thruster: capped` (`orbit_sims/thruster.py`):

- **Drag:** `drag_model: dria_shape` (`orbit_sims/gsi.py`). At every step,
  Sentman/DRIA per species from the local NRLMSISE-00 temperature and
  composition and the air-relative speed, carried over to the density
  model's Cd 2.2 sphere convention. That is about ×1.10 the legacy drag near
  solar maximum
  (`../mission_rough/DRAG_GSI_LITERATURE.md`).
- **Thruster:**
  - It fires at its full capability when the running mean altitude (about
    one orbit) drops below the target; otherwise it is off.
  - Thrust points along the air-relative velocity, and as many 4.7 mm guns
    are used as the current needs.
  - Capability is `F_cap(h, F10.7_81)` at the case's power, fitted per
    altitude to monthly means of the per-row capability along the IRI
    orbits of 2019 and 2024. Scatter is 3–7 %
    (`../../gmat_verification/thruster/capability_table.json` and
    `build_capability_table.py`).
  - F10.7 comes from the same space-weather file as the atmosphere (below).
  - The installed IRI's solar indices stop in July 2026, so the per-step IRI
    option (`thruster.capability: iri`) cannot cover these spans.
- **Body:** the PocketQube-volume can, r 18.69 mm, h 112.1 mm, 250 g,
  flying end-first.
  - `pq`: the bare skin collects (cells on deployable panels).
  - `pq23`: cells on a third of the skin, which then does not collect (the
    plan's 0.52 W case).

- **Space weather:** `orbit_sims/space_weather/sw19571001_extended.txt`,
  the default `orbit.space_weather_file`. It drives both NRLMSISE-00 and the
  thruster's F10.7.
  - Observed data run to 2026-11-26 (CelesTrak, downloaded 2026-11-27),
    followed by NOAA's 45-day forecast to 2027-01-10.
  - After that come CelesTrak's monthly predictions, interpolated to days.
    They put the next minimum near 2030 (F10.7 about 72) and the next
    maximum near 2034–35 (about 148).
  - The monthly predictions carry no Kp/Ap. Tudat reads the blank as Ap = 0,
    which makes the density at 500 km 26–37 % too low (2027–2030). The
    extended file fills Kp/Ap with the observed values from the same date
    11 years earlier, one solar cycle back
    (`orbit_sims/space_weather/extend_space_weather.py`).
  - The thruster's F10.7 reader also skipped the monthly lines and used a
    fixed 150 past the daily data. It now reads them and stops with an error
    past the end of the file.

Cases (`make_cases.py`, 33 in all):

| set | cases |
|---|---|
| power sweep | targets 400, 450, 500, 550 km × 1, 2, 5, 10, 20 W (`pq`) |
| baseline | 500 km, 0.52 W, `pq23` |
| reference | free fall at each target |
| drag band | 450 and 500 km at 2 and 5 W, with `drag_scale` 0.77 and 1.14 (×0.85 and ×1.25 overall) |

## How to run

```bash
cd future_work/pocketqube_pic_stages/mission_cycle
python make_cases.py                 # already done; rewrites cases/*/inputs
bash run_cases.sh 6                  # 6 at a time; or: bash run_cases.sh 6 500km_5W 450km_2W
python analyze.py                    # summary table + results.json
```

Cost:
- About 0.3 GB of RAM and one core per case. A 12-year case takes about
  40 minutes; cases that re-enter take less.
- All 33 at 6 in parallel: about 2–3 hours.
- No GPU.
- Outputs: `cases/<case>/results/{capped,free_fall}.csv` (hourly; git
  ignores `results/`) and `logs/`.

## Results of the one-hour run (stopped 2026-11-27 00:18 local)

Of the 33 cases, 22 ran; `python analyze.py` gives `results.json`.
- Cases that hold were stopped between mid-2027 and early 2030, so the
  cycle-25 maximum and the declining phase are covered. The 2034–35 maximum
  that CelesTrak predicts is weaker (F10.7 about 148 against 191 in 2024).
- Not run yet: the eight drag-band cases and 550 km at 5, 10 and 20 W.
- The "30-day mean minimum" column is the lowest 30-day mean altitude.

| target | free fall | 1 W | 2 W | 5 W | 10 W | 20 W |
|---|---|---|---|---|---|---|
| 400 km | re-enters 2024-07 (186 d) | re-enters 2024-08 (220 d) | re-enters 2024-08 (243 d) | re-enters 2024-11 (331 d) | sags to 375 km in 2025, back at 400 km from 2026 | **holds** (duty 55 % in 2024) |
| 450 km | re-enters 2024-12 (343 d) | re-enters 2025-05 | re-enters 2027-03 (sags from late 2024) | **holds** (duty 68 % in 2024) | holds | holds |
| 500 km | re-enters 2026-07 (2.5 yr) | **holds**, sags to 494 km in 2025 | holds (duty 64 % in 2024) | holds | holds | holds |
| 550 km | 488 km in 2031, still up | **holds** (duty 55 % in 2024) | holds | not run | not run | not run |

- 500 km at 0.52 W with cells on a third of the skin (`pq23`, the plan's
  baseline) does not hold. It sinks to about 462 km by 2026 and stays there,
  firing all the time, as drag falls toward the minimum. It had not
  re-entered by 2027-08, when it was stopped.
- So the least power that holds the altitude through a maximum like
  cycle 25 (whole skin collecting):
  - 400 km: about 10 W with a 25 km sag, 20 W without;
  - 450 km: 5 W;
  - 500 km: 1 W with a 6 km sag, 2 W without;
  - 550 km: 1 W or less.

  This matches the rough estimate (8.6 W at 400 km, 1.1 W at 500 km).
- Duty falls to 4–20 % by 2028–29 for every case that holds.

## What is already known

- **Rough mission** (`../mission_rough/power_needed.py`): average power to
  hold altitude with drag ×1.10:

  | altitude | near solar max (2024) | near solar min (2019) |
  |---|---|---|
  | 400 km | 8.6 W | 0.5 W |
  | 500 km | 1.1 W | 0.03 W |
  | 550 km | 0.45 W | — |

- **GMAT runs before they were stopped** (`../../gmat_verification/thruster/runs_force/`,
  drag ×1.10 constant): the satellite re-entered from 400 km after 215 / 238
  / 322 days at 1 / 2 / 5 W, and from 450 km after 491 days at 1 W.
- **Smoke test** (2 days): at 5 W the can holds 500 km in January 2024,
  firing about 8 % of the time.

## Caveats

- Floats at 400 km near solar maximum reach 250–400 V. The collection law is
  measured only up to 40 V, so these numbers are extrapolated.
- The power is the orbit average available to the thruster. Peak panel power
  in sunlight is higher, and so is the battery demand. Deployable panels
  must lie edge-on to the flow, or they add drag area.
- Not included: the magnetic field (step 7), ram flow, and a working gun
  instead of a fixed bias. The ion mass carries ±5 % at 40 V.
