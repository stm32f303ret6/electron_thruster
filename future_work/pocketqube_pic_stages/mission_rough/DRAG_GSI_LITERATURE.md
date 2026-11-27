# Free-molecular drag coefficient and gas–surface interaction (GSI) for the end-first L/D = 3 can: literature check

Written 2026-11-26. Scope: is Sentman (1961) still the right model, and what Cd should the orbit code
use for a closed cylinder flying end-first (axis along the velocity), L/D = 3, 400–700 km, at 2024 (near
solar maximum) and 2019 (near solar minimum)?

How to read this file
- Each claim carries a citation tag such as [March2021]. The reference list at the end gives the full
  citation and says what was actually read: full text, abstract only, code, or nothing (secondary).
- Numbers marked **(computed here)** are my own calculations from published formulas. The formulas and
  inputs are in Appendix A. They are not taken from any paper.
- "Cd" for our can always uses the **end-cap area πr²** as reference, matching the orbit code's
  normalisation (drag area / cap area). Side area / cap area = 2L/r = 12 for L/D = 3.
- The orbit code's current setup ("code" below) is Cd_cap = 2.2 plus side term
  12 × 0.9/(S√π), where S comes from a fixed 1000 K and 16 amu with the inertial orbital speed
  (`orbit_sims/spacecraft.py::grazing_cd`, `orbit_sims/config.py`). It gives a drag area of
  3.010 (400 km) to 3.028 (700 km) cap areas. The density model is NRLMSISE-00
  (`orbit_sims/environment.py`).

---

## Summary and verdict

1. **Sentman's model is not outdated. It is still the core of current practice.** Sentman's closed-form
   equations with incomplete energy accommodation (α < 1), called DRIA, are the baseline behind the
   official TU Delft/ESA density products for CHAMP, GOCE, Swarm, GRACE and GRACE-FO. These products use
   a constant α = 0.82–0.85 [March2021; Siemes2023; Mehta2023]. A 2024 paper calls Sentman's model
   "the de facto standard" [Tuttas2024]. What changed after 1961 is the inputs, not the equations:
   - α < 1, and α varies with altitude and solar activity;
   - speed ratio and composition per species, taken from an atmosphere model;
   - CLL as the main quasi-specular alternative.
2. **Current recommendation:** use a *variable-accommodation* DRIA, i.e. Sentman plus an α model driven
   by atomic-oxygen coverage such as SESAM [Pilinski2013], at all altitudes [Mehta2023]. This comes from
   the community (ISWAT) review. The same review says a constant α is defensible only below about
   400 km (< 5 % error), that no consensus on the α model exists, and that GSI above 500 km "remains
   unclear" [Mehta2023].
3. **Energy accommodation in LEO is high but below 1, and it falls with altitude and at solar minimum.**
   - Near 200 km: 0.99–1.00 [BowmanMoe2005; MoeMoe2011].
   - At sunspot maximum: about 0.95 at 400 km and 0.90 at 500 km [MoeBowman2005].
   - At sunspot minimum: 0.93 at 300 km and 0.89 at 350 km [MoeBowman2005].
   - Near 500 km: 0.83–0.96 [BernsteinPilinski2022].
   - SESAM gives α(O) = 0.96 → 0.61 over 400 → 700 km in 2024, and 0.79 → 0.48 in 2019
     **(computed here)**.
4. **The tangential momentum coefficient σ_t = 1 (fully diffuse) is the mainstream assumption.**
   - It is used by DRIA, and by the Walker/Mehta CLL implementation [Mehta2023].
   - Long cylinders flying "like an arrow" showed diffuse reemission even at grazing incidence near
     200 km [MoeMoe2011, citing MoeMoeWallace1998].
   - σ_t ≈ 0.5–0.9 near 500 km comes from one study [BernsteinPilinski2022].
   - Quasi-specular, helium-dominated scattering is reported higher up [Dey2025].
   - The code's 0.9 is a defensible middle value. The code comment that "1.0 is outside the literature"
     is not supported.
5. **Our can's physical Cd is above the code's value.** Under DRIA with NRLMSISE-00 temperature and
   composition **(computed here)**, relative to the code:
   - α = 1: +6 to +11 % in 2024; 0 to +28 % in 2019 (helium at 600–700 km).
   - α = 0.90: +15 to +20 % in 2024.
   - SESAM: +10 to +33 % in 2024; +15 to +55 % in 2019.

   Where the α = 1 gap comes from near solar maximum, in roughly equal parts:
   - the fixed 1000 K / 16 amu, while the real T is ≈ 1200–1270 K;
   - S taken from the inertial rather than the air-relative speed;
   - σ_t = 0.9 instead of 1.

   Near solar minimum the code also misses helium, which is 32 % of the mass at 600 km and 61 % at
   700 km in 2019.
6. **But Cd and density cannot be fixed separately.** The empirical density models were built from drag
   data that assumed a fixed Cd ≈ 2.2 for compact objects [Pardini2011; BowmanMoe2005].
   - NRLMSISE-00 reads 7–9 % high below 500 km at solar maximum [Pardini2011], and 10–30 % high against
     the newest α = 0.85 accelerometer densities [March2021; Siemes2023].
   - DTM2020 is 20–30 % below NRLMSISE-00 and JB2008 [BruinsmaBoniface2021].
   - NRLMSIS 2.1 is 13 % below NRLMSISE-00 at 2024 conditions **(computed here)**.
   - Raising Cd to a "physical" value while keeping NRLMSISE-00 counts part of the effect twice.
7. **Best estimate for the code, keeping NRLMSISE-00:** multiply the current drag area (Cd·A) by
   **≈ 1.10 near solar maximum (400–600 km), band 0.85–1.25.** Near solar minimum, use ≈ 1.05 at 400 km
   and ≈ 1.06 / 1.13 / 1.23 at 500 / 600 / 700 km, band about 0.85–1.3 below 500 km and 0.85–1.6 above.
   The central values are the cylinder-to-sphere shape factor under DRIA, applied to the 2.2 that the
   density models assume **(computed here)**. That ratio hardly changes with α. The band spans the
   variable-α models, σ_t from 0.5 to 1, and the known NRLMSISE-00 biases.
8. **The density model itself is at least as uncertain as Cd:**
   - 1σ errors of about 10–15 % in quiet conditions and 30–60 % in storms [Pardini2011];
   - JB2008 about 9–10 % at 400 km [Tobiska2008];
   - observed/model scatter of 18–30 % at GRACE altitudes for DTM2020 [Siemes2023];
   - 20–30 % disagreement in absolute scale between model families [BruinsmaBoniface2021].
9. **Implication for the mission table (qualitative):** near solar maximum the ×1.10 best estimate falls
   between the ×1.057 and ×1.154 rows of `sentman_mission_sensitivity.log`. So pq23 at 550 km (2024)
   drops from 1.11 to roughly 0.9–1.0, which is marginal. 600 km and above, and 2019 above 450 km, are
   not affected in sign.

---

## Q1. Is Sentman outdated? DRIA vs CLL vs quasi-specular (Maxwell/Schamberg)

| Source | Finding | Bearing on our case |
|---|---|---|
| [Tuttas2024] (full text) | Sentman's model "is frequently employed and even described as the de facto standard" for satellite aerodynamics at low altitude. Moe, Moe & Rice [Moe2004] tied α to the reemission temperature; Koppenwallner (2009) later gave a "slightly different expression", which is now widely applied. Both are hyperthermal approximations. Tuttas et al. give a general form valid for any speed ratio. | Sentman is current. The way α enters Tr has competing conventions (see Q2). This matters at the 2–5 % level. |
| [MoeMoe2011] (full text) | Sentman assumes fully diffuse reemission, i.e. contaminated surfaces. Schamberg allows diffuse through quasi-specular. "Both models are still employed by some analysts." Orbit evidence: adsorbed atomic oxygen keeps accommodation high and reemission "nearly diffuse". | Supports a diffuse (Sentman-type) model at 400–700 km, with α < 1. |
| [March2021] (full text) | TU Delft/ESA processing uses DRIA. The GSI model is "diffuse reflections with incomplete accommodation (DRIA), which was adopted according to the current processing algorithms of the official GOCE and Swarm missions' products". Implementation: SPARTA DSMC tables, with α emulated by raising the wall temperature to T_k,r = T_k,i(1−α) + αT_w. "If the DRIA model is adopted … a lower value of α_E needs to be introduced", i.e. 0.85 rather than 0.93. | The operational baseline is Sentman/DRIA with α ≈ 0.85 (Moe convention). |
| [Siemes2023] (full text) | The new CHAMP, GRACE and GRACE-FO densities use DRIA (Sentman) with α = 0.85. The authors call the constant α a "disputable choice", with the largest effect at about 500 km and low solar activity. | Same baseline. They flag the 500 km / solar-minimum regime as the weak point. |
| [Mehta2023] (full text; ISWAT review) | Compares DRIA with constant α, DRIA-SESAM, DRIA-Walker and CLL-Walker on CHAMP, GRACE and GOCE. Differences in C_D and density reach "tens of percent" above about 450 km at solar minimum. A constant α is "likely valid below about 400 km". Recommendation: "the use of a variable accommodation model to account for the effects of changes in composition and temperature for all altitudes and solar conditions". The community "needs to arrive at a consensus". | Use variable-α DRIA as the best estimate, and treat CLL as part of the uncertainty band. |
| [Mehta2014] (abstract; numbers stripped in the accessible copy) | Compares DRIA and quasi-specular CLL with DSMC. The two "compare well at altitudes below [x km] during solar maximum and below [y km] during solar minimum". The sphere and GRACE differences grow at solar minimum. **Unverified: the numeric thresholds could not be read.** | Same picture: agreement low down, divergence high up and at solar minimum. |
| [Walker2014a] (abstract; numbers stripped) | Closed-form CLL drag for simple shapes, with α_n tied to the O partial pressure by a Langmuir isotherm. Both DRIA and CLL match fitted Cd below some altitude at solar maximum. Solar-minimum Cd is higher than at solar maximum. **Numbers unverified.** | CLL is the alternative that can be implemented, and it is coded in ADBSat (see Q6). |
| [Livadiotti2020] (full text, arXiv v3) | Review of lab GSI models (hard/soft cube, washboard, Maxwell, Nocilla, CLL). Most VLEO work assumes diffuse reemission with full accommodation. That is reasonable below about 300 km [citing Moe & Moe 2005] but not necessarily higher. Schamberg and Sentman "are probably the most popular models". Hyperthermal models (Cook) err at near-grazing incidence because thermal motion is neglected. "An easy-to-implement model applicable to different scattering regimes … is still to be defined." | Our side wall is exactly the grazing case: its drag is purely thermal, 1/(S√π). Hyperthermal Newton/Cook/Storch models would give zero side drag. Use Sentman/DRIA or CLL, not a hyperthermal model. |
| [Anton2024] (arXiv, relevant section read) | "Most GSI models not only diverge from each other, but also (partially) disagree with observations above an altitude of 400 km". Suggests the CLL σ_T ≈ 1 convention partly stands in for surface roughness. | Above 400–500 km no model is validated well enough to be preferred. |
| [Dey2025] (abstract) | Closed-form DRIA and CLL for GRACE and C/NOFS. More atomic oxygen lowers Cd, and CLL varies more than DRIA. For C/NOFS, GSI changes "from oxygen-dominated diffuse scattering at lower altitudes to helium-dominated quasi-specular interactions at higher altitudes". GRACE Cd rises with temperature. | GRACE is elongated and flies end-on like our can. That Cd rises with T is what our side term does. |

**Answer.**
- Sentman is not superseded. The current recommended practice is Sentman/DRIA per panel with a variable,
  composition-driven α, and the fully diffuse σ_t = 1 that DRIA implies [Mehta2023].
- CLL (quasi-specular, two coefficients α_n and σ_t) is the main alternative. It is the right tool when
  surfaces are clean or helium-dominated.
- At 400–500 km near solar maximum, DRIA and CLL agree within a few percent [Mehta2023: CHAMP ≤ 3 %].
  Above 450–500 km at solar minimum they can differ by about 30 % [Mehta2023: GRACE 2008–2009].
- For the 600–700 km solar-minimum cases there is no validated choice, so quote a band.

## Q2. Energy accommodation coefficient: values and formulas

### Flight-derived values

| Altitude / condition | α | Source and note |
|---|---|---|
| 159–168 km (S3-1, Proton 2) | 0.99–1.00 | [MoeMoe2011] Table 1 |
| 290 km (Ariel 2) | 0.86 | [MoeMoe2011] Table 1. Measured near solar minimum. |
| 325 km, sunspot minimum | 0.86–0.88 | [BowmanMoe2005], citing Imbro et al. |
| Smooth spheres, sunspot **minimum** | 1.00 (150), 0.99 (200), 0.97 (250), 0.93 (300), 0.89 (350 km) | [MoeBowman2005] Appendix A. Sentman (diffuse) plus a Schamberg quasi-specular correction of −0.01 to −0.05 in Cd. |
| Smooth spheres, sunspot **maximum** | 1.00 (200), 0.99 (250), 0.98 (300), 0.97 (350), **0.95 (400), 0.93 (450), 0.90 (500 km)** | [MoeBowman2005] Appendix B. Derived from the solar-minimum values scaled by atomic-oxygen abundance. |
| Spheres at two sunspot maxima, ≤ 400 km | Differ by < 1 % between maxima | [Pardini2011], from Pardini et al. 2010 Table 5 (that table not read). |
| CHAMP (≈ 300–460 km), wind/attitude analysis | 0.85 (constant DRIA) | [March2021], citing March et al. 2019b. Moe convention. |
| GOCE (≈ 250–270 km) | 0.82 (constant DRIA), previously 0.93 | [March2021] |
| Swarm A/C (450–500 km), May 2014 yaw manoeuvres, F10.7 ≈ 165 | Best consistency at **0.85** (intersections 0.81–0.85); below the 0.93 used before | [March2021]. The new densities are 4–5 % lower. |
| ≈ 500 km, GRACE plus compact satellites, inter-satellite consistency | **0.83–0.96**, with momentum accommodation 0.5–0.9 | [BernsteinPilinski2022] (abstract) |
| VLEO general | "typically assumed … about 0.9 to 1.0" | [Tuttas2024] |

### Trend with altitude and solar activity
- α falls with altitude because the atomic-oxygen coverage of the surface falls [Pardini2011;
  MoeBowman2005; Pilinski2013].
- At a given altitude α is higher at solar maximum, because there is more atomic oxygen [MoeMoe2011;
  MoeBowman2005].
- At solar minimum above about 450–500 km the models disagree most [Mehta2023; March2021].
- The SESAM and Walker α models "strongly depend on the solar activity, which modulates the atomic
  oxygen and helium concentrations" [Mehta2023].

### Recommended formulas

**(a) Pilinski, Argrow & Palo (2010), JSR 47(6)** [Pilinski2010].
- Form: a Langmuir isotherm fitted to the α inferred from orbit fits, as a function of the atomic-oxygen
  partial pressure, α = K·P_O/(1 + K·P_O).
- A stated limitation: α can fall to 0 when there is no oxygen, because there is no surface floor
  [Mehta2023, Sect. 2.1.1].
- **Unverified: the fitted K and the exact definition of P_O could not be checked; the paper was not
  accessible.** A value K ≈ 7.5×10⁻¹⁷ m³ K⁻¹ with P_O written as n_O·T is my recollection only. It was
  not confirmed in any source read for this note, so do not use it without the paper.
- [Sinpetru2022b] (Table 1, full text) applied this model at intermediate solar activity (19 Jan 2015,
  81-day F10.7 = 138). They got α = 1 at 100–200 km, **0.97 at 300 km and 0.81 at 400 km**, and state
  the model "is most accurate at altitudes under 500 km".

**(b) SESAM, Pilinski et al. (2013)** [Pilinski2013]. Equations as given in [Mehta2023, Eqs. 16–22] and
coded in ADBSat `accom_SESAM.m` [ADBSat-code]. Both were read and agree.

```
alpha_eff,k = (1 − θ)·alpha_s,k + θ                     (adsorbate part fully accommodated)
alpha_s,k   = K_s·μ_k/(1 + μ_k)²,  μ_k = m_k/m_surface     (Goodman; K_s 2.4–3.6, Mehta uses 3.0,
                                                          ADBSat defaults K_s = 2.4 and m_s = 65 amu)
θ           = K_L·P_O/(1 + K_L·P_O)
P_O         = ½ ρ_O V² [ (2s²+1)/(√π s³)·e^(−s²) + (4s⁴+4s²−1)/(2s⁴)·erf(s) ]   [Pa], s for atomic O
K_L         = s_o·(5×10⁶ Torr⁻¹) + 3×10⁴ Torr⁻¹ = s_o·3.75×10⁴ Pa⁻¹ + 225 Pa⁻¹
s_o         = adsorption-efficiency term with E_b = 5.7 eV, T_ad = 93.31 K, E_r = ½ m_O V²
              (s_o = 1.000 for circular orbits at 400–700 km — computed here)
```

The 2013 abstract gives an atomic-oxygen binding energy of about 5.7 eV. It also says the model
reconciles circular orbits with highly eccentric ones, where adsorption efficiency drops
[Pilinski2013]. [Mehta2023] warns that all these α models "are only valid for use with the background
thermosphere model used in the orbit fitting", i.e. NRLMSISE-00. The orbit code uses NRLMSISE-00.

**(c) Walker et al. Langmuir split** [Walker2014a; Mehta2023 Eqs. 7, 13–14; WVU-RSM code]:
- C_D = θ·C_D,ads(α = 1) + (1 − θ)·C_D,clean(α_s), with θ = K P_O/(1 + K P_O) and P_O = n_O·k_B·T [Pa].
- K = **1.44×10⁶ Pa⁻¹ (DRIA)** and **2.89×10⁶ Pa⁻¹ (CLL)**. These are the values in Mehta 2023 and in
  the WVU code (`kL_DRIA = 1.44e6`, `kL_CLL = 2.89e6`).
- A different fit from the same group (Walker et al. 2013, AAS 13-746) is quoted by [Anton2024] as
  K_DRIA = 3×10⁶ and K_CLL = 5×10⁶ Pa⁻¹, with Temkin alternatives. So the constants are not unique.
- [Walker2013] (abstract): the one-parameter Langmuir isotherm "works well at altitudes below ~500 km
  but fails to match data at higher altitudes". Two-parameter Freundlich or Temkin isotherms fit better.

**SESAM α for our conditions (computed here; NRLMSISE-00, equatorial, drag-weighted annual mean, K_s = 3, m_s = 65 amu):**

| | 400 km | 500 km | 600 km | 700 km |
|---|---|---|---|---|
| 2024 θ / α(O) / α(He) | 0.92 / 0.96 / 0.94 | 0.76 / 0.88 / 0.80 | 0.50 / 0.74 / 0.58 | 0.26 / 0.61 / 0.38 |
| 2019 θ / α(O) / α(He) | 0.61 / 0.79 / 0.67 | 0.18 / 0.57 / 0.32 | 0.03 / 0.49 / 0.19 | 0.00 / 0.48 / 0.17 |

The 2024 values at 400–500 km (0.96, 0.88) match the sunspot-maximum table of [MoeBowman2005]
(0.95, 0.90). The 2019 values at and above 500 km are extrapolations into the regime where the Langmuir
form is known to fail [Walker2013]. There, [Bernstein2020] reports that current Cd models make
drag-derived densities "underestimated by up to 35 % at and above 500 km". That means these models'
Cd is probably too *high* there.

### The convention caveat (important)
The same α gives different Cd under different conventions, because the definition of Tr differs:
- **Moe:** (V_r/V)² = ⅔(1−α) + α·2kT_w/(mV²), equivalently T_k,i = mV²/(3k). Used by [BowmanMoe2005 Eq. 3], [March2021 Eqs. 3–4], and Walker's DRIA closed form as quoted in [Anton2024 Eq. 121].
- **Koppenwallner/Doornbos:** (V_r/V)² = ½[1 + α(4kT_w/(mV²) − 1)]. Used in ADBSat `coeff_DRIA.m` and `coeff_sentman.m` [ADBSat-code]. Tuttas et al. call the 2kT choice correct for the emitted flux [Tuttas2024].
- **The orbit code's check script** uses E = 2kT plus the incident thermal term, which is close to Koppenwallner.

Numerically **(computed here)**, α = 0.85 under Moe gives the same Cd as α ≈ 0.80 under Koppenwallner.
So **TU Delft's α = 0.85 corresponds to about 0.80 in the convention of our check script.** Always quote
α together with its convention.

## Q3. Tangential momentum accommodation / diffuse fraction

| Source | Finding | Bearing |
|---|---|---|
| [MoeMoe2011], citing [MoeMoeWallace1998] | 1960s long cylindrical reconnaissance satellites were compared with compact satellites. Sentman's diffuse model was accurate near 200 km. Schamberg's quasi-specular model gave "a 70 % disagreement". "We conclude that reemission is diffuse near 200 km altitude, even near grazing incidence on the sides of long cylindrical satellites which fly like an arrow." | Direct evidence for σ_t ≈ 1 on the side wall of an end-first cylinder, but only at about 200 km. |
| [MoeMoe2011] | Gregory & Peters (STS-8, 225 km): O atoms scattered from carbon showed "angular distributions approaching the cosine". Calspheres (Al and Au skins, about 700 km, 1971–1990): lifetimes differed by only 1.5 %. Clean quasi-specular theory predicts 8 %. Conclusion: surfaces stayed contaminated "even at the higher altitudes". | Supports mostly diffuse reemission up to about 700 km, at least on these spheres near solar maximum. |
| [MoeBowman2005] | "At altitudes above 300 km at solar minimum, there is a quasi-specular component". It is modelled as a Schamberg fraction and lowers sphere Cd by 0.03–0.08 at 300–500 km. Surface-material effects "slowly emerge" as adsorbed oxygen decreases. | A small, altitude-growing non-diffuse fraction. |
| [Mehta2023] | In the CLL implementation "previous work assumed that σ_t is unity for FMF", based on lab literature (Comsa 1980; Suetin 1973; Porodnov 1974), leaving α_n as the free parameter. DRIA is σ_t = 1 by construction. | σ_t = 1 is the mainstream assumption. |
| [BernsteinPilinski2022] (abstract) | Densities near 500 km (GRACE plus compact satellites) are most consistent with "incomplete energy and momentum accommodation": momentum accommodation 0.5–0.9 and α 0.83–0.96. "The standard diffuse modeling approach may not be appropriate at these altitudes". Diffuse GSI for GRACE gives about 25 % density error. **The kernel used for the non-diffuse part was not verified (abstract only).** | The main support for σ_t < 1 at our altitudes. GRACE is elongated and flies end-on, like us. |
| [Dey2025] (abstract) | C/NOFS goes from O-dominated diffuse to "helium-dominated quasi-specular" scattering at higher altitude. | The He-rich solar-minimum case may be less diffuse. |
| [Anton2024] | Argues that high σ_T in lab data (Liu et al. 1979) comes from surface roughness. CLL with σ_T ≈ 1 can be seen as an empirical roughness proxy. | Whether σ_t is "really" < 1 is unresolved. |

**Answer.**
- σ_t = 1 is accepted and is the default in operational DRIA and in the Walker/Mehta CLL.
- σ_t ≈ 0.9 (the code's value) is a reasonable middle estimate.
- σ_t down to 0.5 near 500 km is supported by one inter-satellite study [BernsteinPilinski2022]. Use it
  as the lower bound of a sensitivity range.
- At higher altitude (less O coverage) and in helium-rich solar-minimum air, the non-diffuse fraction is
  expected to grow [MoeBowman2005; Dey2025]. No validated number exists for 600–700 km.
- For our can, σ_t scales only the side term, which is about 30–35 % of the total. Going from σ_t = 1 to
  0.9 lowers total Cd by about 3 %; going to 0.5 lowers it by about 15–17 % **(computed here)**.
- Note: the comment in `orbit_sims/config.py` that σ_t "1.0 is outside the literature" is not what the
  literature shows. 1.0 is the standard assumption, and 0.5–0.9 is one study's finding.

## Q4. Elongated bodies, cylinders end-on, CubeSats; is "Cd = 2.2" still OK?

| Source | What it gives | Bearing |
|---|---|---|
| [MoeMoe2011] | 2.2 was proposed by Izakov (1965) and Cook (1965–66) from lab data. It was adopted by King-Hele and Jacchia and "is still widely used (particularly for spacecraft of compact shapes)". | 2.2 is a compact-shape convention, not a value for elongated bodies. |
| [BowmanMoe2005] (full text) | "It has been customary to use the drag coefficient 2.2 for satellites of compact shapes … This assumption has introduced a bias into thermospheric density models": Jacchia 70 is too high by 8 % at 200 km, rising to 13 % at 500 km. Sentman-based sphere Cd (frontal-area reference): 2.08 (150), 2.15 (200), 2.34 (300 km) at solar minimum. Marcos (1985): long cylinders and compact satellites differed by about 10 % at 200 km; using Sentman with orbit-measured parameters cut this to 3 %. | The physical Cd of spheres is already above 2.2 at 300 km and up. Elongated bodies need a shape-specific Cd. |
| [MoeBowman2005] | Sphere Cd at sunspot maximum: 2.21 (350), 2.26 (400), 2.30 (450), 2.34 (500 km). | Sphere reference values. |
| [Pardini2011] (full text) | Physical Cd at sunspot maximum 1999–2002: Taifun spheres 2.15–2.16 (272–280 km); **SNOE, a "cylinder-like body with a hexagonal cross section", 2.51 at 476 km** (reference area 0.8377 m²; attitude not stated); Clementine 2.64 at 625 km. "Physical drag coefficients of satellites of many shapes increase as the altitude increases." [MoeMoe2011] adds that Pardini et al. 2010 measured the Calspheres at 500 km as 2.31, assuming diffuse reemission. | Compact and cylinder-like bodies at 480–630 km: 2.3–2.6 on their own reference areas. |
| [Sutton2009] (**not accessed**) | Per a secondary summary [OliveiraZesta2019]: normalised force coefficients for elongated satellites (CHAMP, GRACE), using Sentman-type diffuse reemission, compared with HASDM. The same secondary source quotes [ValladoFinkleman2014] that CHAMP and GRACE Cd "can acquire values between 2 and 4". **Values and reference areas unverified.** | Elongated end-on bodies: Cd well above 2.2 on frontal area. |
| [Mehta2023] | GRACE (elongated, small face forward, about 475 km): Cd differences between GSI models range from a few % (2002) to about 30 % (2008–2009). [March2021] normalises CHAMP, GRACE, GOCE and Swarm coefficients to 1 m², so they are not directly comparable to ours. | Same geometry class as ours. The spread is GSI-driven. |
| [MostazaPrieto2014] | **Not accessed** (repository blocked). Bibliographic data verified only. | — |
| [Livadiotti2020] | No Cd values for cylinders. Lab-level GSI review (see Q1). | — |
| [MoeMoe2005] | **Not accessed.** Per [Pardini2011]: its Fig. 1 shows Cd of several shapes rising with altitude at solar minimum, from paddle-wheel data. Per [Livadiotti2020]: it proposes a Sentman (diffuse fraction σ) plus Schamberg/Goodman (quasi-specular 1−σ) model. **Cylinder numbers unverified.** | — |
| 3U CubeSats: [MacarioRojas2018] | **Not accessed.** Fits Cd and atomic-oxygen surface coverage to observed 3U CubeSat decay. No numbers verified. [Sheridan2022] builds RSM models for a cube and a cube-with-panels CubeSat; the abstract gives only regression errors. | — |

**Our can (computed here; DRIA per panel; cap-area reference; drag-weighted annual means, NRLMSISE-00):**
- Front cap at normal incidence: Cd 2.15–2.17 at α = 1 (2.20 corresponds to α ≈ 0.99). Side wall:
  1/(S√π) per unit side area, × 12. Rear cap: under 10⁻⁴.
- Total at α = 1: 3.18 (400 km) to 3.37 (700 km) in 2024; 3.01 to 3.86 in 2019.
- A **3U CubeSat flying end-first** has the same side/front area ratio as our can: 4·(a·3a)/a² = 12. Its
  side panels are parallel to the flow too, so in DRIA it has the same Cd on front-face area as our can.
  The panel shape does not enter the grazing term.
- Small attitude errors **(computed here)**: 5° of angle of attack raises Cd (cap reference) by about
  5–6 %, and 10° by 16–22 %.
- Both cans are deep in free-molecular flow. The Cd is the same for the Ø10 mm and Ø37.4 mm cans, since
  only L/D enters.

**Is 2.2 acceptable?**
- Yes, as a default for compact, convex shapes (spheres, tumbling cubes) at roughly 200–400 km, paired
  with an empirical density model built on the same assumption.
- No, as a single number on frontal area for an elongated end-on body, which needs the side term.
- No above about 500 km, where physical Cd of compact bodies is 2.3–2.6 [Pardini2011; MoeMoe2011].
- The code's 2.2 *for the cap alone* is physically right (cap ≈ 2.15–2.2 at α = 0.99–1). The issue is
  the side term's S, and α < 1.

## Q5. Ambient temperature and composition per time step

| Source | Practice |
|---|---|
| [ADBSat-code] `environment.m`, `coeff_DRIA.m` | Calls NRLMSISE-00 (MATLAB Aerospace Toolbox) for local T and eight species. Computes a **speed ratio per species**, s_j = V/√(2kT/m_j), and weights flat-plate coefficients by **mass concentration**. |
| [Mehta2023] Eqs. 11–12, 19 | Per-species Cd (H, He, N, N₂, O, O₂) from NRLMSISE-00 number densities and the local T_a, combined by χ_k·m_k. The SPARTA tables are "first defined for each atmospheric species … and the mass weighted average of the resulting C_D is taken". |
| [March2021] Eq. 1 | s = v_inc/√(2RT_inc/m), using the relative velocity and the local temperature. Tables span s = 0.5–14. Composition and temperature come from NRLMSISE-00. |
| [Paul2022], [WVU-RSM code] | T∞ from NRLMSISE-00; six species; Langmuir weighting from the O partial pressure. |
| [MehtaLinaresSutton2019] (abstract) | At solar minimum (Dec 2008), errors in lower-boundary composition (O, He) explain about 50 % of model–data density differences. O and He "have a direct impact on drag and orbit prediction through gas-surface interactions". |
| [TudatPy-docs] | The current TudatPy API offers aerodynamic coefficients that depend on `temperature_dependent`, `velocity_dependent` and the per-species number densities (`he_…`, `o_…`, `n2_…` … `anomalous_o_number_density_dependent`). It also has a `panelled()` model with GSI types `newton`, `storch`, `sentman` and `cook`. **Not checked: whether the installed tudatpy version has these, and how its `sentman` handles α.** |

**So yes: current methods compute S from local T and composition at every step, per species.**

How much it matters for us **(computed here; NRLMSISE-00, equatorial, drag-weighted annual mean)**:

| | T (K) | O mass frac. | He mass frac. | S(O) | S(He) |
|---|---|---|---|---|---|
| code (fixed) | 1000 | 1 (16 amu) | 0 | 7.52 → 7.36 | — |
| 2024, 400 / 500 / 600 / 700 km | 1199 / 1228 / 1251 / 1269 | 0.85 / 0.91 / 0.91 / 0.88 | 0.00 / 0.01 / 0.03 / 0.07 | 6.47 → 6.12 | 3.2 → 3.1 |
| 2019, 400 / 500 / 600 / 700 km | 769 / 779 / 776 / 761 | 0.92 / 0.87 / 0.64 / 0.31 | 0.02 / 0.10 / 0.32 / 0.61 | 8.06 → 7.89 | 4.0 → 3.95 |

- **Solar maximum:** the real T (≈ 1200–1270 K) together with the air-relative speed puts S(O) 13–17 %
  below the code's S. At α = 1 the total Cd is 6–11 % above the code (400 → 700 km). Breakdown at
  500 km, 2024 **(computed here)**:
  - real T and composition instead of 1000 K / 16 amu: +3 %;
  - air-relative instead of inertial speed: +2.5 %;
  - σ_t = 1 instead of 0.9: +3 %;
  - Sentman cap (2.16) instead of 2.2: −1 %.
- **Solar minimum:** below 450 km the fixed 1000 K is about right, because the colder T (770 K) and the
  air-relative speed cancel. Above 500 km helium takes over, with S(He) ≈ 4, and raises Cd: +4 % at
  500 km, +13 % at 600 km, +28 % at 700 km (α = 1).
- The check script's 700 km He-rich case (single mean mass 7 amu, +13.5 %) **underestimates** the
  per-species, mass-weighted result (+27.5 %).
- Two smaller effects:
  - The code's S uses the inertial orbital speed. For an equatorial prograde orbit the air-relative
    speed is about 6.5 % lower (≈ 7.17 vs 7.67 km/s at 400 km), which adds about 2.5 % to Cd.
  - Using one mean molecular mass instead of per-species S changes Cd by 0.2 % (400 km, 2024) to 3 %
    (700 km, 2019).

## Q6. Open-source tools

| Tool | What it implements | Licence / language | Fit for our can |
|---|---|---|---|
| **ADBSat** [ADBSat-code; Sinpetru2022a; Sinpetru2022b] | Panel method on triangulated OBJ/STL meshes, with pseudo-shading. GSI models: Sentman (Schamberg modification, Koppenwallner ½ factor), DRIA (Doornbos), CLL (Walker fitted closed form), Maxwell, Schaaf & Chambré, Cook, Storch, Newton. Accommodation models: SESAM, Goodman. NRLMSISE-00 environment. V&V: matches Sentman closed forms (including a cylinder) to < 0.1 % and dsmcFoam to within 3 % in free-molecular flow. Recommended error interval 3 %. | GPL-3.0; MATLAB (needs the Aerospace Toolbox for NRLMSISE-00). A third-party Python port exists (`jovbos2208/ADBSat-PyVersion`, licence not stated). | Directly applicable: a closed cylinder is convex, so no multiple reflections. Caveat from the V&V paper: shading "experiences problems when a large proportion of the satellite surface area is oriented parallel to the flow", and it advises evaluating at ±0.1° offsets. That is exactly our side wall at zero angle of attack. |
| **WVU RSM Suite** [WVU-RSM code; Sheridan2022] | Test-particle Monte Carlo (TPMC) with DRIA or CLL, per species, plus Gaussian-process response surfaces. Langmuir or Freundlich adsorption with K_DRIA = 1.44×10⁶, K_CLL = 2.89×10⁶, σ_t = 1, Goodman clean-surface α. | GPL-3.0; Python 3 plus C | Applicable but overkill for a convex body. Useful for CLL numbers and uncertainty quantification. |
| **SPARTA** [SPARTA; Gallis2014] | Sandia DSMC. `surf_collide` styles: specular, diffuse, cll, td, impulsive and others. `diffuse` has "Acc … which determines what fraction of surface collisions are diffusive", which is a Maxwell fraction, not energy accommodation. `cll` has acc_n, acc_t, acc_rot, acc_vib. TU Delft emulates DRIA α through the wall temperature [March2021]. | GPL (GitHub reports GPL-2.0); C++ | Works, but DSMC is unnecessary for a convex body in free-molecular flow. |
| **dsmcFoam+** [White2018] | OpenFOAM-based DSMC. Used to verify ADBSat. Cannot set partial accommodation directly; the wall-temperature workaround is needed [Sinpetru2022b]. | OpenFOAM-2.4.0-MNF fork; GitHub detects no SPDX licence (OpenFOAM is GPL; check before reuse); C++ | Same remark as SPARTA. |
| **SESAM** | Equations in [Pilinski2013] and [Mehta2023]; implemented in ADBSat `accom_SESAM.m` (added 2024). Pilinski's own TPMC code SPARCS is mentioned in [March2021]; **its availability was not verified.** | — | Easy to code from the equations in Q2. Done in Appendix A. |
| **TudatPy** `panelled()` / custom coefficients [TudatPy-docs] | Panel GSI (newton/storch/sentman/cook), and coefficients that can depend on temperature, velocity and species densities. | Tudat licence not checked | Probably the least-effort route inside the existing orbit code. The DRIA formula in Appendix A can be supplied as a custom coefficient. Do **not** use the hyperthermal models (newton, cook, storch): they drop the side-wall thermal term. |

**Conclusion.** For a closed convex cylinder the panel closed forms are exact within the chosen GSI model
[Sinpetru2022b]. A 20-line implementation (Appendix A) is equivalent to ADBSat or TPMC here. A DSMC/TPMC
tool adds value only for CLL cross-checks or appendages.

## Q7. Verdict and recommendation

### Computed Cd for our can (cap-area reference; NRLMSISE-00, equatorial circular orbit, annual drag-weighted mean; T_w = 300 K; air-relative speed) — computed here

Ratios to the code (3.010 / 3.016 / 3.022 / 3.028 at 400 / 500 / 600 / 700 km). Notation: DK = DRIA,
Koppenwallner convention; DM = DRIA, Moe convention.

| Model | 2024: 400 | 500 | 600 | 700 km | 2019: 400 | 500 | 600 | 700 km |
|---|---|---|---|---|---|---|---|---|
| DRIA α = 1 (Sentman, full accommodation) | 1.057 | 1.074 | 1.090 | 1.114 | 1.000 | 1.036 | 1.132 | 1.275 |
| DK α = 0.95 | 1.115 | 1.131 | 1.146 | 1.169 | 1.058 | 1.091 | 1.181 | 1.317 |
| DK α = 0.90 | 1.151 | 1.166 | 1.181 | 1.204 | 1.093 | 1.126 | 1.214 | 1.347 |
| DM α = 0.85 (TU Delft/ESA constant) | 1.203 | 1.218 | 1.233 | 1.255 | 1.145 | 1.177 | 1.263 | 1.394 |
| DRIA-SESAM (DK / DM) | 1.104 / 1.115 | 1.177 / 1.199 | 1.257 / 1.289 | 1.328 / 1.368 | 1.145 / 1.174 | 1.267 / 1.310 | 1.392 / 1.442 | 1.547 / 1.601 |
| DRIA-Walker Langmuir (DM) | 1.104 | 1.192 | 1.287 | 1.368 | 1.204 | 1.323 | 1.444 | 1.602 |
| CLL-Walker Langmuir (σ_t = 1) | 1.111 | 1.232 | 1.402 | 1.566 | 1.321 | 1.578 | 1.729 | 1.870 |
| **Shape factor × 2.2** (cyl/sphere, DRIA) | **1.089** | **1.102** | **1.115** | **1.132** | **1.035** | **1.062** | **1.131** | **1.226** |

Sensitivity notes:
- Surface mass. For SESAM at 500 km, m_s = 27 / 65 / 145 amu gives Cd = 3.46 / 3.55 / 3.63 (2024) and
  3.64 / 3.82 / 3.96 (2019).
- NRLMSIS 2.1 instead of NRLMSISE-00 changes these Cd by ≤ 1.5 %, but lowers density by 13 % in 2024.
- The cylinder-to-sphere ratio is 1.49–1.51 at 400–500 km in 2024 and barely moves with α (1.490 /
  1.491 / 1.490 for α = 1 / 0.9 / SESAM at 400 km). That makes it a robust way to carry the "2.2"
  convention of the density models over to our shape.

### Recommendation
1. **Model:** DRIA, i.e. Sentman's flat-plate equations for cap, side and rear, with:
   - per-species speed ratio from local NRLMSISE-00 T and composition at each step (or a table in
     altitude and solar activity);
   - mass-fraction weighting;
   - the air-relative speed;
   - T_w ≈ 300 K (T_w sensitivity is low [March2021]).

   This is what the community uses [Mehta2023; March2021; ADBSat-code].
2. **Accommodation:**
   - Use SESAM α (or a constant α ≈ 0.90 in the Koppenwallner convention, ≈ 0.93 in Moe's) for
     ≤ 550 km near solar maximum [MoeBowman2005; BernsteinPilinski2022; Pilinski2013].
   - σ_t = 1 is the baseline (0.9 is acceptable). Use σ_t = 0.5 as a sensitivity lower bound.
   - Above 500 km at solar minimum, do not trust the Langmuir or SESAM extrapolation as a point value
     [Walker2013; Bernstein2020]. Carry a band.
3. **Cd·ρ pairing:** keep NRLMSISE-00, and scale the code's current drag area by:
   - **2024:** ×1.09 (400), ×1.10 (500), ×1.12 (600), ×1.13 (700 km);
   - **2019:** ×1.04 (400), ×1.06 (500), ×1.13 (600), ×1.23 (700 km).

   These are the shape-factor values, consistent with density models built on a 2.2 sphere. They
   coincide with the "physical Cd ÷ NRLMSISE-00 bias" route at 500 km (SESAM 1.177 ÷ 1.068 = 1.10, using
   Pardini 2011's +6.8 % NRLMSISE-00 bias at 476 km).
4. **Uncertainty band on Cd·ρ** (excluding day-to-day density noise):
   - **solar maximum ×0.85–1.25.**
     - Low end: α = 1 with σ_t down to 0.5, with the NRLMSISE-00 high bias of 7–30 % taken out.
     - High end: DRIA α = 0.85 (Moe convention) or CLL-Walker, with no density correction.
     - Supporting checks: [Siemes2023] obs/NRLMSISE-00 = 0.7–0.9 at GRACE altitudes with α = 0.85, which
       gives 0.84–1.10 × code. [March2021] gives 0.61–0.99.
   - **solar minimum ≤ 450 km ×0.85–1.3; ≥ 500 km ×0.85–1.6.** CLL-Walker's 1.6–1.9 is treated as an
     outlier given [Bernstein2020].
5. **If you change density model** to NRLMSIS 2.x or DTM2020, which are lower by 13 % and 20–30 %
   respectively, use the *physical* Cd rows instead (e.g. DM α = 0.85 or SESAM). Do not stack the
   shape-factor multiplier on top. DTM2020 was fitted to TU Delft densities processed with α = 0.85
   DRIA [BruinsmaBoniface2021; Mehta2023].

### How big is the difference from the current setup
All values **(computed here)**:
- Fixed 1000 K / 16 amu S, with everything else equal (inertial speed, α = 1, σ_t = 1):
  - near solar maximum the code's Cd is lower by 2 / 3 / 4.5 / 6 % at 400 / 500 / 600 / 700 km;
  - near solar minimum it is higher by 3.5 % at 400 km (colder than 1000 K), equal at 500 km, and lower
    by 8 % at 600 km and 18 % at 700 km, because helium is missing.
- Inertial instead of air-relative speed in S: about −2.5 %.
- σ_t 0.9 instead of 1: −3 % (side term only).
- Cap 2.2 instead of the Sentman α = 1 value of 2.15–2.17: +1 %.
- α = 1 (the 2.2 cap corresponds to α ≈ 0.99): −5 to −20 % against α = 0.85–0.95.
- Combined, at α = 1: the code is 5–10 % below the Sentman total near solar maximum, equal at 400 km
  near solar minimum, and 22 % below at 700 km near solar minimum.
- Net, against the best estimate: the code is low by about 10 % near solar maximum and by 4–23 % near
  solar minimum (400 → 700 km). The band's low end is about −15 %, so it is possible the code overstates
  drag. The signs are not certain.

### What is established, partly studied, and uncertain
- **Established:**
  - Free-molecular flow and the panel closed forms for a convex can [Sinpetru2022b].
  - Diffuse, highly accommodated reemission near 200–300 km, including at grazing incidence on
    end-flying cylinders [MoeMoe2011; BowmanMoe2005].
  - Sentman/DRIA as the operational core [March2021; Siemes2023; Tuttas2024].
  - Per-species speed ratios from local T and composition [ADBSat-code; Mehta2023].
  - Side-wall drag is thermal, so hyperthermal models are unsuitable [Livadiotti2020].
  - Physical Cd rises with altitude [Pardini2011].
- **Partly studied:**
  - α at 400–500 km: sphere data at sunspot maximum, CHAMP/Swarm consistency analyses, inter-satellite
    constraints [MoeBowman2005; March2021; BernsteinPilinski2022].
  - Variable-α models fitted with NRLMSISE-00 below about 500 km [Pilinski2013; Walker2013].
  - Differences between α conventions [Tuttas2024].
  - DRIA vs CLL at 450–500 km [Mehta2023].
- **Uncertain:**
  - GSI above 500 km, especially He-rich air at solar minimum (σ_t, quasi-specular fraction): "remains
    unclear" [Mehta2023]; models may overstate Cd by up to 35 % [Bernstein2020].
  - Surface-material effects at high altitude [MoeBowman2005].
  - The absolute density scale: 20–30 % between model families [BruinsmaBoniface2021]; obs/NRLMSISE-00
    0.61–0.99 [March2021], 0.7–0.9 [Siemes2023]; NRLMSISE-00 bias +7–9 % below 500 km and about 0 % at
    630 km at sunspot maximum [Pardini2011].
  - Density errors: 1σ 10–15 % quiet and 30–60 % disturbed [Pardini2011, citing Volkov 2008 and Yurasov
    2004]; JB2008 9–10 % at 400 km against 16 % for Jacchia 70 [Tobiska2008]; DTM2020 obs/model scatter
    about 18–30 % at GRACE altitudes [Siemes2023]; NRLMSIS 2.0 has lower thermospheric N₂ and O than
    NRLMSISE-00 [Emmert2021].
  - **Not covered here:** solar-cycle forecast uncertainty (the runs use observed 2019/2024 indices).

---

## Appendix A — formulas and inputs used for the "computed here" numbers

- **Atmosphere:** pymsis 0.13.0 [pymsis], NRLMSISE-00 (version 0) and NRLMSIS 2.1. Observed F10.7 and
  Ap from CelesTrak SW-All.csv (downloaded by pymsis). Latitude 0. 24 local times (longitude 0–345° at
  00 UT). Every 4th day of 2019 and of 2024. Altitudes 400–700 km.
- **Species:** N₂, O₂, O, He, H, Ar, N, anomalous O (treated as O).
- **Averages** are density-weighted, i.e. drag-weighted: ⟨Cd⟩ = Σρ·Cd / Σρ. Orbital decay is
  proportional to ∫ρ·Cd.
- **Speed:** V = √(μ/r) − ω_E r (equatorial prograde, co-rotating air). s_k = V / √(2kT/m_k).
  T_w = 300 K.
- **Flat-plate DRIA drag** per unit plate area (ADBSat `coeff_DRIA.m`; γ = cos δ, δ measured from the
  windward normal):
  `C(γ) = P/√π + γ(1 + 1/(2s²))(1 + erf γs) + ½γ(V_r/V)[γ√π(1 + erf γs) + P]`, with P = e^(−γ²s²)/s.
  - Koppenwallner: (V_r/V)² = ½[1 + α(4kT_w/(mV²) − 1)].
  - Moe: (V_r/V)² = ⅔(1−α) + α·2kT_w/(mV²).
- **Cylinder end-first, cap reference:** C_D,k = C(1) + 12·C(0) + C(−1), with C(0) = 1/(s√π). Mixture:
  C_D = Σ_k (ρ_k/ρ)·C_D,k.
  - Check: for 500 km, 1300 K, 16 amu, inertial V and α = 1 this gives 3.187, the same as
    `sentman_check.log`.
- **SESAM, Walker DRIA and Walker CLL:** formulas as in Q2. K_s = 3. m_s = 65 amu unless stated.
  CLL from ADBSat `coeff_CLL.m` (Walker 2014 fitted parameters), with α_n,ads = 1,
  α_n,clean = max(0, 2α_s − 1) clipped to ≥ 10⁻³, σ_t = 1. CLL at α_n = 1 equals DRIA at α = 1 (checked:
  3.1161 vs 3.1161 for O at 1000 K).
- **Sphere** (shape factor): Sentman, `C_D = (2s²+1)/(√π s³)e^(−s²) + (4s⁴+4s²−1)/(2s⁴)·erf s + (2√π/3)(V_r/V)`
  [BowmanMoe2005 Eq. 2; Anton2024 Eq. 121].
- **Angle of attack:** side wall split into 720 azimuthal panels with γ = −sin ε·sin φ; caps at
  γ = ±cos ε; same reference area.
- **Scripts:** `cyl_cd.py` and `cyl_extra.py` in this session's scratchpad
  (`/tmp/claude-1000/-home-rsc-Desktop-repos-warpequisd-electron-thruster-3/9b541003-5c91-4358-840d-217928e23d22/scratchpad/`).
  This location is temporary; the formulas above are enough to reproduce the numbers.

---

## References (with what was actually read)

- [ADBSat-code] Crisp N.H., Mostaza-Prieto D., Sinpetru L., Livadiotti S., Aldakheel M. et al., ADBSat toolkit, GitHub `nhcrisp/ADBSat`, GPL-3.0, MATLAB. https://github.com/nhcrisp/ADBSat. *Read:* `accom_SESAM.m`, `accom_goodman.m`, `coeff_DRIA.m`, `coeff_sentman.m`, `coeff_CLL.m`, `coeff_schaaf.m`, `environment.m`, README.
- [Anton2024] Anton S.-V., Sousa Alves B., Siemes C., van den IJssel J., Visser P.N.A.M. (2024), "A Wave Scattering Approach to Modelling Surface Roughness in Orbital Aerodynamics", arXiv:2411.10874. *Read:* Sect. 4 (satellite application), Table 6, Eqs. 118–122.
- [Bernstein2020] Bernstein V., Pilinski M., Knipp D. (2020), "Evidence for Drag Coefficient Modeling Errors near and Above the Oxygen-to-Helium Transition", J. Spacecraft Rockets 57(6), 1246–1263, doi:10.2514/1.A34740. *Abstract only.*
- [BernsteinPilinski2022] Bernstein V., Pilinski M. (2022), "Drag Coefficient Constraints for Space Weather Observations in the Upper Thermosphere", Space Weather 20(5), e2021SW002977, doi:10.1029/2021SW002977. *Abstract only; full text blocked.*
- [BowmanMoe2005] Bowman B.R., Moe K. (2005), "Drag Coefficient Variability at 175–500 km from the Orbit Decay Analyses of Spheres", AAS 05-257, AAS/AIAA Astrodynamics Specialist Conf. https://spacewx.com/wp-content/uploads/2024/02/AAS_05-257_Drag_Coef_Variability.pdf. *Full text.*
- [BruinsmaBoniface2021] Bruinsma S., Boniface C. (2021), "The operational and research DTM-2020 thermosphere models", J. Space Weather Space Clim. 11, 47, doi:10.1051/swsc/2021032. *Abstract only.* Companion: Boniface C., Bruinsma S. (2021), J. Space Weather Space Clim. 11, 53, doi:10.1051/swsc/2021034 (abstract only).
- [CercignaniLampis1971] Cercignani C., Lampis M. (1971), "Kinetic models for gas-surface interactions", Transport Theory Stat. Phys. 1(2), 101–114, doi:10.1080/00411457108231440. *Bibliographic data only.*
- [Dey2025] Dey S., Anderson P.C., Bukowski A.L., Pilinski M.D. (2025), "Investigation of Gas-Surface Interactions and Neutral Atmospheric Properties and Their Impact on Satellite Drag Coefficients", Earth Space Sci. 12(5), e2024EA003998, doi:10.1029/2024EA003998. *Abstract only (ADS record via GFZ bibliography, OpenAlex).*
- [Emmert2021] Emmert J.T. et al. (2021), "NRLMSIS 2.0: A Whole-Atmosphere Empirical Model of Temperature and Neutral Species Densities", Earth Space Sci. 8(3), e2020EA001321, doi:10.1029/2020EA001321. *Abstract only.*
- [Emmert2015] Emmert J.T. (2015), "Thermospheric mass density: A review", Adv. Space Res. 56(5), 773–824, doi:10.1016/j.asr.2015.05.038. *Not accessed.*
- [Gallis2014] Gallis M.A., Torczynski J.R., Plimpton S.J., Rader D.J., Koehler T. (2014), "Direct simulation Monte Carlo: The quest for speed", AIP Conf. Proc. 1628, 27–36, doi:10.1063/1.4902571. *Bibliographic data only.*
- [Livadiotti2020] Livadiotti S. et al. (2020), "A review of gas-surface interaction models for orbital aerodynamics applications", Prog. Aerosp. Sci. 119, 100675, doi:10.1016/j.paerosci.2020.100675. *Full text (arXiv:2010.00489v3).*
- [Lord1991] Lord R.G. (1991), "Some extensions to the Cercignani–Lampis gas–surface scattering kernel", Phys. Fluids A 3(4), 706–710, doi:10.1063/1.858076. *Bibliographic data only.*
- [MacarioRojas2018] Macario-Rojas A., Smith K.L., Crisp N.H., Roberts P.C.E. (2018), "Atmospheric interaction with nanosatellites from observed orbital decay", Adv. Space Res. 61(12), 2972–2982, doi:10.1016/j.asr.2018.02.022. *Not accessed (blocked).*
- [March2019a] March G., Doornbos E.N., Visser P.N.A.M. (2019), "High-fidelity geometry models for improving the consistency of CHAMP, GRACE, GOCE and Swarm thermospheric density data sets", Adv. Space Res. 63(1), 213–238, doi:10.1016/j.asr.2018.07.009. *Not accessed; cited through March2021.*
- [March2021] March G., van den IJssel J., Siemes C., Visser P.N.A.M., Doornbos E.N., Pilinski M. (2021), "Gas-surface interactions modelling influence on satellite aerodynamics and thermosphere mass density", J. Space Weather Space Clim. 11, 54, doi:10.1051/swsc/2021035. *Full text (TU Delft repository).*
- [Mehta2014] Mehta P.M., Walker A., McLaughlin C.A., Koller J. (2014), "Comparing Physical Drag Coefficients Computed Using Different Gas–Surface Interaction Models", J. Spacecraft Rockets 51(3), 873–883, doi:10.2514/1.A32566. *Abstract only, with the numbers stripped.*
- [Mehta2023] Mehta P.M., Paul S.N., Crisp N.H., Sheridan P.L., Siemes C., March G., Bruinsma S. (2023), "Satellite drag coefficient modeling for thermosphere science and mission operations", Adv. Space Res. 72(12), 5443–5459, doi:10.1016/j.asr.2022.05.064. *Full text (TU Delft repository, CC BY).*
- [MehtaLinaresSutton2019] Mehta P.M., Linares R., Sutton E.K. (2019), "Data-Driven Inference of Thermosphere Composition During Solar Minimum Conditions", Space Weather 17(9), 1364–1379, doi:10.1029/2019SW002264. *Abstract only.*
- [Moe2004] Moe K., Moe M.M., Rice C.J. (2004), "Simultaneous Analysis of Multi-Instrument Satellite Measurements of Atmospheric Density", J. Spacecraft Rockets 41(5), 849–853, doi:10.2514/1.2090. *Bibliographic data; content via Tuttas2024.*
- [MoeBowman2005] Moe K., Bowman B.R. (2005), "The Effects of Surface Composition and Treatment on Drag Coefficients of Spherical Satellites", AAS 05-258. https://spacewx.com/wp-content/uploads/2024/02/AAS_2005_258_Surface_Effects_on_CD_of_Spheres.pdf. *Full text.*
- [MoeMoe2005] Moe K., Moe M.M. (2005), "Gas–surface interactions and satellite drag coefficients", Planet. Space Sci. 53(8), 793–801, doi:10.1016/j.pss.2005.03.005. *Not accessed; content only through Pardini2011 and Livadiotti2020.*
- [MoeMoe2011] Moe K., Moe M.M. (2011), "Gas-Surface Interactions in Low-Earth Orbit", AIP Conf. Proc. (27th Int. Symp. Rarefied Gas Dynamics), 1313–1318, doi:10.1063/1.3562825; volume number not confirmed. https://spacewx.com/wp-content/uploads/2020/07/P_SAT_MOE-6-29-AIP.pdf. *Full text.*
- [MoeMoeWallace1998] Moe K., Moe M.M., Wallace S.D. (1998), "Improved Satellite Drag Coefficient Calculations from Orbital Measurements of Energy Accommodation", J. Spacecraft Rockets 35(3), 266–272, doi:10.2514/2.3350. *Abstract only; cylinder result through MoeMoe2011.*
- [MostazaPrieto2014] Mostaza Prieto D., Graziano B.P., Roberts P.C.E. (2014), "Spacecraft drag modelling", Prog. Aerosp. Sci. 64, 56–65, doi:10.1016/j.paerosci.2013.09.001. *Not accessed (repository blocked).*
- [OliveiraZesta2019] Oliveira D.M., Zesta E. (2019), "Satellite orbital drag during magnetic storms", arXiv:1910.09622. *Full text; used only as a secondary summary of Sutton2009 and ValladoFinkleman2014.*
- [Pardini2011] Pardini C., Moe K., Anselmo L. (2011), "Thermospheric Density Model Biases at Sunspot Maximum", ISTI/CNR Technical Report, 6 Dec 2011. https://openportal.isti.cnr.it/data/2011/207053/2011_207053.pdf. *Full text.* Peer-reviewed version: Pardini C., Moe K., Anselmo L. (2012), "Thermospheric density model biases at the 23rd sunspot maximum", Planet. Space Sci. 67(1), 130–146, doi:10.1016/j.pss.2012.03.004 (bibliographic data only).
- [Pardini2010] Pardini C., Anselmo L., Moe K., Moe M.M. (2010), "Drag and energy accommodation coefficients during sunspot maximum", Adv. Space Res. 45(5), 638–650, doi:10.1016/j.asr.2009.08.034. *Not accessed; results through Pardini2011 and MoeMoe2011.*
- [Paul2022] Paul S.N., Sheridan P.L., Licata R.J., Mehta P.M. (2022), "Stochastic Modeling of Physical Drag Coefficient – its impact on orbit prediction and space traffic management", arXiv:2210.08364. *Full text.*
- [Pilinski2010] Pilinski M.D., Argrow B.M., Palo S.E. (2010), "Semiempirical Model for Satellite Energy-Accommodation Coefficients", J. Spacecraft Rockets 47(6), 951–956, doi:10.2514/1.49330. *Not accessed; the model form comes from Mehta2023 and its application from Sinpetru2022b; K unverified.*
- [Pilinski2013] Pilinski M.D., Argrow B.M., Palo S.E., Bowman B.R. (2013), "Semi-Empirical Satellite Accommodation Model for Spherical and Randomly Tumbling Objects", J. Spacecraft Rockets 50(3), 556–571, doi:10.2514/1.A32348. *Abstract; equations through Mehta2023 and ADBSat-code.*
- [pymsis] pymsis 0.13.0, Python wrapper of NRLMSISE-00 and NRLMSIS 2.x (SWxTREC). https://github.com/SWxTREC/pymsis. *Used for the computations.*
- [Sentman1961] Sentman L.H. (1961), "Free Molecule Flow Theory and Its Application to the Determination of Aerodynamic Forces", Lockheed LMSC-448514 (DTIC AD0265409). *Not accessed (DTIC blocked automated access).* The flat-plate and sphere forms used here agree with ADBSat `coeff_sentman.m` and BowmanMoe2005 Eq. 2.
- [Sheridan2022] Sheridan P.L., Paul S.N., Avendaño-Franco G., Mehta P.M. (2022), "Updates and improvements to the satellite drag coefficient Response Surface Modeling toolkit", Adv. Space Res. 69(10), 3828–3846, doi:10.1016/j.asr.2022.02.044. *Abstract only.*
- [Siemes2023] Siemes C. et al. (2023), "New thermosphere neutral mass density and crosswind datasets from CHAMP, GRACE, and GRACE-FO", J. Space Weather Space Clim. 13, 16, doi:10.1051/swsc/2023014. *Full text (DLR elib copy).*
- [Sinpetru2022a] Sinpetru L.A., Crisp N.H., Mostaza-Prieto D., Livadiotti S., Roberts P.C.E. (2022), "ADBSat: Methodology of a novel panel method tool for aerodynamic analysis of satellites", Comput. Phys. Commun. 275, 108326, doi:10.1016/j.cpc.2022.108326. *Bibliographic data; methods through the code.*
- [Sinpetru2022b] Sinpetru L.A. et al. (2022), "ADBSat: Verification and validation of a novel panel method for quick aerodynamic analysis of satellites", Comput. Phys. Commun. 275, 108327, doi:10.1016/j.cpc.2022.108327. *Full text (arXiv:2110.06118v2).*
- [SPARTA] SPARTA DSMC, Sandia National Laboratories. https://sparta.github.io (GPL; GitHub `sparta/sparta` reports GPL-2.0); `surf_collide` documentation https://sparta.github.io/doc/surf_collide.html. *Read.*
- [Sutton2009] Sutton E.K. (2009), "Normalized Force Coefficients for Satellites with Elongated Shapes", J. Spacecraft Rockets 46(1), 112–116, doi:10.2514/1.40940. *Not accessed; secondary summary only (OliveiraZesta2019).*
- [Tobiska2008] Tobiska W.K., Bowman B.R., Bouwer S.D. (2008), "Solar and Geomagnetic Indices for the JB2008 Thermosphere Density Model", SET TR 2008-002. https://spacewx.com/wp-content/uploads/2024/02/SET_TR2008_002.pdf. *Full text.*
- [TudatPy-docs] TudatPy API, `aerodynamic_coefficients` module. https://py.api.tudat.space/en/latest/aerodynamic_coefficients.html. *Read (latest version; installed version not checked).*
- [Tuttas2024] Tuttas F., Traub C., Pfeiffer M., Fichter W. (2024), "Generalized Treatment of Energy Accommodation in Gas-Surface Interactions for Satellite Aerodynamics Applications", arXiv:2411.11597. *Full text.*
- [ValladoFinkleman2014] Vallado D.A., Finkleman D. (2014), "A critical assessment of satellite drag and atmospheric density modeling", Acta Astronaut. 95, 141–165, doi:10.1016/j.actaastro.2013.10.005. *Not accessed; secondary summary only.*
- [Walker2013] Walker A., Mehta P., Koller J. (2013), "The Effect of Different Adsorption Models on Satellite Drag Coefficients", AAS 13-746, Adv. Astronaut. Sci. 150, 675–686. *Abstract (LANL record); fitted constants through Anton2024.*
- [Walker2014a] Walker A., Mehta P., Koller J. (2014), "Drag Coefficient Model Using the Cercignani–Lampis–Lord Gas–Surface Interaction Model", J. Spacecraft Rockets 51(5), 1544–1563, doi:10.2514/1.A32677. *Abstract, with the numbers stripped; constants through Mehta2023, WVU-RSM code and ADBSat `coeff_CLL.m`.*
- [Walker2014b] Walker A., Mehta P., Koller J. (2014), "Different Implementations of Diffuse Reflection with Incomplete Accommodation for Drag Coefficient Modeling", J. Spacecraft Rockets 51(5), 1522–1532, doi:10.2514/1.A32668. *Bibliographic data only.*
- [White2018] White C., Borg M.K., Scanlon T.J., Longshaw S.M., John B., Emerson D.R., Reese J.M. (2018), "dsmcFoam+: An OpenFOAM based direct simulation Monte Carlo solver", Comput. Phys. Commun. 224, 22–43, doi:10.1016/j.cpc.2017.09.030. *Bibliographic data; repository https://github.com/MicroNanoFlows/OpenFOAM-2.4.0-MNF.*
- [WVU-RSM code] WVU RSM Suite, GitHub `ASSISTLabOrg/WVU_RSM_Suite`, GPL-3.0, Python and C. https://github.com/ASSISTLabOrg/WVU_RSM_Suite. *Read:* `RSM_TPMC/model_evaluation_script.py` (Langmuir/Freundlich constants, Goodman clean-surface α, σ_t = 1).
