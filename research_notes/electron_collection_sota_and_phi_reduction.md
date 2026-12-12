# State of the Art & Engineering Ideas: Improving Ionospheric Electron Collection and Reducing Floating Potential $\varphi$

> **Context & Scope.** Synthesizes primary peer-reviewed literature (1967–2026) and quantitative sweeps against this repository's mission model ([`model/simple_model.py`](../model/simple_model.py)), aerodynamic model ([`orbit_sims/spacecraft.py`](../orbit_sims/spacecraft.py)), and 450 km TudatPy orbits (`slender_can` and `can_10x90_winged`). Complements—without duplicating—the earlier narrower notes in [`research_notes/Ionospheric electron collector designs/`](Ionospheric%20electron%20collector%20designs/).
>
> **Target Envelope.** LEO 400–550 km ($n_e = 3\times 10^{10}\text{–}3\times 10^{12}\ \mathrm{m}^{-3}$, $T_e = 0.07\text{–}0.30\ \mathrm{eV}$, $\lambda_D = 1.5\text{–}15\ \mathrm{mm}$, $B_0 = 30\text{–}50\ \mu\mathrm{T}$, $v_{\mathrm{orb}} \approx 7.6\ \mathrm{km/s}$, $E_{\mathrm{ram}}(\mathrm{O}^+) \approx 4.8\ \mathrm{eV}$, thermal electron gyroradius $r_{ge} \approx 21\text{–}44\ \mathrm{mm}$); propellantless electron thruster on `slender_can` (`Ø10 × 30.5 mm`, $S_{\mathrm{ref}} = 1.08\ \mathrm{cm}^2$) and `can_10x90_winged` (`Ø10 × 90 mm` bare can + $60\ \mathrm{cm}^2$ edge-on wings, $S_{\mathrm{ref}} = 5.67\ \mathrm{cm}^2$, beam power cap $425\ \mathrm{mW}$ conservative / $545\ \mathrm{mW}$ equatorial zenith).

---

## 1. Why Reducing $\varphi$ Is Now the Decisive Mission Lever

Since commit `26cf792` moved the mission model to the 1.5 mm-gap gun ($V_{\mathrm{floor}} = 30\ \mathrm{V}$, $4\times$ higher $K_{\mathrm{EMIT}}$), the thruster is no longer primarily gun-ceiling-limited at moderate drag—it is **collection-limited**.

### 1.1 Exact Coupled Power–Collection Scaling Law
From [`model/simple_model.py`](../model/simple_model.py), delivering thrust $F = C I \sqrt{V - \varphi}$ with return-current law $I = I_0 (1 + e\varphi / kT_e)^\alpha$ ($I_0 \equiv \beta A j_{\mathrm{th}}$) requires total beam power:

$$P(I) = \underbrace{I \cdot \varphi(I)}_{\text{collection / charging power}} + \underbrace{\frac{F^2}{C^2 I}}_{\text{jet kinetic power}}$$

For $\chi = e\varphi/kT_e \gg 1$, minimizing $P(I)$ over $I$ (when the gun ceiling does not bind) gives three exact closed-form scaling laws:

1. **Optimal voltage-to-float ratio:**
   $$V_{\mathrm{opt}} = \left(2 + \frac{1}{\alpha}\right)\varphi_{\mathrm{opt}} \quad (\approx 3.43\,\varphi_{\mathrm{opt}} \text{ at } \alpha = 0.70)$$
2. **Minimum beam power and floating potential:**
   $$P_{\mathrm{opt}} \propto F^{\frac{2\alpha+2}{2\alpha+1}} \cdot \left(\frac{kT_e}{e}\right)^{\frac{\alpha}{2\alpha+1}} \cdot I_0^{-\frac{1}{2\alpha+1}}, \qquad \varphi_{\mathrm{opt}} \propto \left(\frac{F}{I_0}\right)^{\frac{2}{2\alpha+1}}$$
   At $\alpha = 0.66\text{–}0.70$, doubling $I_0$ does *not* merely recover the 6–14 % fixed-$V$ float tax—it unlocks lower $V$ and higher $I$, cutting $\varphi_{\mathrm{opt}}$ by **~44 %** and total $P_{\mathrm{opt}}$ by **~25 %**. Raising the sheath exponent $\alpha$ (e.g., from $0.66$ toward $0.80\text{–}1.0$ via sub-Debye 3D geometry) acts *exponentially* on $(1+\chi)^\alpha$ at $\chi \sim 50\text{–}1000$: on `slender_can` (450 km, 2024), adding $\Delta\alpha = +0.15$ at fixed area beats $2\times$ area (`65.3 mW` vs `66.6 mW`, down from `85.6 mW`, with $\varphi_{50}$ cut from `38.7 V` to `17.5 V`).
3. **The Passive Appendage Drag–Collection Breakeven Law (Fundamental Design Rule):**
   Differentiating $P_{\mathrm{opt}} \propto F^{1+q} I_0^{-q}$ ($q = \frac{1}{2\alpha+1}$) shows that adding any new passive collector appendage with added drag fraction $\Delta S_{\mathrm{ref}}/S_{\mathrm{ref}}$ and added collection fraction $\Delta I_0 / I_0$ (without Lorentz boost) reduces total beam power **if and only if**:

   $$\frac{\Delta I_0 / \Delta S_{\mathrm{ref}}}{I_0 / S_{\mathrm{ref}}} \;>\; 2\alpha + 2 \;\approx\; 3.3\text{–}3.5\times$$

   **Consequence:**
   - **Zero-drag retrofits** (making surfaces that *already* pay aerodynamic drag collect electrons, or re-orienting them relative to $\mathbf{B}_0$) have $\Delta S_{\mathrm{ref}} = 0$ ($\Delta I / \Delta S_{\mathrm{ref}} = \infty$) and are always strictly net-positive.
   - **New passive appendages** (tapes, wires, booms, meshes) that add drag *will raise total beam power even while lowering $\varphi$* unless they beat the baseline craft's $I/S_{\mathrm{ref}}$ by $>3.3\times$ **or** provide prograde $\mathbf{I}\times\mathbf{B}$ Lorentz thrust.

### 1.2 Why `can_10x90_winged` Currently Fails at 450 km Solar Maximum
Using the completed local `can_10x90_curve` +4.4 V (`0.309 mA`) and +14 V (`0.654 mA`) runs ($\alpha_{\mathrm{anchor}} = 0.658$, $\beta A = 18.57\ \mathrm{cm}^2$) on the 450 km 2024 orbit CSV:
- Baseline (`can_10x90_winged`, can collects, $60\ \mathrm{cm}^2$ wings insulated): $F_{\mathrm{avg}} = 105.0\ \mathrm{nN}$, **$P_{\mathrm{avg}} = 769.4\ \mathrm{mW}$** (fails both the `425 mW` conservative and `545 mW` equatorial-zenith supply caps), $\varphi_{50} = 104.1\ \mathrm{V}$, $\varphi_{99} = 291.8\ \mathrm{V}$, $V_{50} = 364\ \mathrm{V}$, `9.8 %` clipped rows.
- Because the insulated wings contribute `4.01 cm²` of `S_ref` (`71 %` of total drag) while collecting zero current (and floating at $\sim -0.4$ to $-1\ \mathrm{V}$, shadowing the can), the craft's collection-per-drag figure of merit drops to **$I(7\mathrm{V})/S_{\mathrm{ref}} = 0.074\ \mathrm{mA/cm}^2$** (vs `0.251 mA/cm²` for the bare can).

---

## 2. Ranked Portfolio of High-Impact Ideas (Quantitative Comparison)

Every candidate below was evaluated against primary literature and simulated on the actual 450 km `can_10x90_winged` orbit data (`model/simple_model.py` laws, $B_0 = 30\ \mu\mathrm{T}$, 500 V cap, stride-10 365-day sweep).

### 2.1 Quantitative Performance on `can_10x90_winged` (450 km, 2024 Solar Max; Supply Cap: 425 / 545 mW)

| # | Configuration / Lever | $F_{\mathrm{avg}}$ (nN) | $P_{\mathrm{avg}}$ (mW) | $\Delta P$ | $\varphi_{50}$ (V) | $\varphi_{99}$ (V) | $V_{50}$ (V) | Clipped | Lorentz Share | Closes 545 / 425 mW? |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **0** | **Baseline** (bare can, insulated horizontal wings, $1\times$ gun) | 105.0 | **769.4** | — | 104.1 | 291.8 | 364 | 9.8 % | 0 % | NO / NO |
| **1** | **Conductive wings ($2.5\times$ col., zero extra drag):** TiN/Au back + hybrid ITO/Au-mesh front ($1\times$ gun) *(requires breaking $\mathbf{B}_0$ insulation — see §3.2!)* | 105.0 | **527.4** | **−31.5 %** | **39.9** | 153.9 | 203 | 0.4 % | 0 % | **YES** / NO |
| **2** | Same as #1 + **$4\times$ FEA emitter area** (CNT/Spindt array) | 105.0 | **509.6** | **−33.8 %** | 49.4 | 153.9 | 168 | 0.4 % | 0 % | **YES** / NO |
| **3** | **#1 + Smooth AO-immune surfaces** ($\sigma_t = 0.75$ vs $0.90$, realistic TiN/CMG per Xu et al. 2025) | 90.9 | **433.6** | **−43.6 %** | **33.4** | 133.5 | 187 | 0.2 % | 0 % | **YES** / ~Edge |
| **4** | **#1 + $\alpha = 0.78$** (3D / sub-Debye high-$\alpha$ enhancement, $2\times$ base col.) | 105.0 | **477.6** | **−37.4 %** | **20.5** | **89.4** | 158 | 0.0 % | 0 % | **YES** / NO |
| **5** | **Axial OML bare tape** ($1\ \mathrm{m} \times 5\ \mathrm{mm} \times 40\ \mu\mathrm{m}$, edge-on, NO Lorentz boost) | 162.1 | **927.1** | **+20.5 %** | 49.4 | 271.8 | 263 | 4.5 % | 0 % | **NO (drag trap!)** |
| **6** | **Nadir broadside round wire** ($5\ \mathrm{m} \times 100\ \mu\mathrm{m}$, $4\times$ FEA) | 197.6 | **1254.8** | **+63.1 %** | 141.3 | 309.5 | 394 | 19.4 % | 22.9 % | **NO (drag trap!)** |
| **7** | **Nadir edge-on bare tape** ($2\ \mathrm{m} \times 5\ \mathrm{mm} \times 40\ \mu\mathrm{m}$, $4\times$ FEA — hybrid EDT) | 233.9 | **585.0** | **−24.0 %** | **29.0** | 302.4 | 120 | 1.2 % | **43.3 %** | Near / NO |
| **8** | **Combined: Conductive wings + $\sigma_t=0.75$ + 2 m nadir edge-on tape + $4\times$ FEA** | 200.8 | **478.5** | **−37.8 %** | **16.4** | 133.5 | 108 | 0.1 % | **38.3 %** | **YES** / NO |
| **9** | **Plasma-aware orbit scheduling** (software-only, added to any row above) | unchanged | **−2.6 % (2024) / −8.7 % (2019)** | — | **−10–15 %** | **−55 to −88 %** | lower | **0 %** | — | Zero hardware cost |

*Note on `slender_can` (450 km, 2024 full-year sweep):* Baseline `85.6 mW` ($\varphi_{50} = 38.7\ \mathrm{V}$, $\varphi_{99} = 113.3\ \mathrm{V}$) drops to `66.6 mW` (−22 %, $\varphi_{50} = 18.5\ \mathrm{V}$) at $2\times \beta A$, `65.3 mW` (−24 %, $\varphi_{50} = 17.5\ \mathrm{V}$) at $\alpha + 0.15$, and `59.1 mW` (−31 %, $\varphi_{50} = 7.5\ \mathrm{V}$) combined. At 400 km 2019 (solar minimum), plasma-aware orbit scheduling alone drops `slender_can` $\varphi_{99}$ from **`302.8 V` to `35.5 V` (−88.3 %)** and mean power by **−9.4 %** with only `1.36 m` max altitude dip.

---

## 3. Deep Research Findings & State-of-the-Art Ideas by Track

### 3.1 Critical Discovery #1 — Magnetic Orientation Hazard of Horizontal Equatorial Wings, and Two Zero/Low-Drag Fixes (Track B)

**The Blind Spot in Current 3D Modeling.** The repository's exploratory 3D script ([`spacecraft/collection/wings_3d/wing_collection.py`](../spacecraft/collection/wings_3d/wing_collection.py)) is electrostatic ($B = 0$). However, on the nominal near-equatorial orbit (`0.5°`), $\mathbf{B}_0 \approx 30\ \mu\mathrm{T}$ points **Northward—parallel to the wingspan ($\pm x$) and grazing the flat wing faces ($\hat{\mathbf{n}} \perp \mathbf{B}_0$)**.

- For the $10\ \mathrm{mm}$ cylinder ($R = 5\ \mathrm{mm}$), $R / r_{ge} = 5 / 26.8 = 0.19 \ll 1$: the cylinder is unmagnetized, which is why the compact-can 3D magnetized check (`magnetized_transverse`) saw only $\Delta\varphi = +2.6\ \mathrm{V}$.
- For the **$60\ \mathrm{cm}^2$ wings** ($76.7\ \mathrm{mm}$ tip-to-tip span, equivalent disk radius $R_d = 43.7\ \mathrm{mm}$), **$\beta \equiv R_d / r_{ge} = 1.63 > 1$** ($R_d / r_{ge} \approx 1.0\text{–}2.1$ across LEO $T_e$, up to $3.5$ in polar $50\ \mu\mathrm{T}$ fields)!
- **Usoltceva et al. (2018)** (*Phys. Plasmas* 25, 063518, DOI `10.1063/1.5028267`) proved analytically and experimentally that a magnetized collector's effective baseline area transitions from geometric area $S_{\mathrm{geom}}$ to magnetic flux-tube projected area $S_\perp$ as:
  $$S_{\mathrm{eff}}^e = S_{\mathrm{geom}} e^{-\beta^2/2} + S_\perp\left(1 - e^{-\beta^2/2}\right)$$
  At $\beta = 1.63$, orienting a flat wing **parallel to $\mathbf{B}_0$** ($S_\perp \approx 0$) suppresses baseline collection by **$e^{-\beta^2/2} = 0.264$ (a $3.8\times$ penalty!)** relative to a plate perpendicular to $\mathbf{B}_0$ ($\hat{\mathbf{n}} \parallel \mathbf{B}_0$).
- At high positive bias ($\phi = 4\text{–}100\ \mathrm{V}$), **Parker & Murphy (1967)** (*JGR* 72, 1631, DOI `10.1029/JZ072i005p01631`), **Rubinstein & Laframboise (1982, 1983)** (*Phys. Fluids* 25, 1174; 26, 3624), and **3D magnetized plate/solar-array PIC studies** (Darian et al. 2017; Marchand 2017; Brask et al. 2024b) confirm that a plate parallel to $\mathbf{B}_0$ suffers magnetic insulation across its broad interior (a **$2\text{–}5\times$ reduction** vs. plane $\perp \mathbf{B}_0$), because finite Child–Langmuir sheath thickness $s_{CL}$ in dense plasma is smaller than the Hull cross-field excursion $d_H = \sqrt{2 m_e \phi/(e B^2)}$.
- Conversely, a **$60\ \mathrm{cm}^2$ flat plate oriented PERPENDICULAR to $\mathbf{B}_0$** ($\hat{\mathbf{n}} \parallel \mathbf{B}_0$, $\Phi_0 = e B^2 R_d^2 / (8 m_e) = 0.0378\ \mathrm{V}$ at $30\ \mu\mathrm{T}$) has a Parker–Murphy upper bound of **$I_{\mathrm{PM}} = 2.58\ \mathrm{mA}$ at $+7\ \mathrm{V}$** and **$3.57\ \mathrm{mA}$ at $+14\ \mathrm{V}$** (at anchor plasma). Even taking $60\%$ of PM per **Sonmor & Laframboise (1991)** (*Phys. Fluids B* 3, 2472), that is **$1.55\text{–}2.14\ \mathrm{mA}$** ($3.7\times$ the bare can!).

**Three Concrete Fixes for Magnetic Orientation (Equatorial Orbit):**
1. **Idea A1 — Thin Bare-Metal Ventral (Nadir) Collector Fin (Best Overall Magnetic + Aerodynamic + Attitude Fix):**
   - Keep the horizontal $60\ \mathrm{cm}^2$ solar wings flat for maximum equatorial sun (`0.305` sun factor) and add a razor-thin bare-metal **ventral (nadir) fin** along the bottom centerline ($y < 0$, plane in $y\text{–}z$, **100% perpendicular to $\mathbf{B}_0$**, edge-on to ram flow $+z$):
   - Example: **`H = 20 mm × L = 90 mm × t = 0.10 mm`** ($36\ \mathrm{cm}^2$ two-sided bare TiN-coated foil, `< 0.5 g`):
     - Added drag: $\Delta S_{\mathrm{ref}} = 1.13\ \mathrm{cm}^2$ (`+19.9 %` at $\sigma_t = 0.90$; only `0.94 cm²` at $\sigma_t = 0.75$).
     - Magnetic flux-tube collection (anchor plasma, $0.6 \times I_{\mathrm{PM}}$): **`0.82 mA` at $+7\ \mathrm{V}$**, **`1.15 mA` at $+14\ \mathrm{V}$** — giving **`1.02 mA/cm²` of drag area**, which is **$8.8\times$ the baseline `can_10x90_winged`** (easily clearing the $3.32\times$ breakeven threshold by $2.6\times$!).
     - **Triple bonus:** (i) sits clear of any sunward dielectric wing coverglass; (ii) provides passive **yaw weathervane stability** (matching horizontal wings' pitch stability); (iii) extends **nadir**, giving favorable prograde Lorentz force sign instead of zenith retrograde drag!
2. **Idea A2 — Moderate Roll Cant (`20°–30°`) of Conductive Wings (ZERO Added Drag, ZERO Added Mass):**
   - Rolling the flat conductive wings by $20^\circ\text{–}30^\circ$ about the velocity axis ($+z$) keeps them 100% edge-on to ram flow while projecting $A_{\perp,\mathbf{B}} = 60\sin\theta = 20.5\text{–}30.0\ \mathrm{cm}^2$ unobstructed to both $\pm\mathbf{B}_0$ flux tubes ($I_{\mathrm{PM}}(14\mathrm{V}) = 2.05\text{–}2.49\ \mathrm{mA}$), at only a $6\text{–}13\%$ cosine reduction in equatorial zenith sun ($\cos 20^\circ = 0.940$; and *avoid* symmetric V-dihedral `\/` where the two inner faces magnetically shadow each other along $\mathbf{B}_0$!).
3. **Idea A3 — Vertical Fin in Dawn–Dusk SSO (Already Flagged in `spacecraft/flights/README.md`):**
   - Yields $2.96\times$ solar supply (`1575 mW` vs `522 mW`) and naturally intercepts horizontal $\mathbf{B}_0$ components over low/mid latitudes (though polar $\mathbf{B}_0$ becomes vertical and polar nightside $n_e$ is thinner, requiring orbit-specific 3D magnetized modeling).

---

### 3.2 Critical Discovery #2 — Surface Architecture: Eliminating Negative-Dielectric Shadowing & Ohmic Loss on the $60\ \mathrm{cm}^2$ Wings (Track D)

**The Two Hidden Traps of Standard ITO Coverglass:**
1. **Negative-dielectric barrier effect:** Uncoated CMG coverglass or bare FR-4 floating at $-0.4$ to $-1\ \mathrm{V}$ abutting the $10\ \mathrm{mm}$ cylinder ($0.67\text{–}6.7\,\lambda_D$) creates an electrostatic saddle point that pinches low-bias electron collection (**Katz et al. 1981**; **Laframboise, Godard & Kamitsuma 1982**; **Mandell et al. 2006**; **Brask et al. 2024a** show guard separation must exceed $6\text{–}8\,\lambda_D$). Deliberate dielectric **snapover** does not activate until **$+100\text{ to }+250\ \mathrm{V}$** (**Stillwell et al. 1985**; **SAMPIE: Hillard & Ferguson 1993**; **PASP Plus: Davis et al. 1998**; **Vayner et al. 2004**)—useless at $+4\text{–}30\ \mathrm{V}$ and an arcing hazard at high bias.
2. **Standard ESD ITO fails at mA active collection:** Space static-dissipative ITO (Excelitas CMG-ITO `< 5 kΩ/□`, NASA ECSA `≤ 30 kΩ/□`) is built for $\text{nA/cm}^2$ ESD bleed. Collecting $1.5\ \mathrm{mA}$ per wing ($\sim 1\text{–}2$ squares) drops **$\Delta V \approx 3.8\text{–}22.5\ \mathrm{V}$** laterally (doubling under LEO AO/UV per MISSE-9 2024)—crippling low-$\varphi$ operation! Conversely, thick low-$R_s$ ITO ($\sim 100\ \mathrm{nm}$, $10\text{–}30\ \Omega/\square$) or FTO suffers **10–15 % optical transmittance loss** plus severe NIR free-carrier absorption.

**Idea B1 — Hybrid Ultra-Thin ITO + Flush Au-Capped Metal Micro-Mesh on CMG-AR (State-of-the-Art Solar Collector Front):**
- Deposit **15–20 nm ultra-smooth ITO** ($R_s \approx 1\text{–}5\ \mathrm{k}\Omega/\square$, $R_q < 2\ \mathrm{nm}$, optical penalty only ~2–2.5 % vs. CMG-AR, proton-stable to +1.8 % $R_s$ over 100 yr LEO eq. per **Ungeheuer et al. 2025**, *Appl. Sci.* 15, 754, DOI `10.3390/app15020754`) paired with a **flush Au-capped Cr/Ti micro-grid** ($5\text{–}10\ \mu\mathrm{m}$ lines at $0.5\text{–}1.0\ \mathrm{mm}$ pitch $< \lambda_D$, $< 1.5\%$ optical shadow, $R_s < 0.5\text{–}2\ \Omega/\square$ per **Muzzillo et al. 2020**, **Sissoko et al. 2023**).
- **Performance:** Carries $3\ \mathrm{mA}$ with **$< 10\ \mathrm{mV}$ ohmic drop**; grid pitch $< \lambda_D$ merges positive sheaths across every cell from $\phi = +4\ \mathrm{V}$ ("pre-snapped-over", matching SAMPIE flight lessons); preserves **~93–94 % net transmittance** with zero NIR free-carrier loss; completely removes negative-dielectric shadowing.
- **Arc-Free PV Isolation (ECSS-E-ST-20-06C / NASA-HDBK-4006A / ECSA):** Standard **50–100 $\mu$m DC 93-500 silicone** adhesive (14.8–19 kV/mm ASTM D149) provides **740–1,900 V** breakdown margin beneath the 100 $\mu$m CMG glass (plus overhanging edges + silicone/Kapton sidewall grouting). Tie the front micro-grid directly to the collector bus via front-surface **NuSil CV-2646** Ag-silicone tabs ($< 10\ \Omega$; **omit** the standard NASA-HDBK-4002B $100\ \mathrm{k}\Omega$ passive bleed resistor!).
- **Reject bare Ag nanowires and bare graphene/CNT coverglasses:** Bare AgNW oxidizes rapidly to insulating $\text{Ag}_2\text{O}$ in 4.5 eV LEO atomic oxygen (and hermetic oxide encapsulation blocks electron collection); monolayer graphene erodes to $\text{CO}/\text{CO}_2$ ($E_y \sim 7\times 10^{-25}\text{–}10^{-24}\ \mathrm{cm}^3/\text{atom}$).

**Idea B2 — Mirror-Smooth PVD TiN on Cylinder & Wing Backsides (Low Elastic Backscatter + Realistic VLEO Drag Reduction):**
- **High-$\varphi$ & Low-$\varphi$ Backscattering Physics:** Inside a positive sheath ($+\varphi = 4\text{–}300\ \mathrm{V}$), low-energy true secondaries ($2\text{–}10\ \mathrm{eV}$) and inelastically backscattered electrons ($\Delta E > kT_e$) are **electrostatically recaptured**. *Only* **elastically reflected electrons ($\eta_{\mathrm{el}}$)** escape to infinity and degrade net collection efficiency by $(1 - \eta_{\mathrm{el}})$!
  - At dayside low bias ($4\text{–}20\ \mathrm{V}$), **Cimino et al. (2004)** (*PRL* 93, 014801) proved $\eta_{\mathrm{el}}$ peaks at **20–40 %** on technical metals.
  - At nightside high bias ($100\text{–}300\ \mathrm{V}$), conditioned **PVD TiN** holds $\eta_{\mathrm{el}} \approx 5\%$ vs. high-$Z$ gold's $\sim 8\text{–}15\%$ (**Furman & Pivi 2002**; **El Gomati et al. 2008**; **Cazaux 2012**), with zero volatile AO erosion and multi-year LEO flight heritage on **Swarm** and **DEMETER** (**Lebreton et al. 2006**; **Knudsen et al. 2017**; **Catapano et al. 2022**).
- **VLEO Grazing-Drag Synergy (81 % of `can_10x90_winged` drag!):**
  - **Xu et al. (2025)** (*CEAS Space J.*, DOI `10.1007/s12567-025-00628-5`) directly tested hyperthermal O-atom scattering on real spacecraft surfaces and proved that **rough FR-4 PCB and Alodine Al** suffer multi-bounce trapping and reactive loss ($\sigma_t \to 0.95\text{–}1.0$, worst drag), whereas **nanometer-smooth coverglass and smooth coatings** preserve impulsive scattering and lower accommodation.
  - **Honest engineering bound (Moe & Moe 2005; Pilinski et al. 2010; SOAR flight mission: Crisp et al. 2021, 2022):** Chemisorbed atomic oxygen prevents long-duration AO-immune conductive surfaces from sustaining $\sigma_t \le 0.5$ at 400–550 km; realistic mirror-smooth ($R_q < 2\ \mathrm{nm}$) **TiN, sputtered Au, and smooth CMG-ITO** achieve **$\sigma_t \approx 0.70\text{–}0.85$** (a defensible **10–25 % drag cut** over rough FR-4/Al, translating to `−13.5 %` total drag and **`−18 %` extra beam power savings** on `can_10x90_winged`!).
  - **Explicitly avoid:** bare FR-4 wing backs, bare/Alodine Al (insulating $\text{Al}_2\text{O}_3$ + high $\sigma_t$), DAG-213 (binder erodes in AO), thin a-C (erodes at $4.15\times 10^{-25}\ \mathrm{cm}^3/\text{atom}$ per MISSE-2 PEACE), and laser-textured low-SEY surfaces (destroy grazing specularity, forcing $\sigma_t \to 1.0$).

---

### 3.3 Critical Discovery #3 — Sub-Debye Bare Tapes, Meshes, Multi-Wire Arrays & High-$\alpha$ 3D Collectors (Track A)

**Exact OML Limits & Conformal Equivalence (Sanmartín & Estes 1999; Estes & Sanmartín 2000; Sanmartín et al. 2008; Chiabó et al. 2021):**
- Cylindrical OML current scales with **perimeter** $p$, while OML validity scales with **conformal equivalent radius** $R_{\mathrm{eq}} \le R_{\max}(\chi, T_i/T_e) \sim 1\text{–}2\,\lambda_D$:
  - Round wire: $R_{\mathrm{eq}} = R$, $p = 2\pi R$.
  - Thin flat tape of width $w$: **$R_{\mathrm{eq}} = w/4 \implies w_{\max} = 4 R_{\max}$** ($\sim 6\text{–}20\ \mathrm{mm}$ in LEO; chamber-validated in mesosonic flow up to **$w \approx 11\,\lambda_D$** by **Gilchrist et al. 2002**, *IEEE TPS* 30, 2023!). A flat tape at its OML limit has **$4/\pi = 1.273\times$ larger perimeter** than the widest OML round wire, and **stays unmagnetized** whenever $w \ll r_{ge} \approx 27\ \mathrm{mm}$—bypassing Parker–Murphy completely!
  - **Edge-on tape vs. round wire drag:** An edge-on $5\ \mathrm{mm} \times 40\ \mu\mathrm{m}$ tape provides **$9.1\times$ higher perimeter per unit drag area** than a broadside round wire (even with diffuse grazing friction $\sigma_t = 0.9$).
  - **Caveat (The Breakeven Trap from §1.1):** Adding a pure *axial* $1\ \mathrm{m} \times 5\ \mathrm{mm}$ bare tape (no Lorentz boost) lowers $\varphi_{50}$ from `104 V` to `49 V`, yet **increases** `can_10x90_winged` 450 km 2024 power from `769 mW` to `927 mW` (+20.5 %) because its $+54\%$ added grazing drag outpaces its $\alpha = 0.5$ collection gain at high $\varphi$. Edge-on bare tapes only beat zero-drag conductive wings when **deployed nadir for Lorentz boost** (§3.4) or on **nightside/high-drag cases** where the wings alone are magnetically choked!

**Finite-Length 3D High-$\alpha$ Tips & Separated Multi-Element Arrays:**
- **Laframboise & Parker (1973)** (*Phys. Fluids* 16, 629) proved exact spherical OML ($\alpha = 1.0$) holds for arbitrary convex 3D shapes with $R \ll \lambda_D$ up to prolate axis ratio $a/b \le 1.653$ and oblate ratio $a/b \le 2.537$. At $\chi = 133$, unmagnetized spherical OML gives **$13.1\times$ higher $I/S_{\mathrm{ref}}$** than an infinite normal cylinder!
- **Hoskinson & Hershkowitz (2006)**, **Marholm & Marchand (2020)**, **Guthrie et al. (2021)**, and **Liu et al. (2023)** showed finite cylinders of length $L = 10\text{–}30\,\lambda_D$ boost $\alpha$ from $0.50$ to **$0.62\text{–}0.75$** via end effects (matching this repo's measured $\alpha = 0.704\text{–}0.773$ on `Ø10 × 30.5 mm`!).
- **Two Severe Physical Ceilings on Multi-Tip / Comb / Whisker Arrays:**
  1. **Sheath cannibalization:** **Sanmartín & Estes (2001)** (*Phys. Plasmas* 8, 4234) and **Kjølerbakken et al. (2021)** proved spacing must exceed $d \gtrsim 2 r_s$ ($20\text{–}40\,\lambda_D$ at high bias, not merely $2\,\lambda_D$!) for independent collection, and **Brask et al. (2024a)** (*J. Plasma Phys.* 90, DOI `10.1017/S0022377823001411`) proved standoff from the spacecraft body must exceed **$6\text{–}8\,\lambda_D$** ($12\text{–}120\ \mathrm{mm}$). The drag of long standoff booms erases the tip gain unless the boom itself collects efficiently (i.e., an edge-on tape/fin).
  2. **Magnetic ceiling:** **Parker & Murphy (1967)** and **Brask et al. (2024b)** (*Phys. Plasmas* 31, 023506, DOI `10.1063/5.0177775`) show spherical $\Phi^{1.0}$ scaling collapses toward $\Phi^{0.5}$ once $R$ grows beyond a few mm at $B = 30\ \mu\mathrm{T}$ (a $24\ \mathrm{mm}$ sphere loses $6.3\times$ vs. unmagnetized OML at $20\ \mathrm{V}$).

**Open Wire-Mesh / Grid Spheres, Slotted Tapes & Fractal Lattices:**
- **Hollow Grid-Spheres (Stone & Moore 2004 [AIAA 2004-1505]; Khazanov, Krivorutsky & Sheldon 2005 [*JGR* 110, A12304, DOI `10.1029/2005JA011100`]):** Optimal optical transparency $T = 80\text{–}90\%$ achieves **$2.4\text{–}2.8\times$ lower mass**, but **only $1.2\text{–}1.4\times$ lower drag per collected amp** than a solid sphere—NOT $5\text{–}10\times$! Two penalties limit it: (i) neutral atoms traverse *both* front and back hemispheres ($\sim 2s$ projected drag), and (ii) in collisionless LEO plasma, electrons entering an equipotential hollow cage ballistically exit the far side ($P_{1\text{-transit}} \approx 2s$) unless trapped onto multi-pass orbits (**Rider 1995**; **Emmert & Santarius 2010**; **Stenzel et al. 2011**). Whether cm-scale ($R_g \sim 1\text{–}3\ \mathrm{cm}$) sparse wire cages achieve multi-pass trapping via discrete-wire angular scattering + geomagnetic deflection is an **untested 3D PIC gap**.
- **Slotted / Perforated / Braided Tapes (Gilchrist et al. 2002; Choinière et al. 2005; Ikeda et al. 2007 [IEPC-2007-280]; Kawamoto et al. 2009):** Splitting solid conductor area into spaced filaments increases perimeter $p$ per unit mass and frontal drag; **longitudinally slotted** edge-on extensions outperform holed tapes parallel to flow, while **holed/porous** tapes win transverse to flow.
- **3D Fractal / Micro-Truss Lattices:** Zero primary plasma-collection literature exists; by Faraday/sheath screening, interior struts inside an outer envelope collect zero extra outer flux while catching neutral atoms—strictly degrading $I/S_{\mathrm{ref}}$.

---

### 3.4 Critical Discovery #4 — Hybrid Lorentz-Force Coupling & Nadir Edge-On Bare Tape (Track B)

In prograde (eastward) equatorial LEO ($\mathbf{v} = +v_{\mathrm{orb}}\hat{\mathbf{E}}$, $\mathbf{B} = +B_\perp \hat{\mathbf{N}}$), the motional electric field is $\mathbf{E}_m = \mathbf{v}_{\mathrm{orb}} \times \mathbf{B} = +0.228\ \mathrm{V/m}\,\hat{\mathbf{U}}$ (**pointing ZENITH**).

- **Exact Sign Rule & Design Hazard (**Sanmartín et al. 1993; Cosmo & Lorenzini 1997; Bell, Gilchrist, McTernan & Bilén 2017 [*JSR* 54, 55, DOI `10.2514/1.A33629`]; Sánchez-Arriaga, Lorenzini & Bilén 2024 [*Acta Astronaut.* 225, 158]**):**
  - **Zenith collector / Nadir emitter:** Electrons flow down $\implies$ conventional current $\mathbf{I}$ flows **UP ($+\hat{\mathbf{U}}$)** $\implies \mathbf{F}_L = \mathbf{I}L \times \mathbf{B}$ is **WESTWARD (RETROGRADE DRAG!)**.
  - **Nadir collector / Zenith emitter:** Electrons flow up $\implies$ conventional current $\mathbf{I}$ flows **DOWN ($-\hat{\mathbf{U}}$)** $\implies \mathbf{F}_L = \mathbf{I}L \times \mathbf{B}$ is **EASTWARD (PROGRADE THRUST BOOST!)**, with only a tiny $E_m L = 0.228\ \mathrm{V/m}$ tip-bias deduction!
- **Startling Crossover Scale ($L_{\mathrm{cross}} = r_{g,\mathrm{beam}}$):**
  Since $F_{\mathrm{beam}} = I \sqrt{2 m_e e V_b}/e = I\,r_{g,\mathrm{beam}}\,B_\perp$ and $F_L = I L_{\mathrm{eff}} B_\perp$:
  - At $V_b = 30\ \mathrm{V}$ ($B_0 = 30\ \mu\mathrm{T}$): **$L_{\mathrm{cross}} = 0.62\ \mathrm{m}$**!
  - At $V_b = 100\ \mathrm{V}$: **$L_{\mathrm{cross}} = 1.12\ \mathrm{m}$** (`0.96 m` at $35\ \mu\mathrm{T}$)!
  - **Warning:** Mounting a $1\ \mathrm{m}$ **zenith** collector boom cancels **100 % of a 100 V electron thruster**! Even on a $90\ \mathrm{mm}$ body, vertical current asymmetry creates $\pm 8\text{–}15\%$ thrust shift at low voltage.
- **Idea C1 — Hybrid Nadir Edge-On Bare Tape (`1–2 m × 5 mm × 25–40 µm`) + Higher-Current FEA Emitter:**
  - When paired with a **$4\times$ FEA emitter** (e.g., **TU Dresden planar/radial CNT FEA**, **Peiffer, Nerger & Tajmar 2025** [38th IVNC] & **Hentsch & Tajmar 2025** [*J. Electric Propulsion*], demonstrating $>2\ \mathrm{mA/W}$ and $4\text{–}15\ \mathrm{mA}$ continuous in compact CubeSat form factor, overcoming `OPTIMIZATION_LEVERS.md` lever #1), a $2\ \mathrm{m}$ nadir edge-on tape provides **38–43 % of total thrust via free prograde Lorentz force**, cuts $\varphi_{50}$ from **`104.1 V` → `16.4–29.0 V` (−72 to −84 %)**, drops $V_{50}$ from `364 V` to `108–120 V`, and cuts beam power to **`478.5 mW`** (with conductive wings + smooth $\sigma_t = 0.75$) while breaking the nightside Parker–Murphy bottleneck via unmagnetized OML collection!
  - *Critical engineering caveat:* Requires attitude control / gravity-gradient alignment keeping the tape edge-on to $\mathbf{v}_{\mathrm{orb}}$ within a few degrees, and works best in equatorial/mid-inclination orbits ($i \lesssim 55^\circ$).

---

### 3.5 Critical Discovery #5 — Flowing Mesothermal Plasma & Ram Placement (Track B)

- At $\varphi > E_{\mathrm{ram}}(\mathrm{O}^+)/e \approx 4.8\ \mathrm{V}$, incoming $\mathrm{O}^+$ ions reflect upstream, forming a ram-side ion density caustic ($n_i/n_\infty \approx 2.5\text{–}3.6$) and a downstream wake extending $15\text{–}30\,\lambda_D$ (**Onishi et al. 2001/2002**; **Sánchez-Arriaga & Pastor-Moreno 2014** [*Phys. Plasmas* 21, 073504, DOI `10.1063/1.4889732`]; **Darian et al. 2017**; **Jao et al. 2022**).
- While total electron current to an isolated thin cylinder stays close to stationary OML ($I/I_{\mathrm{OML}} \approx 1$, because front-side trapped electrons neutralize reflected ions per Sánchez-Arriaga & Pastor-Moreno 2014), **wake-side vs. ram-side placement** of biased surfaces on a spacecraft body suffers a **10–50 % wake penalty** ($I_{e,\mathrm{wake}}/I_{e,\mathrm{ram}} \approx 0.5\text{–}0.9$, strongest at low bias $5\text{–}15\ \mathrm{V}$ and dense plasma $\lambda_D = 1.5\text{–}3\ \mathrm{mm}$; **Samir & Stone**; **Choinière 2004**).
- **Idea D1 — Forward / Ram-Biased Collector Placement:** Keep bare collector surfaces and any ventral fin or wingtip collector **forward / unobstructed by the ram wake** (avoid placing collecting patches exclusively behind trailing bulkheads or inside the aft beam-gun recess). Note also that **TSS-1R's 2–3× super-Parker–Murphy turbulence** (**Thompson et al. 1998**; **Cooke & Katz 1998**; **Papadopoulos et al. 1998**; **Singh & Leung 1998**) is **transit-time starved** on a cm-scale craft ($\tau_{\mathrm{transit}} \approx 13\ \mu\mathrm{s} \ll T_{LH} \approx 150\ \mu\mathrm{s}$) and must **not** be budgeted passively.

---

### 3.6 Critical Discovery #6 — Orbit-Phase / Plasma-Density-Aware Thrust Scheduling (Track C + Repo Sweep)

- **Primary Literature:** **Sharifi & Sánchez-Arriaga (2024)** (*Acta Astronautica* 222, DOI `10.1016/j.actaastro.2024.04.039`) and **Simon-Aznar, Vatankhahghadim & Sánchez-Arriaga (2025)** (*J. Guid. Control Dyn.*, DOI `10.2514/1.G008544`) proved density-threshold and orbital duty-cycle scheduling ($D_{\mathrm{orb}} \approx 25\text{–}50\%$) for short EDTs across day/night F-region gradients.
- **Exact Analytical Optimum for This Thruster:** Minimizing $\int P_{\mathrm{opt}}(T)\,dt$ over an orbit subject to fixed total impulse $\int T\,dt = \int F_{\mathrm{drag}}\,dt$ yields:
  $$T_{\mathrm{opt}}(t) \propto n_e(t)\,T_e(t)^{1/2 - \alpha} \qquad (\text{when gun ceiling does not bind})$$
  or, in general (including the Child–Langmuir gun ceiling $I \le K V^{1.5}$ and $V \ge 30\ \mathrm{V}$), equalizing exact numerical marginal power **$\partial P / \partial T = \lambda$** across each orbit.
- **Idea E1 — Zero-Hardware Plasma-Aware Throttle Law (Measured on Repo Orbits):**
  - On **2019 solar-minimum orbits** (where nightside $n_e$ troughs drive $\varphi_{99} \approx 296\text{–}303\ \mathrm{V}$!), shifting thrust out of nightside troughs into dayside F-region / EIA peaks:
    - Slashes `slender_can` 400 km $\varphi_{99}$ from **`302.8 V` → `35.5 V` (−88.3 %)** and mean beam power by **−9.4 %** (max altitude dip only `1.36 m`)!
    - Slashes `can_10x90_winged` 450 km $\varphi_{99}$ from **`296.5 V` → `56.6 V` (−81 %)** and mean beam power by **−7.5 % to −8.8 %**!
  - On **2024 solar-maximum orbits**, exact marginal-cost scheduling cuts `can_10x90_winged` power by `−2.6 %` (modest because 2024 dayside drag already peaks in phase with $n_e$ and hits the single-gun ceiling), while **slashing $\varphi_{99}$ by −55 %** (`295.7 V` → `134.4 V` with wing backsheet; `63.1 V` → `25.2 V` combined) AND firing primarily in **direct sunlight**—drastically reducing eclipse battery mass and cycle depth!
  - **Flight sensing:** Closed-loop throttling on a `< 5 mW` spacecraft-potential / **Twin-Probe Langmuir sensor** (**Leon et al. 2022**, *IEEE TPS* 50, 349; **Leon, Hoegy & Gilchrist 2025**, *JSR*, DOI `10.2514/1.A36004`), throttling down whenever $\varphi > \varphi_{\mathrm{cap}}$ and making up impulse on the sunlit dayside.

---

## 4. Definitively Ruled-Out Dead Ends (Do Not Spend GPU-Hours or Lab Budget)

Primary-source analysis rules out six tempting but physically flawed concepts for a $100\text{–}500\ \mathrm{mW}$, propellantless, 400–550 km LEO thruster:

| Concept | Verdict | Quantitative Primary-Source Proof of Why It Fails |
|---|---|---|
| **1. Fast $\mu$s Pulsed Positive Bias** (trying to exploit transient ion-matrix sheath) | **Strictly Worse** | Sub-$\tau_{pi}$ current spikes are **capacitive displacement current** ($\oint C_{\mathrm{sh}}\,dV/dt\,dt = 0$, zero net charge; **Stenzel et al. 2011**, *Phys. Plasmas* 18, 062112; **Lobbia & Gallimore 2010**; **Nuwal et al. 2022**, *Phys. Plasmas* 29, 112105). At fixed average thrust $\bar{F}$, pulsing at duty cycle $D$ multiplies charging power by **$D^{-1/\alpha}$** ($4\times$ worse at $D=0.5, \alpha=0.5$) plus $f_{\mathrm{rep}} C_{\mathrm{sh}} \varphi^2$ switching loss. Moreover, orbital motion ($7.6\ \mathrm{km/s}$) already refreshes magnetic flux tubes every $1.3\text{–}13\ \mu\mathrm{s}$ (preventing the stationary-chamber depletion seen by Urrutia & Stenzel 1986). |
| **2. RF / AC / Wave-Assisted Collection** (MHz / ECR / UHR modulation) | **Power-Negative ($>20\times$ worse than DC)** | Best reported linear efficiency (**Choinière, Gilchrist & Bilén 2001**, AIAA-2001-3339; **Choinière 2004**) is only **$\sim 9\%/(\mathrm{W}\cdot\mathrm{m})$** at $75\text{–}90\ \mathrm{MHz}$ ($\approx 0.3\text{–}3\ \mathrm{mA/W}$ on our craft). Spending $100\ \mathrm{mW}$ directly on DC bias yields $>20\times$ more $\Delta I$. Zero net-system-power demonstrations exist in 2001–2026; strong RF sheaths also expel plasma via ponderomotive forces. |
| **3. Propellantless Ambient-Gas Ionization / BPD / ABEP Contactor** | **Physically Impossible at 400–550 km** | Ambient neutral density ($n_n \sim 10^{13}\text{–}10^{15}\ \mathrm{m}^{-3}$) is **$3\text{–}7$ orders of magnitude below** Paschen/BPD breakdown thresholds (**Szuszczewicz et al. 1982**; **Cooke & Katz 1988**). Electron-impact ionization mean free path is $\lambda_{\mathrm{ion}} \sim 70\text{–}7{,}000\ \mathrm{km}$; ABEP intakes fail above $250\text{–}330\ \mathrm{km}$ (**Andreussi et al. 2022**). |
| **4. Low-Work-Function / Thermionic / Photo-Emitting Collector Coatings** | **Wrong Polarity** | $\text{C}_{12}\text{A}_7:\text{e}^-$ ($W \approx 2.4\ \mathrm{eV}$; **Williams et al. 2012**; **Sánchez-Arriaga & Chen 2018**; **Toledo et al. 2023**) and UV photoemission emit electrons—solving the *cathode*, not the *anode*. On a $+4$ to $+300\ \mathrm{V}$ collector, $1\text{–}3\ \mathrm{eV}$ emitted electrons are electrostatically trapped back onto the surface (and any escape would raise $+\varphi$!). |
| **5. Multi-Potential / Segmented DC Biasing of a Fixed Collector Area** | **No Power Saving** (isolation utility only) | Total power is $P_{\mathrm{tot}} = I_{\mathrm{esc}}|\varphi_c| + \sum_k I_k \varphi_k$. By convexity of $I_k \varphi_k \propto I_k^{1+1/\alpha}$ ($\alpha \le 1$), holding all available collector area at one **uniform equipotential** strictly minimizes total collection power. Biasing an isolated coupon higher only shifts voltage off the chassis (useful for avionics/optics protection, not bus-power savings; **Tajmar & Sánchez-Arriaga 2021**; **del-Pino-Jiménez & Sánchez-Arriaga 2024**). |
| **6. Bare AgNW, Monolayer Graphene, DAG-213, Thin a-C, Bare Al, or Laser-Textured Low-SEY Coatings** | **Material / Drag Failure in LEO** | AgNW oxidizes to insulating $\text{Ag}_2\text{O}$; graphene/DAG-213/thin a-C erode in 4.5 eV AO (**MISSE-2 PEACE**); bare Al grows insulating $\text{Al}_2\text{O}_3$; laser-textured low-SEY cavities trap hyperthermal O atoms forcing $\sigma_t \to 1.0$ (**Xu et al. 2025**). |

---

## 5. Recommended Action Plan: Highest-Value Next PIC & Model Experiments

Ordered by information gain per GPU-hour and direct ability to flip the `can_10x90_winged` 450 km solar-max mission verdict from **FAIL (`769 mW`)** to **PASS (`< 425–545 mW`)**:

1. **Immediate PIC Priority #1 — Add $B_x = 30\ \mu\mathrm{T}$ (along wingspan) to [`spacecraft/collection/wings_3d/wing_collection.py`](../spacecraft/collection/wings_3d/wing_collection.py) and Run a 4-Way Matched Cohort at $+7\ \mathrm{V}$ and $+14\ \mathrm{V}$:**
   - **Arm 0 (Control):** `can` + `insulated` horizontal wings ($B_x = 0$ vs. $B_x = 30\ \mu\mathrm{T}$) — directly measures both negative-dielectric shadowing and magnetic suppression.
   - **Arm 1 (Zero-Drag Conductive Horizontal Wings):** `bare` backsheet + conductive front (representing hybrid 15 nm ITO / Au micro-grid) at $B_x = 0$ vs. **$B_x = 30\ \mu\mathrm{T}$** — directly tests Track B's prediction that parallel-to-$\mathbf{B}_0$ horizontal wings lose $2\text{–}4\times$ collection when $B_x$ turns on!
   - **Arm 2 (Zero-Drag $25^\circ\text{–}30^\circ$ Rolled Conductive Wings at $B_x = 30\ \mu\mathrm{T}$):** Tests whether rolling the existing wings breaks magnetic insulation with zero added drag.
   - **Arm 3 (Horizontal Solar Wings + `20 × 90 × 0.1 mm` Ventral Nadir Bare Fin at $B_x = 30\ \mu\mathrm{T}$):** Directly measures flux-tube-perpendicular fin collection against the `+19.9 %` drag penalty (pre-registered prediction: $> 0.8\ \mathrm{mA}$ at $+7\ \mathrm{V}$, clearing the $3.32\times$ breakeven easily).
   - *Numerical check:* Use realistic wing thickness/rim exclusion, and add a follow-up check in **450 km nightside plasma** ($n_e = 5.9\times 10^{11}\ \mathrm{m}^{-3}$, $\lambda_D = 3.1\ \mathrm{mm}$) and **mesothermal O⁺ ram flow** (at true ion Mach number $M_i \approx 7$, not reduced-mass drift!).
2. **Immediate Model Priority #2 — Add Exact Marginal-Cost ($\partial P / \partial T = \lambda$) Orbit Scheduling & Surface-$\sigma_t$ Sensitivity to [`model/simple_model.py`](../model/simple_model.py) / [`can_10x90_power.py`](../spacecraft/flights/scripts/can_10x90_power.py):**
   - Incorporate realistic smooth-surface $\sigma_t = 0.75$ (mirror-smooth TiN/CMG vs. $0.90$ rough baseline) and exact per-orbit marginal-power scheduling with a finite battery model (showing both the $\varphi_{99}$ collapse and eclipse battery savings).
3. **Medium-Term Hardware / System Priority #3 — Couple Higher-Current CNT FEA Emitter ($4\times K_{\mathrm{EMIT}}$) with Nadir Edge-On Tape Hybrid Architecture:**
   - Benchmark TU Dresden-class compact CNT FEAs ($>2\ \mathrm{mA/W}$, Peiffer et al. 2025) including gate power in the system-power ledger, and evaluate a `1–2 m` nadir edge-on bare-tape hybrid (`38–43 %` Lorentz thrust share, $\varphi_{50} \approx 16\ \mathrm{V}$) including attitude/gravity-gradient stability.
4. **Exploratory PIC Priority #4 — Cm-Scale Open Wire-Cage Multi-Pass Trapping Check (Genuine Research Gap):**
   - Literature Track A revealed zero 3D magnetized PIC data on whether a cm-scale ($R_g \sim 1.5\text{–}2.5\ \mathrm{cm}$) sparse wire cage ($T = 80\text{–}90\%$) achieves multi-pass electron trapping at $10\text{–}50\ \mathrm{V}$ in $30\ \mu\mathrm{T}$ LEO plasma. Only pursue after Priorities #1–#3 if an even lighter passive collector is needed.

---

## 6. Key Primary-Source References

### Passive Sub-Debye, OML, Mesh, Multi-Wire & 3D Finite-Length Geometries
1. **Laframboise, J. G., & Parker, L. W. (1973).** Probe design for orbit-limited current collection. *Phys. Fluids*, 16(5), 629–636. DOI: `10.1063/1.1694398`
2. **Sanmartín, J. R., Martínez-Sánchez, M., & Ahedo, E. (1993).** Bare wire anodes for electrodynamic tethers. *J. Propul. Power*, 9(3), 353–360. DOI: `10.2514/3.23629`
3. **Sanmartín, J. R., & Estes, R. D. (1999).** The orbital-motion-limited regime of cylindrical Langmuir probes. *Phys. Plasmas*, 6(1), 395–405. DOI: `10.1063/1.873293`
4. **Estes, R. D., & Sanmartín, J. R. (2000).** Cylindrical Langmuir probes beyond the orbital-motion-limited regime. *Phys. Plasmas*, 7(10), 4320–4325. DOI: `10.1063/1.1288400`
5. **Sanmartín, J. R., & Estes, R. D. (2001).** Interference of parallel cylindrical Langmuir probes. *Phys. Plasmas*, 8(9), 4234–4239. DOI: `10.1063/1.1390332`
6. **Gilchrist, B. E., Bilén, S. G., Choinière, É., Gallimore, A. D., & Smith, T. B. (2002).** Analysis of chamber simulations of long collecting probes in high-speed dense plasmas. *IEEE Trans. Plasma Sci.*, 30(5), 2023–2034. DOI: `10.1109/TPS.2002.807538`
7. **Stone, N. H., & Moore, J. D. (2004).** Grid-sphere electron collectors for electrodynamic tethers. *AIAA Paper 2004-1505*.
8. **Khazanov, G. V., Krivorutsky, E., & Sheldon, R. B. (2005).** Solid and grid sphere current collection in view of the tethered satellite system TSS 1 and TSS 1R mission results. *JGR Space Physics*, 110, A12304. DOI: `10.1029/2005JA011100`
9. **Hoskinson, A. R., & Hershkowitz, N. (2006).** Effect of finite length on the current–voltage characteristic of a cylindrical Langmuir probe in a multidipole plasma discharge. *Plasma Sources Sci. Technol.*, 15(1), 85–90. DOI: `10.1088/0963-0252/15/1/013`
10. **Ikeda, K., Nakamura, Y., Yamagiwa, Y., Otsu, H., Kawamoto, S., Ohkawa, Y., & Nakajima, K. (2007).** Electron collection characteristics of double-line bare electrodynamic tethers. *IEPC-2007-280*.
11. **Sanmartín, J. R., Choinière, É., Gilchrist, B. E., Ferry, J.-B., & Martínez-Sánchez, M. (2008).** Bare-tether sheath and current: Comparison of asymptotic theory and kinetic simulations in a stationary plasma. *IEEE Trans. Plasma Sci.*, 36(5), 2851–2858. DOI: `10.1109/TPS.2008.2003978`
12. **Emmert, G. A., & Santarius, J. F. (2010).** Atomic and molecular effects on spherically convergent ion flow. *Phys. Plasmas*, 17, 013502 & 013503. DOIs: `10.1063/1.3294344`, `10.1063/1.3294345`
13. **Sánchez-Arriaga, G., Bombardelli, C., & Chen, X. (2015).** Impact of nonideal effects on bare electrodynamic tether performance. *J. Propul. Power*, 31(3), 951–955. DOI: `10.2514/1.B35393`
14. **Marholm, S., & Marchand, R. (2020).** Finite-length effects on cylindrical Langmuir probes. *Phys. Rev. Research*, 2, 023016. DOI: `10.1103/PhysRevResearch.2.023016`
15. **Chiabó, L., Shahsavani, S., & Sánchez-Arriaga, G. (2021).** Kinetic analysis of the plasma sheath around an electron-emitting object with elliptic cross section. *Phys. Rev. E*, 104(5), 055204. DOI: `10.1103/PhysRevE.104.055204`
16. **Guthrie, J., Marchand, R., & Marholm, S. (2021).** Inference of plasma parameters from fixed-bias multi-needle Langmuir probes (m-NLP). *Meas. Sci. Technol.*, 32, 095906. DOI: `10.1088/1361-6501/abf804`
17. **Brask, S. M., Marholm, S., Miloch, W. J., & Marchand, R. (2024a).** Effects of guard and boom on needle Langmuir probes studied with particle-in-cell simulations. *J. Plasma Phys.*, 90(1). DOI: `10.1017/S0022377823001411`
18. **Brask, S. M., Mishra, S. K., Holen, M. M., Miyake, Y., Usui, H., & Miloch, W. J. (2024b).** Electron collection by a positively biased spherical probe in a magnetized plasma. *Phys. Plasmas*, 31, 023506. DOI: `10.1063/5.0177775`

### Magnetized Collection, Flowing Mesothermal Plasma & Lorentz-Force Coupling
19. **Parker, L. W., & Murphy, B. L. (1967).** Potential buildup on an electron-emitting ionospheric satellite. *JGR*, 72(5), 1631–1636. DOI: `10.1029/JZ072i005p01631`
20. **Rubinstein, J., & Laframboise, J. G. (1982, 1983).** Theory of a spherical probe in a collisionless magnetoplasma, *Phys. Fluids* 25(7), 1174, DOI: `10.1063/1.863896`; Axially symmetric probes (spheroids, cylinders, disks), *Phys. Fluids* 26(12), 3624, DOI: `10.1063/1.864123`
21. **Cooke, D. L., & Katz, I. (1988).** Ionization-induced instability in an electron-collecting sheath. *J. Spacecr. Rockets*, 25(2), 132–138.
22. **Sonmor, L. J., & Laframboise, J. G. (1991).** Exact current to a spherical electrode in a collisionless, large-Debye-length magnetoplasma. *Phys. Fluids B*, 3(9), 2472–2490. DOI: `10.1063/1.859619`
23. **Laframboise, J. G., & Sonmor, L. J. (1993).** Current collection by probes and electrodes in space magnetoplasmas: A review. *JGR*, 98(A1), 337–357. DOI: `10.1029/92JA02061`
24. **Thompson, D. C., et al. (1998).** The current–voltage characteristics of a large probe in low Earth orbit: TSS-1R results. *GRL*, 25(4), 413–416. DOI: `10.1029/97GL02958`
25. **Cooke, D. L., & Katz, I. (1998).** TSS-1R electron currents: Magnetic limited collection from a heated presheath. *GRL*, 25(5), 753–756. DOI: `10.1029/97GL03102`
26. **Papadopoulos, K., Chang, C.-L., & Drobot, A. (1998).** On the physics of the TSS-1R anomalous current collection. *GRL*, 25(5), 745–748. DOI: `10.1029/97GL03768`
27. **Singh, N., & Leung, W. C. (1998).** Numerical simulation of plasma processes in the TSS-1R satellite sheath. *GRL*, 25(5), 741–744. DOI: `10.1029/97GL03227`
28. **Choinière, É., & Gilchrist, B. E. (2007).** Self-consistent 2-D kinetic simulations of high-voltage plasma sheaths surrounding ion-attracting conductive cylinders in flowing plasmas. *IEEE Trans. Plasma Sci.*, 35(1), 7–22. DOI: `10.1109/TPS.2006.889300`
29. **Sánchez-Arriaga, G., & Pastor-Moreno, D. (2014).** Direct Vlasov simulations of electron-attracting cylindrical Langmuir probes in flowing plasmas. *Phys. Plasmas*, 21, 073504. DOI: `10.1063/1.4889732`
30. **Bell, I. C., Gilchrist, B. E., McTernan, J. K., & Bilén, S. G. (2017).** Investigating miniaturized electrodynamic tethers for picosatellites and femtosatellites. *J. Spacecr. Rockets*, 54(1), 55–66. DOI: `10.2514/1.A33629`
31. **Darian, D., Marholm, S., Mortensen, M., & Miloch, W. J. (2017).** Numerical simulations of a sounding rocket in ionospheric plasma: Effects of magnetic field on the wake formation and rocket potential. *JGR Space Physics*, 122(9), 9603. DOI: `10.1002/2017JA024284`
32. **Usoltceva, M., Ochoukov, R., Crombé, K., et al. (2018).** Effective collecting area of a cylindrical Langmuir probe in magnetized plasma. *Phys. Plasmas*, 25, 063518. DOI: `10.1063/1.5028267`
33. **Jao, C.-S., et al. (2022).** 3D kinetic simulations of CubeSat plasma interactions in LEO. *Adv. Space Res.*, 69(2), 856. DOI: `10.1016/j.asr.2021.11.012`
34. **Sánchez-Arriaga, G., Lorenzini, E. C., & Bilén, S. G. (2024).** Dimensionless analysis and review of electrodynamic tether propulsion. *Acta Astronautica*, 225, 158–168. DOI: `10.1016/j.actaastro.2024.09.002`

### Pulsed, RF, Active, Flight Heritage, CNT Emitters & Orbit-Phase Scheduling
35. **Winckler, J. R. (1980).** The application of artificial electron beams to magnetospheric research (ECHO). *Rev. Geophys. Space Phys.*, 18(3), 659–682. DOI: `10.1029/RG018i003p00659`
36. **Szuszczewicz, E. P., Papadopoulos, K., Bernstein, W., Lin, C. S., & Walker, D. N. (1982).** Threshold criterion for a space simulation beam-plasma discharge. *JGR*, 87(A3), 1565–1573.
37. **Urrutia, J. M., & Stenzel, R. L. (1986).** Anomalous currents to an electrode in a magnetoplasma. *Phys. Rev. Lett.*, 57(6), 715. DOI: `10.1103/PhysRevLett.57.715`
38. **Myers, N. B., et al. (1990).** Vehicle charging effects during electron beam emission from the CHARGE-2 experiment. *J. Spacecr. Rockets*, 27(1), 25–37. DOI: `10.2514/3.25925`
39. **Choinière, É., Gilchrist, B. E., & Bilén, S. G. (2001).** Enhancement of electrodynamic tether electron current collection using radio frequency power. *AIAA-2001-3339 / AIP Conf. Proc. 552*.
40. **Lobbia, R. B., & Gallimore, A. D. (2010).** Temporal limits of a rapidly swept Langmuir probe. *Phys. Plasmas*, 17(7), 073502. DOI: `10.1063/1.3449588`
41. **Stenzel, R. L., Gruenwald, J., Ioniţă, C., & Schrittwieser, R. (2011).** Electron-rich sheath dynamics. I. Transient currents and sheath-plasma instabilities. *Phys. Plasmas*, 18(6), 062112. DOI: `10.1063/1.3601858` (and grid anode: *Phys. Plasmas* 18, 012104, DOI `10.1063/1.3533437`).
42. **Williams, J. D., Sanmartín, J. R., & Rand, L. P. (2012).** Low work-function coating for an entirely propellantless bare electrodynamic tether. *IEEE Trans. Plasma Sci.*, 40(5), 1441–1445. DOI: `10.1109/TPS.2012.2189589`
43. **Sánchez-Arriaga, G., & Chen, X. (2018).** Modeling and performance of electrodynamic low-work-function tethers with photoemission effects. *J. Propul. Power*, 34(1), 213–220. DOI: `10.2514/1.B36561`
44. **Ohkawa, Y., Okumura, T., Kawamoto, S., & Kobayashi, Y. (2019).** Charging behavior of the H-II Transfer Vehicle by active electron emission (KITE). *IEEE Trans. Plasma Sci.*, 47(8), 3852. DOI: `10.1109/TPS.2019.2915819`
45. **Tajmar, M., & Sánchez-Arriaga, G. (2021).** A bare-photovoltaic tether for consumable-less and autonomous space propulsion and power generation. *Acta Astronautica*, 180, 350–360. DOI: `10.1016/j.actaastro.2020.12.053`
46. **Nuwal, N., Yamauchi, T., Sharma, A., Levin, D. A., & Rovey, J. L. (2022).** Kinetic modeling and experiments of a pulsed-bias plasma in a multipole plasma chamber. *Phys. Plasmas*, 29(11), 112105. DOI: `10.1063/5.0126692`
47. **Leon, O., et al. (2022, 2025).** The Twin-Probe method, *IEEE TPS* 50(2), 349, DOI: `10.1109/TPS.2021.3137765`; Plasma Spacecraft Interaction Codes (PSIC), *J. Spacecr. Rockets*, DOI: `10.2514/1.A36004`.
48. **Andreussi, T., et al. (2022).** The AETHER project: development of air-breathing electric propulsion for VLEO missions. *CEAS Space J.* DOI: `10.1007/s12567-022-00442-3`
49. **Sharifi, G., & Sánchez-Arriaga, G. (2024).** Strategies for hollow cathode command in short electrodynamics tether-based deorbit devices. *Acta Astronautica*, 222. DOI: `10.1016/j.actaastro.2024.04.039`
50. **del-Pino-Jiménez, A., & Sánchez-Arriaga, G. (2024, 2025).** Bare-photovoltaic tether electric model & short-EDT emulator. *Acta Astronautica*, 214, 609 & 226, 298. DOIs: `10.1016/j.actaastro.2023.11.008`, `10.1016/j.actaastro.2024.11.008`
51. **Simon-Aznar, J., Vatankhahghadim, B., & Sánchez-Arriaga, G. (2025).** Optimal spin plane and performance of spinning electrodynamic tethers for orbital maneuvering. *J. Guid. Control Dyn.* DOI: `10.2514/1.G008544`
52. **Peiffer, L., Nerger, R., & Tajmar, M. (2025).** Planar CNT array for space application (*38th IVNC*); **Hentsch, G., & Tajmar, M. (2025).** Compact radial CNT field emission cathodes (*J. Electric Propulsion*).
53. **Leon, O., Gilchrist, B., Delzanno, G. L., et al. (2025/2026).** Beam–Spacecraft Plasma Interaction and Charging Experiment (B-SPICE). *J. Spacecr. Rockets*. DOI: `10.2514/1.A36749`

### Conductive Coverglass, Dielectric Shadowing, SEY/Backscattering & VLEO Aerodynamics
54. **Katz, I., Mandell, M. J., Schnuelle, G. W., Parks, D. E., & Steen, P. G. (1981).** Plasma collection by high-voltage spacecraft at LEO. *J. Spacecr. Rockets*, 18(1), 79–82. DOI: `10.2514/3.57790`
55. **Hillard, G. B., & Ferguson, D. C. (1993).** Solar Array Module Plasma Interactions Experiment (SAMPIE). *J. Spacecr. Rockets*, 30(4), 488–494. DOI: `10.2514/3.25588`
56. **Davis, V. A., Gardner, B. M., & Guidice, D. A. (1998).** PASP Plus solar array parasitic current collection flight results. *IEEE Trans. Plasma Sci.*, 26(1), 46–58. DOI: `10.1109/27.664790`
57. **Furman, M. A., & Pivi, M. T. F. (2002).** Probabilistic model for the simulation of secondary electron emission. *Phys. Rev. ST Accel. Beams*, 5, 124404.
58. **Cimino, R., et al. (2004).** Can low-energy electrons affect high-energy physics accelerators? *Phys. Rev. Lett.*, 93, 014801.
59. **Vayner, B. V., Galofaro, J. T., & Ferguson, D. C. (2004).** Interactions of high-voltage solar arrays with their plasma environment. *J. Spacecr. Rockets*, 41(6), 1031–1050. DOIs: `10.2514/1.4271`, `10.2514/1.4272`
60. **Moe, K., & Moe, M. M. (2005).** Gas–surface interactions and satellite drag coefficients. *Planet. Space Sci.*, 53(8), 793–801. DOI: `10.1016/j.pss.2005.03.005`
61. **Mandell, M. J., et al. (2006).** Nascap-2k spacecraft charging code overview. *IEEE Trans. Plasma Sci.*, 34(5), 2084–2093. DOI: `10.1109/TPS.2006.883776`
62. **Pilinski, M. D., Argrow, B. M., & Palo, S. E. (2010).** Semiempirical model for satellite energy-accommodation coefficients (SESAM). *J. Spacecr. Rockets*, 47(6), 951–956. DOI: `10.2514/1.49330`
63. **Cazaux, J. (2012).** Electron back-scattering coefficient below 5 keV: Analytical expressions and surface-barrier effects. *J. Appl. Phys.*, 112, 084905.
64. **Cho, M., et al. (2014).** Three hundred fifty volt photovoltaic power generation in LEO (HORYU-II). *J. Spacecr. Rockets*, 51(1), 379–381. DOI: `10.2514/1.A32559`
65. **Knudsen, D. J., et al. (2017).** Thermal ion imagers and Langmuir probes in the Swarm electric field instruments. *JGR Space Physics*, 122(2), 2655–2673. DOI: `10.1002/2016JA022571`
66. **Muzzillo, C. P., et al. (2020).** Cracked film lithography metal grids replacing TCOs in thin-film solar cells. *ACS Appl. Mater. Interfaces*. DOI: `10.1021/acsami.0c04958`
67. **Crisp, N. H., Roberts, P. C. E., Livadiotti, S., et al. (2021, 2022).** SOAR in-orbit aerodynamic measurements (*Acta Astronautica* 180, 85, DOI: `10.1016/j.actaastro.2020.12.024`; *CEAS Space J.* 14, 655, DOI: `10.1007/s12567-022-00434-3`).
68. **Catapano, F., et al. (2022).** Swarm Langmuir probes' data quality validation and future improvements. *Geosci. Instrum. Method. Data Syst.*, 11(1), 149–162. DOI: `10.5194/gi-11-149-2022`
69. **Ungeheuer, K., et al. (2025).** Influence of proton irradiation on thin films of AZO and ITO transparent conductive oxides—simulation of space environment. *Appl. Sci.*, 15(2), 754. DOI: `10.3390/app15020754`
70. **Xu, C., Caracciolo, A., Jorge, P. D. C., Gouzman, I., Pilinski, M. D., & Minton, T. K. (2025).** Inelastic scattering dynamics of hyperthermal O atoms on engineering surfaces relevant to satellites in LEO. *CEAS Space J.* DOI: `10.1007/s12567-025-00628-5`
71. **Standards & Space Hardware Specs:** ECSS-E-ST-20-06C; NASA-HDBK-4002B; NASA-HDBK-4006A; Qioptiq/Excelitas CMG Coverglass Datasheet; Dow Corning DC 93-500 (14.8–19 kV/mm); NuSil CV-2646 Ag-silicone.
