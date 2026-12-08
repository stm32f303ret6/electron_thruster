# Less friction and more current for `can_10x90_winged`

Friction had only a short section in
[`electron_collection_sota_and_phi_reduction.md`](electron_collection_sota_and_phi_reduction.md);
this note fills that gap and checks the collection ideas against the new 3D runs
([`winged_can_3d`](../future_work/winged_can_3d/README.md)). 2026-12-07.

**Friction is the stronger lever.** With the measured bare-back law (α = 0.565), power goes as
drag^1.47 and collecting area^−0.47: 1 % less drag saves 3× as much as 1 % more current.

## What lower friction would do

Friction is 81 % of this craft's drag. Same orbits and scripts as the mission README, 30 % cells,
bare-metal wing backs. σt is the share of molecules that leave with no memory of their direction.

| σt | Drag | 2024 need | Flat wings | Rolling wings |
|---|---|---|---|---|
| 0.9 (used now) | – | 665 mW | 78 %, falls d 410 | 101 %, falls d 505 |
| 0.8 | −9 % | 579 mW | 90 %, falls d 490 | 116 %, **lowest 426 km, 449 km in Aug 2025** |
| 0.7 | −18 % | 498 mW | 105 %, **lowest 413 km, 425 km in Aug 2025** | 135 %, lowest 446 km |
| 0.5 | −36 % | 348 mW | 150 %, holds 450 km | 193 %, holds 450 km |

These σt values are assumptions, not measurements of a material. Solar data after 2025-07-02 is forecast.

## Friction: what the literature says

- **Smooth glass and Teflon scatter better than circuit board and treated aluminium.** 4.7 eV O atoms at
  0–60° from the normal: scattering at 60° is quasi-specular on all four; the authors expect more drag
  from FR4 and Alodine Al. Roughness: cover glass 1.5 nm, FEP 10 nm, FR4 200 nm, Al 1600 nm. No drag or
  accommodation value is given. [Xu et al. 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC13144222/) (text read, figures not)
- **Incomplete tangential accommodation is also inferred in orbit**, with large uncertainty, and is higher
  for helium than for oxygen. [Pilinski, slides citing Bernstein & Pilinski 2022](https://cpaess.ucar.edu/sites/default/files/punch-6-presentation/pilinski-marcin.pdf)
- **Coatings:** a patent proposes atomically smooth, oxygen-proof layers (Al2O3, SiO2, TiO2, In2O3…) for
  grazing surfaces. Its 57.5 % drag cut is a calculated example, not a measurement.
  [US 12,311,634 B2, 2025](https://patents.google.com/patent/US12311634B2/en)
- **Simulated O on smooth Al2O3:** energy accommodation 0.61, against 0.82–1.0 on real spacecraft.
  [PubMed 42848461](https://pubmed.ncbi.nlm.nih.gov/42848461/) (search extract only)
- **Counter-evidence:** Swarm densities agree best with diffuse scattering at 0.85 energy accommodation.
  [March et al. 2021](https://www.swsc-journal.org/articles/swsc/abs/2021/01/swsc210025/swsc210025.html) (search extract only)
- **Roughness matters most at grazing angles**, where atoms only see the steep parts of the surface.
  [Anton et al. 2024](https://arxiv.org/abs/2411.10874)
- **Shape:** with today's surfaces (0.95) an optimised body with a tapered tail (8°, 25 % of the length)
  lives 13 % longer than a plain cylinder of the same volume; with 0.65 surfaces, 46 %.
  [Hild et al. 2022](https://arxiv.org/abs/2202.11779)
- **No published in-orbit accommodation values from SOAR**, the CubeSat built to measure them, were found.

For this craft (our estimates): air meets the wings at only 5–8° from the surface, far more grazing than
the 60° tests, which favours specular scattering if the surface stays smooth. Tilting the wings costs
+5 % drag at 2° and +30 % at 5°. A tapered tail on the can saves ~3 %.

## Collection

- **Conducting wings:** the earlier note assumes 2.5× the can's current (527 mW). The 3D runs give
  1.61× at 14 V and ~1.46× at 40 V for bare backs (665 mW). A conducting cell side (thin ITO plus a
  metal mesh) is not simulated; +25 % current would save ~10 % power.
- **Magnetic field: the largest open question for the bare backs.** On the equatorial orbit it runs along
  the wingspan, and every 3D run has B = 0. The earlier note expects 2–5× less wing current. Our estimate is
  milder: the flux tubes within reach of a 90 mm strip (canonical momentum, 30 µT, ends ignored) carry about
  2.2 mA at 14 V and 3.8 mA at 40 V, and the runs sit at about half of that. Only a run with B can settle it.
- **Orbital motion may offset part of it.** 2D PIC: flow across the field "considerably" raises the current
  above the Parker-Murphy limit ([Singh & Vashi 1991](https://ntrs.nasa.gov/citations/19910008403)); a moving
  bare tether collects ~1.3× the OML current ([Onishi et al. 2001](https://electricrocket.org/IEPC/245_3.pdf)).
- **Dead ends** (earlier note, §4): RF or pulsed bias, ionising the ambient gas, and rough low-emission
  coatings, which also raise friction.

## Next tests

1. 3D bare-back run at 14 V with B = 30 µT along the span (needs half the domain instead of a quarter).
2. The same with a conducting cell side.
3. A σt measurement or flight value for smooth, oxygen-proof, conducting layers at < 10° from the surface.
