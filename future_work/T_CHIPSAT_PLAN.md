# T-Shape ChipSat Feasibility Plan: Built-ChipSat Sizing + Orbit & PIC Simulations

> **Status (2026-11-29): plan only, nothing run.** Circuit, emitter, converter, and solar-cell parameters come from published ChipSats and space hardware; aerodynamic demand, free-fall lifetime, 3D wing-shadowing on return-current collection, floating potential, and thrust are demonstrated with TudatPy (`orbit_sims/`) and WarpX (`concept/pic_sims/`).

---

## Summary: 4 Steps & Time Estimates

| Step | Scope | Source of Numbers | Environment | Wall-Clock Time | Deliverable |
|---|---|---|---|---|---|
| **1. Hardware Sizing** | Fix dimensions & mass of solar T-bar, circuit, and metal bundle | Built ChipSats + SOTA datasheets + preliminary drag/power balance | Python / Markdown | **~15 min** | Frozen T-shape geometry table (`mm`, `g`, `mW`) |
| **2. Orbit Campaign** | 16 trajectories (`400–550 km` × `SK`/`FF` × `2024`/`2019`, `0.5°` eq.) | **TudatPy + NRLMSISE-00 + IRI-2020** | `tudat-sk` (CPU) | **~35 min** | `spacecraft/orbit_cases/t_chipsat/` (16 CSVs) |
| **3. 3D PIC Campaign** | Measure T-bar collection shadowing, $\varphi$, $f_{\mathrm{esc}}$, and $F$ | **WarpX 3D Cartesian electrostatic + Boris $B_\perp$** | `warpx-cpu-mpich-dev` (RTX 3060) | **~1.5 h** (3A check) + **~10 h** (3B settled curve, if triggered) | Self-contained 3D PIC stage + `metrics.json` / `verdict.json` |
| **4. Mission Closure** | Replay 16 TudatPy orbits with PIC-calibrated thruster & solar cap | `model/simple_model.py`, extended to the T-shape body | `warpx-cpu-mpich-dev` (CPU) | **~20 min** | Final T-ChipSat feasibility report, dip table, and plots |

---

## Geometry & Flight Pose

```text
          +y (Zenith / Sun-facing solar cells)
           ^
           |     [========= Solar-panel T-bar (W_p x L_p x t_p) =========]  (insulated)
  v_ram -->|               +-----------------------------------+
  (+z)     |               |  Metal bundle (2*r_b x L_b)       |====> e- beam (+z)
           |               |  [Circuit + Battery | 4.7 mm Gun] |
           |               +-----------------------------------+
           +-------------------------------------------------------------> +z (flow & thrust axis)
          (x is out of page: wing span W_p)
```

1. **Flight pose:** Edge-on along `+z`. Orbital flow hits the thin leading edge (`W_p × t_p`) of the solar T-bar and the front cap (`π r_b²`) of the metal bundle; both flat faces of the solar T-bar (`2 × W_p × L_p`) lie parallel to the flow and pay only free-molecular grazing shear ($C_{d,\mathrm{side}} \approx 0.068$, ~32× below broadside $C_d = 2.2$).
2. **Top bar (solar panels):** Flat rectangular PCB/substrate of span `W_p` (along `x`), chord `L_p` (along `z`), and thickness `t_p` (along `y`), mounted tangentially on top of the metal bundle with a thin dielectric insulator so no slot is cut out of the cell area.
3. **Middle stem (metal bundle + circuit + thruster):** Closed thin metal cylinder (`Ø2r_b × L_b`, `L_b / r_b ≈ 6`, matching the PIC-validated slender aspect ratio) enclosing the SOTA ChipSat electronics and the `4.7 mm`-gap electron gun. The outer metal skin is the sole return-current collector at floating potential $+\varphi_{\mathrm{bundle}}$; the thruster fires aft along `+z` from the unobstructed tail cap.

---

## Step 1: Collect Built-ChipSat Data & Freeze Dimensions (~15 min)

Nothing is simulated before one physical geometry `(W_p, L_p, t_p, r_b, L_b, mass_kg)` is locked. Step 1 gathers literature hardware numbers and solves the preliminary sizing algebra once.

### Actions
1. **Compile built-ChipSat & SOTA subsystem table (literature only, no custom circuit model):**
   - **Avionics & structure:** KickSat-2 *Sprite* (`35 × 35 × ~1.5 mm`, `~4 g`), *Monarch* (`50 × 50 × <2 mm`, `~3 g`), thin FR-4 / polyimide substrate areal density, and MCU + telemetry quiescent power $P_{\mathrm{hk}}$.
   - **Cold cathode & HV supply:** Chip-scale MEMS Spindt / CNT field-emitter array (`< 5 × 5 mm` die, zero heater power, gate overhead) + miniature stepped/piezo/Cockcroft–Walton HV boost (`100–350 V` at `< 1 mA`, converter efficiency $\eta_{\mathrm{conv}}$, mass, and PCB area) + micro solid-state/LiPo energy buffer for eclipse.
   - **Space solar cells:** Triple-junction GaAs ($\eta_{\mathrm{cell}} = 0.30$, coverglass + substrate thickness $t_p \approx 0.3\text{--}0.5\ \mathrm{mm}$, areal mass $\mathrm{g/cm^2}$, and equatorial zenith-pointing orbit-average illumination factor).
2. **Size the closed metal bundle (`r_b, L_b`):**
   - Partition the internal bay into `[circuit + HV + battery length] + [4.7 mm gun gap]`.
   - Test first whether a single-strip ChipSat layout (`~8 × 24 mm`) fits inside the already-calibrated **`Ø10 × 30.5 mm`** (`r_b = 5 mm`, `L_b = 30.5 mm`, `0.1 mm` Al/Ti shell) slender bundle; if the SOTA components require more width, scale preserving `L_b / r_b ≈ 6` (e.g., `Ø12 × 36 mm`) so the axial geometry stays in the slender corridor.
3. **Size the solar T-bar (`W_p, L_p, t_p`) and total mass:**
   - Couple panel area $A_p = W_p L_p$ to added edge-on reference area $\Delta S_{\mathrm{ref}}(W_p, L_p, t_p)$ using the `orbit_sims` drag-per-$S_{\mathrm{ref}}$ benchmark at the chosen solar-maximum design altitude (`450 km` or `500 km`, 2024):
     $$\eta_{\mathrm{conv}}\, P_{\mathrm{solar}}(A_p) - P_{\mathrm{hk}} \;\ge\; \gamma_{\mathrm{margin}} \, P_{\mathrm{beam}}\!\left(S_{\mathrm{ref,bundle}} + \Delta S_{\mathrm{ref}}(W_p, L_p, t_p)\right)$$
   - Pick aspect ratio (`W_p` vs `L_p`) to minimize leading-edge ram (`W_p · t_p`) while keeping structural stiffness realistic (`W_p ≤ 80–100 mm`).
4. **Stop for user sign-off** on the frozen millimeter dimensions and mass budget before running TudatPy or WarpX.

---

## Step 2: Orbit Simulations in TudatPy (`orbit_sims/`, ~35 min CPU)

Compute true drag demand and unpropelled re-entry lifetimes for the frozen T-shape ChipSat across all 16 reference cases.

### Actions
1. **Extend `orbit_sims` schema cleanly (preserving `slender_can` byte-identity):**
   - Add optional keys `wing_span_m`, `wing_chord_m`, and `wing_thickness_m` (all defaulting to `0.0`) in `orbit_sims/config.py` and `orbit_sims/spacecraft.py`.
   - Effective axial reference area in `spacecraft.py`:
     $$A_{\mathrm{ram}} = \pi r_b^2 + W_p t_p, \qquad A_{\mathrm{parallel}} = 2\pi r_b L_b + 2 W_p L_p + 2 t_p L_p$$
     $$S_{\mathrm{ref}} = A_{\mathrm{ram}} + \frac{C_{d,\mathrm{side}}}{C_d}\, A_{\mathrm{parallel}}$$
   - Add unit tests in `orbit_sims/tests/test_orbit_sims.py` verifying (i) exact zero-diff on `slender_can` when wing keys are omitted/`0.0` and (ii) analytic area closure for `t_chipsat`.
2. **Create the 16 scenario configs under `spacecraft/orbit_cases/t_chipsat/`:**
   - Altitudes: `400, 450, 500, 550 km` (`0.5°` near-equatorial, J2-corrected circular injection).
   - Modes: `station_keeping` (`mission.thruster: cancel`, `365 d`, `300 s` output with IRI-2020 `n_e, Te, Ti`) and `free_fall` (`mission.thruster: off`, up to `1826 d` or `120 km` floor).
   - Epochs: `2024` (solar maximum) and `2019` (solar minimum).
3. **Execute all 16 TudatPy propagations** in `conda activate tudat-sk` (parallelized across CPU cores; ~25–35 min wall clock) and verify completeness of all 8 `station_keeping.csv` and 8 `free_fall.csv` outputs.

---

## Step 3: 3D WarpX PIC Simulations (`concept/pic_sims/`, ~1.5 h check + ~10 h settled if needed)

Because the T-bar breaks axisymmetry and sits tangent to the positive metal bundle, 3D Cartesian PIC is required to measure whether the insulated solar wing shadows electron collection, alters $\varphi_{\mathrm{bundle}}$, or perturbs the escaping beam.

### Architecture & Execution Rules
- Per `concept/pic_sims/ARCHITECTURE.md`, new 3D geometry lives in a self-contained stage (never inside parameter-only `characterization/`), using `ladder_contract.py` immutable manifests, `random_seed: 42`, and pre-registered `acceptance.yaml` gates committed before production runs.
- Per `SETUP.md` §6, WarpX runs **strictly one job at a time** on the 12 GiB RTX 3060 (`gpu_arena_bytes` verified before launch).

### Stage 3A: 3D Floating Thruster + Insulated T-Wing Matched Pair (~1.5 h total at 800 ns)
Built directly on `concept/pic_sims/ladder/magnetized_3d/2_transverse_thruster/` (`dx = 1.0 mm`, flight transverse geomagnetic field `Bx = 30 µT`, `200 V` slender operating current, prescribed aft lid beam):

1. **Two-node 3D embedded boundary (`bundle` + `wing`):**
   - Union implicit function of the `Ø2r_b × L_b` stem cylinder and the tangential `W_p × L_p × t_p` T-bar slab.
   - Two unit-potential vacuum Laplace solves at initialization (`[1, 0] V` and `[0, 1] V`) measure the $2 \times 2$ mutual capacitance matrix $\mathbf{C}$ via Gauss's law / surface field.
   - At each step, scraped particles on `"eb"` are partitioned by hit coordinates `(x, y, z)` into **metal bundle** ($dQ_{\mathrm{bundle}}$ including emitted beam) and **insulated wing** ($dQ_{\mathrm{wing}}$, ambient impacts only, driving $I_{\mathrm{net,wing}} \to 0$ near $-0.28\ \mathrm{V}$); `set_potential_on_eb` rewrites the piecewise two-region potential `[\varphi_bundle, \varphi_wing]`.
2. **Matched cohort:**
   - `slender_3d_control`: Bare `Ø2r_b × L_b` bundle in the exact same 3D box and `Bx = 30 µT` field (closes on RZ slender reference).
   - `t_chipsat_3d`: Bundle + insulated T-bar wing in identical plasma, grid, box, and seed.

### Stage 3B: Settled 3D T-Shape Collection Curve (~10 h GPU, conditional)
Triggered if Stage 3A measures a wing-shadowing shift $|\Delta\varphi_{\mathrm{bundle}}| / \varphi_{\mathrm{bundle}} > 5\,\%$, or if Step 1 sizes $r_b \ne 5\ \mathrm{mm}$:
- Fixed-bias closed-body 3D sweep at `+4.4 V, +14 V, +40 V` on the metal bundle (with the T-bar floating at $I_{\mathrm{net,wing}} = 0$, $m_i = 25\,m_e$ validated by `collection.ion_mass_equivalence`, settled over ion-sheath time) to fit $(\alpha_T, \beta A_T)$ directly.
- If Stage 3A shows $\le 5\,\%$ shift on the `r_b = 5 mm` bundle, the mission model uses the settled 23 µs `slender_curve` law ($\alpha = 0.7039, \beta A = 8.91\ \mathrm{cm}^2$) with Stage 3A's measured 3D wing factor carried as an explicit sensitivity.

### Pre-Registered Predictions & Falsification Bounds (Stage 3A)

| Quantity | Pre-registered prediction | Falsified / Re-design triggered if |
|---|---|---|
| Beam escape $f_{\mathrm{esc}}$ (`t_chipsat_3d`) | $\ge 98.0\,\%$ ($|\Delta f_{\mathrm{esc}}| \le 1.0\ \mathrm{pp}$ vs control) | $< 95\,\%$ (wing field deflects/intercepts plume) |
| Insulated wing potential $\varphi_{\mathrm{wing}}$ | $-0.6\ \mathrm{V}$ to $+0.2\ \mathrm{V}$ ($I_{\mathrm{net,wing}} \approx 0$) | Drifts outside $[-2, +2]\ \mathrm{V}$ |
| Effective collection ratio $I_{\mathrm{coll,T}} / I_{\mathrm{coll,control}}$ | $0.75\text{--}0.98$ ($\Delta\varphi_{\mathrm{bundle}}$ $+2\,\%$ to $+35\,\%$) | $\varphi_{\mathrm{bundle}} > 150\ \mathrm{V}$ (wing chokes return circuit) |
| Net thrust shift $|\Delta F_{\mathrm{thrust}}| / F_{\mathrm{thrust}}$ | $\le 5\,\%$ (tracks $\sqrt{V - \varphi_{\mathrm{bundle}}}$) | Residual $> 5\,\%$ beyond $\varphi_{\mathrm{bundle}}$ energy shift |

---

## Step 4: Coupled Mission & Altitude-Hold Closure (`model/`, ~20 min CPU)

Combine the TudatPy demand/lifetime CSVs (Step 2), the WarpX collection/thrust calibration (Step 3), and the SOTA ChipSat electrical budget (Step 1).

### Actions
1. **Register `t_chipsat` in `model/simple_model.py`:** It accepts the bare slender can only. Add the T-shape body with the PIC-measured $(\alpha_T, \beta A_T)$ calibration and sweep all 8 `t_chipsat` station-keeping CSVs (`--all` and `--vcap 350`), flagging any rows outside the tested voltage/density/float envelope.
2. **Add a power cap to the schedule and run the power- and voltage-capped altitude hold:**
   - Replace the bare cylinder's `37 mW` example supply with the T-ChipSat's net beam-power budget:
     $$P_{\mathrm{beam,cap}} = \eta_{\mathrm{conv}}\,\big(P_{\mathrm{solar}}(W_p, L_p) - P_{\mathrm{hk}}\big)$$
   - Integrate altitude deficit `da/dt = 2a(F_thrust - F_drag)/(mv)` across `400, 450, 500, 550 km` in `2024` and `2019`, and compare directly against the 8 TudatPy `free_fall.csv` lifetimes.
3. **Publish final T-ChipSat summary & plots:** Output exact component dimensions (`mm`), mass breakdown (`g`), 16-case hold/dip vs free-fall table, and a mission comparison plot matching `paper/imgs/missions.png`.

---

## Open Decisions Before Starting Step 1

1. **Solar-max design altitude for sizing the T-bar:** Size `W_p × L_p` to hold **`450 km` in 2024** (hardest solar-max case inside 350 V; larger wing) or **`500 km` in 2024** (smaller wing; `450 km` reported as partial/lifetime-extension)?
2. **Solar-panel backsheet coupling:** Keep the T-bar **fully insulated** ($I_{\mathrm{net,wing}} = 0$, only the metal bundle collects current — current plan default) or tie a **conductive `-y` backsheet** to the metal bundle (turning the shaded underside of the T-bar into extra collector area)?
3. **Eclipse strategy:** Include a **micro battery/thin-film cell** (`~1–2 g`) for continuous full-orbit thrust (default), or size for **daylight-only thrusting** (minimum mass, coasting in eclipse)?
4. **PIC runtime tier:** Run **Stage 3A (`~1.5 h`)** first and gate Stage 3B (`~10 h`) on the 5 % shadowing check (default), or schedule both up front?
