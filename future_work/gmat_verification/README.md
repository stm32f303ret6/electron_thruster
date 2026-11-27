# GMAT verification of the orbit pipeline (2026-11-26)

NASA's General Mission Analysis Tool (GMAT R2026a, Ubuntu build, installed in
`~/.local/share/gmat/GMAT/R2026a/`) re-flies the committed TudatPy free-fall
cases (`orbit_sims/`) independently, with the same inputs.

Files:
- `gmat_check.py`: writes the GMAT scripts, runs them and compares.
- `run_all.sh`: runs every script, 6 in parallel.
- `scripts/`, `reports/` (hourly UTC MJD, geodetic altitude, SMA) and
  `logs/` hold the GMAT side; `results.json` and `compare.log` hold the
  comparison.
- `tudat_pq/` holds two PocketQube cases flown with the TudatPy pipeline
  for the cross-check (`run_pq.py` points `orbit_sims/run_station_keeping.py`
  at that folder, in conda env `tudat-sk`).

```bash
python gmat_check.py run --cases all --models all   # or: bash run_all.sh
python gmat_check.py compare --cases all
```

## What is held the same

- Epoch.
- Initial state: circular at the ascending node, with the J2 speed boost,
  exactly as `orbit_sims/propagate.py:initial_state`.
- Mass, Cd = 2.2, Cr = 1.2.
- Drag and SRP area from `orbit_sims/spacecraft.py:from_dims`: the axial
  pose with the grazing side-wall term folded in.
- 8×8 gravity, Sun and Moon point masses, cannonball SRP.
- NRLMSISE-00 driven by CelesTrak space weather (observed F10.7 and Ap),
  and the 120 km floor.

What differs by construction:
- gravity coefficients (GMAT EGM96 against TudatPy's default field);
- ephemerides (DE405 against SPICE);
- integrator (GMAT RK89, variable step, against TudatPy RKF7(8), fixed
  60–120 s);
- the space-weather file version: GMAT's observed data run to 2025-03-20,
  TudatPy's to 2025-07-02.

## Result: the orbit pipeline is verified

Lifetimes are counted to 160 km, which both hourly outputs resolve; the
last 40 km take under a day.

| case (equatorial, axial pose) | TudatPy | GMAT, NRLMSISE-00 | difference | GMAT MSISE90 | GMAT Jacchia-Roberts |
|---|---|---|---|---|---|
| slender, 400 km, 2024 | 40.8 d | 40.8 d | **+0.00 %** | −3.6 % | +3.5 % |
| slender, 500 km, 2024 | 179.5 d | 179.3 d | **−0.09 %** | −0.7 % | −1.8 % |
| slender, 400 km, 2019 | 171.0 d | 171.5 d | **+0.29 %** | +5.8 % | −8.3 % |
| slender, 500 km, 2019 | 1196.1 d | 1197.5 d | **+0.12 %** | +2.0 % | −1.1 % |
| PocketQube, 400 km, 2024 | 199.4 d | 199.0 d | **−0.19 %** | | |
| PocketQube, 400 km, 2019 | 978.7 d | 980.4 d | **+0.18 %** | | |

- With the same atmosphere model, the two codes agree to 0.3 % in lifetime.
  Along the decay the altitude agrees within 1 km up to 90 % of the
  lifetime (`results.json`, `dh_km`).
- The orbit mechanics, drag implementation, space-weather handling and
  initial state in `orbit_sims/` are therefore correct.
- **The atmosphere model is a much larger uncertainty than the code.**
  MSISE90 and Jacchia-Roberts move the same lifetimes by −8 % to +6 %.
- The drag coefficient is the other large uncertainty: +6 % to +15 % drag
  near solar maximum, from `../pocketqube_pic_stages/mission_rough/`,
  "Drag check against Sentman".

This check covers free fall only: orbit, drag and decay. The thruster model
(collection, float, thrust per watt) has no GMAT counterpart and rests on
the PIC runs.

## By-product: PocketQube free-fall lifetimes (plan step 8, M3)

The PocketQube-volume can is Ø37.4 × 112.1 mm and 250 g, flying axially,
with Cd 2.2 and the folded grazing term: S_ref 15.0 cm². Results are from
GMAT with NRLMSISE-00, on equatorial orbits:

| start | 400 km | 500 km | 550 km |
|---|---|---|---|
| 2024-01-01 (near solar max) | 199 d (0.55 yr) | **899 d (2.5 yr)** | > 5 yr (484 km after 5 yr) |
| 2019-01-01 (near solar min) | 980 d (2.7 yr) | > 5 yr (445 km) | > 5 yr (531 km) |

- After 2025-03-20 GMAT uses CelesTrak's predicted solar activity, so the
  2024 cases above 400 km partly rest on predictions.
- Those predictions are monthly and carry no Ap. Tudat reads the blank as
  Ap = 0 (`orbit_sims/README.md`, "Space weather"). How GMAT fills it has not
  been checked, so the 2024 lifetimes above 400 km in this table are
  provisional.
- The plan's ×5.8 scaling estimates (SSO: about 270 days at 400 km and
  about 3.2 years at 500 km) are of the same order. These runs are
  equatorial, and Sentman's correction (+6 % drag near maximum) would
  shorten them a little.

What this means for the thruster (from `mission_rough/`):
- At 500 km near solar maximum the thruster covers about half the drag, so
  free fall lasts about 2.5 years and the thruster roughly doubles that.
- By then the cycle is heading to minimum, where the same thruster covers
  15× the drag and can climb back.
- Whether that makes 500 km sustainable through a whole cycle is a GMAT
  question in its own right: an electric thruster capped at 0.52 W, with
  the thrust per watt from `mission_rough`. That run (plan step 8, M5) is
  the natural next step.

## Solar-cycle thruster runs in GMAT (2026-11-26/27, stopped)

The power-capped thruster was first flown in GMAT (`thruster/`).
- `thruster/build_capability_table.py` builds the capability table
  (F_cap vs altitude and F10.7, per power). The TudatPy version now reuses
  it.
- `thruster/thruster_force.py` adds the thruster as a Python external force.
  GMAT R2026a's `libExternalForceModel_py312` leaks memory on every call:
  processes grew to 1.4–4.7 GB within half an hour and filled the machine's
  30 GB. They were stopped.
- `thruster/thruster_cmd.py` replaces it with an hourly command: one
  `CallPythonFunction` per simulated hour sets the burn time of a constant
  FiniteBurn. It reproduced the external-force result exactly (re-entry
  after 215.5 d in both) at 0.1 GB.
- Four external-force cases had already finished; they are in
  `thruster/runs_force/`.
- `thruster_force.py` read F10.7 only from full daily lines and used 150
  wherever it found none, so past the daily data it never saw the monthly
  predictions. That is fixed (2026-11-27): it reads the monthly lines too and
  fails rather than fall back. The four finished cases re-entered by early
  May 2025, about when GMAT's daily data end, so they are hardly affected.

The author then chose to run the solar cycle in `orbit_sims` instead,
because GMAT has already verified it for free fall. It also has the
per-step drag model, which GMAT lacks. See
`../pocketqube_pic_stages/mission_cycle/`.
