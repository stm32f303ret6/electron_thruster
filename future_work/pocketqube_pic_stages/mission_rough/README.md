# Rough PocketQube mission estimate (2026-11-26, preliminary)

This is a CPU-only first pass at step 8 of
[`../../POCKETQUBE_CAN_PLAN.md`](../../POCKETQUBE_CAN_PLAN.md). Can the
PocketQube-volume can hold its altitude with the thruster on its
body-mounted supply of 0.52 W (orbit average)?

- Script: `rough_mission.py`; output in `results/rough_mission.json` and
  `rough_mission_run.log`.
- Sensitivity: `sensitivity_alpha_hi.py` (log `sensitivity_alpha_hi.log`).

## Method

The thrust law, escape fraction, voltage search and 100 V floor all come
from the committed mission model (`model/mission_model.py`). The model's
operating-point code, re-run with its own law, reproduces the committed
slender 500 km result exactly (P mean 47.86 mW).

What changes for the PocketQube:
- **Demand:** the slender station-keeping drag × 13.97. The shape is the
  same, so S_ref scales exactly with the skin.
- **Collection:** the settled fixed-bias laws from `../1_fixed_bias_can/`
  ("Big-can curve read").
  - The two cans share a shape, so the normalized law depends only on the
    body radius in Debye lengths, a/λ_D.
  - Slender can (2.54): α 0.704, β 0.799. Big can (9.51): α 0.499, β 0.774.
  - α and β are interpolated in ln(a/λ_D) for each orbit row and held
    constant outside 2.54–9.51.
- **Guns:** no emission ceiling (as many 4.7 mm guns as the optimum needs;
  the count is reported), or 4 guns.

| variant | collection law |
|---|---|
| old | the committed slender law (800 ns, α 0.893) × area: what the plan's predictions assumed |
| sl | the settled slender law × area: settling, with no size effect |
| **pq** | the PocketQube's own law (a/λ_D similarity), whole skin collecting |
| **pq23** | pq with cells on 1/3 of the skin, so 2/3 collects. This is the case consistent with the 0.52 W, which assumes those cells |
| pq_n4 | pq with 4 guns |

## Result: supply / demand (orbit-mean power needed against 0.52 W)

Equatorial cases, 2024 (near solar maximum) and 2019 (near solar minimum),
every 4th 300 s row of a year.

| altitude | old | sl | **pq** | **pq23** | pq, 4 guns | pq float median / p90 (V) | guns needed (pq, median) |
|---|---|---|---|---|---|---|---|
| 400 km, 2024 | 0.18 | 0.12 | **0.07** | **0.06** | 0.07 | 230 / 357 | 3 |
| 500 km, 2024 | 1.00 | 0.78 | **0.55** | **0.45** | 0.52 | 68 / 111 | 7 |
| 550 km, 2024 | 2.05 | 1.71 | **1.34** | **1.11** | 1.24 | 43 / 73 | 9 |
| 600 km, 2024 | 4.0 | 3.5 | **3.1** | **2.6** | 2.8 | 26 / 51 | 8 |
| 650 km, 2024 | 7.6 | 6.9 | 6.5 | 5.7 | 6.0 | 11 / 36 | 5 |
| 700 km, 2024 | 13.9 | 13.1 | 12.9 | 11.7 | 12.2 | 6 / 22 | 3 |
| 400 km, 2019 | 1.95 | 1.46 | **1.15** | **0.96** | 1.14 | 70 / 172 | 5 |
| 500 km, 2019 | 17.9 | 16.9 | 16.7 | 15.4 | 16.3 | 9 / 48 | 2 |
| 550–700 km, 2019 | 46–340 | | 44–337 | 43–332 | | ≤ 3 / ≤ 27 | 1 |

Above 1 the supply covers the mean demand. The "old" column reproduces the
plan's prediction table: 0.25 / 0.8–1.1 / 2.2 / 4.0 at 400 / 500 / 550 /
600 km.

## Reading

- **Near solar maximum the PocketQube holds station only from about 550 km
  up**, at 1.1–1.3×. At 500 km it covers about half the drag (0.45–0.55×),
  against 1.0× under the old assumption. At 400 km it covers 6–7 %.
- **Near solar minimum it holds 400 km at the margin** (0.96–1.15×), and
  500 km and above easily.
- Where the loss from the old assumption comes from, at 500 km:
  - settling: 1.00 → 0.78;
  - body size: 0.78 → 0.55;
  - cells on a third of the skin: 0.55 → 0.45.
- The gun count is not a lever: 4 guns cost 5–10 % more power than an
  unlimited count. About 4–9 guns are needed where the thruster matters.
- Against the plan's free-fall estimates (×5.8 scaling: about 270 days at
  400 km, about 3.2 years at 500 km and more than 5 years at 550 km near
  maximum), the thruster closes only where the craft barely needs it
  (≥ 550 km). At 500 km it is a lifetime extender: at C/F ≈ 0.5 the drag
  is roughly halved, so near maximum the decay life roughly doubles, and
  near minimum it holds outright. Whether 500 km can be held over a whole
  solar cycle, losing height at maximum and climbing back at minimum,
  needs the orbit simulation with a power cap (plan step 8, M5).

## How much to trust it

- **Floats above 40 V are extrapolated.** χ is above the measured 352 on
  83 % of the 500 km rows, 40 % at 550 km and 93 % at 400 km in 2019. The
  sensitivity run replaces α above 40 V with 0.4 or 0.3:

  | case | α fit | α_hi 0.4 | α_hi 0.3 |
  |---|---|---|---|
  | 500 km, pq / pq23 | 0.55 / 0.45 | 0.52 / 0.42 | 0.50 / 0.39 |
  | 550 km, pq / pq23 | 1.34 / 1.11 | 1.31 / 1.06 | 1.30 / 1.03 |
  | 400 km 2019, pq / pq23 | 1.15 / 0.96 | 1.02 / 0.82 | 0.97 / 0.77 (up to 3 % of rows unsolved) |

  The verdicts at 500 km (no) and 550 km (yes, marginally) survive this.
  The 400 km solar-minimum case does not: it goes either way.
- **Plasma.**
  - Near maximum, 6–20 % of the rows lie outside a/λ_D 2.5–9.5 at the
    decisive altitudes. The decisive rows sit at a/λ_D ≈ 5–6, inside the
    range but interpolated between the two cans.
  - Near minimum, 29–100 % of the rows are thinner than the slender can's
    2.5. They are held at the slender law, but those cases have margins of
    15–340×.
- **Not included:**
  - the magnetic field (step 7; r/r_g 0.49, so it can only cut collection
    further);
  - ram flow and a working gun instead of a fixed bias;
  - the ion mass (±5 % at 40 V);
  - packaging and the mass (250 g).

## Drag check against Sentman (1961)

Sentman, *Free Molecule Flow Theory and Its Application to the
Determination of Aerodynamic Forces*, LMSC-448514 (1961), assumes diffuse
reflection. `sentman_check.py` (log `sentman_check.log`) compares it with
the orbit code's axial pose (`orbit_sims/spacecraft.py`):
- front cap: Cd = 2.2;
- side wall: Cd_side = σ_t / (S √π), with σ_t = 0.9, Ti = 1000 K and
  16 amu, fixed in every case (2024 and 2019 alike).

**The form is right.**
- The side-wall term is exactly Sentman's cylinder result at zero angle of
  attack (Sec. III-C eq. 14: (r y₂ / A_ref) · 2√π / S, i.e. 1/(S√π) per
  unit side area), times σ_t.
- The rear cap carries no drag in Sentman at S ≈ 7, and the code leaves it
  out.
- The front cap at normal incidence (Sec. III-B eq. 8) gives 2.13–2.15
  with complete thermal accommodation, against the code's 2.2.
- For L/D = 3 the total drag area is 3.02 × the cap area in the code,
  against 3.05 from Sentman at the code's own inputs (+1.3 %) and 3.10 at
  his figure conditions (S = 7, √(Tr/Ti) = 0.425; Fig. IV-6, +2.6 %).

**The inputs are where it differs:**

| conditions (500 km) | S | cap | side | total / code |
|---|---|---|---|---|
| the code's inputs (1000 K, 16 amu), complete accommodation | 7.47 | 2.148 | 0.0756 | 1.013 |
| solar max (Ti ≈ 1300 K), complete accommodation | 6.55 | 2.153 | 0.0861 | **1.057** |
| solar max, energy accommodation 0.95 | 6.55 | 2.337 | 0.0861 | 1.118 |
| solar max, energy accommodation 0.90 | 6.55 | 2.447 | 0.0861 | **1.154** |
| solar min (Ti ≈ 800 K, 15 amu) | 8.08 | 2.150 | 0.0698 | 0.990 |
| 700 km solar min, He-rich (750 K, 7 amu) | 5.62 | 2.231 | 0.1004 | 1.135 |

Three things drive the difference:
- Sentman's S comes from the actual ambient temperature and gas (Sec.
  V-D). The code's fixed 1000 K is too cold for solar maximum and too hot
  for solar minimum.
- σ_t = 0.9 sits below Sentman's fully diffuse σ = 1.
- Sentman recommends "nearly complete energy accommodation". If it is
  lower, the cap Cd rises, and his Sec. V-D says Tr must then come from an
  energy balance.

The Ti and composition values in the table are illustrative, not read
from the atmosphere model.

**Effect on the decisive mission cases** (2024; `sentman_mission_sensitivity.py`,
log `sentman_mission_sensitivity.log`):

| case | code drag | × 1.057 | × 1.154 |
|---|---|---|---|
| 500 km, pq / pq23 | 0.55 / 0.45 | 0.50 / 0.42 | 0.44 / 0.37 |
| 550 km, pq / pq23 | 1.34 / 1.11 | 1.23 / 1.02 | 1.09 / **0.90** |
| 600 km, pq / pq23 | 3.07 / 2.58 | 2.84 / 2.38 | 2.51 / 2.10 |

The margin falls faster than the drag rises, because more current means a
higher float. The 500 km "no" and the 600 km "yes" stand. 550 km near
solar maximum becomes marginal: 0.90–1.23 depending on accommodation and
whether the cells collect.

A fix in the orbit code would compute S per step from the atmosphere
model's temperature and composition, use Sentman's cap formula with an
accommodation parameter, and set σ_t = 1 or justify 0.9. It is not done
here.

## What would firm up the decisive cases (500–550 km near maximum, 400 km near minimum)

1. **Big can at about 80 and 150 V.** The decisive floats are 40–110 V
   (median to p90). The sensitivity above says this moves the answer by
   about 0.1, more at 400 km near minimum.
2. **Axial B, big can, 14 V.** This could lower every PocketQube column.
3. **A middle-sized can (a/λ_D ≈ 5) at 14 and 40 V.** The decisive rows
   sit there, between the two measured sizes.
4. **The orbit simulation with a power cap** (plan step 8, M3–M5), for
   lifetimes and the whole-cycle question.

Thin-plasma points (a/λ_D < 2.5) would not change any verdict, since they
matter only where the margin is 15× or more.
