# Electron thruster

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22115923.svg)](https://doi.org/10.5281/zenodo.22115923)

The idea is an electron thruster for LEO station keeping on small spacecraft.
It emits electrons from a cathode and lets the ionosphere return the current to the spacecraft body.
It needs no tank, no neutralizer and no propellant: only a cathode, an aperture and a high-voltage supply.

![Chipsat thruster at 200 V, simulated: electron density, beam fates, thrust and beam-supply power](docs/paper/imgs/dashboard_200v.gif)

## Why

LEO drag on a small spacecraft at 400–550 km is nanonewtons.
An electron beam gives ~200× less thrust per watt than an ion thruster, because electrons are so light, but at this scale that means 15–236 mW near solar maximum instead of ~1 mW.
The goal is the lowest barrier to actually flying a thruster, not the highest performance.

## How it works

1. A negative cathode emits and accelerates electrons out of the spacecraft. The escaping beam makes the thrust.
2. The beam leaves the body charged positive, so the body attracts electrons from the ionosphere.
3. The body settles at the potential where the current it collects equals the current it emits. The high-voltage supply sends the collected electrons out again as the beam.

![Concept, step by step](docs/paper/imgs/concept_steps_mpl.png)

## Results

| question | answer | details |
|---|---|---|
| Does it make thrust? | Yes, in a PIC simulation of a whole chipsat (Ø10 × 30.5 mm): 15.7 nN at 200 V and 68 mW, 0.6 % below the ideal thrust relation, with more than 99.9 % of the beam escaping | [`concept/`](concept/README.md#measured-numbers) |
| Does it cancel drag? | Yes, in the mission model, on a near-equatorial orbit (0.5°): a 10 g can holds 400–550 km on 15–236 mW near solar maximum and 0.44–18 mW near minimum. Near solar maximum and without thrust, it re-enters from 400 km in 118 days | [`concept/`](concept/README.md#does-it-cancel-drag) |
| Can a craft live on its own solar power? | Yes, as a model estimate that shows what the thruster could do, not a full mission analysis: a 77 g Ø20 × 120 mm can with solar wings, also near-equatorial, stays in orbit for all 39.6 years of 1986–2025. Without thrust it re-enters after 1.9 years | [`spacecraft/`](spacecraft/README.md) |
| Does it scale to CubeSats? | Possibly: a first-order estimate gives 1.6–3.6 W for a 1U at 500–550 km near solar maximum, 46–134 mW near minimum | [`concept/`](concept/README.md#does-it-scale-to-cubesats) |

![Altitude of the winged can, 2019–2024](docs/paper/imgs/solar_cycle.png)

**Main limits.** Every mission result is for a near-equatorial orbit (0.5°), the most favorable one for this thruster: the ionosphere is densest there and the magnetic field weakest.
Polar and sun-synchronous orbits, where many small satellites fly, are not covered; the body would float at an estimated ~3× the voltage there.
Most mission points lie outside the plasma conditions where electron collection was simulated.
The thrust relation was checked in a whole thruster at 200 V; at the highest currents the beam spreads and the thrust is up to 6 % lower.
Emitter life, cell ageing and attitude control are not modeled.
[Full list](concept/README.md#limitations-and-open-items).

This is a research repository with a working physics model, not a product.

## Where things are

| folder | what it is |
|---|---|
| [`concept/`](concept/README.md) | does the thruster work? The PIC simulations, theory and measured numbers |
| [`spacecraft/`](spacecraft/README.md) | what could a craft do with it? The Ø20 × 120 mm winged can, a capability demonstration |
| [`model/`](model/README.md) | shared: thrust, gun, collection and thrust schedule |
| [`orbit_sims/`](orbit_sims/README.md) | shared: the orbit propagator and all its cases |
| [`docs/paper/`](docs/paper/README.md) | the paper ([PDF](docs/paper/main.pdf)) and its figures |
| [`docs/prior_disclosure/`](docs/prior_disclosure/README.md) | 19 Nov 2020 public presentation (YouTube/Wayback links, metadata and transcript) |
| [`experimental/`](experimental/README.md) | bench test of the negative-cathode electrode topology |
| `docs/` | [setup](docs/SETUP.md) and environment files (`docs/env/`) |

## How to run

Install the two environments with [`docs/SETUP.md`](docs/SETUP.md), then:

```bash
# orbit demand
conda activate tudat-sk
cd orbit_sims && python3 run_station_keeping.py held/500km_station_keeping_2024

# PIC evidence
conda activate warpx-cpu-mpich-dev
cd concept && python run_ladder.py --check --group all
```

Tests in the warpx env need `PYTHONNOUSERSITE=1`.

## Prior disclosure

The author first presented this concept publicly on **19 November 2020** in the Open Space SPIN live stream ([YouTube, 31:00–39:18 and 47:56–54:06](https://www.youtube.com/watch?v=_CVQFqC-lEg); [Wayback Machine archive](https://web.archive.org/web/20261003171857/https://www.youtube.com/watch?v=_CVQFqC-lEg)).
Archived metadata, transcripts and verification links are in [`docs/prior_disclosure/`](docs/prior_disclosure/README.md).

## Author

Ricardo Sebastian Casimiro - [ORCID 0009-0008-5188-1326](https://orcid.org/0009-0008-5188-1326)

## License

[MIT](LICENSE)

## Citing

If you use this work, please cite:

```bibtex
@software{casimiro2026electron,
  author    = {Casimiro, Ricardo Sebastian},
  title     = {Electron thruster for LEO drag compensation},
  version   = {1.2},
  year      = {2026},
  doi       = {10.5281/zenodo.22955751},
  url       = {https://github.com/stm32f303ret6/electron_thruster},
}
```

This DOI is for version 1.2 (25 September 2026).
To cite all versions, use the concept DOI [10.5281/zenodo.22115923](https://doi.org/10.5281/zenodo.22115923), which always resolves to the latest release.

## Acknowledgements

The PIC evidence was produced with [WarpX](https://blast-warpx.github.io) 26.05 (J.-L. Vay et al., *WarpX: An advanced Particle-In-Cell code*, [DOI:10.5281/zenodo.4571577](https://doi.org/10.5281/zenodo.4571577)), built on [AMReX](https://amrex-codes.github.io) (Zhang et al., JOSS 4(37), 1370, 2019).
Orbit propagation used [TudatPy](https://docs.tudat.space).

This research used the open-source particle-in-cell code WarpX. Primary WarpX contributors are with LBNL, LLNL, CEA-LIDYL, SLAC, DESY, CERN, Helion Energy, TAE Technologies, and Realta Fusion. We acknowledge all WarpX contributors.
