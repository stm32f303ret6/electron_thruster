# pocketqube.fixed_bias_can: a closed can at fixed bias, sized for supply

Stage deck for the revised [`../../POCKETQUBE_CAN_PLAN.md`](../../POCKETQUBE_CAN_PLAN.md).
It measures the **settled** electron current that a closed conducting
cylinder collects at a fixed positive bias, in electrostatic RZ, in a domain
that can actually supply that current.

> **Status (2026-11-22):** step 1 (the ion-mass test) is running; a start-up
> test was added before the 400 mₑ run (see "Start-up test"). No result below
> is final until its analysis is committed.

## Why a new deck

The original plan reused the `collector.biased_*` protocol. Those decks bring
plasma in only through the open faces, as a one-sided Maxwellian at the
thermal flux Γ_th = n₀⟨v⟩/4, and have no reservoir. In steady state a body
can then never collect more than

```
I_inj = e · Γ_th · A_injecting_faces
```

The small collector sphere (9 µA) sat far below its domain's 129 µA. The
planned Stage 1 domain for the PocketQube-volume can supplies 1.76 mA against
4.3–30 mA expected, so it would have measured the domain. This deck sizes
every domain for supply and gates on the supply margin S = I_body / I_inj.

## Model

| | |
|---|---|
| body | closed cylinder, EB `min(a − r, h − \|z\|) > 0`, fixed bias against 0 V walls |
| plasma | n₀ = 1.627 × 10¹² m⁻³, Te = 1318.8 K, Ti = 936.2 K (the row of every committed deck); ion mass is a parameter |
| supply | bulk Maxwellian fill at t = 0 (`initial_fill: bulk`, the default) or none (`empty`); one-sided Maxwellian flux injection on r = r_max and z = ±z_half; no reservoir, no recycling |
| collisions | none by default; optional pairwise e–e Coulomb collisions with a fixed Coulomb log (`ee_coulomb_log`, `ee_ndt`) |
| mirror (optional) | domain z ∈ [0, z_half], Neumann φ and specular particles at z = 0 (the closed can is mirror-symmetric) |
| numerics | Δr = Δz = `cell`, dt = 0.32·cell / (√(2eV/mₑ) + 4v_th,e), 16 ppc, linear shape, MLMG |
| run length | `ion_crossings` × t_cross, t_cross = r_max / c_s, c_s = √(kTe/mᵢ); floor `t_min` |

Observers never change the physics:

- **Ledger** (`diags/ledger.csv`). Every `ledger_period` steps it sums the
  particle boundary buffers: charge absorbed on the body and charge lost
  through each open face, per species. It then clears the buffers. This
  replaces openPMD scrape dumps, which would be tens of GB at these currents.
  Two midplane potential probes ride along.
- **Census** (`diags/census.csv`). At each field frame it counts electrons
  with E = KE − eφ < 0. Every injected electron starts with E ≥ 0 at the
  φ = 0 wall. A bulk-filled electron inside the future sheath starts bound
  (see "Start-up test"). E is evaluated against φ averaged over the last
  field period.
- **Fields.** `fields/` holds instantaneous frames and `fields_avg/`
  time-averaged ones, each the mean over its output period.

Switching the bias on rings the whole box at about ω_pe (2π/ω_pe ≈ 87 ns,
barely damped at kλ_D ≈ 0.04). The pilot's instantaneous census swung
between 2 % and 26 % from frame to frame because frames 46 ns apart aliased
that ringing. The analysis therefore reads `fields_avg/`, and the ledger
reports the ringing as `phi_far_rms_over_kTe`.

## Step 1: the ion-mass test (pre-registered 2026-11-21, before the production runs)

**Question.** Does the settled collected current depend on the ion mass? At
χᵢ = eφ/kTi = 54–494 the ions are fully repelled. In steady state they should
then follow n₀·exp(−eφ/kTi), which contains no mass, so lighter ions should
only shorten the transient. A pass licenses lighter ions for production and
also supports the 400 mₑ assumption under every committed deck.

**Risk.** Electrons trapped during the transient. Lighter ions clear out
faster, φ rises faster, and more electrons can end up bound inside the
sheath, where they shield the body. The census measures this directly.

| config | body, bias | domain (r_max = z_half) | ion mass | mirror | est. GPU-h |
|---|---|---|---|---|---|
| `mass_14V_m400` | slender Ø10 × 30.5 mm, +14 V | 80 mm (S_law = 0.48) | 400 mₑ | no | 5.8 |
| `mass_14V_m100` | same | same | 100 mₑ | no | 3.0 |
| `mass_14V_m25` | same | same | 25 mₑ | no | 1.6 |
| `mass_14V_m25_mirror` | same | same | 25 mₑ | yes | 1.0 |
| `mass_40V_m100_mirror` | slender, +40 V | 128 mm (S_law = 0.50) | 100 mₑ | yes | ~8 |
| `mass_40V_m25_mirror` | same | same | 25 mₑ | yes | ~4 |

Every run lasts 2 ion crossings of r_max (6 µs minimum), so all masses reach
the same scaled time t/t_cross.

**Gates.**
- Per run ([`acceptance.yaml`](acceptance.yaml)), required: supply S ≤ 0.5;
  late drift ≤ 3 % per ion crossing; I ≤ 1.05 × OML; measured injection
  within 5 % of analytic.
- Per run, reported: containment ≤ 0.1 kTe/e; far density; Boltzmann ions
  within 15 %; bound fraction in the sheath ≤ 5 %.
- Cohort ([`acceptance_mass.yaml`](acceptance_mass.yaml)), required: settled
  currents agree within 3 % across masses; every member settled and
  supply-safe.
- Cohort, reported: mirror vs full within 3 %; Boltzmann at all masses;
  bound-in-sheath fraction spread ≤ 2 points across masses.

**Predictions** (written before the production runs):

1. Mass independence holds at 14 V: 25, 100 and 400 mₑ agree within 3 %.
2. Repelled ions are Boltzmann within 15 % for φ ≤ 3 kTi/e at every mass.
3. The settled current sits *below* the 800 ns law (I/I_law < 1). The one
   settled committed case, the 3D squat-can control, needed 2.3× the 800 ns
   float to carry the same current. Disclosure: the 25 mₑ pilot already read
   0.40 mA (I/I_law = 0.47) at 0.37 µs, before any settling, so this
   prediction is not independent of that glimpse.
4. Mirror and full domain agree within 3 %.
5. Trapping is the most likely failure, at 40 V with 25 mₑ. If the
   bound-in-sheath fraction grows as the mass drops, the knob stops at the
   lightest mass that passes.

**Decision.** Production uses 25 mₑ if the cohort passes at both biases.
Otherwise it uses the lightest passing mass; if none passes, Boltzmann ions or
drop the 25/40 V big-body points.

## Start-up test (added 2026-11-22, before its runs)

**Why.** The census column note above was wrong for bulk-filled runs. The
bulk fill loads a uniform plasma at t = 0 with the body already at +14 V, so
an electron placed inside the future sheath starts with E = KE − eφ < 0.
At 0.16 µs, 33 % of all electrons are bound. Most are collected, but some
stay on orbits around the body, and with no collisions nothing frees them.
How many survive depends on how fast the ions leave, so on the ion mass:

| | 25 mₑ (bulk) | 100 mₑ (bulk) |
|---|---|---|
| bound fraction in the sheath, 0.5–1 crossing | 0.12 | 0.17–0.19 |
| body current at 0.4–0.6 crossings | 0.358 mA | 0.338 mA |
| body current at 0.9–1.25 crossings | 0.373 mA | 0.370 mA |

The 100 mₑ current lagged by 6 % during the transient and then caught up to
within 1 %, so the current may not depend on these electrons. The bulk start
still puts an artefact into every run. This test removes it.

| config | ion mass | start | run | est. GPU-h |
|---|---|---|---|---|
| `start_14V_m25_mirror_empty` | 25 mₑ | empty | 3 crossings (8.5 µs) | 1.2 |
| `start_14V_m100_mirror_empty` | 100 mₑ | empty | 3 crossings (17 µs) | 2.5 |

`initial_fill: empty` drops the t = 0 fill, so plasma enters only through the
open faces and every electron starts with E ≥ 0 at the φ = 0 wall. The extra
crossing pays for the fill. Both configs share a study hash, so
`compare_mass.py` checks them as a cohort. They run before `mass_14V_m400` and
the 40 V pair, which are deferred until this test reads (`logs/queue_start.sh`).

**Predictions** (written before the runs):

1. The bound fraction in the sheath falls below 5 % at both masses.
2. 25 and 100 mₑ agree within 3 % (the mass cohort gate).
3. The empty-start current at 25 mₑ is within 3 % of the bulk-start 0.371 mA.
   If so, the trapped electrons do not set the current.

**Decision.** If 1 holds, every remaining run starts empty: the mass cohort is
finished with empty starts (400 mₑ and the 40 V pair), and steps 2–4 switch to
empty. If 1 fails, trapping happens during the fill itself. It then belongs to
this collisionless model, and the next question is a weak detrapping process.
If 3 holds as well, the bulk-start runs stay valid evidence for the current.

**25 mₑ result** (run `20261122T021117Z_start_14V_m25_mirror_empty_1a5113ce`,
all 4 required gates PASS): I_e = 0.3827 ± 0.0006 mA, drift −0.004 ±
0.003 per crossing, S = 0.216, Boltzmann ions within 5 %.

- Prediction 1 fails: bound in the sheath is 0.068 over the steady window,
  not below 0.05. It does not settle either. It is 0.02 at 1–3 µs, then
  climbs about 1 point per µs to 0.07 at 8 µs.
- Prediction 3 fails narrowly: the current is 3.1 % above the bulk-start
  mirror run (0.3711 mA). Fewer trapped electrons mean more current.

**100 mₑ result** (run `20261122T032219Z_start_14V_m100_mirror_empty_f1e7923a`,
all 4 required gates PASS): I_e = 0.3762 ± 0.0011 mA, drift −0.008 ± 0.003
per crossing, bound in the sheath 0.108. Cohort (`compare_mass.py`, analysis
`results/joint_440cf45e/20261122T054548Z_69423f9e`): 100 mₑ is 1.7 % below
25 mₑ (5.2σ). The required gates PASS, so prediction 2 holds; the reported
trapping check fails (spread 4.1 points).

The mass difference is a run-length effect. Read against absolute time,
the two empty starts trap at the same rate, and once the ions have cleared,
their currents agree within 1 %:

| t [µs] | 25 mₑ: I, bound | 100 mₑ: I, bound |
|---|---|---|
| 2–4 | 0.379 mA, 0.029 | 0.359 mA, 0.027 (ions still clearing) |
| 4–6 | 0.385, 0.053 | 0.371, 0.046 |
| 6–8 | 0.383, 0.065 | 0.380, 0.064 |
| 8–10 | 0.381, 0.070 | 0.379, 0.076 |
| 14–17 | | 0.376, 0.105 |

A 100 mₑ run lasts twice as long in µs, so it collects more trapped
electrons and less current by its end. Trapping runs on an electron time
scale, not an ion one, so lighter ions do not shorten it. If the settled
state needs trapping to level off, the run length is set in µs, whatever
the ion mass. The trapping test below measures that time.

## Trapping test (added 2026-11-22, before its runs)

**Why.** The trapped electrons are not just a start-up artefact. From an empty
start they build up during the run, and the bulk-start fraction creeps from
0.105 to 0.121 between 3 and 7 µs. In a static field an electron's energy is
conserved, so something has to scatter electrons onto trapped orbits. The
likely candidate is the PIC particle noise, which acts like collisions. An
estimate of ω_pe / (particles per Debye area) gives a numerical collision
rate of order 10⁵–10⁶ s⁻¹. The real e–e rate in this plasma is about 10³ s⁻¹.
Real collisions would also fill these orbits, but over milliseconds, which
is still short against a mission. So the population is physical in the long
run, but its rate and level in these runs may be set by the noise. Across
all runs so far, the current falls by about 0.5 % for each point of trapped
fraction. The 2–3 crossing runs passed the drift gate while their trapped
populations were still changing.

| config | start | ppc | run | est. GPU-h |
|---|---|---|---|---|
| `trap_14V_m25_mirror_empty_8x` | empty | 16 | 8 crossings (23 µs) | 3.1 |
| `trap_14V_m25_mirror_bulk_8x` | bulk | 16 | 8 crossings (23 µs) | 3.1 |
| `trap_14V_m25_mirror_empty_8x_ppc8` | empty | 8 | 8 crossings (23 µs) | ~2 |

**Predictions** (written before the runs):

1. In both 16 ppc runs the bound fraction in the sheath levels off: it
   changes by less than 1 point over the last 2 crossings.
2. The bulk and empty starts converge: final currents within 1 % and bound
   fractions within 2 points.
3. At 8 ppc the bound fraction rises about twice as fast as at 16 ppc after
   the fill, because noise scattering scales as 1/ppc.
4. If the 8 ppc run levels off, it does so within 2 points of the 16 ppc
   level.

**Decision.**
- If 1 and 2 hold, the settled state does not depend on the start. Production
  runs then last until the trapping levels off: a run length set by trapping,
  not by ion crossings. The mass test is judged again at that point.
- If 3 holds but 4 fails, the level is a numerical artefact. The current is
  then reported as a bracket, and a controlled weak collision model becomes
  an open item.
- If 1 fails, the cost model (2 crossings per run) is wrong and the plan
  needs re-costing before step 5.

**Empty start, 16 ppc** (run `20261122T054454Z_trap_14V_m25_mirror_empty_8x_f7749622`,
all 4 required gates PASS; the drift gate reads −0.006 ± 0.001 per
crossing, but in µs the current is still falling):

| t [µs] | I_e | bound in sheath | mean E of bound electrons |
|---|---|---|---|
| 4–6 | 0.385 mA | 0.049 | −0.11 eV |
| 10–12 | 0.378 | 0.090 | −0.14 |
| 16–18 | 0.374 | 0.111 | −0.20 |
| 20–23 | 0.370 | 0.131 | −0.24 |

Prediction 1 fails for the empty start: the trapped fraction rises about
0.5 points per µs and has not levelled off at 23 µs, and the current is down
4 % from its peak. The bound electrons also sink deeper (mean E falls),
as diffusion in energy would make them. The 100 mₑ empty start follows the
same curve against µs (0.109 at 16–18 µs). The drift gate per ion crossing
cannot see a drift that runs on an electron time scale: at 25 mₑ one
crossing is only 2.8 µs.

**Bulk start, 16 ppc** (run `20261122T090119Z_trap_14V_m25_mirror_bulk_8x_1ae8ac85`,
all 4 required gates PASS, drift −0.004 ± 0.001 per crossing), next to the
empty start:

| t [µs] | bulk I_e | bulk bound | empty I_e | empty bound |
|---|---|---|---|---|
| 4–6 | 0.371 mA | 0.112 | 0.385 mA | 0.049 |
| 10–12 | 0.369 | 0.129 | 0.378 | 0.090 |
| 16–18 | 0.367 | 0.150 | 0.374 | 0.111 |
| 20–23 | 0.364 | 0.164 | 0.370 | 0.131 |

- Prediction 1 fails for both starts. Over the last 2 crossings the bound
  fraction rises 1.1 points (bulk) and 1.8 points (empty). After 13 µs the
  slopes are 0.28 and 0.46 points per µs, and the currents fall 0.16 % and
  0.23 % per µs.
- Prediction 2 fails at 23 µs, but the two starts are converging. The current
  gap shrinks from 3.6 % at 4–6 µs to 1.4 % at 20–23 µs, and the bound gap
  from 6.3 to 3.3 points.
- A joint fit of f(t) = f∞ − (f∞ − f₀) e^(−t/τ) to both runs (1 µs bins from
  3 µs, shared f∞ and τ, separate f₀) gives f∞ = 0.22 ± 0.02 with
  τ = 27 ± 5 µs, and I∞ = 0.358 ± 0.003 mA with τ = 24 ± 5 µs (rms residual
  0.006 and 0.001 mA). This is an extrapolation beyond the data, so it is
  only a guide. If it holds, the collisionless state at 16 ppc sits about
  3.5 % below the 2-crossing values, and reaching it within 1 % would take
  about 3τ ≈ 75 µs, 3× the 23 µs runs.

**Decision, from the rule above:** prediction 1 failed, so the 2-crossing
cost model is wrong and the plan is re-costed before step 5. The run length
for every production case is now set in µs by the trapping, not by ion
crossings. Whether that length is about 75 µs (collisionless, noise-driven)
or shorter (controlled collisions) depends on the 8 ppc run and the
collision test.

**Empty start, 8 ppc** (run `20261122T122144Z_trap_14V_m25_mirror_empty_8x_ppc8_5d087c32`,
all 4 required gates PASS, drift −0.004 ± 0.001 per crossing). It took
2.85 h against 3.28 h at 16 ppc, so the field solve, not the particles,
dominates the cost.

| t [µs] | 16 ppc I_e | 16 ppc bound | 8 ppc I_e | 8 ppc bound |
|---|---|---|---|---|
| 4–6 | 0.385 mA | 0.049 | 0.382 mA | 0.068 |
| 12–14 | 0.375 | 0.093 | 0.370 | 0.132 |
| 16–18 | 0.374 | 0.111 | 0.372 | 0.149 |
| 20–23 | 0.370 | 0.131 | 0.369 | 0.161 |

- **Prediction 3 fails as stated, but the direction holds.** Between 5 and
  13 µs the bound fraction rises 0.80 points per µs at 8 ppc and 0.55 at
  16 ppc. That is 1.45× faster, not 2×. Single-run fits give τ = 10.6 ± 1.5 µs
  at 8 ppc and 17.6 ± 6.6 µs at 16 ppc, a ratio of 1.7 ± 0.7. PIC noise
  drives part of the trapping, but the scaling is weaker than 1/ppc.
- **Prediction 4 cannot be judged strictly.** The 8 ppc run did not level
  off by the prediction 1 test: it rose 1.2 points over the last 2
  crossings, though it is slowing (0.30 points per µs after 13 µs).
  - The fitted levels agree: f∞ = 0.187 ± 0.009 at 8 ppc against
    0.179 ± 0.031 at 16 ppc. The joint bulk + empty fit at 16 ppc gave
    0.22 ± 0.02, so the 16 ppc level is not well pinned.
  - The currents agree closely: at 20–23 µs the two read 0.369 and 0.370 mA,
    within 0.1 %, although the bound fractions differ by 3 points. The 8 ppc
    current is nearly flat after 13 µs (−0.06 % per µs against −0.23 % at
    16 ppc).
  - So the "0.5 % of current per point of bound fraction" relation does not
    hold across ppc. Part of the bound count may itself be noise: the
    classifier uses the instantaneous φ, which is noisier at 8 ppc.

**Reading, not a pre-registered verdict.** The rate depends on ppc and the
level does not appear to. That is the weak-collision pattern the collision
test assumes. The collision test (queued, started 15:13 UTC) is still the
decider.

## Collision test (added 2026-11-22, before its runs)

**Why.** If PIC noise is what scatters electrons onto trapped orbits, the
trapped level is set by the noise and by how long the run lasts. A real
plasma reaches its own level through collisions in about 1 ms. Here pairwise
e–e Coulomb collisions with a boosted Coulomb log (`numerics.ee_coulomb_log`,
every `ee_ndt` = 20 steps) set the scattering rate on purpose, well above the
physical 1.6 × 10³ s⁻¹. Even at the faster rate the mean free path stays
longer than the domain. If the trapped population evolves only by
scattering and loss, its steady state does not depend on the rate, only the
time taken to reach it does. A smoke test measured the collision cost at
under 1 % per step.

| config | thermal ν_ee | mean free path | ν · t_end | est. GPU-h |
|---|---|---|---|---|
| `coll_14V_m25_mirror_empty_8x_nu1e6` | 1.0 × 10⁶ s⁻¹ | 141 mm | 23 | 3.1 |
| `coll_14V_m25_mirror_empty_8x_nu3e5` | 3.0 × 10⁵ s⁻¹ | 471 mm | 6.9 | 3.1 |

Both start empty at 25 mₑ with the mirror, run 8 crossings (23 µs), and
queue after the trapping test (`logs/queue_coll.sh`).

**Predictions** (written before the runs):

1. At ν = 10⁶ s⁻¹ the trapped fraction levels off: it changes by less than 1
   point over the last 5.7 µs (2 crossings).
2. If ν = 3 × 10⁵ s⁻¹ also levels off, the two agree: trapped fractions within
   2 points, currents within 1 %.
3. The levelled-off current is below 0.370 mA, the collisionless empty-start
   value at 20–23 µs, which was still falling.

**Decision.**
- If 1 and 2 hold, the settled state is defined as this weak-collision
  limit. Production runs use collisions at a rate that levels off inside
  the run. Run length becomes the levelling time in µs plus the ion
  settling, and the mass test and the 40 V pair are redone that way.
- If 2 fails, the level depends on the rate, so these rates are not weak
  enough. Results are then reported as a range, collisionless to
  collisional, with this caveat attached.

**Note added 2026-11-22, 12:40 UTC, after the trapping runs and before
either collision run starts. The predictions above are unchanged.** This is
the trapped-ion effect around a dust grain, with the species swapped:
attracted electrons around a positive body instead of attracted ions around
a negative grain. Lampe et al. (Phys. Plasmas 10, 1500, 2003,
doi:10.1063/1.1562163) found that trapped ions dominate the shielding in
steady state even when the mean free path is very long. That supports the
weak-collision limit assumed here. They also found that collisions raise
the collected current, because scattering moves particles onto collected
orbits as well as trapped ones. If that holds here, prediction 3 (current
below 0.370 mA) could fail even when predictions 1–2 hold. The decision
rule uses only predictions 1–2. Prediction 3 tests the sign.

**ν = 10⁶ s⁻¹** (run `20261122T151317Z_coll_14V_m25_mirror_empty_8x_nu1e6_bf3abc8a`,
all 4 required gates PASS, drift −0.001 ± 0.001 per crossing), next to the
collisionless empty start:

| t [µs] | no collisions I_e | bound | ν = 10⁶ I_e | bound | mean E bound |
|---|---|---|---|---|---|
| 2–4 | 0.380 mA | 0.032 | 0.386 mA | 0.091 | −0.07 eV |
| 4–6 | 0.385 | 0.049 | 0.391 | 0.098 | −0.08 |
| 8–10 | 0.380 | 0.083 | 0.387 | 0.128 | −0.11 |
| 12–14 | 0.375 | 0.093 | 0.386 | 0.129 | −0.15 |
| 16–18 | 0.374 | 0.111 | 0.387 | 0.141 | −0.17 |
| 20–23 | 0.370 | 0.131 | 0.385 | 0.142 | −0.19 |

- **Prediction 1 passes.** Over the last 2 crossings the bound fraction
  changes 0.4 points (0.144 → 0.148 in 1 µs bins), and the current is flat
  (0.3857 → 0.3856 mA). A single-run fit gives f∞ = 0.150 ± 0.007 with
  τ = 7.1 ± 2.5 µs. After 8 µs the current stays within 0.3 % of its
  settled value (0.3859 ± 0.0005 mA, I/I_law800 = 0.450).
- **Prediction 3 fails: the sign is the other way.** With collisions the
  current is 4 % above the collisionless value at 20–23 µs, not below it. It
  is also 8 % above the collisionless asymptote from the joint fit. This is
  the sign anticipated by the note above: collisions also scatter
  electrons onto collected orbits.
- The collisionless downward drift does not appear. The bound electrons
  stop sinking: their mean E levels at about −0.18 eV.
- ν = 10⁶ s⁻¹ is not obviously weak for passing electrons. A thermal
  electron crosses the 80 mm domain in about 0.6 µs, so ν · t_transit ≈ 0.6.
  The current excess may scale with ν. Prediction 2 (ν = 3 × 10⁵ s⁻¹,
  running, done about 22:00 UTC) decides. If it fails, the two points
  give a slope dI/dν to extrapolate to ν → 0, reported with the range.

**Literature, recorded 2026-11-22 20:40 UTC, before the ν = 3 × 10⁵ run
reads.** Details are in `STATE_OF_THE_ART.md`. The weak-collision theory for
charge-exchange ions (Goree 1992; Lampe et al. 2003) gives a trapped level
independent of ν, reached in a time ∝ 1/ν, and an extra collected current
∝ ν. Applied here, it predicts three things for ν = 3 × 10⁵:
- a trapped level near 0.15, approached 2–3× more slowly, so it may not
  level off by 23 µs;
- a current that is **not** rate-independent, about 0.366–0.375 mA by
  linear interpolation to the collisionless value, so prediction 2 would
  fail on the current;
- if instead the level is clearly below 0.15, bound orbits are leaking onto
  the finite cylinder without collisions.

The closest precedent is Werner et al. 2022 (Phys. Plasmas 29, 013502). It
found noise-driven trapping in long electrostatic PIC of an ion-attracting
probe, with lifetimes that grow with ppc, and suggested adding physical
Coulomb collisions. It did not add them.

**ν = 3 × 10⁵ s⁻¹** (run `20261122T184033Z_coll_14V_m25_mirror_empty_8x_nu3e5_0b84a178`,
all 4 required gates PASS, drift −0.004 ± 0.001 per crossing). The three
rates side by side:

| t [µs] | ν = 0 I_e | bound | ν = 3 × 10⁵ I_e | bound | ν = 10⁶ I_e | bound |
|---|---|---|---|---|---|---|
| 4–6 | 0.385 mA | 0.049 | 0.389 mA | 0.076 | 0.391 mA | 0.098 |
| 10–12 | 0.378 | 0.090 | 0.383 | 0.105 | 0.387 | 0.128 |
| 16–18 | 0.374 | 0.111 | 0.380 | 0.127 | 0.387 | 0.141 |
| 20–23 | 0.370 | 0.131 | 0.376 | 0.139 | 0.385 | 0.142 |

- **ν = 3 × 10⁵ s⁻¹ does not level off in 23 µs.** Over the last 2
  crossings the bound fraction rises 1.9 points (0.126 → 0.144). After
  13 µs the current falls 0.15 % per µs, close to the collisionless 0.23 %.
  At this rate the PIC noise is still comparable to the controlled
  scattering.
- **Prediction 2 fails on the current.** The settled-window currents are
  0.3780 ± 0.0007 mA here against 0.3859 ± 0.0005 mA at 10⁶: 2.1 % apart,
  against a 1 % limit. The bound fractions at 20–23 µs agree (0.139 against
  0.142, within 2 points), and the bound electrons sit at the same depth
  (mean E −0.18 against −0.19 eV; collisionless −0.24).
- **At a fixed time the current is linear in ν.** At 20–23 µs a line
  through ν = 0, 3 × 10⁵ and 10⁶ gives I = 0.3703 mA + 0.40 % per
  10⁵ s⁻¹, with residuals ≤ 0.001 mA. That is the collision-enhanced flux
  ∝ ν of Lampe et al. 2003. The literature prediction recorded above
  (0.366–0.375 mA) is close: the run reads 0.376 at 20–23 µs and 0.378 over
  its settled window.

**Decision, from the rule above:** prediction 2 failed, so these rates are
not weak enough for the current. Results are reported as a range,
collisionless to collisional:
- At 14 V and 23 µs the range is 0.370–0.386 mA, or ±2 % about 0.378 mA.
  (Energy-corrected upper end 0.385 mA: correction check, 2026-11-23.)
  The upper end is the settled ν = 10⁶ value. The lower end is the
  collisionless value, which is still falling.
- The physical value sits near the ν → 0 intercept of a *settled* I(ν). It
  would take rates in the window ν_noise ≪ ν to reach, which means more
  particles per cell. That is the paper track in `../../README.md` item 10,
  not pursued.
- The collisional mass cohort stays at ν = 10⁶ s⁻¹ (with energy
  correction): it is the only rate that settles inside 23 µs, and the mass
  question holds the numerics fixed.

## Collisional mass test (added 2026-11-22, 19:00 UTC, before its runs and before the ν = 3 × 10⁵ run reads)

**Why.** The decision rule of the collision test redoes the mass test and
the 40 V pair under the collisional protocol if predictions 1–2 hold.
They are queued to start right after the ν = 3 × 10⁵ run
(`logs/queue_cmass.sh`), so the GPU does not sit idle. They are worth
running whatever prediction 2 says. They ask whether the ion mass changes
the current with everything else fixed, and at ν = 10⁶ s⁻¹ the trapping
levels off inside the run, which makes that comparison clean. If
prediction 2 fails, they stay valid as a mass test at fixed numerics, and
the ν-dependence is reported separately.

Protocol: empty start, ν = 10⁶ s⁻¹ (lnΛ 8090, every 20 steps), mirror,
16 ppc, run length = max(2 ion crossings, 23 µs). Each bias's members share
one study hash: 14 V is `02d34dec2c`, 40 V is `1af654ac1a`. The 14 V
25 mₑ member is the collision-test run itself.

| config | V | mₑ | domain | steps | crossings | est. h |
|---|---|---|---|---|---|---|
| `coll_14V_m25_mirror_empty_8x_nu1e6` (done) | 14 | 25 | 80 mm | 400000 | 8.1 | — |
| `cmass_14V_m400_mirror_nu1e6` | 14 | 400 | 80 mm | 400000 | 2.0 | 3.3 |
| `cmass_14V_m100_mirror_nu1e6` | 14 | 100 | 80 mm | 400000 | 4.1 | 3.3 |
| `cmass_40V_m25_mirror_nu1e6` | 40 | 25 | 128 mm | 624000 | 5.1 | ~13 |
| `cmass_40V_m100_mirror_nu1e6` | 40 | 100 | 128 mm | 624000 | 2.5 | ~13 |

**Predictions** (written before the runs):

1. At 14 V, 25 and 100 mₑ read within 1.5 % of 400 mₑ. The cohort gate
   `mass_independence` (3 %, reference = heaviest) passes.
2. At 14 V the bound fraction in the sheath agrees within 2 points across
   the three masses (`trapping_independent_of_mass`). The collisionless
   bulk cohort failed this check.
3. At 40 V, 25 mₑ reads within 3 % of 100 mₑ.
4. Every member levels off: the bound fraction changes by less than 1
   point over its last 6 µs.

**Decision.**
- If 1 and 3 hold, production uses 25 mₑ with this protocol.
- If only 1 holds, the 40 V and larger big-body cases use 100 mₑ.
- If 1 fails, the lightest mass that passes at 14 V is used, and the plan
  is re-costed again.

**Amendment, 2026-11-22 20:40 UTC, before any of these runs started. The
predictions and decision above are unchanged.**
- The literature review (`STATE_OF_THE_ART.md`, §5) points out that WarpX
  binary collisions between unequal macroparticle weights conserve energy
  and momentum only on average. The per-cell correction,
  `collisions.correct_energy_momentum`, is off by default. RZ weights grow
  with r, and our rate is boosted ×625, so any such error is boosted too.
- New optional key `numerics.ee_correct_energy` (default off, left out of
  the hash). All 29 run directories keep their hashes, and 32 tests pass.
  A 600-step smoke test shows the correction kernel running, no WarpX
  warnings, and an unchanged cost per step.
- All cohort members now use the correction. The new study hashes are
  `f32df99c0c` (14 V) and `07a6743d26` (40 V).
- The 14 V 25 mₑ member is now `coll_14V_m25_mirror_empty_8x_nu1e6_ec`,
  which runs first. It is identical to the ν = 10⁶ run except for the
  correction, so it doubles as the correction check.
- Queue: ν = 3 × 10⁵ (running) → `_ec` (3.3 h) → 14 V 400 → 14 V 100 →
  40 V 100 → 40 V 25. This adds 3.3 h before the mass results.
- Correction-check prediction: the corrected current is within 0.5 % of
  0.3859 mA and the bound fraction within 1 point of 0.150. If so, the
  uncorrected collision-test results stand. If not, they are superseded by
  corrected reruns.

**Correction check, read 2026-11-23 02:00 UTC** (`_ec` against ν = 10⁶,
analysis `logs/coll_14V_m25_mirror_empty_8x_nu1e6_ec_analysis.log`). The
14 V 400 mₑ run had started but had not been read.
- **Current: within the limit.** 0.3852 ± 0.0006 mA against
  0.3859 ± 0.0005 mA, −0.18 % (limit 0.5 %). I/I_law800 0.449 against
  0.450. Drift per crossing −0.0014 against −0.0014.
- **Bound fraction: misses by 0.15 points.** The gate value is 0.139
  against 0.150, 1.15 points apart (limit 1 point). All four required gates
  pass.
- **Why the miss is noise.** The gate's bound fraction is the *last census
  frame only* (`analyze.py`, "last frame"). Frame-to-frame scatter after
  17 µs is 0.6–0.8 points (SD over 11 frames), so two single frames differ
  by about 1 point (1σ) even for identical runs. Averaged values agree:
  - mean over t ≥ 17 µs: 0.146 against 0.144;
  - joint exponential fit: level 0.150 ± 0.005 (τ 7.0 µs) against
    0.150 ± 0.007 (τ 7.1 µs);
  - the 2 µs bins agree within 0.6 points throughout.

  The limit was set tighter than the noise of the statistic it was judged
  on. That is a fault in the prediction, not evidence of a correction
  effect.
- **Verdict as pre-registered: FAIL** (on the bound fraction). The rule is
  applied:
  - `_ec` supersedes the uncorrected ν = 10⁶ run everywhere. The range's
    upper end becomes 0.385 mA.
  - `coll_14V_m25_mirror_empty_8x_nu3e5_ec` (study `afce3c4b49`, 3.3 h) is
    queued *after* the mass cohort (`logs/queue_coll_ec.sh`, waits on the
    cohort queue), so it delays no mass result. It can be dropped any time
    before it starts.
  - Until it reads, the ν = 3 × 10⁵ numbers carry the label "uncorrected".
    No decision rests on them: prediction 2 already failed, and the range
    is set by its two end points.

**Amendment, 2026-11-23 02:00 UTC, before any cohort member is read.** The
cohort statistics in predictions 2 and 4 are unchanged, and verdicts are
judged on them. For each member the analysis also reports, *for
information only*, the bound fraction averaged over t ≥ 17 µs and its
frame-to-frame SD. Reason: the check above shows a 2-point spread of
last-frame values across three identical runs is not rare (roughly 10–15 %
at an SD of 0.7 points).

**Amendment, 2026-11-23 04:50 UTC (rule agreed with the author at about
04:30), before any cohort member is read.** The 40 V 100 mₑ run becomes
conditional.
- **Why.** `size_domains.py --t-min-us 23`: on the slender can, 25 and
  100 mₑ cost the same, because the 23 µs trapping floor sets the run
  length. On the PocketQube-volume body, 2 ion crossings take longer than
  23 µs, so 100 mₑ costs about twice as much: step 6 is 54 against
  105 GPU-h, step 7 is 38 against 75. The ~80–90 GPU-h that 25 mₑ saves
  sits mostly at 25 and 40 V. The 40 V pair is the only high-bias mass
  check, but it costs 13 h.
- **Queue reordered** (`logs/queue_cmass_swap.sh`, log
  `logs/queue_cmass_swap_20261123.log`):
  14 V 400 (running) → 14 V 100 → 40 V 25 → 40 V 100 if the rule says so
  → `coll_14V_m25_mirror_empty_8x_nu3e5_ec`. The old queue was stopped
  with the 400 mₑ run left running, and the new queue runs its analysis.
- **Rule.** The 40 V 100 mₑ run goes ahead if any of these holds:
  1. At 14 V the settled-window currents of 25 mₑ (`_ec`) and 400 mₑ
     differ by more than 0.75 % of the 400 mₑ value (half the prediction-1
     limit).
  2. Their bound fractions, averaged over t ≥ 17 µs, differ by more than
     1 point.
  3. The 40 V 25 mₑ run fails its ion-Boltzmann gate (`ions_boltzmann`),
     the premise of the steady-state mass-scaling theorem.

  Otherwise it is skipped. I write the outcome of 1–2 to
  `logs/decision_40V_m100.txt` (`run` or `skip`) once the 14 V cohort is
  read. The queue checks 3 itself. A missing file means the run goes ahead.
- **Decision when skipped.** If prediction 1 holds and the rule skips the
  40 V run, production uses 25 mₑ. The 40 V evidence is then the
  steady-state theorem (Werner et al. 2022; `STATE_OF_THE_ART.md` §4)
  plus the 40 V ion-Boltzmann gate. Prediction 3 is reported as "not
  tested". If the run goes ahead, the decision rules above apply
  unchanged.

**Interim, 14 V 400 mₑ read 2026-11-23 05:25 UTC** (no cohort verdict until
the 100 mₑ run reads). All four required gates pass. One reported gate fails:
far density 0.898 of n₀, limit 0.9. The heavy ions refill the far field
slowly in 2 crossings; at 25 mₑ it is 0.915.
- **Against 25 mₑ (`_ec`).** Current 0.3870 against 0.3852 mA: 25 mₑ reads
  0.48 % lower (2.3σ; first written as 0.46 %, a rounding slip). The prediction-1 limit is 1.5 % and the 40 V-rule
  threshold 0.75 %.
- **Bound fraction.** Last frame 0.152 against 0.139 (1.3 points). Mean over
  t ≥ 17 µs 0.143 against 0.146 (0.3 points; 40 V-rule threshold 1 point).
- **Start-up.** At 400 mₑ the current reaches its level at about 12 µs, against
  about 4 µs at 25 mₑ (0.233 mA at 2–4 µs). From 12 µs on, the 2 µs bins agree
  within 0.3–1.4 %.
- **Levelling (prediction 4).** The linear trend of the bound fraction over
  the last 6 µs is +0.81 ± 0.57 points at 400 mₑ and −0.56 ± 0.55 points at
  25 mₑ, both under 1 point.

**14 V cohort verdict, read 2026-11-23 08:55 UTC** (`compare_mass.py`,
analysis `results/joint_d0306b04/20261123T084942Z_69423f9e`). The required
cohort gates PASS. `mirror_equivalence` is skipped because there is no
same-mass full/mirror pair.

| member | I (settled) | vs 400 mₑ | bound, last frame | bound, mean ≥ 17 µs | trend, last 6 µs |
|---|---|---|---|---|---|
| 25 mₑ (`_ec`) | 0.3852 ± 0.0006 mA | −0.48 % (2.3σ) | 0.139 | 0.146 | −0.56 ± 0.55 pt |
| 100 mₑ | 0.3854 ± 0.0004 mA | −0.43 % (2.5σ) | 0.159 | 0.146 | +1.30 ± 0.59 pt |
| 400 mₑ | 0.3870 ± 0.0005 mA | — | 0.152 | 0.143 | +0.81 ± 0.57 pt |

- **Prediction 1: PASS.** 25 and 100 mₑ read within 0.5 % of 400 mₑ
  (limit 1.5 %). `mass_independence` is 0.48 % (limit 3 %). 25 and 100 mₑ
  agree with each other within 0.05 %. 400 mₑ is the high one; its start is
  slower (level at about 12 µs). In the 20–23 µs bin the gap is 0.36 %.
- **Prediction 2: PASS, narrowly.** The last-frame spread is 1.99 points
  (limit 2). Averaged over t ≥ 17 µs it is 0.27 points (for information).
  The mass-dependent trapping of the collisionless bulk cohort (0.12 at
  25 mₑ, 0.18 at 100 mₑ) is gone.
- **Prediction 4: FAIL for 100 mₑ.** Its bound fraction rises
  +1.30 ± 0.59 points over the last 6 µs (limit 1 point); 25 and 400 mₑ
  pass. Its current drifts −0.75 ± 0.15 % per crossing (5.7 µs at
  100 mₑ), about −0.13 % per µs at 23 µs. The three trends show no ordering
  with mass. What follows: values at the 23 µs floor can carry a residual
  drift of about 0.1 % per µs, far inside the ±2 % collision range. No
  decision rests on prediction 4.
- **40 V rule.** Condition 1: 0.48 % (threshold 0.75 %). Condition 2:
  0.27 points (threshold 1). No hint, so `logs/decision_40V_m100.txt` says
  `skip`. Condition 3, the ion-Boltzmann gate of the 40 V 25 mₑ run, is
  checked by the queue when that run ends (about 23:00 UTC).
- **Decision, pending condition 3.** Prediction 1 holds and the rule skips
  the 40 V run, so production uses **25 mₑ with the collisional protocol**:
  ν = 10⁶ s⁻¹ with energy correction, empty start, runs of at least
  23 µs. If the 40 V ions fail the Boltzmann gate, the 40 V 100 mₑ run goes
  ahead and the original rules decide.
- **What 25 mₑ buys** (`size_domains.py --t-min-us 23`). On the slender
  can, nothing: the 23 µs floor sets the length. On the PocketQube-volume
  body (step 6), 54 GPU-h against 105 at 100 mₑ and 210 at 400 mₑ.

**40 V 25 mₑ read 2026-11-23 17:15 UTC** (`cmass_40V_m25_mirror_nu1e6`,
analysis `logs/cmass_40V_m25_mirror_nu1e6_analysis.log`). The queue was
held after this run at the author's request: a pause of about 2 h, with
nothing lost.
- **Required gates pass.** I = 0.819 ± 0.027 mA (block error 3.2 %, against
  0.1 % at 14 V). I/I_law800 is 0.376 (0.45 at 14 V); drift per crossing
  −0.017 ± 0.025; S = 0.18. Run time 8.1 h, not the estimated 13 h
  (0.71 µs per cell-step, against 1.16 at 14 V).
- **Reported gates fail.** Ion-Boltzmann maximum deviation 0.90 (limit
  0.15; mean ratio 1.69). Bound fraction in the sheath 0.58 in the last
  frame, 0.30 ± 0.24 frame to frame after 17 µs. Far density 0.896.
- **Cause: a growing oscillation that fills the domain.** The far-probe
  potential (r_max/2, z = 0) is quiet until 8 µs (SD 0.03 V). It then
  grows, and from 10 µs it saturates at 1.0–2.0 V RMS (12 kTe; every 14 V
  run, with or without collisions, has 0.07–0.21 kTe).
  - Spectral peak 10.5–10.9 MHz, against f_pe(n₀) = 11.45 MHz, so
    0.92–0.95 f_pe.
  - Snapshot SD of φ after 12 µs: about 1.3 V over r = 20–70 mm and
    z < 75 mm, falling to zero at the φ = 0 outer faces. Near the body it is
    0.1–0.5 V.
  - From 10 µs on, the current in 2 µs bins swings between 0.77 and
    0.90 mA. Before the onset, at 4–8 µs, it is 0.85–0.86 mA. The bound
    electrons sit deeper (mean E −0.4 to −0.7 eV, against −0.1 before the
    onset; −0.2 at 14 V).
  - So the "bound" census and the time-averaged field checks are
    contaminated: E = KE − eφ uses an instantaneous φ that swings by
    volts.
- **Candidate mechanism (not yet tested).** Stenzel, Phys. Rev. Lett. 60,
  704 (1988), doi 10.1103/PhysRevLett.60.704, and Phys. Fluids B 1, 2273
  (1989): a positively biased electrode in a Maxwellian plasma drives
  coherent oscillations at the sheath–plasma resonance, below f_pe. The
  sheath resistance turns negative through the electron transit time, and
  the oscillation needs a threshold bias. That fits "quiet at 14 V,
  unstable at 40 V". Only the abstract was checked.
  - The alternative is an artefact of the closed box. The φ = 0 outer faces
    make the domain a cavity, and the mode's amplitude follows the box. In
    open space the wave would leave.
  - The onset at about 8 µs, near 2 ion crossings at 25 mₑ, hints that the
    ion profile has to form first. If so, the onset would move with ion
    mass.
- **40 V rule.** Condition 3 fails, so by the rule the 40 V 100 mₑ run goes
  ahead. The failure comes from the oscillation; it does not show that the
  ion mass matters. The next GPU step is to be agreed with the author
  before the queue resumes.

## Box test (added 2026-11-24 00:50 UTC, before its run)

Agreed with the author: the box test runs before the 40 V 100 mₑ run. The
rule above put 40V100 next. That run is deferred, not dropped: the box
result decides where it runs. Queue (`logs/queue_box_20261124.log`):
`box_40V_m25_mirror_nu1e6_R176` (about 9 h), then
`coll_14V_m25_mirror_empty_8x_nu3e5_ec` (3.3 h, unchanged from the
correction check above).

`box_40V_m25_mirror_nu1e6_R176` is `cmass_40V_m25_mirror_nu1e6` with
r_max = z_half = 176 mm (was 128; S_law 0.25, was 0.48) and a 14 µs floor
(t_end 14.23 µs, 384 000 steps). Everything else is the same: empty start,
ν = 10⁶ with energy correction, 16 ppc, seed 42.

Read-out: `osc_probe.py`, written and checked on the 128 mm run before this
run starts. On the 128 mm run it gives:
- onset, defined as the start of the first 0.5 µs bin after 2 µs where the
  probe's SD exceeds its threshold:
  - near probe (fixed at r = 9 mm, z = 0; threshold 0.12 V): 9.5 µs;
  - far probe (r_max/2, z = 0; threshold 0.3 V): 9.0 µs;
- for comparison, 2 ion crossings of r_max take 9.05 µs;
- spectral peak 0.943 f_pe;
- SD map maximum at r = 40 mm, z = 44 mm, half-max outer edges at 85 mm in r
  and 90 mm in z (0.67 r_max, 0.70 z_half);
- mean current over 4–8 µs 0.858 mA.

The 14 V control (`coll_..._nu1e6_ec`) shows no onset.

Hypotheses:
- **H_body.** The oscillation is set by the body and its sheath (for
  example Stenzel's sheath–plasma resonance). The onset does not move with
  the box.
- **H_box.** The oscillation is set by the box: its φ = 0 faces, or ions
  arriving from the open faces. The onset moves with 2 ion crossings of
  r_max, from 9.05 to 12.4 µs (near probe about 13.1 µs), or it does not
  appear by t_end.

**Decision**, on the near-probe onset, because the near probe sits at the
same place in both boxes:
1. Onset ≤ 10.5 µs: **H_body**. 40V100 runs next on the 128 mm box, as the
   rule says. The 40 V field gates are judged on time-averaged φ, and that
   change is pre-registered before 40V100 reads.
2. Onset ≥ 12.0 µs, or no onset by t_end: **H_box**. 40V100 is not run on
   the 128 mm box. The next step is a change to the box or its boundary, to
   be agreed with the author.
3. Onset between 10.5 and 12.0 µs: **inconclusive**. Report and agree with
   the author.

The far-probe onset is reported as support only, because the far probe
moves outward with the box.

For information, not gates:
- **Frequency** (only if t_on + 2 µs ≤ t_end). H_body predicts the peak
  within 3 % of 0.943 f_pe.
- **SD map** (only if t_on + 2 µs ≤ t_end):
  - H_body: the maximum stays near 40 mm and the half-max edge near 85 mm;
  - H_box: they move with the box, to about 55 and 118 mm.
- **Supply check** (step 3, collisional): mean current over 4–8 µs against
  0.858 mA. A change above 3 % means the 40 V production domains need
  S < 0.48. The 4–8 µs window is before the onset in both boxes. The
  bigger box fills more slowly, though, so a difference may be a start-up
  effect rather than supply.

**Box test read 2026-11-24 15:30 UTC.** The run was stopped at 01:04 UTC,
15 minutes in, because the author needed the GPU; that run is incomplete and
not evidence. It was restarted from step 0 at 08:04 and finished at 15:25
(7.4 h, 67 ms/step). Run
`20261124T080345Z_box_40V_m25_mirror_nu1e6_R176_b2c3afb2`. Read-out
`logs/box_40V_m25_mirror_nu1e6_R176_osc.log`; analysis
`logs/box_40V_m25_mirror_nu1e6_R176_analysis.log`.

| | 128 mm | 176 mm | H_body | H_box |
|---|---|---|---|---|
| onset, near probe | 9.5 µs | **11.0 µs** | ≤ 10.5 | ≥ 12.0 (13.1) |
| onset, far probe | 9.0 µs | 11.0 µs | — | 12.4 |
| growth rate, far / near | 0.81 / 0.66 per µs | 0.80 / 0.75 per µs | — | — |
| SD map maximum (r, z) | 40, 44 mm | 46, 48 mm | ~40 mm | ~55 mm |
| half-max outer edge (r, z) | 85, 90 mm | 84, 88 mm | ~85 mm | ~118 mm |
| spectral peak | 0.943 f_pe | 0.987 f_pe ± 0.07 | — | — |
| I, 4–8 µs | 0.858 mA | 0.843 mA (−1.8 %) | — | — |

- **Verdict as pre-registered: inconclusive.** The near-probe onset, 11.0 µs,
  falls in the 10.5–12.0 µs band. By the rule this is reported and the
  next step is agreed with the author.
- **The information-only reads point to the body.**
  - The oscillating region has the same size in mm in both boxes: its
    half-maximum ends at 84–88 mm. Beyond that the 176 mm box is quiet. A
    cavity mode of the box would fill about 0.7 of it, out to about
    120 mm.
  - The growth rate is the same in both boxes, 0.8 per µs at the far probe.
    Only the onset moves.
  - Caveats: the map uses only 4 frames (13.0–14.2 µs), taken while the
    mode is still growing. The frequency is not resolved: only 1.2 µs of
    record remains after t_on + 2 µs, so the resolution is 0.07 f_pe.
- **Why the onset moved: an idea formed after the result, not tested.**
  - The onset moved by 1.5–2.0 µs, about half the 3.4 µs that box scaling
    predicts.
  - With an empty start the ions must first travel in from the open
    faces. In the 176 mm box they have 48 mm further to go, which takes
    48 mm / c_s = 1.7 µs.
  - So the onset may be the ion fill time plus a fixed growth time near
    the body (about 5 µs). That would make the box dependence a start-up
    effect, with the oscillation itself set by the body.
- **Supply check passes.** The 4–8 µs current is 1.8 % lower in the bigger
  box (2.0 % over 6–8 µs), inside the 3 % limit. The 128 mm box (S 0.48) is
  big enough for 40 V supply. The bigger box also fills more slowly
  (2–4 µs: 0.761 against 0.820 mA), so the true supply difference is
  probably smaller still.
- **The analysis verdict, FAIL, is expected and is not part of this test.**
  The "settled" gate fails (drift 0.095 per crossing; limit 0.03) because
  the window, 10–14.2 µs, sits on the oscillation's growth: the current
  rises to 0.94 mA. The ion-Boltzmann and bound-fraction gates fail for the
  same reason as at 128 mm.

## Lean plan (added 2026-11-24 19:00 UTC, before its runs)

The author chose the lean plan (`../../POCKETQUBE_CAN_PLAN.md`, "Revision 3").
Tonight's queue (`logs/queue_lean.sh`, log `logs/queue_lean_20261124.log`):

| order | config | what it checks | est. GPU-h |
|---|---|---|---|
| 1 | `fill_40V_m25_mirror_nu1e6_bulk` | does the 40 V oscillation wait for ions to arrive from the faces? | 5 |
| 2 | `num_14V_m25_mirror_nu1e6_ec_cell1mm` | 1 mm against 0.5 mm cells, 14 V | 1 |
| 3 | `num_40V_m25_mirror_nu1e6_cell1mm` | 1 mm against 0.5 mm cells, 40 V | 2 |
| 4 | `curve_4p4V_m25_mirror_nu1e6` | low end of the settled slender curve | 1.5 |
| 5 | `cmass_40V_m100_mirror_nu1e6` | ion mass at 40 V: **only if run 1 gives H_fill** | 8 |

Each config is its reference run with one change:
- run 1: `cmass_40V_m25_mirror_nu1e6` with a bulk start and a 12 µs floor;
- runs 2–3: their 0.5 mm reference with 1 mm cells;
- run 4: the same protocol at 4.4 V in a 48 mm box (S_law 0.49).

**Run 1, fill test.**
- **H_fill (the oscillation is set by the body).** In the empty-start runs
  the onset is the ion fill time from the faces plus about 5 µs (128 mm:
  4.35 + 5.15; 176 mm: 6.05 + 4.95). With ions everywhere at t = 0 the
  near-probe onset comes by 7.0 µs.
- **H_box.** The onset is tied to 2 ion crossings of the box and stays near
  9 µs (9.05 µs) whatever the start.

Read with `osc_probe.py`, near probe, same thresholds as the box test:
1. Onset ≤ 7.0 µs: **H_fill**. The queue writes `run` to
   `logs/decision_40V_m100_lean.txt` and run 5 goes ahead.
2. Onset ≥ 8.5 µs, or no onset by t_end: **H_box**. Run 5 is held, and the
   40 V setup is agreed with the author.
3. Onset between 7.0 and 8.5 µs: **inconclusive**. Run 5 is held.

The queue applies this rule itself from the read-out log.

**Runs 2–3, cell size.** Pre-registered in step 2: the 1 mm current agrees
with the 0.5 mm current within 3 %.
- 14 V: steady-window mean against 0.3852 mA. The block errors are about
  0.1 %, so this is the clean test.
- 40 V: two comparisons.
  - Mean current over 4–8 µs, before the oscillation, against 0.858 mA.
    This is the verdict.
  - Steady-window mean against 0.819 mA, for information only, because
    the oscillation limits its precision.

If both verdicts pass, the big can uses 1 mm cells. If one fails, it uses
0.5 mm at about 8× the cost, and the lean plan is re-costed.

**Run 4, 4.4 V.** No comparison. It counts as a curve point if the required
analysis gates pass (supply, settled, below the OML ceiling, injection).

**Run 5, ion mass at 40 V** (only after H_fill). Verdict on the
steady-window mean current, 100 mₑ against 25 mₑ (0.819 ± 0.027 mA):
- **PASS:** within 5 %, and the 100 mₑ near-probe onset at ≤ 14 µs, so that
  both windows sit in the saturated oscillation.
- **FAIL:** more than 5 % apart, and also more than 2 combined block errors.
- **Inconclusive:** more than 5 % but within 2 block errors (limited by
  noise), or a 100 mₑ onset after 14 µs (the windows are not alike). In
  that case the 4–8 µs means are reported for information.

The 14 V result (25 mₑ valid within 0.5 %) is unchanged by any of this.

## Fill test read (2026-11-24 21:30 UTC)

Run `outputs/20261124T190427Z_fill_40V_m25_mirror_nu1e6_bulk_9bf91489`,
read-out `logs/fill_40V_m25_mirror_nu1e6_bulk_osc.log`.

The author needed the GPU at 21:25 UTC, so the run was stopped at
t = 6.34 µs (step 171,000 of 328,000). It was a single run with no
checkpoint, so the rest of it is lost.

**Verdict: H_fill.** The near-probe onset is 2.0 µs, against the rule's
7.0 µs. Run 5 (`cmass_40V_m100`) goes ahead, and
`logs/decision_40V_m100_lean.txt` says `run`. The onset is the first bin
above threshold, so the part of the run that never ran cannot change it.
2.0 µs is also the earliest bin the rule reads. The near SD already reaches
0.122 V in the 1.5 µs bin.

It is the same oscillation, not the start-up transient:
- The t = 0 transient (near SD 1.34 V) has died out by 0.5 µs (0.08 V).
  After that the SD grows steadily from 1.0 µs to 4.0 µs.
- Growth rate: 0.178 → 0.557 V over 2–4 µs, about 0.6 per µs, against about
  0.8 per µs in the empty start.
- Peak frequency: 0.895 f_pe (resolution 0.04 f_pe), against 0.943 f_pe.
- SD map: maximum at r 37 mm, z 47 mm, with half-max out to 80 mm (r) and
  88 mm (z). The empty starts gave 85 / 90 mm (128 mm box) and 84–88 mm
  (176 mm box).

So with ions everywhere at t = 0 the mode starts at once. In the empty
starts, its delay was the time ions took to arrive from the faces, not
anything set by the box.

New, for information only: here the oscillation peaks at 4.0–4.5 µs (near SD
0.56 V) and then decays to 0.16–0.18 V by 5.5–6.3 µs. That is still above
threshold. Whether it dies out or settles cannot be read, because the run
stopped. No decision depends on it.

Currents (not a verdict input; the start differs from the reference):

| window (µs) | 0–2 | 2–4 | 4–6 | 6–6.34 |
|---|---|---|---|---|
| I (mA) | 1.033 | 0.869 | 0.825 | 0.70 (short bin) |

The pause and resume:
- Stopped at 21:25 UTC.
- Runs 2–5 resume with `bash logs/queue_lean_resume.sh` (log it to
  `logs/queue_lean_resume_<date>.log`). Run 1 is not repeated.

## Cell-size read (2026-11-25 08:10 UTC)

Runs:
- `outputs/20261125T043342Z_num_14V_m25_mirror_nu1e6_ec_cell1mm_2d77377d`
- `outputs/20261125T054201Z_num_40V_m25_mirror_nu1e6_cell1mm_306a1c7c`

Read-out: `logs/num_40V_m25_mirror_nu1e6_cell1mm_osc.log`.

**Verdict: FAIL at both biases.** 1 mm cells read 5–7 % low, against the
3 % limit.

| | 1 mm | 0.5 mm (reference) | change |
|---|---|---|---|
| 14 V, steady window (verdict) | 0.3584 ± 0.0008 mA | 0.3852 ± 0.0006 mA | **−7.0 %** (about 27σ) |
| 40 V, 4–8 µs mean (verdict) | 0.811 mA | 0.858 mA | **−5.5 %** |
| 40 V, steady window (information) | 0.782 ± 0.018 mA | 0.819 ± 0.027 mA | −4.6 % (1.2σ) |
| 14 V, bound fraction in sheath | 0.234 | 0.139 | +9.5 points |
| 40 V, near-probe onset | 8.5 µs | 9.5 µs | |
| 40 V, peak frequency | 0.919 f_pe | 0.943 f_pe | |

All required gates pass at both biases, so the runs themselves are sound.
The 40 V oscillation is the same mode: the SD map reaches 76 / 84 mm,
against 85 / 90 mm.

The 1 mm runs keep many more electrons trapped near the body (14 V: 0.23
against 0.14), and that is where the current goes. This fits the earlier
finding that noise-driven trapping lowers the current:
- 1 mm cells at 16 ppc put 4× fewer particles in each Debye area, so the
  runs are noisier;
- λ_D is 2 cells instead of 4;
- the body radius is 5 cells instead of 10.

This test cannot say which of these causes the loss. That matters for the
big can, whose radius is 18.7 cells at 1 mm.

Not shown here: whether 0.5 mm is itself converged. Halving the cell moved
the current 5–7 %, so the 0.5 mm values may still sit a few per cent low.
- The slender comparisons (ion mass, collision rate, start, box) are all
  made at 0.5 mm, so as comparisons they stand.
- The absolute curve carries this as an open systematic.

**Consequence (rule above): the big can uses 0.5 mm, and the lean plan is
re-costed.** `size_domains.py` had assumed 1 mm for the big can, so every
big-can cost goes up about 8× (4× the cells, half the time step). Costs at
the 23 µs floor and 25 mₑ, 0.71–1.16 µs per cell-step:

| big can | 1 mm, current sizing | 0.5 mm, current sizing | 0.5 mm, sized on the measured current |
|---|---|---|---|
| 4.4 V | 0.9–1.4 h | 6.6–10.9 h | 3.4–5.5 h (R 128 mm) |
| 14 V | 3.5–5.7 h | 27.7–45.2 h | 13.1–21.5 h (R 204 mm) |
| 40 V | 19.8–32.3 h | 158–259 h | 45–74 h (R 304 mm) |

"Sized on the measured current" means S_law of 1.0 / 1.05 / 1.2, which puts
the measured S at about 0.45–0.47, inside the 0.5 supply gate.

At 0.5 mm the three big-can points cost about 62–101 GPU-h, against 24–39
at 1 mm. The axial-B run at 14 V costs about 13–22 h instead of about 6.

Slender wall times: 1 mm took 1.14 h (14 V) and 2.33 h (40 V), against 3.5
and 8.1 h at 0.5 mm, so 3.1–3.5× rather than 8×. These grids are small and
leave the GPU underused; the big-can grids (66k–370k cells) will come
closer to 8×.

The next step for the big can is the author's choice, taken before any
big-can run.

## Runs 4–5 read (2026-11-25 18:10 UTC)

The lean queue ended at 17:28 UTC.

**Run 4, 4.4 V** (`outputs/20261125T080206Z_curve_4p4V_m25_mirror_nu1e6_c6268458`):
**a curve point.** All four required gates pass.
- I = 0.1758 ± 0.0002 mA: 0.568 of the 800 ns law and 0.270 of OML;
  S = 0.275; settled drift −0.0001 ± 0.0003 per crossing.
- Information gates: `far_density_matches_n0` reads 0.885, just outside
  0.9, and the bound fraction in the sheath is 0.12.

The slender curve at 0.5 mm, 25 mₑ, collisional protocol:

| bias | 4.4 V | 14 V | 40 V |
|---|---|---|---|
| I (mA) | 0.1758 | 0.3852 | 0.819 |

The local power-law slope is 0.68 between 4.4 and 14 V and 0.72 between
14 and 40 V, so I ∝ V^0.7 to within these three points. The cell-size
caveat above applies to the absolute values.

**Run 5, 40 V at 100 mₑ** (`outputs/20261125T094757Z_cmass_40V_m100_mirror_nu1e6_f0e0724b`,
read-out `logs/cmass_40V_m100_mirror_nu1e6_osc.log`; 25 mₑ re-read into
`logs/cmass_40V_m25_mirror_nu1e6_osc.log`).

**Verdict: inconclusive.** The near-probe onset is 15.5 µs, after the
rule's 14 µs, so the steady windows are not alike. The analysis FAIL
(`settled`, drift −0.050 per crossing) has the same cause: the window sits
on the oscillation's growth.

| | 100 mₑ | 25 mₑ | change |
|---|---|---|---|
| steady window (not alike, information only) | 0.855 ± 0.036 mA | 0.819 ± 0.027 mA | +4.4 % (0.8σ) |
| 4–8 µs mean (reported under the rule) | 0.832 mA | 0.858 mA | −3.0 % |
| 8–10 µs mean (both before onset) | 0.850 mA | 0.865 mA | −1.7 % |
| near-probe onset | 15.5 µs | 9.5 µs | |
| peak frequency | 0.945 f_pe | 0.943 f_pe | |
| SD map, half-max r / z | 81 / 87 mm | 85 / 90 mm | |

Readings:
- Before the oscillation, ion mass moves the 40 V current by 2–3 %, the
  same order as at 14 V (0.5 %).
- The oscillation is the same mode and fills the same region.
- The onset supports H_fill a second time.
  - At 100 mₑ the ions are 2× slower, so the fill time from the faces is
    about 8.7 µs (2 × 4.35).
  - The observed onset is 15.5 µs: fill plus about 6.8 µs, against plus
    5.15 µs at 25 mₑ. That is a slower growth (later onset) with heavier
    ions, not a box effect.
- Not measured: the saturated-oscillation current at 100 mₑ. It would need
  a run to about 35 µs (about 12 GPU-h, with no checkpoint unless it runs
  as a chain).

Whether the big 40 V run may use 25 mₑ is the author's choice. Run 5 bounds
the ion-mass effect at about 3 % before the oscillation and about 5 % in a
mismatched window. That is the same size as the open cell-size systematic.

## Big-can start (added 2026-11-25 19:45 UTC, before its runs)

After the recommendations (big can at 14 V with both cell sizes, and 25 mₑ
kept for 40 V with a ±5 % ion-mass systematic) the author said "continue
with simulations". Both recommendations are taken as accepted.

Queue `logs/queue_big14.sh`, log `logs/queue_big14_20261125.log`:

| order | what | config | epoch steps | est. GPU-h |
|---|---|---|---|---|
| A | pause/resume equivalence check | `num_14V_m25_mirror_nu1e6_ec_cell1mm` (slender, 1 mm) as a chain | 50,000 (4 epochs) | 1.2 |
| B | big can, 14 V, 1 mm | `big_14V_m25_mirror_nu1e6_cell1mm` (224 × 224 cells) | 26,000 (8) | 2–3.5 |
| C | big can, 14 V, 0.5 mm | `big_14V_m25_mirror_nu1e6` (448 × 448 cells) | 51,000 (8) | 16–26 |

B and C use the same 224 mm box: S_law 0.86, so the measured S is about 0.39
if I/I_law is as on the slender can. That is 8 % above the measured-current
sizing in "Cell-size read", bought as margin on the required supply gate.
Both runs use the slender collisional protocol: empty start, ν_ee ≈ 10⁶ s⁻¹
energy-corrected, 23 µs floor, 25 mₑ, 16 ppc.

**A, equivalence check.**
- The chain runs epoch 0 sealed on schedule.
- About 8 minutes into epoch 1 the queue sends `run_chain.py pause`. The
  epoch must seal by pause; then `resume` finishes the chain.
- Reference: the plain run `20261125T043342Z_num_14V_m25_mirror_nu1e6_ec_cell1mm_2d77377d`,
  0.3584 ± 0.0008 mA.

Required:
- the chain reaches 200,000 steps;
- one epoch is sealed by pause;
- the ledger has no gap or overlap between epochs;
- the chain analysis (`analyze.py --chain`) passes the four required gates.

Verdict on the steady-window current:
- **PASS:** within 1 % of the plain run (about 3 combined block errors;
  the epochs draw different seeds, so the runs agree statistically, not
  bit for bit). B and C run as chains.
- **FAIL:** anything else, or a required item missing. B and C run as
  plain runs (no pause without loss), and the chain is investigated
  separately.

The queue applies this rule itself and writes `logs/decision_chain.txt`.

**B against C, big-can cell size.**
- Required: all four required gates pass on both runs. If the supply gate
  fails on either, the box is too small and there is no verdict.
- Verdict on the steady-window mean current:
  - **PASS:** |I_1mm / I_0.5mm − 1| ≤ 3 %. The big-can 4.4 V, 40 V and
    axial-B runs use 1 mm.
  - **FAIL:** more than 3 %. They use 0.5 mm.
- For information:
  - bound fraction in the sheath for both;
  - the first R(φ) point, (I_big / A_big) / (I_slender / A_slender), from
    C against the slender `_ec` run (0.3852 ± 0.0006 mA).

C is also the 14 V big-can production point. osc_probe is not run, because
it reads single runs and 14 V has shown no oscillation.

## Equivalence check read (2026-11-25 21:00 UTC)

Chain `chain_2f4b4f99e8bac709`, 5 epochs; log `logs/eqv_chain_20261125T194659Z.log`,
analysis `logs/eqv_chain_analysis.log`.

**Verdict: PASS.** B and C run as chains (`logs/decision_chain.txt`).

Required items:
- The chain is complete at 200,000 steps.
- Epoch 1 was sealed by pause at step 74,346. The pause was sent at
  20:11:37 and the driver had exited by 20:11:38; resume started the next
  epoch a second later.
- The ledger is continuous across all 5 epochs.
- The four required gates pass.

| | chain | plain | change |
|---|---|---|---|
| steady-window current | 0.3614 ± 0.0010 mA | 0.3584 ± 0.0008 mA | **+0.83 %** (rule: ≤ 1 %) |
| bound fraction in sheath | 0.256 | 0.234 | +2.2 points |
| wall time | 67 min | 68 min | no overhead |

Note: +0.83 % is 2.3 combined block errors, near the top of what the block
errors explain. The epochs draw different seeds, and the block error
measures only noise within one run, not the spread from seed to seed.
These two numbers are the first measure of that spread, so a 14 V
comparison closer than about 1 % should not rest on a single seed. The
3 % cell-size rule for B against C is well above this.

## Run B read (2026-11-25 23:25 UTC): big can, 14 V, 1 mm

Chain `chain_6079c2bdf5dd1329`, 8 epochs, 2.32 h wall time; analysis
`logs/big_14V_m25_mirror_nu1e6_cell1mm_analysis.log`.

All four required gates pass. This is half of the B-against-C cell
verdict, which is read when C ends.

| | big can, 1 mm | slender, 1 mm (plain / chain) |
|---|---|---|
| I, steady window | 1.9649 ± 0.0026 mA | 0.3584 / 0.3614 mA |
| I / I_law800 | 0.164 | 0.418 |
| I / I_OML | 0.069 | 0.176 |
| supply S (measured) | 0.141 | 0.204 |
| bound fraction in sheath | 0.018 | 0.234 / 0.256 |
| containment, edge φ / kTe | 0.093 (limit 0.1) | 0.058 |
| settled drift per crossing | +0.0007 ± 0.0020 | −0.0004 ± 0.0015 |

**First look at R(14 V), information only.** It is (I_big / A_big) /
(I_slender / A_slender), with A_big / A_slender = 13.97 for the closed cans:
- 1 mm against 1 mm: R = 0.392 (plain), or 0.389 (chain).
- Big can at 1 mm against slender at 0.5 mm: R = 0.365.

Per unit area the PocketQube-sized can collects about 40 % of what the
slender can collects at the same bias, and 16 % of what the 800 ns law
gives for its area. Step 6 needs an R inside [0.9, 1.1] for "null"; this
sits far below 0.9. A cell-size shift of the slender size (5–7 %) cannot
bring it near 0.9, but the formal verdict waits for C and its error
budget. If C confirms it, every mission and paper number that scales the
slender current or the 800 ns law to the PocketQube body by area overstates
the current about 2.5× and about 6× respectively
(`future_work/README.md`, open item 9).

The big can also traps far fewer electrons (0.018 in the sheath, against
0.23 on the slender can at 1 mm), so trapping matters much less for the
larger body.

For the later big-can boxes: supply is not the limit. The measured S is
0.14, against the predicted 0.39, because I / I_law is 0.164 and not 0.449.
(Corrected in "Run C read": the 0.093 kTe edge potential is 1 mm noise; at
0.5 mm the same box reads 0.027.)

## Run C read (2026-11-26 09:55 UTC): big can, 14 V, 0.5 mm

Chain `chain_8085b01c65babaf0`, 8 epochs, 10.6 h wall time; analysis
`logs/big_14V_m25_mirror_nu1e6_analysis.log`. All four required gates pass,
and so does every information gate except the bound fraction (0.076).

The run took 10.6 h, against the predicted 16–26 h. That is 0.47 µs per
cell-step: the 200k-cell grid uses the GPU much better than the 50k-cell one
(0.84 µs).

**Big-can cell verdict: PASS.** The 4.4 V, 40 V and axial-B big-can runs
use 1 mm.

| | B, 1 mm | C, 0.5 mm | change |
|---|---|---|---|
| I, steady window | 1.9649 ± 0.0026 mA | 1.9735 ± 0.0011 mA | **−0.44 %** (rule ≤ 3 %; 3.1σ) |
| bound fraction in sheath | 0.018 | 0.076 | |
| edge φ / kTe | 0.093 | 0.027 | |
| far-probe φ RMS / kTe | 0.62 | 0.31 | |

On the slender can 1 mm read −7.0 %; on the big can it reads −0.44 %.
- The slender loss fits the body being resolved by only 5 cells per
  radius (with trapping as the channel), not λ_D being 2 cells, because
  the big can at 1 mm has 2 cells per λ_D too.
- The 1 mm edge potential (0.093 kTe) is noise. The far-probe RMS is twice
  that at 0.5 mm, and the 0.5 mm box reads 0.027. The Run B note is
  corrected.

**R(14 V), step 6 verdict: alternative.**
R = (I_big / A_big) / (I_slender / A_slender) = (1.9735 / 15582) /
(0.3852 / 1115.3) = **0.367**, both at 0.5 mm.

Error budget:
- block errors: 0.2 %;
- big-can grid: 0.4 %;
- slender grid: the 0.5 mm slender value may still read 2–7 % low, so R
  may be lower, down to 0.34;
- seed spread: about 1 % (equivalence check);
- domain: at most about 2 % (the 40 V box test moved 1.8 %);
- stationarity: below 0.5 % (drift +0.0018 ± 0.0013 per crossing).

The interval is about [0.33, 0.38], entirely below 0.9. Per unit area the
PocketQube-sized can collects about 37 % of the slender can at 14 V. The
slender law does not carry to this size by area, and the PocketQube needs
its own collection law, fitted to its own curve.

## Big-can curve (added 2026-11-26 09:55 UTC, before its runs)

Queue `logs/queue_big_curve.sh`, log `logs/queue_big_curve_20261126.log`.
Both runs are chains at 1 mm with the slender protocol: empty start,
ν_ee ≈ 10⁶ s⁻¹ energy-corrected, 25 mₑ, 16 ppc.

| order | config | box | t_end | epoch steps | est. GPU-h |
|---|---|---|---|---|---|
| 1 | `big_4p4V_m25_mirror_nu1e6_cell1mm` | 224 mm (as 14 V) | 24.1 µs | 17,000 (8) | ~1.5 |
| 2 | `big_40V_m25_mirror_nu1e6_cell1mm` | 304 mm | 28.5 µs | 48,000 (8) | ~6–8 |

**4.4 V** counts as a curve point if the four required gates pass. For
information, R(4.4 V) against the slender 0.1758 mA.

**40 V**
- Ion mass: 25 mₑ, with the ±5 % systematic accepted by the author.
- Why the longer run: on the slender can the oscillation started at the
  ion fill time plus about 5 µs (H_fill). Here the fill time is
  304 mm / 29 mm per µs ≈ 10.4 µs, so the prediction, if the big body
  carries the same mode, is a near-probe onset at about 15.5 µs. The 28 µs
  run puts the steady window (from about 19.6 µs) after saturation.
- Read with `osc_probe.py chain_<id>`: onset, frequency, SD map.
- Curve point if the four required gates pass.
- If the settled gate fails because the window sits on the oscillation's
  growth (onset later than about 17 µs), the point is **inconclusive**. The
  pre-onset mean over 8 µs to (onset − 1 µs) is reported for information,
  and the author decides whether to extend.
- For information: R(40 V) against the slender 0.819 ± 0.027 mA.

## Big-can curve read (2026-11-26 18:28 UTC)

Runs (chains at 1 mm):
- 4.4 V: `big_4p4V_m25_mirror_nu1e6_cell1mm`, 1.5 h.
- 40 V: `big_40V_m25_mirror_nu1e6_cell1mm`, 7.0 h; read-out
  `logs/big_40V_m25_mirror_nu1e6_cell1mm_osc.log`.

**4.4 V: a curve point.** All four required gates pass.
- I = 1.1147 ± 0.0029 mA: 0.258 of the law and 0.123 of OML; S = 0.080.
- Drift +0.006 ± 0.004 per crossing; bound fraction in the sheath 0.051.

**40 V: not a curve point by the rule.** The required `settled` gate fails:
drift −0.059 ± 0.044 per crossing, against 0.03. The pre-registered
inconclusive branch was written for a late onset that would leave the
window on the oscillation's growth. That did not happen: the near-probe
onset is **11.5 µs**, and the window starts at 19.9 µs, 8.4 µs into the
saturated oscillation. The failure is the oscillation's noise:
- the drift is 1.3σ from zero;
- the 2 µs bins over the window show no trend: 3.28, 3.44, 3.23, 3.35 and
  3.09 mA (the last bin is short);
- the window covers only 0.8 ion crossings, so the drift per crossing is
  poorly measured.

The rule does not cover this case. The author decides between:
- **(a)** taking it as a provisional point with a wider error;
- **(b)** a longer run, about 10 h for about 40 µs.

| 40 V big can | value |
|---|---|
| I, steady window (in the oscillation) | 3.318 ± 0.060 mA (0.109 of the law, 0.041 of OML; S 0.130) |
| I, 4–8 µs (before the oscillation) | 3.477 mA (steady/pre ratio 0.954; slender 0.954) |
| near / far onset | 11.5 / 11.0 µs (predicted ~15.5 µs by fill + 5 µs: missed, 4 µs early) |
| peak frequency | 0.824 f_pe (slender 0.943) |
| SD map | max at r 82 mm, z 108 mm; half-max out to 146 mm (r), 168 mm (z): 0.48 / 0.55 of the box |
| edge φ / kTe | 0.042 |

The big body carries the oscillation too:
- It sits at a lower frequency, and its region is about 1.8× larger in mm
  (the body is 3.7× larger). The region stays well inside the 304 mm box.
- The oscillation lowers the current by the same 4.6 % on both bodies.
- So R(40 V) comes out the same from either window: 0.2900 from the steady
  window, 0.2899 from 4–8 µs.

**The two curves** (slender at 0.5 mm, big can at 0.5 mm for 14 V and 1 mm
otherwise; 25 mₑ; collisional protocol):

| bias | χ = eV/kTe | slender I (mA) | big I (mA) | R |
|---|---|---|---|---|
| 4.4 V | 38.7 | 0.1758 | 1.1147 | 0.454 |
| 14 V | 123.2 | 0.3852 | 1.9735 | 0.367 |
| 40 V | 352 | 0.819 | 3.318 (provisional) | 0.290 |

R falls with bias: the larger body loses more of the per-area current the
higher the bias.

Fits of I = β · A · j_the · (1 + χ)^α, for information (step 8 refits them
with uncertainties):

| body | α | β | residuals |
|---|---|---|---|
| slender | 0.704 | 0.799 | +0.6, −1.2, +0.6 % |
| big can | 0.499 | 0.774 | −0.06, +0.13, −0.07 % |

For comparison, the mission law in use (800 ns, squat can) has α = 0.8931.

Uncertainties not in the table:
- ion mass at 40 V: ±5 % (accepted);
- slender grid: the 0.5 mm slender may read 2–7 % low, so R may be lower;
- seed spread: about 1 %.

## Big-can 100 V (added 2026-11-27 07:45 UTC, before its run)

**Why.** The solar-cycle runs (`../mission_cycle/`) put the can's float well
above the measured curve.

| operating point | float 10 % / median / 90 % |
|---|---|
| 500 km, 1 W, 2024 | 60 / 77 / 129 V |
| 500 km, 2 W, 2024 | 95 / 120 / 197 V |
| 550 km, 1 W, 2024 | 74 / 89 / 153 V |
| solar minimum | above 150 V |

These come from the station-keeping n_e and Te, at the gun voltage that
gives the most thrust. The big-can law was fitted at 4.4–40 V, so the
mission extrapolates it by 2–5× in bias. The author chose this run over
more mission cases: the PIC is the point of the work, the mission only
demonstrates the concept.

**Run.**
- Config: `configs/big_100V_m25_mirror_nu1e6_cell1mm.yaml`. It is the 40 V
  big-can deck with only the bias changed: 304 mm box, 1 mm cells, 25 mₑ,
  empty start, ν_ee ≈ 10⁶ s⁻¹ energy-corrected, t_min 28 µs.
- dt 49.3 ps (40 V: 74.1 ps), 576,000 steps (28.4 µs), run as a chain of
  8 epochs of 72,000 steps.
- Queue: `logs/queue_big_100V.sh`.
- Expected cost: about 10.5 GPU-h at the 40 V cost per step (65.6 ms).
- The box is kept on purpose. `size_domains.py` would ask for 456 mm at
  S_law 1.2, but its 800 ns law over-predicts the measured current about 9×
  (40 V: S_law 1.19, measured S 0.130).
- Scaled by the big-can law, the 100 V supply is S ≈ 0.13 × 1.58 ≈ 0.21,
  inside the 0.5 gate. Same box as 40 V, so the two points compare directly.

**Prediction.** The big-can fit, I = β A j_the (1 + χ)^α with α 0.499 and
β 0.774, extrapolated to χ = 879.9:

| law | I(100 V) |
|---|---|
| big-can fit (from the fit) | **5.23 mA** |
| big-can fit (anchored on the measured 3.318 mA at 40 V) | **5.24 mA** |
| for information: slender exponent α 0.704 | 6.32 mA |
| for information: old 800 ns mission law α 0.8931 | 7.51 mA |

**Reading rule** (written before the run):
1. **Gates.**
   - The four required gates apply as for every run.
   - If `settled` fails only through the oscillation's noise, the point is
     provisional and is read as at 40 V. "Only through noise" means the
     drift is within 2σ of zero and the 2 µs bins over the window show no
     trend.
   - Reported in every case: the steady-window mean, the 2 µs bins and the
     4–8 µs (pre-onset) mean.
2. **Containment.**
   - If `supply_margin` fails, or the optional `containment_kTe` gate fails
     (edge φ/kTe > 0.1), the box was too small: not a curve point, and a
     larger box follows.
   - The same applies if the oscillation's half-max SD region reaches past
     0.8 of the box in r or z (`osc_probe.py chain_<id>`).
3. **Verdict on the law**, from the steady-window current, or from the
   4–8 µs mean × 0.954 if the window is unusable. 0.954 is the
   steady-to-pre-onset ratio measured on both bodies at 40 V.
   - **4.71–5.75 mA (within ±10 % of 5.23):** the extrapolation holds, and
     the mission's thresholds stand.
   - **Above 5.75 mA:** the law steepens. The float would be lower than the
     mission assumes, so the thresholds are conservative. Refit α on the
     four points.
   - **Below 4.71 mA:** the law flattens. The float would be higher than
     assumed, giving less thrust per watt. Refit α, rebuild the capability
     table and re-run the three threshold cases.
   - Why ±10 %: at fixed current a 10 % current error moves the float by
     about 20 % (φ ∝ I^(1/α)). At the operating point the gun voltage is
     3–4× the float, so the thrust per watt moves by only a few per cent.
4. **For information:** onset, frequency and SD map from `osc_probe.py`,
   against 40 V (onset 11.5 µs, 0.824 f_pe, half-max region at 0.48 / 0.55
   of the box).

## Big-can 100 V read (2026-11-27 18:20 UTC)

Run: chain `chain_dc5a21c6c6ea9ba8`, 8 epochs, 10.5 h (07:46–18:13 UTC,
65.3 ms per step). Analysis
`results/joint_55bc311c/20261127T181254Z_c09cd126`
(`logs/big_100V_m25_mirror_nu1e6_cell1mm_analysis.log`); read-out
`logs/big_100V_m25_mirror_nu1e6_cell1mm_osc.log`.

**Not a curve point by the rule: the box is too small.**
- The four required gates pass. `settled` passes outright (drift
  +0.004 ± 0.035 per crossing), so the point is not provisional.
- Containment fails on both pre-registered criteria, each narrowly:
  - `containment_kTe`: edge φ/kTe is 0.105, against 0.1 (40 V: 0.042);
  - the oscillation's half-max SD region reaches 252 mm in z, 0.83 of the
    box, against 0.8 (in r: 0.51).
- Rule 2 then calls for a larger box. It has not been run: it waits for the
  author's go-ahead (options below).
- Two non-required reads point the same way: the body's potential reaches
  further out at 100 V.
  - Far density is 0.898 of n₀, just outside its 10 % gate (40 V: 0.938).
  - The mean φ at (r_max/2, 0) is 1.97 kTe (40 V: 0.21 kTe).

**The current, for information only.** It is not a curve point, so it does
not enter the verdict on the law.

| 100 V big can | value |
|---|---|
| I, steady window 19.9–28.4 µs | 6.017 ± 0.135 mA (0.030 of OML; S 0.235) |
| 2 µs bins over the window | 5.80, 6.12, 6.24, 5.77 mA (no trend) |
| I, 4–8 µs (before the oscillation) | 6.352 mA (steady/pre ratio 0.947; 40 V: 0.954) |
| against the prediction, 5.23 mA | +15 %, and 4.6 % above the band's upper edge (5.75 mA) |
| against the slender exponent's 6.32 mA | −4.8 % |
| local exponent, 40 → 100 V | 0.65 (fit at 4.4–40 V: 0.499; slender: 0.704) |

- If it were a curve point, it would read **steepens**: the float would be
  lower than the mission assumes, so the thresholds would be conservative.
- Known biases:
  - **Box.** At 40 V the 176 mm box read 1.8 % below the 128 mm box
    (4–8 µs), so a small box reads high. The larger box measures the size of
    this effect at 100 V.
  - **Ion mass.** ±5 %, accepted at 40 V and untested at 100 V.
- An inference, not part of the rule: the only branch that changes the
  mission is **flattens**, below 4.71 mA. Reaching it takes a 22 % drop,
  far larger than either bias above.

**The oscillation, for information, against 40 V** (same box, cells and ion
mass):

| | 40 V | 100 V |
|---|---|---|
| near-probe onset | 11.5 µs | 7.0 µs |
| peak frequency | 0.824 f_pe | 0.795 f_pe (f_pe 11.45 MHz) |
| φ RMS at (r_max/2, 0), steady window | 13.1 kTe | 18.2 kTe |
| SD map maximum (r, z) | 82, 108 mm (2.68 V) | 12, 180 mm (2.35 V) |
| half-max extent, r / z | 0–146 / 0–168 mm (0.48 / 0.55) | 0–154 / 82–252 mm (0.51 / 0.83) |

- The far probe's onset reads 2.0 µs, but that is the start-up transient.
  The far SD falls from 1.7 V to 0.17 V by 4 µs and only then rises, from
  4.5 µs, to a 9 V peak at 8 µs.
- After that peak, the far SD beats with a period of about 3.3 µs (peaks at
  8.0, 12.5, 16.0, 19.0, 22.0, 25.3 and 28.0 µs).
- At 100 V the region has left the midplane. Its maximum sits on the axis,
  123 mm ahead of the end cap (the cap is at z = 57 mm).
- The onset came 4.5 µs earlier than at 40 V in the same box, with the same
  ion fill. So the fill-time idea from the box test (onset = ion fill time +
  a fixed growth time of about 5 µs) does not hold across bias: the growth
  time shortens as the bias rises. This is noted after the result.

**Next step, for the author.** Neither option runs without a go-ahead.

| run | change from this deck | est. GPU-h | what it settles |
|---|---|---|---|
| larger box (rule 2) | r_max = z_half = 400 mm. t_end stays 28.4 µs: 2 crossings take 27.6 µs, under the 28 µs floor | ~18 | whether 100 V is a curve point, and the box bias at 100 V |
| ion mass at 100 V | 100 mₑ, same 304 mm box. 2 crossings take 42 µs | ~15.5 | the ±5 % ion-mass bias, measured as a paired difference in the same box |

- **Why 400 mm rather than 352 mm.** If the edge potential falls as 1/r,
  352 mm gives 0.091, a narrow pass, and 400 mm gives 0.080. If the
  oscillation region is set by the body, as at 40 V, its z edge sits at 0.63
  of a 400 mm box.
- **The cost of the ion-mass check.** In the 400 mm box it would take about
  35 GPU-h. It can no longer reach the flattens branch, so it only decides
  between holds and steepens.

## Steps 2–3: cell size and supply ladder (queued after step 1)

| config | what it checks | domain | S_law | est. GPU-h |
|---|---|---|---|---|
| `num_40V_m25_mirror_cell1mm` | 1 mm vs 0.5 mm cells (big body would use 1 mm) | 128 mm | 0.48 | 0.6 |
| `supply_14V_m25_mirror_R112` | supply ladder at 14 V | 112 mm | 0.25 | 2.1 |
| `supply_14V_m25_mirror_R160` | supply ladder at 14 V | 160 mm | 0.12 | 5.9 |
| `supply_40V_m25_mirror_R176` | supply ladder at 40 V | 176 mm | 0.25 | 12.0 |

They run against `mass_14V_m25_mirror` (80 mm) and `mass_40V_m25_mirror`
(128 mm). Pre-registered: the 0.5 mm and 1 mm currents agree within 3 %. If
the current changes by more than 3 % between S ≈ 0.5 and S ≈ 0.25, the
production domains use a smaller S target. These replace the planned 1D
runs, which WarpX cannot do: its electrostatic solver is not supported in
1D cylindrical or spherical geometry (`Source/WarpX.cpp:734`).

## Results

Interim (2026-11-22); no cohort verdict yet. Logs: `logs/queue_step1_20261121.log`, then
`logs/queue_start_20261122.log`, `logs/queue_trap_20261122.log` and
`logs/queue_coll_20261122.log`.

| run | I_e (settled window) | I/I_law800 | drift / crossing | S | bound in sheath | required gates |
|---|---|---|---|---|---|---|
| `mass_14V_m25` | 0.3701 ± 0.0005 mA | 0.432 | −0.010 ± 0.003 | 0.209 | 0.120 | PASS |
| `mass_14V_m25_mirror` | 0.3711 ± 0.0008 mA | 0.433 | −0.009 ± 0.004 | 0.209 | 0.114 | PASS |
| `mass_14V_m100` | 0.3643 ± 0.0009 mA | 0.425 | −0.014 ± 0.004 | 0.205 | 0.176 | PASS |
| `start_14V_m25_mirror_empty` | 0.3827 ± 0.0006 mA | 0.446 | −0.004 ± 0.003 | 0.216 | 0.068 (rising) | PASS |
| `start_14V_m100_mirror_empty` | 0.3762 ± 0.0011 mA | 0.439 | −0.008 ± 0.003 | 0.212 | 0.108 (rising) | PASS |
| `trap_14V_m25_mirror_empty_8x` | 0.3715 ± 0.0007 mA | 0.434 | −0.006 ± 0.001 | 0.209 | 0.133 (rising) | PASS |
| `trap_14V_m25_mirror_bulk_8x` | 0.3654 ± 0.0004 mA | 0.426 | −0.004 ± 0.001 | 0.206 | 0.162 (rising) | PASS |
| `trap_14V_m25_mirror_empty_8x_ppc8` | 0.3697 ± 0.0006 mA | 0.431 | −0.004 ± 0.001 | 0.208 | 0.158 (slowing) | PASS |
| `coll_14V_m25_mirror_empty_8x_nu1e6` (superseded by `_ec`) | 0.3859 ± 0.0005 mA | 0.450 | −0.001 ± 0.001 | 0.218 | 0.150 (level) | PASS |
| `coll_14V_m25_mirror_empty_8x_nu3e5` (uncorrected) | 0.3780 ± 0.0007 mA | 0.441 | −0.004 ± 0.001 | 0.213 | 0.143 (rising) | PASS |
| `coll_14V_m25_mirror_empty_8x_nu1e6_ec` | 0.3852 ± 0.0006 mA | 0.449 | −0.001 ± 0.001 | 0.217 | 0.139 last frame; 0.150 fitted (level) | PASS |
| `cmass_14V_m400_mirror_nu1e6` | 0.3870 ± 0.0005 mA | 0.451 | +0.006 ± 0.007 | 0.218 | 0.152 last frame; 0.143 mean ≥ 17 µs | PASS |
| `cmass_14V_m100_mirror_nu1e6` | 0.3854 ± 0.0004 mA | 0.449 | −0.008 ± 0.002 | 0.217 | 0.159 last frame; 0.146 mean ≥ 17 µs | PASS |
| `cmass_40V_m25_mirror_nu1e6` | 0.819 ± 0.027 mA | 0.376 | −0.017 ± 0.025 | 0.180 | 0.58 last frame (oscillation; not meaningful) | PASS |
| `coll_14V_m25_mirror_empty_8x_nu3e5_ec` | 0.3790 ± 0.0005 mA | 0.442 | −0.004 ± 0.001 | 0.214 | 0.130 last frame | PASS |
| `box_40V_m25_mirror_nu1e6_R176` (14 µs; window on the oscillation's growth) | 0.905 ± 0.013 mA | 0.415 | +0.095 ± 0.013 | 0.105 | 0.24 (oscillation; not meaningful) | FAIL (settled) |
| `num_14V_m25_mirror_nu1e6_ec_cell1mm` (1 mm cells) | 0.3584 ± 0.0008 mA | 0.418 | −0.000 ± 0.001 | 0.202 | 0.234 last frame | PASS |
| `num_40V_m25_mirror_nu1e6_cell1mm` (1 mm cells) | 0.782 ± 0.018 mA | 0.359 | −0.027 ± 0.017 | 0.172 | 0.61 last frame (oscillation; not meaningful) | PASS |
| `curve_4p4V_m25_mirror_nu1e6` (48 mm box) | 0.1758 ± 0.0002 mA | 0.568 | −0.0001 ± 0.0003 | 0.275 | 0.122 last frame | PASS |
| `cmass_40V_m100_mirror_nu1e6` (onset 15.5 µs; window on the oscillation's growth) | 0.855 ± 0.036 mA | 0.392 | −0.050 ± 0.046 | 0.188 | 0.13 last frame (oscillation; not meaningful) | FAIL (settled) |
| `num_14V_m25_mirror_nu1e6_ec_cell1mm` as chain `chain_2f4b4f99e8bac709` (paused once) | 0.3614 ± 0.0010 mA | — | — | 0.204 | 0.256 last frame | PASS |
| `big_14V_m25_mirror_nu1e6_cell1mm` (big can, 224 mm, chain) | 1.9649 ± 0.0026 mA | 0.164 | +0.001 ± 0.002 | 0.141 | 0.018 last frame | PASS |
| `big_14V_m25_mirror_nu1e6` (big can, 224 mm, 0.5 mm, chain) | 1.9735 ± 0.0011 mA | 0.165 | +0.002 ± 0.001 | 0.142 | 0.076 last frame | PASS |
| `big_4p4V_m25_mirror_nu1e6_cell1mm` (big can, 224 mm, chain) | 1.1147 ± 0.0029 mA | 0.258 | +0.006 ± 0.004 | 0.080 | 0.051 last frame | PASS |
| `big_40V_m25_mirror_nu1e6_cell1mm` (big can, 304 mm, 28.5 µs, chain; oscillation from 11.5 µs) | 3.318 ± 0.060 mA | 0.109 | −0.059 ± 0.044 | 0.130 | 0.13 last frame (oscillation; not meaningful) | FAIL (settled; noise) |

ν = 3 × 10⁵ with the energy correction (read 2026-11-24 19:10 UTC): the
correction moves its current by +0.26 % (0.3780 → 0.3790 mA), so the
"uncorrected" label above is retired. Against ν = 10⁶ (`_ec`) the current
is 1.6 % lower and the last-frame bound fraction is about 1 point lower
(0.130 against 0.139; frame-to-frame SD 0.6–0.8 points). The 14 V current
range across the collision rates is therefore 0.379–0.385 mA.

Mirror against full at 25 mₑ: +0.3 %, inside prediction 4's 3 %. All three
runs fail one reported gate, bound in the sheath. The 25 mₑ mirror run also
fails the Boltzmann-ion check (max deviation 0.19).

Partial bulk-start cohort, without 400 mₑ (`compare_mass.py`, analysis
`results/joint_de484956/20261122T021215Z_69423f9e`): the required gates PASS.
100 mₑ reads 1.6 % below 25 mₑ, which is 5.8σ: real, but inside the 3 % gate.
The reported trapping check fails: bound in the sheath rises from 0.12 to
0.18 between 25 and 100 mₑ. The current falls in the same direction, so the
start-up artefact may be what makes the current depend on mass. If the trend
continued to 400 mₑ, the gap would reach about 3 %. The start-up test decides.

## Commands

```bash
conda activate warpx-cpu-mpich-dev
python size_domains.py                               # step 0: domain sizes, cost
python simulation.py --config configs/mass_14V_m25.yaml
python analyze.py --run outputs/<run-id>             # per-run gates
python compare_mass.py --runs outputs/<a> outputs/<b> ...   # cohort verdict
setsid nohup bash run_queue.sh configs/*.yaml > logs/queue.log 2>&1 < /dev/null &
PYTHONNOUSERSITE=1 python -m pytest -q tests         # no WarpX needed
```

Long runs as a pause/resume chain (step 4; pic_sims/ARCHITECTURE.md):

```bash
python run_chain.py start  --config configs/X.yaml --epoch-steps E   # E: multiple of field_period
python run_chain.py status --config configs/X.yaml --epoch-steps E   # prints the chain id
python run_chain.py pause  --config configs/X.yaml --epoch-steps E   # or Ctrl-C / shutdown / closed terminal
python run_chain.py resume --config configs/X.yaml --epoch-steps E
python analyze.py --chain <chain-id>                                 # all COMPLETE epochs as one run
```

Each epoch is its own run directory. WarpX's `break_signals` (INT, TERM,
HUP) stop it at the end of the current step and flush the checkpoint and
every diagnostic. The epoch is then sealed short, and `resume` continues
from that checkpoint after re-hashing it. A `kill -9` loses only the epoch
in progress. Each epoch uses `seed = H(seed, epoch_index)`.

One WarpX process at a time. Three concurrent processes on the RTX 3060 ran
500 ms per step each, against 30–50 ms for one alone.

## Cost

Measured 2026-11-21 on the RTX 3060: 1.04 µs per cell-step with all
observers (0.89 µs without the averaged diagnostic). `size_domains.py` prints
the domain and GPU-hours for every body, bias and ion mass.

CPU against GPU, measured 2026-11-23 after the RAM upgrade (dual-channel
DDR4-3200, about 26 GB/s). The OpenMP build (`build_rz_omp/` in the WarpX
repo, double precision like the CUDA build) and the benchmark run dirs were
deleted afterwards; the author decided not to use the CPU for runs. Each case
is the first 0.43 µs of a bulk-fill collisional run (logs and configs in
`logs/bench_cpu_gpu_20261123/`):

| case | GPU | CPU, 8 threads | CPU, 16 threads |
|---|---|---|---|
| 14 V, 7 500 steps | 4.2 min (33 ms/step) | 10.1 min (2.4× slower) | 10.9 min (2.6× slower) |
| 40 V, 11 700 steps | 11.3 min (58 ms/step) | 37.0 min (3.3× slower) | 36.7 min (3.3× slower) |

- The CPU field solve keeps up with the GPU (13 against 16 ms per solve at
  14 V), but the particle work (gather, push, deposit) is about 4.5× slower.
  The gap therefore grows with particle count.
- With 16 threads the particle work runs faster than with 8, but the field
  solve runs 1.8× slower, so 16 threads gives no net gain.
- The RAM upgrade did not measurably speed up a whole GPU step (35.0 against
  35.8 ms at 14 V, same start). Small boundary kernels run about 20 % faster,
  probably because the RTX 3060 no longer drives the display.
- About 9–14 % of each GPU step is `PushP`. WarpX resynchronizes the particle
  velocities on every step that a diagnostic computes, and the averaged
  diagnostic computes on almost every step. This probably explains the 15 %
  cost of the averaged diagnostic noted above. It has not been changed: the
  bound-electron census reads particle kinetic energies, so turning the
  synchronization off would need a check.

## Limitations

- Fixed bias, closed cylinder: no beam, no gun, no aperture.
- Electrostatic, axisymmetric, unmagnetized (Stage 2 adds axial B).
- A single plasma row, 16 ppc, one seed.
- The φ = 0 outer wall is still a wall. Supply sizing does not guarantee
  containment, which is reported in kTe units.
