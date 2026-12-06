# Simplified mission model (bare slender can)

`simple_model.py` is the project's mission model: every mission number in the
README, the paper and `PROJECT_CONTEXT.md` comes from it (since 2026-12-05).
It started as a stripped-down companion to `../mission_model.py`, which is kept
as the legacy model for the bodies this one refuses. It imports nothing from
that file and changes nothing in it. It covers the bare
`slender_can` only (`Ø10 × 30.5 mm`, `L/r = 6.1`); other bodies are refused.
Requires only numpy.

## Laws

```
thrust      F = C · I · √(V − φ)                  C = √(2mₑ/e) = 3.3721 nN/(mA·√eV)
ceiling     I ≤ K · V^1.5                         K = 9.692·10⁻⁴ mA/V^1.5 (1.5 mm gap: 1.19× planar I_CL)
collection  I = βA · j_the(n, Tₑ) · (1 + χ)^α(x)   χ = eφ/kTₑ,  x = r/λ_D
            α(x) = 0.7375 · (max(x, 1.60) / 2)^−0.2195,   βA = 9.237 cm²
closed form P = F·√V / C = ½·F·v   (φ ≪ V: the jet power)
schedule    T = drag, never above the 500 V limit; clipped impulse refilled within the orbit
```

Per orbit row, the operating point is the least beam power `P = V·I` that
delivers the thrust, with `30 V ≤ V ≤ 500 V` and the ceiling respected. The
solver uses the current as its free variable: `φ(I)` comes straight from the
collection law, `V = φ + (F/(C·I))²`, `P = V·I`. One scan over a log grid of
I gives the optimum, with no fixed-point iteration.

### Thrust schedule

The thrust follows the drag row by row, except where the drag is more than
the supply can deliver at 500 V in that row (the row's limit: 500 V at the
best current up to the ceiling):

1. Clip: thrust = min(drag, limit).
2. Refill: within the same orbit (ascending node to ascending node), add the
   clipped impulse to the rows in proportion to their spare thrust,
   limit − thrust. Rows with the most room take the most.
3. Carry: if the orbit has less spare thrust than it needs, every row runs at
   its limit and the rest is added to the next orbit's need.

The altitude offset is the semi-major-axis drift from thrust − drag,
`da/dt = 2a(T − F)/(m·v)`, accumulated over the year on top of the orbit run,
which cancels drag exactly.

## What is simpler than `mission_model.py`

| `mission_model.py` | here |
|---|---|
| fitted thrust slope c_F = 3.2675 (gun runs) | C = √(2mₑ/e), no fit |
| κ: launch-corrected 1.0 or PIC-measured 0.806 (`--kappa-measured`) | none: KE = e(V − φ) is energy conservation |
| escape fraction interpolated from 3 runs | all of the beam escapes |
| ceiling from gap, spot and the 1.46 ratio, floor 100 V | the 1.5 mm-gap gun: one perveance K (4× the 4.7 mm gun's 2.92×), floor 30 V, both measured in the vacuum gun (`characterization.gun_short_gap`) |
| squat body fitted on 800 ns snapshots (`--alpha-settled`, settled-φ table) | removed: no mission uses it |
| slender collection from `slender_curve` at one plasma row, density-band flag | α depends on r/λ_D, fitted on the 450 km day and night curves; `slender_curve` kept as a held-out test |
| voltage grid × 80 damped fixed-point iterations | explicit in I |
| 5 envelope flags | 1: collection outside calibration (no row exceeds the cap or lacks a solution) |
| `altitude_hold.py` (reactive catch-up) and `thrust_scheduling.py` (per-orbit cost curves, cheapest-first) | one rule: clip at the 500 V limit, refill within the orbit in proportion to spare thrust |

The gun runs are no longer calibration inputs. They appear only in the
validation printout.

## Collection: why day and night, and why α depends on r/λ_D

The three settled slender curves differ only in plasma state. Moving from
the capstone row through the 450 km day median to the night median, α rises
from 0.704 to 0.731 to 0.773 as r/λ_D falls from 2.54 to 2.12 to 1.60, while
βA hardly moves. One (α, βA) pair pooled over the day and night points fails:
it misses those points by up to ±15 % and the capstone curve by 21–40 %. With
α(r/λ_D) as a power law, three constants fit the six day and night points
within 2.2 % and predict the held-out `slender_curve` within 2.8 %.

Most mission rows sit in thinner plasma than any run: 49–80 % of rows at
500–550 km in 2024 and 80–100 % in 2019 have r/λ_D < 1.60. There α is held
at its night value (0.775). The measured trend, and the sphere-like limit of
a sheath much larger than the body, both say α keeps rising there, so holding
it is the conservative side. Extrapolating the power law (capped at α = 1)
would lower mission power by a further 2.5–3 %. Rows denser than the capstone
row (r/λ_D > 2.54) follow the power law downward, which is also conservative.

## Validation (`python model/simple/simple_model.py`)

- Collection: train residuals −1.3 to +2.2 %. Held-out `slender_curve`:
  +1.5 / +2.8 / +0.5 % at 4.4 / 14 / 40 V.
- Thrust: all six full gun-in-can runs (100–500 V) give
  c_F / (C · escape) = 0.988–0.992. The ideal law is therefore optimistic by
  the escape loss (1–4 %) plus about 1 % divergence and energy spread.
- Floor and ceiling: `pic_sims/characterization/gun_short_gap/` runs the
  thruster gun with its gap shortened from 4.7 to 1.5 mm at K (1.19× planar
  I_CL at 1.5 mm) at 30 V (the floor) and at 500 V (the cap): collector
  100.007 % and 99.998 %, nothing on the lid, no current back to the cathode
  (10/10 gates; 5× at 30 V also transmits, 99.996 %). It is a vacuum-gun run:
  no full floating-thruster run uses the 1.5 mm gap yet. Before 2026-12-05 the
  model used the 4.7 mm gun at 2.92× with a 50 V floor
  (`characterization.gun_floor_ceiling`). The earlier 100 V floor came from
  gun-in-can runs driven at 8–15× planar, not from low voltage.
- κ = 1 is not tested here. The evidence is `future_work/CATHODE_LAUNCH_PLAN.md`
  (the launch offset accounts for the whole 0.806 deficit) and
  `pic_sims/characterization/gun_from_rest/` (the gun draws its commanded
  current from rest).
- The tests (`tests/test_simple_model.py`) check the solver against an
  independent voltage-parametrized brute force (within 1 %), the 500 V limit
  against a fine current scan, and the schedule: each orbit delivers its own
  impulse, a short orbit carries its deficit to the next, no row exceeds the
  cap, and the altitude offset follows the circular-orbit drift.

## Results (`--all`, `results/SUMMARY.md`)

Year-mean beam-supply power for the bare `slender_can`, flown with the 500 V schedule:

| altitude | 2024 P mean (mW) | 4.7 mm gun, 2.92× / 50 V | `mission_model.py` | 2019 P mean (mW) | 4.7 mm gun, 2.92× / 50 V | `mission_model.py` |
|---|---|---|---|---|---|---|
| 400 km | 236 | 241 | 288 | 17.6 | 18.1 | 22.7 |
| 450 km | 85.6 | 90.5 | 110 | 4.48 | 4.64 | 5.96 |
| 500 km | 34.5 | 37.2 | 45.7 | 1.29 | 1.42 | 1.96 |
| 550 km | 15.1 | 16.2 | 20.1 | 0.444 | 0.529 | 0.748 |

Against `mission_model.py` (18–41 % lower), two steps add up:

- **Ideal thrust law and plasma-aware collection law:** −4 to −15 % together (about −4 % of it from the thrust law), the largest on the thin-plasma rows that need high voltage.
- **1.5 mm gun (4× ceiling, 30 V floor):** −9 to −17 % at solar max and −9 to −38 % at solar min, against the earlier 1.46× / 100 V. The largest gains are at 500–550 km in 2019, where the median voltage drops to the floor (33 V and 30 V). Against the 4.7 mm gun at 2.92× / 50 V it is −2 to −7 % at solar max and −3 to −16 % at solar min.

With this gun the ceiling and the floor barely bind: on six of the eight missions the power is within 0.04 % of a gun with no ceiling and no floor. The exceptions are 500 km (+1.3 %) and 550 km (+9 %) in 2019, where the 30 V floor still holds 42 % and 74 % of the rows. The rest of the power is set by the collection law: the body must float high enough to collect the beam current back.

The schedule changes mean power by less than 0.2 % from matching drag with the voltage free.

The orbit runs are reused unchanged: they hold altitude with an ideal
drag-cancelling thruster and contain no thruster model.

### What the schedule does

Matching drag in every row with the voltage free would need more than 500 V
on a few rows. The cause is thin night plasma, where the body floats high to
collect its return current (400 km in 2019 needs up to 1771 V for at most
12.9 nN). Storm drag no longer outruns the gun: at 400 km in 2024 the 500 V
limit is 152 nN on the median row, above the 119 nN peak drag. The limit
at 500 V is set by collection, not by the gun's ceiling, so the clipped rows
and the dips below are the same as with the 4.7 mm gun. The schedule
holds every row at or below 500 V:

| altitude, year | rows above 500 V if matched (peak V) | rows clipped | max dip | orbits short |
|---|---|---|---|---|
| 400 km, 2024 | 1.82 % (2759) | 0.57 % | 3.0 m | 0 |
| 450 km, 2024 | 0.11 % (830) | 0.03 % | 0.4 m | 0 |
| 500 km, 2024 | 0.01 % (642) | < 0.01 % | < 0.1 m | 0 |
| 550 km, 2024 | 0 (533) | 0 | 0 | 0 |
| 400 km, 2019 | 3.90 % (1771) | 2.10 % | 0.2 m | 0 |
| 450 km, 2019 | 0.25 % (988) | 0.06 % | < 0.1 m | 0 |
| 500 km, 2019 | 0 (497) | 0 | 0 | 0 |
| 550 km, 2019 | 0 (306) | 0 | 0 | 0 |

Fewer rows are clipped than exceed 500 V when matched: on the rest, 500 V
still delivers the drag at a higher current, which costs a little more power
than the higher voltage would have. At 450–550 km the schedule clips at
most 0.06 % of rows and the altitude moves by under half a metre. At 400 km
every orbit absorbs its own clipped impulse, so no orbit ends short; the
altitude swings by up to 3.0 m (2024) within an orbit. Peak power at 400 km in
2024 drops from 1133 mW (matched) to 912 mW: 500 V delivers the storm drag,
where the 1.46× ceiling held it to 677 mW and fell behind (23 orbits short,
12.5 m dip).

## Caveats

- The thrust law ignores the escape and divergence losses (2–5 % optimistic).
- The gun is the 1.5 mm-gap design, measured in the vacuum gun only
  (`characterization.gun_short_gap`); escape past the floating body is taken
  from the 4.7 mm full-thruster runs (96–99.3 %).
- The rows the cap binds float far above the 40 V (χ ≤ 380) of the
  calibration runs: at 400 km, all of the rows run at 500 V (1.5 % in 2024,
  3.5 % in 2019) are beyond χ = 380, with median φ of 230 V and 300 V. The 500 V limit,
  the clipped rows and the dips rest on the collection law extrapolated in
  χ. A +100 V point on the day and night curves (already planned in the
  night-curve README) would test this directly.
- The schedule uses each orbit's own drag, known in advance. In flight that
  needs a forecast of the orbit's drag (the previous orbit is a close one).
- The dip is the semi-major-axis drift only. Uneven thrust within the orbit
  also adds some eccentricity, which is not computed; it should be small
  because the schedule moves little impulse (at most 2.1 % of rows are
  clipped).
- Rows whose thrust lies within the solver's 0.36 % current step of the limit
  take the limit point itself (500 V, the limit current): slightly
  conservative on power.
- The collection law is extrapolated on most rows. The `collection
  extrapolated` column counts rows with r/λ_D outside 1.60–2.54 or χ outside
  the calibrated 30–380.
- P is the beam-supply power V·I only.

## Usage

```bash
python model/simple/simple_model.py            # constants + validation
python model/simple/simple_model.py --all      # bare slender_can missions -> results/ (~3 min)
python model/simple/simple_model.py --all --vcap 400   # another supply cap
python -m pytest model/simple/tests
```

The root `.gitignore` ignores `results/` folders, so committing
`results/SUMMARY.md` needs `git add -f`, as `model/results/` did.
