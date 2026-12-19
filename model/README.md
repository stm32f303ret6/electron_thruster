# Mission model

`simple_model.py` is the project's mission model: every mission number in the
README, the paper and `docs/PROJECT_CONTEXT.md` comes from it. Requires only numpy.

- **Bare can.** The command below, its collection law and its mission table cover the bare `slender_can` only
  (`Ø10 × 30.5 mm`, `L/r = 6.1`); it refuses the orbit files of other bodies.
- **Winged cans.** The flights in [`spacecraft/flights/`](../spacecraft/flights/README.md) import the thrust law, gun
  limits, solver and schedule from here. They replace the strength and voltage exponent of the collection law with
  values from their own PIC runs.

It replaced the earlier per-row model `mission_model.py` and its companions
(`altitude_hold.py`, `scale_analysis.py`, `thrust_scheduling.py`), which were
removed on 2026-12-05; they are in git history up to commit `26cf792`.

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

## Design choices

- Thrust: C = √(2mₑ/e), no fitted slope. KE = e(V − φ) is energy
  conservation for an electron leaving the cathode at rest (κ = 1), and the
  whole beam is taken to leave straight (η = 1, an ideal gun, like the ideal
  converter).
- Gun: one perveance K for the 1.5 mm-gap gun (4× the 4.7 mm gun's 2.92×) and
  a 30 V floor, both measured in the vacuum gun ([`emitter.short_gap`](../concept/ladder/electron_gun/3_short_gap/README.md)).
- Collection: α depends on r/λ_D, fitted on the 450 km day and night curves;
  `slender_curve` is kept as a held-out test.
- Solver: explicit in the current, no fixed-point iteration.
- One envelope flag: collection outside calibration (no row exceeds the cap or
  lacks a solution).
- One schedule rule: clip at the 500 V limit, refill within the orbit in
  proportion to spare thrust.

The gun runs are not calibration inputs. They appear only in the validation
printout.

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

## Validation (`python model/simple_model.py`)

- Collection: train residuals −1.3 to +2.2 %. Held-out `slender_curve`:
  +1.5 / +2.8 / +0.5 % at 4.4 / 14 / 40 V.
- Thrust: the chipsat run (200 V, 0.342 mA, the 1.5 mm gun, into the plasma)
  gives 15.73 nN against 15.83 nN from the law: η = 0.994, with 99.996 % of the
  beam escaping ([`capstone.emission`](../concept/ladder/capstone/2_emission/README.md)).
- Floor and ceiling: [`emitter.short_gap`](../concept/ladder/electron_gun/3_short_gap/README.md) runs the
  thruster's gun (1.5 mm gap) at K (1.19× planar
  I_CL at 1.5 mm) at 30 V (the floor) and at 500 V (the cap): collector
  100.007 % and 99.998 %, nothing on the lid, no current back to the cathode
  (10/10 gates; 5× at 30 V also transmits, 99.996 %). It is a vacuum-gun run;
  `capstone.emission` fires the same gun from the chipsat into the plasma. Before 2026-12-05 the
  model used a 4.7 mm gun at 2.92× with a 50 V floor (git tag `old-gun-4.7mm`).
- κ = 1 is energy conservation for electrons that start at the cathode. In the
  chipsat run they start 0.3 mm above it with the 39.1 eV they would have gained
  by then, and leave with 189.2 eV against a drop of 188.5 eV. In the vacuum gun
  they start 0.05 mm above it, almost at rest, and still carry the full current.
- The tests (`tests/test_simple_model.py`) check the solver against an
  independent voltage-parametrized brute force (within 1 %), the 500 V limit
  against a fine current scan, and the schedule: each orbit delivers its own
  impulse, a short orbit carries its deficit to the next, no row exceeds the
  cap, and the altitude offset follows the circular-orbit drift.

## Results (`--all`, `results/SUMMARY.md`)

Year-mean beam-supply power for the bare `slender_can`, flown with the 500 V schedule:

| altitude | 2024 P mean (mW) | 4.7 mm gun, 2.92× / 50 V | 2019 P mean (mW) | 4.7 mm gun, 2.92× / 50 V |
|---|---|---|---|---|
| 400 km | 236 | 241 | 17.6 | 18.1 |
| 450 km | 85.6 | 90.5 | 4.48 | 4.64 |
| 500 km | 34.5 | 37.2 | 1.29 | 1.42 |
| 550 km | 15.1 | 16.2 | 0.444 | 0.529 |

Against the 4.7 mm gun at 2.92× / 50 V, the 1.5 mm gun (4× ceiling, 30 V floor) saves 2–7 % at solar max and 3–16 % at solar min. The largest gains are at 500–550 km in 2019, where the median voltage drops to the floor (33 V and 30 V).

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
2024 drops from 1133 mW (matched) to 912 mW, and 500 V still delivers the
storm drag.

## Caveats

- η = 1 is an ideal. The beam spreads more the harder the gun is driven: two extra
  runs at the winged can's typical and hardest points gave η = 0.974 and 0.940
  ([why they are not in the ladder](../concept/ladder/capstone/2_emission/README.md#result)).
- The gun's current limit is measured in vacuum only (`emitter.short_gap`); the
  chipsat run in the plasma uses 12 % of it.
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
python model/simple_model.py            # constants + validation
python model/simple_model.py --all      # bare slender_can missions -> results/ (~3 min)
python model/simple_model.py --all --vcap 400   # another supply cap
python -m pytest model/tests
```

The root `.gitignore` ignores `results/` folders, so committing
`results/SUMMARY.md` and `results/summary.json` needs `git add -f`.
