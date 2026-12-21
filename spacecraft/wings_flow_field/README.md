# The Ø20 × 120 mm winged can with plasma flow and magnetic field (3D)

Exploratory, not a registered stage. Started 2026-12-10.

**Question:** the mission's collection model has no plasma flow and no magnetic field. Does adding
them lower the craft's electron current (the model overestimates) or raise it (the model is conservative)?

This folder runs the 14 V point only, as the user decided on 2026-12-10. A curve for the mission needs
40 and 80 V too (about 4 and 5 more days on the local RTX 3060). One point gives no survival verdict.

## Setup

`can_flow_b.py` joins two existing decks and adds no physics of its own:

- **Body, grid, plasma, collisions, booking** from `../wings_3d/wing_collection.py` (`--shape bare`):
  Ø20 × 120 mm can, 60 mm wings (tip 70 mm from the axis), bare-metal wing backs at the can's bias,
  solar-cell faces insulated at −0.4 V. Cells 2 × 1 × 2 mm. n = 1.627·10¹² m⁻³, Te = 1318.8 K,
  Ti = 936.2 K, lnΛ = 8090.
- **Flow, field and ions** from `../iss_probe/probe_3d.py`, which passed the ISS flight check
  (`../iss_probe/REPORT.md`): flux injection of a drifting Maxwellian, motional field on the particles,
  unmagnetized light ions (400 mₑ with the O⁺ ram energy).

Craft frame for a prograde near-equatorial orbit: the plasma flows along the can's axis at 7100 m/s
(orbit minus corotation, as the 2D can runs in `../ion_drag/`). B = 30 µT along the wing span
(north; the paper's value). E = −V × B = 0.213 V/m toward zenith. The span midplane, normal to B, is a
mirror: half the craft is simulated.

| | No flow, no field (reference) | This run |
|---|---|---|
| Run | `../wings_3d/reference_results/d20_bare_14V` | `reference_results/bare_14V_flow_B` |
| Part simulated | a quarter (two mirrors) | a half (span mirror only) |
| Box | ±192 mm | ±192 mm across; 168 mm upstream, 248 mm downstream (the 2D flow runs' proportions) |
| Ions | 25 mₑ, thermal | 400 mₑ, O⁺ ram energy |
| Particles per cell | 8 | 4 (on the ISS probe, 2 and 32 per cell changed the current by −4 % and 0 %) |
| Length | 11 µs | 3 ion crossings = 20.6 µs (57,400 steps) |
| Time step | 180 ps | 359 ps (checked: `bare_14V_cfl1` gives 1.1946 against 1.1950 mA) |
| Electron current, whole craft | **2.17 mA** (can 0.83, backs 1.33) | ? |

Command (local RTX 3060):

```bash
python can_flow_b.py --bias 14 --chk-steps 20000 --out outputs/bare_14V_flow_B
```

## Fixed before the run (2026-12-10)

**Measure.** Electron current collected by the whole craft (can + backs + rims; the insulated cell face
is not counted), as the reference books it. Ratio **f(14 V) = I / 2.17 mA**. Two numbers, as for the
ISS probe:

- **window:** mean over the last half ion crossing, error from 8 blocks;
- **last crossing:** mean of the last four quarter-crossing means.

**My prediction:** f(14 V) between 1.0 and 2.0, most likely about 1.4. Reasons: the can is weakly
magnetized (the electron gyroradius, 2.7 cm, is 2.7 can radii; on the ISS probe it was 0.3 radii, and
there the field cut the current 2.8×), and flow alone raised the can's current 2.3× in 2D at 40 V.

**How it will be read:**

- f ≥ 1.0: at 14 V the model does not overestimate; flow wins over field.
- 0.85 ≤ f < 1.0: the model slightly overestimates at 14 V.
- f < 0.85: the model overestimates by more than the craft's margin (it falls at 0.85× in the
  1986–2025 flight with the 80 % converter and ion drag) at this voltage.
- If the two numbers fall in different bands, the run is reported as not settled, with both.

The ISS check found this method reads 13–27 % high. Both f and f / 1.2 will be reported.

**What it cannot say:** the craft floats at 35–80 V for most of the 1986–2025 flight, so 14 V is the low
end of the curve. The field's effect grows with the sheath size, so f at 40 and 80 V may be lower.

## Decision, 2026-12-10 03:28 local (14 V at step 5,000 of 57,400 = 0.26 crossings, nothing settled)

- **Runs: 14 and 40 V only** (user's decision). The mission curve is a power law through the two points;
  above 40 V it is an extrapolation and will be reported as one.
- **Box: no 1.5× box run.** Instead: (1) from the 14 V run's mean potential (`phi_mean.npz`), the
  potential near the box walls; (2) only if that is not clearly near 0 V, a 0.75× box run at 14 V,
  which must agree with the full box within 15 % (the ISS probe's box rule).
- 40 V: same deck and rules, box ±240 mm across, 208 mm upstream, 304 mm downstream (the 2D flow run's box).

## Runs started

| Run | Machine | Started (local) | Command |
|---|---|---|---|
| `bare_14V_flow_B_3060_oom` | local RTX 3060 | 2026-12-10 02:45 | `python can_flow_b.py --bias 14 --chk-steps 20000 --out outputs/bare_14V_flow_B`: **crashed at 06:10** (GPU out of memory while writing the step-20,000 checkpoint; the process hung and was found at 14:34). Kept for the record, not used |
| `bare_14V_flow_B` | Google Cloud spot A100 (queued 14:40, after the box checks) | 2026-12-10 ~15:15 | `python can_flow_b.py --bias 14 --chk-steps 20000 --arena-gb 28 --out outputs/bare_14V_flow_B` |
| `bare_40V_flow_B` | Google Cloud spot A100-SXM4-40GB (driver 580.196.07), WarpX package of `../iss_probe/cloud/` | 2026-12-10 03:51 | `python can_flow_b.py --bias 40 --box 240e-3 --up 208e-3 --down 304e-3 --chk-steps 25000 --arena-gb 28 --out outputs/bare_40V_flow_B` |

Same deck on both (SHA1 `dd2a3ac7dfdcb162f78c5f1d878bb237591d3f43`). The cloud pipeline is in `gcp/`: `create.sh`
(VM without a public IP, as the organization policy requires; SSH through IAP; Cloud NAT for downloads),
`go_vm.sh` (runs on the VM, resumes from checkpoints after a spot stop), `watch.sh` (local: polls, restarts,
downloads, then deletes the VM and the NAT router).

**Spot stops (40 V).** Google stopped the VM at 04:39, 07:59 and 08:16 local. Each time it was started again and
the run resumed from its last checkpoint (the first time from step 0, so the first 50 minutes were lost).
A restart appends to `ledger.csv`, so `analyze.py` keeps each step's last row: the segment that continues
through the checkpoints. The no-flow reference at 40 V is `d20_bare_40V` from 7 µs on, as at 14 V: 3.738 mA
(`../wings_3d/README.md` quotes 3.764 mA from a slightly different window).

## Results

**Verdict (2026-12-10 18:00): the collection model does not overestimate the can's current; with flow and
field the can collects 1.73–1.78× the model at 14 and 40 V.** By the rule fixed before the runs, both points
are in the band f ≥ 1.0. The box rule failed (the 0.73× boxes read 23–29 % lower), so the 1× values are not
converged; but the smaller box reads *lower*, as on the ISS probe, so the converged f is more likely above
1.73–1.78 than below. The lowest reading of all four runs, divided by the method's 1.2, is still f = 1.02.

| | 14 V, 1× box | 14 V, 0.73× box | 40 V, 1× box | 40 V, 0.73× box |
|---|---|---|---|---|
| Window (last half crossing) | 3.852 ± 0.012 mA | 2.974 ± 0.026 mA | 6.478 ± 0.019 mA | 4.625 ± 0.012 mA |
| Last crossing | 3.875 mA | 2.893 mA | 6.467 mA | 4.591 mA |
| No-flow, no-field reference | 2.167 mA | | 3.738 mA | |
| **f (window / last crossing)** | **1.78 / 1.79** | 1.37 / 1.34 | **1.73 / 1.73** | 1.24 / 1.23 |
| f / 1.2 | 1.48 / 1.49 | 1.14 / 1.11 | 1.44 / 1.44 | 1.03 / 1.02 |
| 0.73× / 1× (window / last crossing) | | 0.77 / 0.75 | | 0.71 / 0.71 |
| Upstream plateau (median) | +1.21 V | +1.57 V | +1.48 V | +2.61 V |
| Machine, run time | A100, 1.94 h | A100, 0.99 h | A100, 3.63 h (last segment) | A100, 2.38 h |

- **Prediction (fixed before the run):** f(14 V) between 1.0 and 2.0, most likely 1.4. Result 1.78: inside
  the range, above the central guess.
- **Box rule (03:28): failed.** Both 0.73× boxes differ from the 1× box by more than 15 %. Direction: the
  smaller the box, the higher the potential plateau in front of the craft and the lower the current. On the
  ISS probe the same happened from 0.55× to 1× (+60 %), and from 1× to 1.5× the current changed by −1.7 %
  while the plateau halved. Where the can's current levels off is not known: a 1.5× box would show it
  (about 5× the 1× run: on an A100 about 10 h at 14 V and about 34 h at 40 V).
- **Voltage:** f is nearly the same at 14 and 40 V. Power-law exponent from 14 to 40 V: 0.495 with flow and
  field, 0.519 without. Extrapolated to 80 V: f ≈ 1.70 (not simulated).
- **Settling:** all four runs are flat within ±3 % over the last two crossings (quarter-crossing histories
  printed by `analyze.py`).

**For the mission** (Appendix A of `../iss_probe/REPORT.md`): with the 80 % converter and the 2D ion-drag
estimate, the craft survives 1986–2025 at f = 1.0 and falls at f = 0.85. Every reading here is f ≥ 1.0, so the
collection model does not make the can fall. Not covered by these runs: ion drag (not measured here: the 2D
estimate is used), 80 V (extrapolated), other field directions (B along the span only, 30 µT), one seed.

**Flights with the measured factor** (2026-12-10 18:20, `ion_cur.py` jobs, a script removed on 2026-12-21 with the
earlier collection law; 1986–1992, the hardest maximum; ion drag 0.36× of the 2D estimate; 450 km, 500 km when the 81-day F10.7 > 80; lowest altitude
per year 1989–1992):

| Converter | f = 1.0 (model) | f = 1.02 (worst reading) | f = 1.24 | f = 1.73 (measured, 1× box) |
|---|---|---|---|---|
| 80 % | in orbit, 491/491/490/493 km | in orbit, 492/491/491/497 | in orbit, 495/496/493/499 | in orbit, 497/499/496/499 |
| 70 % | **falls 22 Aug 1990** | | | in orbit, 493/493/492/499 |

**Ion drag is not measured in 3D** (`can_flow_b.py` books currents only; the 2D deck `../ion_drag/ion_drag_rz.py`
books momentum). How much it may grow before the can falls, at f = 1.73 (same flights, 1989–1992 lowest altitudes):

| Ion drag (× the 2D estimate 0.36) | 0 | 1 | 2 | 3 | 4 | 6 |
|---|---|---|---|---|---|---|
| 80 % converter | 498/500/497/500 | 497/499/496/499 | 497/498/495/499 | 495/495/493/499 | 492/493/492/499 | **falls 1 Dec 1991** |
| 70 % converter | | 493/493/492/499 | 491/491/490/495 | 488/488/485/476 | | |

With the measured current the can tolerates ion drag up to about 4× the 2D estimate (80 % converter).


### 40 V (finished 2026-12-10 12:03, A100, 3.63 h of the last segment)

| | Current | f = I / 3.738 mA | f / 1.2 |
|---|---|---|---|
| Window (last half crossing, 8 blocks) | 6.478 ± 0.019 mA | **1.73** | 1.44 |
| Last crossing | 6.467 mA | **1.73** | 1.44 |

Both numbers are in the band **f ≥ 1.0: at 40 V the model does not overestimate.** With flow and field the
craft collects 1.73× what the no-flow, no-field model gives. Quarter-crossing history (mA): 0.92, 6.12, 6.30,
6.33, 6.28, 6.50, 6.59, 6.67, 6.33, 6.58, 6.47, 6.49: flat within ±3 % from the second quarter on.
By part (window): can 2.50, wing backs 3.93, rims 0.05 mA; ram half 4.70 mA; no ions collected.

**Box: the potential is not near 0 V at the walls.** In front of the craft the plasma sits on a plateau of
about +1.5 V (median +1.48 V between 15 and 35 % of the box length); the potential climbs from the
upstream wall (0 V) to +0.84 V within 8 mm and to +1.6 V at 9 cm; up to 1.4 V near a side wall. The
"upstream" sample in the log (electrons n/n0 1.27 and 87 km/s, ions 1.24 and 44.6 km/s) lies on this
plateau and partly in the sheath (it ends 29 mm in front of the nose), so it is not undisturbed plasma.

The ISS probe runs had the same plateau (`phi_mean.npz` there): +1.80 V in the 1× box of the sweep-1
test, +1.59 V for sweep 2, +0.80 V in the 1.5× box, +0.08 V without the field. There the 1× and 1.5×
boxes gave the same current within 1.7 %, and the too-small 0.55× box read 37 % low. So on the probe the
plateau is a field effect (electrons held on their field lines while reflected ions pile up), and a box
that is too small lowers the current rather than raising it. Whether that holds for the can is not shown.
Under the rule of 03:28 this calls for the 0.75× box run (fixed there at 14 V).

### Box check runs (decided 2026-12-10 12:15, after the 40 V result; both on a spot A100)

The full box (1×) is compared with a box 0.73× as large in every direction (cells must be multiples of 8):

| Run | Across | Upstream / downstream | Added when |
|---|---|---|---|
| `bare_40V_flow_B_box073` | ±176 mm (1×: ±240) | 156 / 228 mm (1×: 208 / 304) | after seeing the 40 V plateau: not in the 03:28 rule |
| `bare_14V_flow_B_box073` | ±144 mm (1×: ±192) | 124 / 180 mm (1×: 168 / 248) | the 03:28 rule (0.75× box at 14 V) |

Pass: each agrees with its full box within 15 % (both numbers), as in the 03:28 rule. Same deck, same
3 ion crossings, 4 particles per cell.

## Ion drag run (decided 2026-12-10 18:45, before it started)

**Why.** The runs above book currents only. The flights use the drag of the 2D run (no wings, no field):
0.36× the no-flow shortcut area, which is **4.89 nN for the whole craft at 14 V**. With f = 1.73 the can stays
up while the drag is at most 4× that, and falls at 6× (flights above). This run measures the drag in 3D.

**Deck.** `can_flow_b.py` v2 (SHA1 `8a7689a8ad9e53b48511386b37ee93084fbe79c2`) = `can_flow_b_v1.py` (SHA1 `dd2a3ac7`, used for the four runs above)
plus momentum booking only: particles saved at the five absorbing walls, the box's particle number and x
momentum, the force of the applied B on the electrons (−e B Σ w u_y), and the electric stress on the x walls
(½ε₀E_x²). Same inputs and seed; the physics is unchanged, so the current should repeat 3.85 mA within ~2 %.

**Method** (as `../ion_drag/ion_drag_rz.py`, plus the field): force on the half craft along the flow =
injected x momentum (from the faces, as WarpX samples them: `SampleGaussianFluxDistribution.H`) − momentum
leaving through the walls + B force on the electrons + wall stress − change of the box's momentum. Whole
craft = 2×. The ions get no net force from the applied fields (the deck takes the push back every step).

**Smoke test** (RTX 3060, 0.73× box, 1,600 steps, 6.6 min): particles in = out + change in the box within
±0.5 % per 200-step row (noise); over the test +0.07 % for ions, +0.04 % for electrons.

**Measure** (`analyze_drag.py`): window = last half ion crossing, error from 8 blocks; also the last crossing.
R = whole-craft drag / 4.89 nN.

| R | Meaning |
|---|---|
| ≤ 1 | the flights' ion drag is on the safe side |
| 1–4 | above the flights' value, inside the margin: with f = 1.73 the can stays up (80 % converter) |
| 4–6 | between the last flight that stays up and the first that falls: fly it at the measured value |
| ≥ 6 | beyond the margin: the can falls |

**Prediction:** R about 1 (0.5–2).

**Limits fixed now:**
- **Method offset:** the 2D control at 0 V read about 1 nN high, 0.2 % of its injected momentum. Here 0.2 % of
  the injected momentum would be about 0.8 nN for the whole craft (0.16 in R). Not subtracted.
- **One voltage:** the flights scale the drag with the potential and run at 40–140 V. The ratio at those
  voltages is not measured.
- **One box:** 1× only. The current failed the box check, and the drag's box dependence is not measured.

| Run | Machine | Started | Command |
|---|---|---|---|
| `bare_14V_flow_B_drag` | Google Cloud spot A100 | 2026-12-10 ~18:50 | `python can_flow_b.py --bias 14 --chk-steps 20000 --arena-gb 28 --out outputs/bare_14V_flow_B_drag` |

### Drag result (finished 2026-12-10 21:26, A100, ~2.5 h; downloaded 21:36, VM deleted)

**Whole-craft drag at 14 V: 9.40 ± 0.09 nN = 1.92× the flights' ion drag (4.89 nN).** Last crossing 9.45 nN
(1.93×). Band 1–4: above the flights' value, inside the margin; with f = 1.73 the can stays up. The flights at
2× (ion drag 0.72) already exist above: 80 % converter 497/498/495/499 km, 70 % converter 491/491/490/495 km
(lowest altitude per year, 1989–1992). Prediction was R ≈ 1 (0.5–2): inside the range, at its top.

| Whole craft, window | nN |
|---|---|
| Ions (in − out − change in the box) | +20.18 |
| Electrons, own momentum | +0.03 |
| Applied B on the electrons (Hall current in the box) | −6.84 |
| Electric stress on the x walls | −3.96 |
| **Drag on the craft** | **+9.40 ± 0.09** |
| of which brought by particles hitting the craft | +11.25 |

- **Checks:** particle balance in the window 0.0000 for both species; current 3.883 mA (window) against
  3.852 mA in the first 14 V run (+0.8 %, inside the 2 % fixed before); drag flat over the last two crossings
  (quarter values 8.4–9.8 nN).
- **Box caveat, sharper than expected:** 10.8 nN of the balance passes through fields that reach the box walls
  (wall stress, and the Hall current of electrons drifting in the +1.2 V plateau's field). The bookkeeping is
  exact for this box, but the drag in open space may differ, and no box check was run for the drag.
- **Method offset:** about 0.8 nN (0.16 in R) if it is the 2D method's 0.2 %; not subtracted.
- **Other voltages:** not measured.

### Flights with an ideal converter (2026-12-10 22:00; converter efficiency set out of scope by the user)

`../flights/scripts/can_20x120_ion.py` ([`ION_DRAG_FLIGHTS.md`](../flights/ION_DRAG_FLIGHTS.md)): 1986–2025,
converter efficiency 1.0, 450 km in quiet years and 500 km when the 81-day F10.7 > 80. Ion drag x × 4.45 cm²/V
(2D estimate 0.36; this 3D 14 V run 0.69). Rerun on 2026-12-21 with the can's own collection curve; the first
column of altitudes is the earlier law (the Ø10 × 90 mm RZ curve scaled to this can, script `fly_ideal.py`, removed).

| Current factor f | Ion drag | Result | Lowest altitude in the 1989–91 maximum, earlier law / can's own curve |
|---|---|---|---|
| 1.73 (measured) | 0.69 (measured) | in orbit to 2025 | 499 / 499 km |
| 1.73 | 1.38 (2× measured) | in orbit to 2025 | 497 / 498 km |
| 1.73 | 2.07 (3× measured) | in orbit to 2025 | 496 / 496 km |
| 1.0 (model) | 0.69 (measured) | in orbit to 2025 | 494 / 495 km |
| 1.0 (model) | 0.36 (2D estimate) | in orbit to 2025 | 497 / 497 km |

In every case the can stays between 450 and 500 km through four maxima. The other per-year minima below
500 km (1988, 1998, 2011, 2017, 2022) are the planned climbs from 450 to 500 km, not losses.

### Converter (2026-12-10 22:00)

Converter efficiency is out of scope for the project: every result now uses an ideal converter (`CONV = 1` in
`../flights/scripts/flight.py`). The 80 % and 70 % rows and bands above are kept as written, because
they were fixed before the runs; they also used the earlier collection law (the Ø10 × 90 mm RZ curve scaled to
this can at 14 V, replaced on 2026-12-21 by the can's own curve). The ideal-converter flights with the can's own
curve are the last table above.
