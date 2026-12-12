# Does orbital motion raise the electron current? Flight and laboratory evidence

2026-12-08. Asked because the 2D run of [`spacecraft/ion_drag`](../spacecraft/ion_drag/) collects
**2.3× more electrons with ion flow** (5.75 mA against 2.49 mA; bare Ø20 × 120 mm can, +40 V, n = 1.6·10¹² m⁻³,
no magnetic field, ions of 400 mₑ). **The same run with hydrogen-mass ions (1836 mₑ, 2026-12-09) gives the
same current, 5.75 mA**, and a similar ion drag: 6.7 ± 0.4 nN measured (400 mₑ: 7.4 ± 0.4, both over the last
half crossing), and 28 cm² from tracing through its field. So lighter ions are a valid shortcut here.

**Answer: yes in direction, and the size is plausible, but no flight has measured a body like ours.**
TSS-1 and TSS-1R, the two orbital flights of a large positive satellite, both collected well above the static
theory, TSS-1R by 2–3×. A rocket payload without a beam, about ten times slower, matched the theory.
The only clean laboratory value is smaller: up to 1.4×.

## Measurements

| Experiment | Body, bias | Motion | Current / static theory |
|---|---|---|---|
| TSS-1R satellite, 1996 [1] | 1.6 m sphere, <10 to 1200 V | orbital | **2.2–2.9×** Parker–Murphy (mean 2.5, 15 sweeps) |
| TSS-1 satellite, 1992 [2] | same, a few tens of volts | orbital | "well above" Parker–Murphy; supports a model with fast motion |
| ISS plasma probe, 2006 on [3] | 10 cm sphere, up to +80 V | orbital | above the printed Parker–Murphy curve by ~4–5×; **ambiguous**, see below |
| CHARGE-2 rocket, daughter payload, 1985 [4] | no beam, 400–1000 V | suborbital | **~1×** ("agreed well") |
| CHARGE-2, mother payload [4] | emits a 1 keV electron beam, up to 560 V | suborbital | always above Parker–Murphy; attributed to the beam |
| Hall-thruster plasma, chamber [5] | thin cylinder, up to 100 kTe/e | 95 % fast ions | **up to 1.4×** OML; no gain where only 32 % of the ions are fast |

- The TSS-1R authors call the supersonic speed "the main difference" from the rocket experiments [1].
- On TSS-1R the behaviour changed sharply at **about +5 V, the ram energy of O⁺**, where the body starts to
  reflect ions [1, 6]. Our can is far above that (4.2 eV ions, 40 V).
- In the chamber tests, a similar knee sits near the energy of the ion beam [5].

**ISS probe, the closest in size and voltage.** Figure 7 of [3] shows ~0.90 mA at 40 V and 1.41 mA at 78 V, against
~0.22 and 0.30 mA for Parker–Murphy (read off the plot). The paper does not say whether the theory curves use the
whole sphere or only its ram-facing area, which it uses for its density fit. Our estimate from those curves:

| Theory curves drawn with | Measured / Parker–Murphy | Measured / no-flow, no-field sheath |
|---|---|---|
| whole sphere | 3–9× | 1.4–1.8× |
| ram-facing area | 0.9–2.4× | 0.7–0.9× |

So it shows currents at or above the magnetic limit, not a clean flow factor.
The second row is more likely: it implies n ≈ 1.8·10¹¹ m⁻³, the first 4.5·10¹⁰, and on 5 August 2006 the density in
Figure 9 of [3] stays near or above 10¹¹ (the date of the Figure 7 sweep is not given). **Then this probe does not show a
gain over a no-flow, no-field sheath.**

**It can be simulated.** Figure 4 of [3] gives two full sweeps with their times (5 August 2006, 06:58:26 and 12:20:45 UTC,
in eclipse), and NASA publishes density and temperature every second ([ISS_SP_FPMU](https://doi.org/10.48322/5xwv-fq85)).
It needs 4–16 million 3D cells. TSS-1R at full size needs 2.6–23 billion (cells of λ_D/1.5, sheath without magnetic field).

**Update 2026-12-09, with NASA's measured plasma for the two Figure 4 sweeps** (n = 5.7 and 9.0·10¹⁰ m⁻³,
Te = 0.109 and 0.149 eV, B = 49 and 45 µT). At +40 V vs the plasma the probe collected 0.705 and 1.17 mA:
**4.8× and 3.9× Parker–Murphy** (I_PM = ½ I_th (1 + √(φ/φ₁)), φ₁ = eB²a²/8mₑ), and 12–14 % of OML. So this
probe, like TSS-1R, collects well above the magnetic limit. The guess above (density from the Figure 7 sweep)
does not hold for these sweeps. The simulation is set up in
[`spacecraft/collection/iss_probe`](../spacecraft/collection/iss_probe/), with the pass mark fixed before any result.

## Simulations and theory

- **Cooke & Katz 1998 [7]: the same mechanism we see.** To reflect the ram ions, the plasma ahead of the sheath must
  sit at a small positive potential. Electrons gain energy falling through it, so more reach the sheath: 2–3×
  Parker–Murphy, as measured. Our run has this layer (0.6 V at r = 60 mm, still 0.2 V at 120 mm; without flow 0.02 V).
  A 2023 rework gives 2.95× on average [8].
- Moving thin wire, 2D PIC: ~1.3× OML [9].
- Moving satellite with magnetic field, 2D PIC: +67 % when the field is ~15° off perpendicular to the motion. At high
  bias a bow shock forms in front and **limits** the current [10].
- **Against:** a 2D PIC of a thin wire in flowing plasma finds no change from OML at +50 to +200 V [11]. Its electrons
  were injected with the OML distribution, which may build in the answer.

## What this means for the can

1. The gain is not obviously a numerical artifact: same sign, threshold and mechanism as TSS-1R.
2. **2.3× is above the laboratory value (1.4×)** and should not be budgeted yet. Thin cylinders already collect the
   OML maximum, so they have less to gain than our can (r/λ_D = 5), but that is an argument, not a measurement.
3. The TSS-1R factor is over a *magnetically limited* theory. Its radius was ~30 electron gyroradii; our can's is ~0.4.
   It suggests that the magnetic field is not a hard cap in orbit, and does not give our number.
4. The earlier note says not to budget TSS-1R *turbulence* on a cm-size craft. That still stands. The mechanism of [7]
   does not need it.

**Next test:** the same flow run with the magnetic field. Across the can it needs 3D.

## Sources

Read in full or in the relevant sections: 1, 3, 5, 6, 9, 11. Abstract only: 2, 4, 7, 10. Abstract and introduction: 8.

1. Thompson et al. 1998, GRL 25, 413. [PDF](https://spdf.gsfc.nasa.gov/pub/data/tss/tss_docs/grl10536.pdf)
2. Dobrowolny et al. 1995, JGR 100, 23953. [doi](https://doi.org/10.1029/95JA02076)
3. Barjatya et al. 2009, Rev. Sci. Instrum. 80. [PDF](https://ntrs.nasa.gov/api/citations/20090025959/downloads/20090025959.pdf)
4. Myers et al. 1989, GRL 16, 365. [doi](https://doi.org/10.1029/GL016i005p00365)
5. Choinière et al. 2005, IEEE Trans. Plasma Sci. 33, 1310. [PDF](https://pepl.engin.umich.edu/pdf/IEEE-2005-01495579.pdf)
6. Stone et al. 1999, Adv. Space Res. 24(8). [PDF](https://spdf.gsfc.nasa.gov/pub/data/tss/tss_docs/Stone_TSS1Rresults_AdvSpaceRes_1999.pdf)
7. Cooke & Katz 1998, GRL 25, 753. [doi](https://doi.org/10.1029/97GL03102)
8. Cai, Cai & Cooke 2023. [arXiv:2312.10575](https://arxiv.org/abs/2312.10575)
9. Onishi et al. 2001, IEPC-01-245. [PDF](https://electricrocket.org/IEPC/245_3.pdf)
10. Janeski, Scales & Hall 2014, JGR 119, 7824. [doi](https://doi.org/10.1002/2013JA019473)
11. Sarrailh et al. 2012, 18th SPINE meeting (slides). [PDF](https://www.spis.org/archives/projects/spine/home/meeting/mxviii/data/Sarrailh_FP7_BETs_18th_SPINE_Meeting_march2012_pdf/Sarrailh_FP7_BETs_18th_SPINE_Meeting_march2012.pdf)
