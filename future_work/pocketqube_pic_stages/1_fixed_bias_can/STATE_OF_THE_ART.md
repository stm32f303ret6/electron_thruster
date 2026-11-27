# State of the art: trapped electrons, weak collisions and PIC noise around a positively biased body

Literature review for the Start-up, Trapping, Collision and Collisional mass tests in
[`README.md`](README.md). Compiled 2026-11-22 from primary sources (journal pages, DOIs,
arXiv, theses, code source).

Access markers. **[full text]**: the paper itself was read. **[abstract only]**: only the
abstract or publisher front matter was read. **[via Rn]**: the claim is taken from a later
primary paper that cites it, and the original was not read. **[unverified]**: from general
knowledge, not checked against the source in this review. **[our arithmetic]**: our own
estimate from numbers in the README. Reference numbers [Rn] point to the list at the end.
Page numbers for R25, R31 and R32 are those of the arXiv PDFs. For R6 they are thesis pages.
For R11 and R14 they are journal pages.

## Bottom line

1. Steady-state probe theory (Bernstein–Rabinowitz, Laframboise, OML) leaves bound and trapped orbits empty by assumption. Time-dependent solvers fill them, through the start-up transient, noise or collisions. This is well documented [R1, R11, R9, R10, R6].
2. The closest precedent is Werner et al. 2022 [R25]. In long electrostatic PIC of an ion-attracting probe, PIC noise traps attracted particles, and the potential drifts monotonically for thousands of ion crossings. Trapped lifetimes grow with particles per cell. They argue the same mechanism applies to electrons, and they found the current barely changed. They added no collisions.
3. The weak-collision theory (Goree 1992; Lampe et al. 2001, 2003) gives three results. The trapped density is independent of ν. The time to reach it scales as 1/ν. The collisional addition to the collected current is about linear in ν [R16, R15, R14]. This is established for ion–neutral charge exchange. For e–e Coulomb scattering we found no quantitative study.
4. For the pending ν = 3×10⁵ s⁻¹ run, the literature predicts a similar trapped level, a 2–3× slower approach and a current excess of roughly 1/3 of +4 %. The current is not expected to be rate-independent. Two caveats: the noise channel is of comparable strength, and a finite cylinder can lose trapped orbits through chaotic orbits without any collisions.
5. Numerical collision times in 2D PIC scale with N_D, the macroparticles per Debye square: τ ~ N_D plasma periods [R28 via R31/R32, R31, R32]. Halving ppc should double the rate. Our 1.45 slope ratio is what an exact factor of 2 gives when slopes are read during saturation (1.33–1.46 [our arithmetic]).
6. Reducing the ion mass is exact for steady, collisionless electrostatic plasma at rest, provided ion velocities are scaled at fixed Tᵢ. It has been validated for electron collection up to +20 kTe/e [R25]. It does not shorten trapping that runs on electron time scales.
7. We found no probe, tether or spacecraft PIC paper that boosts collision rates to reach the weak-collision steady state and then extrapolates to the physical ν. The theory supports it [R14, R16, R25].
8. The WarpX binary model is accurate at our ν·Δt_coll ≈ 10⁻³. Two things need checking with a boosted Coulomb log: the σ_max cross-section cap, and energy conservation between unequal RZ weights [R44, R48, R49, R50].
9. Overall verdict: **partially covered.** The electron-attracting, high-bias (120–350 kTe/e) RZ case is not published as far as we found. So are the measured current impact, its ppc and ν scaling, and controlled weak collisions as the route to the physical state.
10. A short Physics of Plasmas paper is feasible. It needs a ν × ppc grid of at least 3 × 2 runs and an intercept fit (see Section 6 and the last section).

---

## 1. Trapped (bound) electron orbits around an electron-attracting body

### 1a. Steady-state collisionless theory excludes them

| Source | Finding | Bearing on us |
|---|---|---|
| Bernstein & Rabinowitz 1959 [R1] | Noted that occasional collisions would let attracted particles lose energy and be trapped. Called the trapped population "determined by collisions and most difficult to calculate", and restricted the theory to sizes where trapped particles cannot occur "to obtain a tractable problem" [via R14, p. 1500–1501]. | The founding theory leaves our bound (E < 0) orbits empty on purpose, and says collisions fill them. |
| Laframboise 1966, UTIAS Rep. 100 [R2] | Numerical collisionless probe theory with the attracted species' trapped orbits empty [via R11 §4.1, R13]. Not read. | Our "collisionless" reference has no trapped electrons by construction. |
| Laframboise & Parker 1973 [R3] | Orbit-limited (OML) design conditions [unverified: content not read]. | The OML ceiling is the bound we quote (I/I_OML ≈ 0.18). |
| Sanmartín & Estes 1999 [R4] | Find the OML regime of cylinders at high bias (R_max(Φ) > λ_D at tether biases), and that "trapped-orbit effects are negligible for tether conditions" [abstract only]. | For thin wires in OML the trapped effect is small. Our body is 2.5 λ_D, well below OML (sheath-limited), where shielding by trapped electrons can matter. |
| Chiabó & Sánchez-Arriaga 2021, JCP [R11] | Stationary Vlasov solvers "neglect the contribution of the trapped population"; "this can lead to incorrect solutions"; "particles can be trapped due to collisions and/or during transient phases" (§4.1, p. 7). For a cylinder at rest, trapped particles only change the potential profile. For non-axisymmetric (elliptic) probes, trapped orbits are chaotic and the trapped/untrapped boundary is fractal (§4.2) [full text]. | Our finite cylinder conserves only E and L_z, so its orbits in (r, z) are not integrable either. Some bound orbits can therefore leak onto the body without collisions (Section 2). |
| Choinière & Gilchrist 2007 (KiPS-2D) [R8]; Choinière 2004 thesis (cited in R11) | Steady-state kinetic (backward-tracing) solver for tethers [abstract only]. R11 attributes a lack of convergence in the thesis partly to trapped-particle and filamentation issues [R11 §1]. | Backward-tracing solvers like KiPS cannot represent our census population. |
| Laframboise & Sonmor 1993, JGR [R5] | Magnetized electrodes: "steady-state collisionless particle dynamics predicts … a toroidal region of trapped orbits"; scattering "by collisions or possibly turbulent fluctuations in this region may also increase current collection" [abstract only]. | Same idea in the magnetized case: scattering into trapped orbits changes the current. |

### 1b. Time-dependent solvers fill them

| Source | Method | Finding | How handled |
|---|---|---|---|
| Onishi 2002, MIT PhD thesis [R6] (with Martínez-Sánchez, Cooke, Sanmartín) | 2D PIC of a bare tether, +25 kTe/e and above | Electrons with E < 0 appear (Sec. 3.2.14, p. 91; Sec. 4.5.5, pp. 114–116). Attributed to "particle-field interactions" and fluctuations (p. 103), and numerically to accumulated leapfrog energy error in the concave sheath potential (p. 115–116). In flowing unmagnetized runs, "the excess current over the 2D OML is due to the trapped electrons" (Fig. 4-6, p. 105). In the nominal magnetized case the trapped-electron current is "negligible" (p. 116). The quiescent check gave currents "just below the Laframboise solutions", within 5–8 % (Sec. 4.1, p. 98) [full text]. | Trapped electrons that leave the domain are reinjected at once with the same total energy (p. 91). Sub-cycling is used to cut energy error. No collisions. |
| Sánchez-Arriaga 2013 [R9] | Direct (Eulerian) Vlasov, bias switched on suddenly | The sheath overshoots, then recovers a steady state. Phase-space diagrams "revealed the presence of a trapped population". Its dependence on probe radius is compared with stationary theory [abstract only]. | Trapping comes from the switch-on transient. This is our bulk-fill effect. |
| Sánchez-Arriaga & Pastor-Moreno 2014 [R10] | Same, flowing mesothermal plasma, electron-attracting | Two trapped-electron populations: one orbiting the probe, one confined at the front. The front population neutralizes reflected ions [abstract only]. R11 calls trapping "a fundamental component of the solution" there (§4.1). | Relevant to later LEO-flow stages: trapped electrons are physical and needed for quasineutrality. |
| Sánchez-Arriaga et al. 2018 (magnetic nozzles) [R12] | Non-stationary Vlasov | Trapped electrons exist, but at a much smaller fraction than heuristic stationary models assumed [via R11 §4.1]. | Transient-filled populations can differ from the steady-state guesses. |
| Pletnev & Laframboise 2006 [R13] | Laframboise iteration plus Monte Carlo collisions, cylinder | Collisional trapped populations included. Collisionless theory holds for attracted electrons when ionization is unimportant. For attracted ions, charge exchange in the sheath dominates the current increase [abstract only]. | Elastic e–neutral collisions barely change electron energy, so they cannot make E < 0. That fits "no effect for electrons". e–e Coulomb collisions exchange energy and can. |
| **Werner et al. 2022, Phys. Plasmas** [R25] | 2D Cartesian electrostatic PIC (VSim), cylinder r_p = 0.71 λ_D, V = −20 T/e (ion-attracting), m_i = m_e, runs to 8×10³ L/v_th,i, 7.4 / 110 / 1700 ions per cell | "Fluctuations in the potential due to stochastic particle noise can reduce particle energy, allowing particles … to become trapped." The potential changes "by small amounts, but monotonically" over thousands of ion crossings, by O(0.05 T/e). The age distribution follows dN/dτ ∼ τ^−0.8 (a random walk in energy). The cutoff lifetime grows with ppc: ~200, ~10³ and ≥5×10³ L/v_th,i. The probe current did converge. The noise is described as "numerical Coulomb collisions"; trapping is "roughly independent of the collisionality", and the same mechanism "applies similarly to electrons … when the probe attracts electrons" (§VIII, pp. 13–16) [full text]. | The closest precedent. They did not add physical collisions and did not quantify the current change from trapping. They suggest one should "determine the minimum number of macroparticles per cell to ensure all trapping effects arise from physical collisions". In practice, "a few percent" accuracy needs O(10) ppc and a few L/v_th,i. |
| Delzanno & Tang 2014 PRL [R26] | PIC plus "OML+" theory | For emitting (positive) grains, OML breaks down "due to potential well effects on trapped electrons". A trapped/passing boundary approximation fixes it [abstract only]. | Different geometry (emitted electrons in a non-monotonic well), same lesson. |

**Spacecraft and probe codes.** We found no primary source on trapped attracted-species orbits
around positive bodies in PTetra [R51], the m-NLP / CubeSat needle-probe studies [R52, R53],
EMSES [R54], NASCAP-2k [R55] or SPIS. Their documentation was not accessible here (DTIC and
SPIS pages blocked). **[unverified]**: whether any of them treats or excludes trapped orbits.
The same holds for CPIC [R56]. Darian et al. 2019 [R61] report PIC probe currents in "good
agreement" with OML-type theory [abstract only], with no trapping analysis. Sanmartín et al.
2008 [R7] compared tether asymptotic theory with steady Vlasov (KiPS) and PIC. They agree on
sheath radius and on the current falling below OML at larger radii [abstract only, via search
summary]. No trapped-orbit result was visible.

**Did anyone quantify the current change, the time scale, and the handling?**
- Current: Onishi [R6] for tethers (trapped electrons carry the excess above 2D OML in flowing runs; negligible in the magnetized nominal case). Werner [R25] for an ion-attracting probe (current converged, potential still drifting). Nothing found for an electron-attracting body at 120–350 kTe/e. Our 3–4 % effect and its sign are not in the literature.
- Time scale: Werner [R25]: thousands of ion crossings with m_i = m_e, lengthening as ppc grows. No study gives a trapping time constant against ppc or ν.
- Handling: excluded by construction (stationary solvers [R11]); reinjection with conserved energy (Onishi [R6]); run long, or accelerate the ions (scaled mass / SLPIC [R25]); suggest physical Coulomb collisions (Werner, not done). We found no paper that adds controlled collisions to reach the weak-collision steady state.

---

## 2. Collisions creating trapped populations in the weak-collision limit

| Source | Finding |
|---|---|
| Goree 1992 PRL [R16] | Ions trapped by a dust grain after a collision. "At steady state, N_trap is independent of the collisional mean free path" (balance of capture and loss) [abstract only]. Monte Carlo confirmation [via R14]. |
| Zobnin, Nefedov, Sinel'shchikov, Fortov 2000 JETP [R17] | A more detailed Monte Carlo found n_t(r) and a self-consistent φ(r). The trapped density "is indeed large" [via R14, p. 1501]. |
| Lampe, Gavrishchaka, Ganguli, Joyce 2001 PRL [R15] | Charge-exchange collisions build up negative-energy trapped ions. They "dominate the shielding cloud" and "substantially increase the ion current … even when the mean-free path is much greater than the Debye length" [abstract only]. |
| **Lampe et al. 2003 Phys. Plasmas 10, 1500** [R14] | Full analytic theory [full text]. (i) The trapped density is independent of ν because creation and loss are both ∝ ν; "the time necessary to reach steady state is inversely proportional to ν" (p. 1509–1510). (ii) Collisional flux F_coll ≈ (r_T³ / a²λ_mfp) F_th (Eq. 30), added to OML (Eq. 31). It is linear in 1/λ_mfp ∝ ν, and "roughly proportional to ν, but nonetheless very large" (p. 1512–1513). (iii) Trapped density "is actually largest in the limit ν → 0" (p. 1513). (iv) The weak-collision assumption: few collisions per transit of the well or per orbit, roughly λ_mfp ≫ λ_D (p. 1501). Cases ν λ_D / v_th = 5×10⁻⁵ and 0.037 are in this limit; 0.47 "pushes the limits" (p. 1512). |
| Sternovsky, Robertson, Lampe 2003 Phys. Plasmas [R18] | Cylindrical probe. Charge exchange swaps fast sheath ions for slow ones, which are more likely to be collected. The effect matters even at λ_mfp ≈ 10³ λ_D. Measured CX current rises "nearly linearly" with neutral pressure [abstract only]. Companion experiment J. Appl. Phys. [R19] and orbiting-ion paper [R20], titles only. |
| Khrapak et al. 2005 PRE [R21] | Measured grain charges several times below OML. Attributed to ion–neutral collisions; MD simulations and a simple collisional model agree [abstract only]. The often-quoted weakly collisional flux √(8π) a² n v_T [1 + zτ + 0.1 (zτ)² λ_D/ℓ] **[unverified: seen only as quoted in later papers]**. |
| Hutchinson & Patacchini 2007 Phys. Plasmas (SCEPTIC) [R22] | Self-consistent PIC with CX at given ν, floating sphere. Agrees with theory at low and high collisionality. Enhancements up to 5× above OML "over a restricted range of collisionality". An analytic fit spans the whole range [abstract only]. Low-ν slope and trapped-ion discussion not seen. |
| Gatti & Kortshagen 2008 PRE [R23] | Analytic charging model across collisionality, checked against MD/Monte Carlo [abstract only]. Extended to cylindrical probes and compared with EDIPIC PIC (DOE report [R24], abstract only). |

**(a) Is the steady trapped density independent of ν?** Yes, for ion–neutral charge exchange in
the weak-collision limit [R16, R14, R15], and Werner [R25] argues the same for noise-driven small
kicks. Three caveats.
1. It needs collisions to be the *only* loss of trapped particles. Werner [R25 p. 15–16]:
   "this applies in the collisionless limit only if there is not some other escape mechanism".
   For example, asymmetries can make orbits "increasingly eccentric until [they] intercept the
   probe". Our closed finite cylinder has only E and L_z conserved, so part of the bound phase
   space can be chaotic and leak to the body without collisions [R11 §4.2]. On that part the
   density is ∝ ν × (collisionless lifetime) and goes to zero as ν → 0 **[our inference]**.
2. Self-consistency: trapped charge lowers the well depth, which slightly lowers the trapped
   density [R14 p. 1513].
3. The level depends on the "temperature" of the scattering bath relative to the well depth,
   not on ν (see (c)).

**(b) Is the collisional current increase linear in ν, vanishing as ν → 0?** Yes, to first
order: Lampe Eq. (30)–(31) [R14] and Sternovsky's experiment [R18]. It saturates or peaks at
intermediate collisionality [R22]. There is a related collisionless effect. Near a collecting
electrode the electron distribution has a loss-cone (depleted) shape set by the electrode's
angular size, and collisions refill it [R27, abstract only]. Jubin et al. [R31, p. 37] note that
numerical diffusion in 2D PIC refills the loss region and raises wall fluxes. That cuts the
other way from our collisionless runs, where the current *fell* as noise-driven trapping grew.

**(c) Charge exchange vs Coulomb scattering.**

| | Ion–neutral charge exchange (dust and probe papers) | e–e Coulomb (our runs) | PIC noise |
|---|---|---|---|
| Kick per event | Large: the ion is replaced by a neutral-temperature ion, E → −eφ(r) + O(kT_n) in one step; L → ~0, so it often falls onto the grain next [R14 p. 1501] | Small-angle and diffusive (Fokker–Planck); E and L random-walk; trapping happens by diffusion across E = 0 | Fokker–Planck-like drag plus diffusion from the fluctuation spectrum [R31, R32]; energy not exactly conserved |
| Bath | Fixed cold neutrals (T_n ≪ T_e) | The electrons themselves (non-linear, energy-conserving); one electron is trapped only if another gains energy | Numerical fluctuations; not characterized in a non-uniform sheath |
| Steady level | Independent of ν [R14, R16] | Independent of ν expected by the same balance argument, if no collisionless loss [R25, qualitative] | Independent of ppc expected by the same argument [R25]; our 8/16 ppc fitted levels agree (0.187 ± 0.009 vs 0.179 ± 0.031) |
| Current change | Up, ∝ ν [R14, R18] | Up 4 % at ν = 10⁶ (our run) | Down, as trapped shielding grows (our runs). Not reported elsewhere |

Elastic e–neutral collisions conserve electron energy to O(m_e/M). They scatter angular momentum
(loss-cone refill) but cannot create E < 0 electrons. That is consistent with Pletnev &
Laframboise's "collisionless theory holds for electrons" [R13]. The loss-cone analogue in stellar
dynamics (stars bound to a black hole, consumed through a diffusively refilled loss cone, with a
consumption rate ∝ relaxation rate in the "empty loss cone" regime) is the same mathematics
[R57, R58, R59] **[unverified: standard result, papers not re-read]**.

**Electron-attracting analogues found:** Werner [R25] (by argument only), Laframboise & Sonmor
[R5] (magnetized), Onishi [R6] (tether PIC, no collisions), Delzanno & Tang [R26] (emitted
electrons). None quantifies e–e Coulomb trapping around a positive body.

---

## 3. Numerical (noise-driven) collisionality of PIC

| Source | Finding |
|---|---|
| Hockney 1971 JCP [R28] | 2D thermal PIC measurements of collision and heating times. The empirical rule as restated in [R32 Eq. 4]: τ_num ω_p ∝ N_DM + N_CM, i.e. ∝ N_DM (1 + (Δ/λ_D)²), with N_DM = macroparticles per Debye square and N_CM = per cell [via R31, R32]. |
| Okuda & Birdsall 1970 [R29] | Finite-size particles reduce drag and diffusion. The reduction is small for v ≫ v_th, where fast particles act like point charges [via R31, p. 13]. |
| Birdsall & Langdon (textbook) [R30] | States the numerical collision operator [via R31]. Not read. |
| Turner 2006 Phys. Plasmas [R34] | In **1D**, adding Monte Carlo collisions shortens the numerical thermalization time by up to 3 orders of magnitude [abstract only]. R31 explains this: 1D numerical relaxation is ∝ N_D² ("kinetic blocking"), which MCC disrupts (also Lai et al. [R35], title only). "There is no such distinction in 2D"
(τ ∝ N_D) [R31, p. 14–15]. So our added e–e collisions should not amplify the noise scattering the way they do in 1D **[inference]**. |
| Touati et al. 2022 PPCF [R33] | Kinetic theory of the PIC collision operator [via R31]. |
| Melzani et al. 2013 A&A [R36] | Numerical collision and thermalization times scale with the number of superparticles per cell [abstract only]. |
| **Jubin et al. 2024 Phys. Plasmas 31, 023902** [R31] | Drag and diffusion coefficients for 2D PIC. They scale as 1/N_D,PIC; thermalization takes "roughly comparable to N_D,PIC τ_pe" (§3.2). They fall off with velocity *more slowly* than Landau (Coulomb) coefficients (p. 13). Hockney's rule matches the theory to order of magnitude. Numerical parallel diffusion refills loss regions and raises wall fluxes; "bear in mind when using PIC codes to simulate plasmas which contain populations of trapped cold electrons" (p. 37) [full text]. |
| **Park, Moore, Baalrud 2026 Phys. Plasmas 33, 073906** [R32] | PIC collision times from velocity-autocorrelation decay in 1D, 2D and 3D match Okuda–Birdsall–Langdon theory, with "convergence to the expected 1/N_DM scaling". They warn of "false convergence with respect to macroparticles per cell". The ratio τ_num/τ_phys is species-independent [full text, §I–III read in part]. |
| Werner, Adams, Cary 2025 [R60] | Smoothing suppresses particle noise and velocity diffusion in 1D electrostatic PIC [abstract only]. |

**RZ-specific.** We found no study of numerical collisionality in RZ geometry. What exists:
- Ring macroparticles at r ≫ λ_D interact like 2D rods, so the 2D theory (N_D per Debye square)
  should apply in our sheath at r = 2.5–8 λ_D **[inference]**.
- Variable radial weights are standard. Poorly resolved weights near the axis made density
  "artificially large" in RZ PIC/MCC [R37, abstract only]. Density-conserving and symmetric
  weighting near the axis: [R40, R39] (titles only).
- Lehe et al. 2026 (WarpX authors) [R38, abstract only]: with unequal weights, PIC relaxes to an
  *unphysical* equilibrium. Low-weight particles end up hotter, high-weight ones colder, on the
  numerical-collision time scale. WarpX RZ weights scale with r, so this is a possible bias on the
  trapped population that also scales as 1/ppc.

**Numbers for our runs [our arithmetic].**
- N_D,PIC = ppc · (λ_D/Δ)² = 16 · 16 = 256 at 16 ppc, and 128 at 8 ppc.
- With "τ ~ N_D,PIC τ_pe" [R31]: τ_num ≈ 22 µs (16 ppc) and 11 µs (8 ppc) if τ_pe = 2π/ω_pe = 87 ns. It is 3.5 and 1.8 µs if τ_pe = 1/ω_pe; the definition in R31 was not resolved from the extracted text.
- The fitted trapping τ are 17.6 ± 6.6 µs and 10.6 ± 1.5 µs, inside that bracket.
- Velocity dependence: sheath electrons reach v ≈ 15 v_th,e. Physical e–e rates fall as v⁻³; the 2D numerical ones fall more slowly [R31]. So noise outweighs physical Coulomb scattering by even more in the sheath than in the bulk.

**Why 1.45× and not 2×?**
1. *Mostly the measure.* The README compares mean slopes over 5–13 µs, while the 8 ppc run is
   already saturating. Take an exponential approach with equal f∞, τ₈ = 10.6 µs and τ₁₆ = 21.2 µs
   (an exact factor of 2). The mean-slope ratio over 5–13 µs is then 1.33 for a start at
   t₀ = 0 and 1.46 for t₀ = 2 µs **[our arithmetic]**. The observed 1.45 is what a factor of 2
   produces. The fitted τ ratio, 1.7 ± 0.7, is consistent with 2. Compare fitted rates, not slopes.
2. *Channels that do not scale with ppc.* Trapping needs a time-varying φ [R25 p. 14]. That
   includes the switch-on ringing at ω_pe ("barely damped"), the ion clearing, and the potential
   drift itself. Leapfrog energy error in a concave sheath potential is deterministic and depends
   on dt [R6 pp. 115–116]. A rate a + b/ppc with a ≈ 1.2 b/16 would also give 1.45
   **[our arithmetic]**. Tests: ramp the bias on, halve dt.
3. *The classifier.* φ is noisier at 8 ppc, so some "bound" counts are misclassified (README).
4. *Unequal-weight relaxation* [R38] and the velocity dependence of numerical coefficients
   [R31]. These change the prefactor but should keep the 1/N_D scaling.

---

## 4. Artificially reduced ion mass

| Source | Finding |
|---|---|
| **Werner et al. 2022** [R25] | For steady-state collisionless electrostatic (Vlasov–Poisson) systems, the reduced-mass solution "can be scaled to the solution for the real mass ratio, with no approximation"; "the self-consistent electrostatic field is independent of the mass ratio". Ions must be loaded at the same Tᵢ, i.e. with v_th scaled by √(m_i/m_i′), and any drift scaled the same way. Validated on a cylindrical probe (r_p = 0.71 λ_D) in e–Ar plasma, V = −20 … +20 T/e. True mass (≈7×10⁴), m_i = m_e and SLPIC gave currents "always quite close together compared with the statistical error". The error against OML, common to all three methods, was about 10 % at e\|V\|/T = 20 (§VII). Approaches to steady state can differ between methods, "including different field fluctuations" (§VIII) [full text]. |
| Onishi 2002 [R6] | Used a "hypothetical mass ratio (mi/me = 1)" for the quiescent tether case: ions are Boltzmann-like, and the ion density does not depend on mass, as in Laframboise's calculation (pp. 59, 98). Switched to the real atomic-oxygen mass for flowing cases (p. 70) [full text]. |
| Totorica, Lezhnin, Fox 2026 CPC [R41] | A reduced mass ratio changes particle collisionality. Species-dependent scaling factors restore inter- and intra-species rates [abstract only]. Relevant only if e–i or i–i collisions are added. |

Bearing on us:
- Our 25 vs 100 mₑ agreement within 1 % at equal absolute time is what the exact scaling
  predicts for the steady state.
- The 1.6 % gap at equal ion crossings is a time-dependent trapping effect. The scaling theorem
  does not cover it.
- With **e–e collisions only**, the equivalence should still hold in steady state: ions stay
  collisionless and enter only through Poisson, and the electron operator does not involve m_i
  **[our inference]**.
- Werner used the scaled mass to *speed up ion trapping*. For electron-attracting bodies the
  trapping runs on electron time scales, so a lighter ion does not shorten it (README finding,
  not in the literature).
- For later flowing-plasma (ram) stages, the drift must be scaled too [R25].

**Verdict:** established for steady, collisionless, non-flowing plasma. Not validated at
120–350 kTe/e, at r = 2.5 λ_D, or with trapping or collisions present.

---

## 5. Boosted collisions as a relaxation device, and binary-collision accuracy

**Precedent.**
- *Theory supports it.* The weak-collision steady state is independent of ν, and the time to
  reach it is ∝ 1/ν [R14 p. 1509–1510, R16]. Raising ν inside the weak-collision window
  therefore shortens the run without changing the trapped level (the current is another matter;
  see 2(b)).
- *Practice.* Hutchinson & Patacchini [R22] and Patacchini & Hutchinson (PRL 2008, arXiv
  0804.1556; abstract only) scan charge-exchange ν in SCEPTIC as a physical parameter, not as a
  convergence trick. Totorica et al. [R41] deliberately rescale collision rates in scaled PIC to
  hit a target collisionality. Werner [R25] suggests adding physical Coulomb collisions and
  finding the ppc at which they dominate noise, but did not do it.
- *Gap.* We found no probe, tether, dust or spacecraft PIC paper that boosts Coulomb collisions
  to reach the weak-collision steady state and extrapolates to ν → ν_phys.
  **Apparently open.**

**Weak-collision window for us [our arithmetic].**
- With v_th = (2kTe/m)^½ = 2.0×10⁵ m/s, Lampe's parameter ν λ_D / v_th is 0.010 at
  ν = 10⁶ s⁻¹, 0.003 at 3×10⁵ and 1.6×10⁻⁵ at the physical 1.6×10³. All are in his weak range.
- On the domain scale, ν L / v_th is about 0.4 at 10⁶ s⁻¹. Collisions then begin to reshape the
  injected one-sided Maxwellian and refill the loss cone over the whole presheath [R27]. Part
  of the +4 % may come from that rather than from the well.
- The useful window is ν_noise ≪ ν ≪ v_th/L ≈ 2.5×10⁶ s⁻¹. With ν_noise ~ 1/τ_num ≈ 5×10⁴–3×10⁵ s⁻¹
  at 16 ppc (Section 3), the window is narrow. More ppc widens it.

**Binary Coulomb model (Takizuka–Abe [R42], Nanbu [R43], Pérez [R44]; WarpX [R50]).**
- *Coulomb log.* With a fixed `CoulombLog`, lnΛ enters only as a multiplier of the cross-section,
  σ_eff = π b₀² lnΛ (WarpX `UpdateMomentumPerezElastic.H`). A value of 8090 means nothing as an
  impact-parameter ratio, but it scales the small-angle (Landau) rate uniformly.
- *Time step.* Accuracy needs a small normalized path s₁₂ ~ ν Δt_coll per collision call. Nanbu
  has smaller time-step errors than Takizuka–Abe [R45]. Statistical noise can mask time-step
  error [R47]. Accuracy of Nanbu's operator: [R46] (title only). Ours: ν Δt_coll = 10⁶ × 20 ×
  5.75×10⁻¹¹ ≈ 1.2×10⁻³, which is fine. WarpX defaults to Bobylev's angle sampling,
  cos χ = 1 − min(s₁₂, 2) [R50].
- *σ_max cap (new with a large lnΛ).* WarpX limits σ_eff ≤ σ_max = 1/(n r_min), with
  r_min = (4πn/3)^−⅓, so the mean free path stays at least the interparticle spacing (Pérez §II.C
  [R44, R50]). At n₀ and lnΛ = 8090 the cap binds for pairs with v_rel ≲ 3.9×10⁴ m/s
  (≈0.27 v_th,e), roughly 0.2 % of thermal pairs **[our arithmetic]**. The effect is a modest
  reduction of the nominal ν, larger where n is higher.
- *Unequal weights (RZ).* Binary pairing with unequal weights gave wrong scattering frequencies
  in the original weighted scheme [R48]. WarpX uses the Angus et al. 2025 effective density
  n₁₂ = w_max·N/dV [R49, R50]. Per-collision energy and momentum are *not* exactly conserved
  unless `collisions.correct_energy_momentum = 1`, which is off by default [R50 docs]. Our
  configuration (`simulation.py`, `picmi.CoulombCollisions`) does not set it. A boosted rate
  boosts any such error.
- *RZ restriction.* WarpX RZ collisions require `n_rz_azimuthal_modes = 1`, i.e. axisymmetry
  [R50 docs]. We satisfy this.

---

## 6. Verdict

| Question | Status | Key sources |
|---|---|---|
| 1. Steady-state theory excludes trapped orbits; time-dependent runs fill them | **Well established** | R1, R11, R9, R10, R6, R25 |
| 1. Their effect on electron current for a high-bias positive body, its time scale and handling | **Partially studied** (tethers [R6], ion-attracting probe [R25]); not for our regime | R6, R25 |
| 2(a) Trapped level independent of ν (weak collisions) | **Well established** for ion–neutral charge exchange; **argued, not shown** for small-angle and Coulomb kicks; fails if collisionless leaks exist | R16, R14, R15, R25 |
| 2(b) Collisional current increase ∝ ν | **Well established** for ions, theory and experiment | R14, R18, R22 |
| 2(c) e–e Coulomb trapping around a positive body | **Apparently open** | — |
| 3. Numerical collisionality ∝ 1/N_D (2D) | **Well established** for uniform plasmas; **partially** for sheaths and trapping [R25, R31]; **open** for RZ | R28, R29, R31, R32, R38 |
| 4. Reduced ion mass | **Well established** for steady, collisionless, non-flowing plasma (exact scaling); **partially** with trapping or collisions, at high bias, and for transients | R25, R6, R41 |
| 5. Boosted collisions to reach the weak-collision steady state | **Apparently open** in probe, tether and spacecraft PIC; theory supports it | R14, R16, R25 |
| 5. Binary-collision accuracy | **Well established** (time step, weights); large-lnΛ effects (σ_max cap) **not discussed** in the literature, but visible in the code | R44, R45, R47, R48, R49, R50 |

**Is our topic already published?** Partly.
- *Published:* noise-driven trapping in long electrostatic PIC of a probe, slow monotonic drift,
  lifetimes that grow with ppc, and the Goree analogy. All are in Werner et al. 2022 [R25], for
  an ion-attracting 2D probe at 20 T/e with m_i = m_e. The weak-collision theory for
  charge-exchange ions is in [R16, R14].
- *Not found:*
  - the electron-attracting, closed-body RZ case at 120–350 kTe/e;
  - a measured 3–4 % effect on the *collected current*, of opposite sign for noise and Coulomb
    collisions;
  - trapping rates against ppc, compared with the Hockney/Jubin N_D scaling;
  - controlled e–e collisions used to reach the weak-collision state, with the trapped level
    shown independent of ν and the current extrapolated to ν_phys;
  - the observation that a lighter ion mass does not speed up electron-time-scale trapping.

**What a short paper needs to show.**
1. Trapping rate ∝ 1/N_D,PIC at three or more ppc (8/16/32), by fitted rates, set against
   R28/R31/R32 estimates.
2. Trapped level and current against ν at three or more boosted rates plus ν = 0, at two ppc.
   Show the level is ν-independent (or find the chaotic-leak part), and that the current is
   linear in ν with a well-defined intercept.
3. A check of the reference against stationary theory: a Laframboise/OML-type current with
   trapped orbits empty, or a steady Vlasov solve.
4. Ion-mass independence at fixed ν (the scaled-mass theorem [R25] with collisions).
5. Numerical hygiene: dt, the bias ramp, energy conservation of the collision operator
   (`correct_energy_momentum`), and the σ_max cap.
6. The physical message. Give the settled current at the physical ν_ee (the intercept I* with
   its error), next to the collisionless value. Show that the collisionless PIC "steady state"
   is set by noise and run length, not by physics.

**Venues.**
- *Physics of Plasmas* is the best fit; R25, R14, R22, R31 and R32 are all there.
- *IEEE Trans. Plasma Sci.* suits an applied spacecraft/tether framing.
- *J. Comput. Phys.* or *Comput. Phys. Commun.* only if the emphasis is a general protocol
  (ppc/ν design, a WarpX implementation) with broader tests.
- *JGR Space Physics* only if tied to a space measurement or mission current.
- *Plasma Sources Sci. Technol.* only if framed as electron-saturation Langmuir probes in lab
  plasmas.

**Prediction for the pending ν = 3×10⁵ s⁻¹ run (from the literature).**
- *Trapped level.* Close to the ν = 10⁶ level (~0.15) if Coulomb scattering dominates noise
  and there is no collisionless leak [R14, R16]. Reached about 3× more slowly, *minus* the
  noise contribution, which acts at a comparable rate (ν_noise ≈ 0.5–3×10⁵ s⁻¹ equivalent). So
  it may not have levelled off by 23 µs, and it may sit between the collisional ~0.15 and the
  noise-driven 0.18–0.22.
- *Leak test.* A level clearly *below* 0.15 that scales with ν would point to chaotic loss of
  bound orbits to the finite body [R11, R25].
- *Current.* **Not rate-independent.** The collisional enhancement is ∝ ν to first order
  [R14 Eq. 30–31, R18]. A linear interpolation between the collisionless value (0.358–0.370 mA,
  depending on the reference) and 0.3856 mA at 10⁶ gives about **0.366–0.375 mA**
  **[our arithmetic]**. A reading near 0.386 mA would mean the +4 % is set by the
  (rate-independent) trapped shielding rather than by collisional flux. That would be a new
  result.

---

## What this means for our runs

1. **Read ν = 3×10⁵ with a joint fit.** Fit f(t) and I(t) with shared f∞ and separate τ.
   Check whether 1/τ ≈ c·(ν + ν_noise), with ν_noise from the collisionless τ. Report dI/dν.
2. **Add ν = 10⁵ s⁻¹ (16 ppc)** to get three collisional points. Fit I(ν) = I* + aν, and
   f∞(ν) for a constant or ∝ ν part. The physical value is I(ν_phys ≈ 1.6×10³) ≈ I*.
3. **Add one 32 ppc run** (collisionless, or ν = 3×10⁵). This tests the 1/ppc trapping rate
   and widens the ν_noise ≪ ν window. Cost is field-solve dominated (8 ppc took 2.85 h vs 3.28 h
   at 16), so 32 ppc should be affordable. Design target: I = I* + aν + b/ppc.
4. **Fit rates, not window slopes,** when comparing ppc (Section 3, item 1).
5. **Turn on `collisions.correct_energy_momentum = 1`** in one ν = 10⁶ rerun. RZ weights are
   unequal and the rate is boosted ×625. If the current moves by more than 0.5 %, keep it on.
6. **Ramp the bias on** over ≳10 plasma periods in one collisionless run, and halve dt in
   another. Together these size the ppc-independent trapping (ringing, leapfrog error).
7. **Ion mass:** keep 25 mₑ with e–e collisions only (scaled-mass equivalence [R25]). Set run
   length in µs by trapping or collision relaxation, not by ion crossings. Scale the drift too
   once the plasma flows.
8. **Report** the settled current as the weak-collision value I*, with the collisionless
   noise-limited value at the same time and the ν = 10⁶ value as a bracket. State ν·L/v_th, so
   readers can see whether the presheath was collisional.

---

## References

Access: F = full text read; A = abstract or front matter only; V = via the cited later paper;
T = title or record only; U = content unverified.

- [R1] I. B. Bernstein, I. N. Rabinowitz, "Theory of electrostatic probes in a low-density plasma", Phys. Fluids 2, 112–121 (1959). doi:10.1063/1.1705900 — V (quoted in R14)
- [R2] J. G. Laframboise, "Theory of spherical and cylindrical Langmuir probes in a collisionless, Maxwellian plasma at rest", UTIAS Report No. 100, Univ. of Toronto (1966) — V (R11, R13)
- [R3] J. G. Laframboise, L. W. Parker, "Probe design for orbit-limited current collection", Phys. Fluids 16, 629–636 (1973). doi:10.1063/1.1694398 — T
- [R4] J. R. Sanmartín, R. D. Estes, "The orbital-motion-limited regime of cylindrical Langmuir probes", Phys. Plasmas 6, 395–405 (1999). doi:10.1063/1.873293 — A
- [R5] J. G. Laframboise, L. J. Sonmor, "Current collection by probes and electrodes in space magnetoplasmas: A review", J. Geophys. Res. 98(A1), 337–357 (1993). doi:10.1029/92JA00839 — A
- [R6] T. Onishi, "Numerical study of current collection by an orbiting bare tether", PhD thesis, MIT (2002). http://hdl.handle.net/1721.1/29748 — F
- [R7] J. R. Sanmartín, E. Choinière, B. E. Gilchrist, J.-B. Ferry, M. Martínez-Sánchez, "Bare-tether sheath and current: comparison of asymptotic theory and kinetic simulations in stationary plasma", IEEE Trans. Plasma Sci. 36, 2851–2858 (2008). doi:10.1109/TPS.2008.2003978 — A (via search abstract)
- [R8] E. Choinière, B. E. Gilchrist, "Self-consistent 2-D kinetic simulations of high-voltage plasma sheaths surrounding ion-attracting conductive cylinders in flowing plasmas", IEEE Trans. Plasma Sci. 35, 7–22 (2007). doi:10.1109/TPS.2006.889300 — A
- [R9] G. Sánchez-Arriaga, "A direct Vlasov code to study the non-stationary current collection by a cylindrical Langmuir probe", Phys. Plasmas 20, 013504 (2013). doi:10.1063/1.4774398 — A
- [R10] G. Sánchez-Arriaga, D. Pastor-Moreno, "Direct Vlasov simulations of electron-attracting cylindrical Langmuir probes in flowing plasmas", Phys. Plasmas 21, 073504 (2014). doi:10.1063/1.4889732 — A
- [R11] L. Chiabó, G. Sánchez-Arriaga, "Limitations of stationary Vlasov–Poisson solvers in probe theory", J. Comput. Phys. 438, 110366 (2021). doi:10.1016/j.jcp.2021.110366 — F
- [R12] G. Sánchez-Arriaga, J. Zhou, E. Ahedo, M. Martínez-Sánchez, J. J. Ramos, "Kinetic features and non-stationary electron trapping in paraxial magnetic nozzles", Plasma Sources Sci. Technol. 27, 035002 (2018). doi:10.1088/1361-6595/aaad7f — V (R11)
- [R13] V. Pletnev, J. G. Laframboise, "Current collection by a cylindrical probe in a partly ionized, collisional plasma", Phys. Plasmas 13, 073503 (2006). doi:10.1063/1.2208620 — A
- [R14] M. Lampe, R. Goswami, Z. Sternovsky, S. Robertson, V. Gavrishchaka, G. Ganguli, G. Joyce, "Trapped ion effect on shielding, current flow, and charging of a small object in a plasma", Phys. Plasmas 10, 1500–1513 (2003). doi:10.1063/1.1562163 — F (https://ireap.umd.edu/Theory/Publications/pub2003-5.pdf)
- [R15] M. Lampe, V. Gavrishchaka, G. Ganguli, G. Joyce, "Effect of trapped ions on shielding of a charged spherical object in a plasma", Phys. Rev. Lett. 86, 5278–5281 (2001). doi:10.1103/PhysRevLett.86.5278 — A
- [R16] J. Goree, "Ion trapping by a charged dust grain in a plasma", Phys. Rev. Lett. 69, 277–280 (1992). doi:10.1103/PhysRevLett.69.277 — A
- [R17] A. V. Zobnin, A. P. Nefedov, V. A. Sinel'shchikov, V. E. Fortov, "On the charge of dust particles in a low-pressure gas discharge plasma", JETP 91, 483–487 (2000). doi:10.1134/1.1320081 — V (R14)
- [R18] Z. Sternovsky, S. Robertson, M. Lampe, "The contribution of charge exchange ions to cylindrical Langmuir probe current", Phys. Plasmas 10, 300–309 (2003). doi:10.1063/1.1529661 — A
- [R19] Z. Sternovsky, S. Robertson, M. Lampe, "Ion collection by cylindrical probes in weakly collisional plasmas: Theory and experiment", J. Appl. Phys. 94, 1374–1381 (2003). doi:10.1063/1.1587889 — T
- [R20] Z. Sternovsky, M. Lampe, S. Robertson, "Orbiting ions in the Debye shielding cloud around dust particles in weakly collisional plasmas", IEEE Trans. Plasma Sci. 32, 632–636 (2004). doi:10.1109/TPS.2004.826081 — T
- [R21] S. A. Khrapak et al., "Particle charge in the bulk of gas discharges", Phys. Rev. E 72, 016406 (2005). doi:10.1103/PhysRevE.72.016406 — A
- [R22] I. H. Hutchinson, L. Patacchini, "Computation of the effect of neutral collisions on ion current to a floating sphere in a stationary plasma", Phys. Plasmas 14, 013505 (2007). doi:10.1063/1.2431584 — A
- [R23] M. Gatti, U. Kortshagen, "Analytical model of particle charging in plasmas over a wide range of collisionality", Phys. Rev. E 78, 046402 (2008). doi:10.1103/PhysRevE.78.046402 — A
- [R24] U. Kortshagen, J. Held, "New model for the ion collection by cylindrical probes over a wide range of collisionality", DOE/OSTI report (2025). doi:10.2172/2524042 — A
- [R25] G. R. Werner, S. Robertson, T. G. Jenkins, A. M. Chap, J. R. Cary, "Accelerated steady-state electrostatic particle-in-cell simulation of Langmuir probes", Phys. Plasmas 29, 013502 (2022). doi:10.1063/5.0072994; arXiv:2109.12765 — F
- [R26] G. L. Delzanno, X.-Z. Tang, "Charging and heat collection by a positively charged dust grain in a plasma", Phys. Rev. Lett. 113, 035002 (2014). doi:10.1103/PhysRevLett.113.035002; arXiv:1408.3776 — A
- [R27] B. Scheiner, "Presheath-like structures and effusive particle losses for biased probes at and near I-V electron saturation", arXiv:2312.17465 (2023) — A
- [R28] R. W. Hockney, "Measurements of collision and heating times in a two-dimensional thermal computer plasma", J. Comput. Phys. 8, 19–44 (1971). doi:10.1016/0021-9991(71)90032-5 — V (R31, R32)
- [R29] H. Okuda, C. K. Birdsall, "Collisions in a plasma of finite-size particles", Phys. Fluids 13, 2123–2134 (1970). doi:10.1063/1.1693210 — V (R31)
- [R30] C. K. Birdsall, A. B. Langdon, *Plasma Physics via Computer Simulation* (IOP / Taylor & Francis) — V (R31)
- [R31] S. Jubin, A. T. Powis, W. Villafana, D. Sydorenko, S. Rauf, A. V. Khrabrov, S. Sarwar, I. D. Kaganovich, "Numerical thermalization in 2D PIC simulations: Practical estimates for low-temperature plasma simulations", Phys. Plasmas 31, 023902 (2024). doi:10.1063/5.0180421; arXiv:2401.06057 — F
- [R32] R. M. Park, C. H. Moore, S. D. Baalrud, "Numerical thermalization in n-D particle-in-cell simulations", Phys. Plasmas 33, 073906 (2026). doi:10.1063/5.0322906; arXiv:2606.25528 — F (in part)
- [R33] M. Touati, R. Codur, F. Tsung, V. K. Decyk, W. B. Mori, L. O. Silva, "Kinetic theory of particle-in-cell simulation plasma and the ensemble averaging technique", Plasma Phys. Control. Fusion 64, 115014 (2022). doi:10.1088/1361-6587/ac9016 — V (R31)
- [R34] M. M. Turner, "Kinetic properties of particle-in-cell simulations compromised by Monte Carlo collisions", Phys. Plasmas 13, 033506 (2006). doi:10.1063/1.2169752 — A
- [R35] P. Y. Lai, T. Y. Lin, Y. R. Lin-Liu, S. H. Chen, "Numerical thermalization in particle-in-cell simulations with Monte-Carlo collisions", Phys. Plasmas 21, 122111 (2014). doi:10.1063/1.4904307 — T
- [R36] M. Melzani et al., "Apar-T: code, validation, and physical interpretation of particle-in-cell results", Astron. Astrophys. 558, A133 (2013). doi:10.1051/0004-6361/201321557 — A
- [R37] K. Hara, T. Robertson, J. Kenney, S. Rauf, "Effects of macroparticle weighting in axisymmetric particle-in-cell Monte Carlo collision simulations", Plasma Sources Sci. Technol. 32, 015008 (2023). doi:10.1088/1361-6595/acb28b — A
- [R38] R. Lehe, A. Formenti, J. R. Angus, J.-L. Vay, "Macroparticles with different weights relax to different temperatures in Particle-In-Cell simulations", arXiv:2608.23894 (2026) — A
- [R39] J. P. Verboncoeur, "Symmetric spline weighting for charge and current density in particle simulation", J. Comput. Phys. 174, 421–427 (2001). doi:10.1006/jcph.2001.6923 — T
- [R40] W. M. Ruyten, "Density-conserving shape factors for particle simulations in cylindrical and spherical coordinates", J. Comput. Phys. 105, 224–232 (1993). doi:10.1006/jcph.1993.1070 — T
- [R41] S. R. Totorica, K. V. Lezhnin, W. Fox, "Particle collisionality in scaled kinetic plasma simulations", Comput. Phys. Commun. 319, 109899 (2026). doi:10.1016/j.cpc.2025.109899; arXiv:2506.08495 — A
- [R42] T. Takizuka, H. Abe, "A binary collision model for plasma simulation with a particle code", J. Comput. Phys. 25, 205–219 (1977). doi:10.1016/0021-9991(77)90099-7 — T
- [R43] K. Nanbu, "Theory of cumulative small-angle collisions in plasmas", Phys. Rev. E 55, 4642–4652 (1997). doi:10.1103/PhysRevE.55.4642 — T
- [R44] F. Pérez, L. Gremillet, A. Decoster, M. Drouin, E. Lefebvre, "Improved modeling of relativistic collisions and collisional ionization in particle-in-cell codes", Phys. Plasmas 19, 083104 (2012). doi:10.1063/1.4742167 — A (plus WarpX implementation, R50)
- [R45] C. Wang, T. Lin, R. Caflisch, B. I. Cohen, A. M. Dimits, "Particle simulation of Coulomb collisions: Comparing the methods of Takizuka & Abe and Nanbu", J. Comput. Phys. 227, 4308–4329 (2008). doi:10.1016/j.jcp.2007.12.027 — A
- [R46] A. M. Dimits, C. Wang, R. Caflisch, B. I. Cohen, Y. Huang, "Understanding the accuracy of Nanbu's numerical Coulomb collision operator", J. Comput. Phys. 228, 4881–4892 (2009). doi:10.1016/j.jcp.2009.03.041 — T
- [R47] B. I. Cohen, A. M. Dimits, A. Friedman, R. E. Caflisch, "Time-step considerations in particle simulation algorithms for Coulomb collisions in plasmas", IEEE Trans. Plasma Sci. 38, 2394–2406 (2010). doi:10.1109/TPS.2010.2049589 — A
- [R48] D. P. Higginson, I. Holod, A. Link, "A corrected method for Coulomb scattering in arbitrarily weighted particle-in-cell plasma simulations", J. Comput. Phys. 413, 109450 (2020). doi:10.1016/j.jcp.2020.109450 — A
- [R49] J. R. Angus, Y. Fu, V. Geyko, D. Grote, D. Larson, "Moment-preserving Monte-Carlo Coulomb collision method for particle codes", J. Comput. Phys. 531, 113927 (2025). doi:10.1016/j.jcp.2025.113927 — T (as used in R50)
- [R50] WarpX source and docs, local checkout `/home/rsc/Desktop/repos/warpequisd` (commit eba7343d, 2026-06-11): `Source/Particles/Collision/BinaryCollision/Coulomb/{ElasticCollisionPerez.H, UpdateMomentumPerezElastic.H, PairWiseCoulombCollisionFunc.H}`, `Docs/source/usage/parameters.rst` (pairwisecoulomb, CoulombLog, correct_energy_momentum); Bobylev & Potapenko, J. Comput. Phys. 246, 123–144 (2013), doi:10.1016/j.jcp.2013.03.024 (default angle sampler, T) — F (code)
- [R51] R. Marchand, "PTetra, a tool to simulate low orbit satellite–plasma interaction", IEEE Trans. Plasma Sci. 40, 217–229 (2012). doi:10.1109/TPS.2011.2172638 — T
- [R52] S. Marholm, R. Marchand, "Finite-length effects on cylindrical Langmuir probes", Phys. Rev. Research 2, 023016 (2020). doi:10.1103/PhysRevResearch.2.023016 — T
- [R53] S. Marholm, R. Marchand, D. Darian, W. J. Miloch, M. Mortensen, "Impact of miniaturized fixed-bias multineedle Langmuir probes on CubeSats", IEEE Trans. Plasma Sci. 47, 3658–3666 (2019). doi:10.1109/TPS.2019.2915810 — T
- [R54] Y. Miyake, H. Usui, "New electromagnetic particle simulation code for the analysis of spacecraft-plasma interactions", Phys. Plasmas 16, 062904 (2009). doi:10.1063/1.3147922 — T
- [R55] M. J. Mandell, V. A. Davis, D. L. Cooke, A. T. Wheelock, C. J. Roth, "Nascap-2k spacecraft charging code overview", IEEE Trans. Plasma Sci. 34, 2084–2093 (2006). doi:10.1109/TPS.2006.881934 — T
- [R56] G. L. Delzanno et al., "CPIC: A curvilinear particle-in-cell code for plasma–material interaction studies", IEEE Trans. Plasma Sci. 41, 3577–3587 (2013). doi:10.1109/TPS.2013.2290060 — T
- [R57] A. P. Lightman, S. L. Shapiro, "The distribution and consumption rate of stars around a massive, collapsed object", Astrophys. J. 211, 244 (1977). doi:10.1086/154925 — U
- [R58] H. Cohn, R. M. Kulsrud, "The stellar distribution around a black hole: numerical integration of the Fokker–Planck equation", Astrophys. J. 226, 1087 (1978). doi:10.1086/156685 — U
- [R59] J. N. Bahcall, R. A. Wolf, "Star distribution around a massive black hole in a globular cluster", Astrophys. J. 209, 214 (1976). doi:10.1086/154711 — U
- [R60] G. R. Werner, L. C. Adams, J. R. Cary, "Suppressing grid instability and noise in particle-in-cell simulation by smoothing", arXiv:2503.05123 (2025) — A
- [R61] D. Darian, S. Marholm, M. Mortensen, W. J. Miloch, "Theory and simulations of spherical and cylindrical Langmuir probes in non-Maxwellian plasmas", Plasma Phys. Control. Fusion 61, 085025 (2019). doi:10.1088/1361-6587/ab27ff — A
