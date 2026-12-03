# Simplified mission model (bare slender can)

`simple_model.py` is a stripped-down companion to `../mission_model.py`. It
imports nothing from that file and changes nothing in it. It covers the bare
`slender_can` only (`Ø10 × 30.5 mm`, `L/r = 6.1`); other bodies are refused.
Requires only numpy.

## Laws

```
thrust      F = C · I · √(V − φ)                  C = √(2mₑ/e) = 3.3721 nN/(mA·√eV)
ceiling     I ≤ K · V^1.5                         K = 1.2115·10⁻⁴ mA/V^1.5
collection  I = βA · j_the(n, Tₑ) · (1 + χ)^α(x)   χ = eφ/kTₑ,  x = r/λ_D
            α(x) = 0.7375 · (max(x, 1.60) / 2)^−0.2195,   βA = 9.237 cm²
closed form P = F·√V / C = ½·F·v   (φ ≪ V: the jet power)
schedule    T = drag, never above the 500 V limit; clipped impulse refilled within the orbit
```

Per orbit row, the operating point is the least beam power `P = V·I` that
delivers the thrust, with `100 V ≤ V ≤ 500 V` and the ceiling respected. The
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
| ceiling from gap, spot and the 1.46 ratio | one perveance K |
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

| altitude | 2024 P mean (mW) | `mission_model.py` | 2019 P mean (mW) | `mission_model.py` |
|---|---|---|---|---|
| 400 km | 260 | 288 | 19.4 | 22.7 |
| 450 km | 100 | 110 | 5.37 | 5.96 |
| 500 km | 41.5 | 45.7 | 1.84 | 1.96 |
| 550 km | 18.2 | 20.1 | 0.715 | 0.748 |

About −4 % comes from the ideal thrust law and the rest from the plasma-aware
collection law. The largest change, −15 % at 400 km in 2019, is on the
thin-plasma rows that need high voltage. The schedule changes mean power by
less than 0.2 % from matching drag with the voltage free.

The orbit runs are reused unchanged: they hold altitude with an ideal
drag-cancelling thruster and contain no thruster model.

### What the schedule does

Matching drag in every row with the voltage free would need more than 500 V
on a few rows. Two things cause it: storm drag beyond what 500 V delivers
(about 100 nN; 119 nN peak at 400 km in 2024), and thin night plasma, where
the body floats high to collect its return current (400 km in 2019 needs up
to 1771 V for at most 12.9 nN). The schedule holds every row at or below 500 V:

| altitude, year | rows above 500 V if matched (peak V) | rows clipped | max dip | orbits short |
|---|---|---|---|---|
| 400 km, 2024 | 2.98 % (2759) | 1.67 % | 12.5 m | 23 |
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
in 2024 the storm days exceed the 500 V limit for whole orbits: 23 orbits run
at the limit and carry a deficit, the craft sinks by up to 12.5 m and climbs
back once the storm passes. Peak power there drops from 1133 mW (matched) to
677 mW, the 500 V ceiling.

## Caveats

- The thrust law ignores the escape and divergence losses (2–5 % optimistic).
- The rows the cap binds float far above the 40 V (χ ≤ 380) of the
  calibration runs: at 400 km, 97–100 % of the rows held at 500 V are beyond
  χ = 380, with median φ of 156 V (2024) and 301 V (2019). The 500 V limit,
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
