# ladder: verification ladder to the chipsat thruster

![The chipsat thruster at 200 V](../../docs/paper/imgs/dashboard_200v.gif)

*The last RZ step in motion: the chipsat thruster ([`capstone/2_emission`](capstone/2_emission/README.md)).*

See [`LADDER_SUMMARY.md`](LADDER_SUMMARY.md) for every step's test, measured numbers, and theory comparison on one page.

## What this is

A series of self-contained PIC simulations in order of increasing physics, each gated against closed-form theory or a disclosed anchor. The ladder validates two things:

1. The code, including WarpX RZ electrostatics, embedded boundaries, flux emission, scraping and the charge pump.
2. The configuration: grid resolution, plasma parameters, ppc, emitted current, aperture geometry. By the capstone every numerical choice has already passed a gate at a cheaper step.

The ladder ends with the chipsat, whose thrust agrees with the thrust equation within 1 %. Separate studies measure [settled current collection](../collection_model/README.md) and [the effect of a transverse field on the earlier squat thruster](../magnetized_3d/README.md).

## RZ concept-validation ladder (`group="ladder"`)

| Step | Folder | Stage ID | What it tests | Cost |
|---|---|---|---|---|
| 1 | [`electron_gun/1_negative_cathode`](electron_gun/1_negative_cathode/README.md) | `emitter.negative_cathode` | plane diode, no EB | ~3 min |
| 2 | [`electron_gun/2_electron_gun`](electron_gun/2_electron_gun/README.md) | `emitter.holed_anode` | + holed-anode plate (3 scenarios) | ~10 min |
| 3 | [`electron_gun/3_short_gap`](electron_gun/3_short_gap/README.md) | `emitter.short_gap` | the thruster's 1.5 mm gun at its current limit, 30 V and 500 V | ~27 min |
| 4 | [`current_collection/1_thermal`](current_collection/1_thermal/README.md) | `collector.thermal` | sphere at 0 V, exact theory | ~16 min |
| 5 | [`current_collection/2_biased_3v`](current_collection/2_biased_3v/README.md) | `collector.biased_3v` | OML ceiling, χ = 26.4 | ~1 h |
| 6 | [`current_collection/3_biased_10v`](current_collection/3_biased_10v/README.md) | `collector.biased_10v` | sheath growth, χ = 88 | ~2 h |
| 7 | [`current_collection/4_floating`](current_collection/4_floating/README.md) | `collector.floating` | charge pump → floating potential | ~35 min |
| 8 | [`capstone/1_two_node_laplace`](capstone/1_two_node_laplace/README.md) | `capstone.two_node_laplace` | two-node EB in vacuum | seconds |
| 9 | [`capstone/2_emission`](capstone/2_emission/README.md) | `capstone.emission` | **does the thrust equation hold?** Chipsat, body held at a known voltage: η = 0.994 | ~1 h on an A100 |

The earlier gun, with 4.7 mm between cathode and lid, its 200 V thruster (13.65 nN) and the fourteen runs that varied it are at the git tag `old-gun-4.7mm`. One of their results still matters here: a magnetic field along the beam does nothing at flight strength (30 µT); at ten times that, the body charges 33 V higher and loses 11 % of the thrust.

## Architecture

See [`../ARCHITECTURE.md`](../ARCHITECTURE.md) for the full contract. In brief:

- Each ladder rung is a self-contained folder (`config.yaml`, `acceptance.yaml`, `simulation.py`, `helpers.py`, `analyze.py`, `tests/`, `reference_results/`).
- The studies in `../collection_model/` that only change parameters carry no code: they run the `fixed_bias_can` scripts.
- Shared run/analysis lifecycle and fail-closed gate evaluation live in `../ladder_contract.py`.

## Commands

```bash
conda activate warpx-cpu-mpich-dev

# contract + topology check across all 19 stages
python ../run_ladder.py --check --group all

# run + analyze the 9-stage RZ ladder (default)
python ../run_ladder.py

# run + analyze the settled current-collection calibration (../collection_model/)
python ../run_ladder.py --group collection

# run a single stage
python ../run_ladder.py --stages emitter.short_gap

# unit tests (no WarpX required)
PYTHONPATH="" PYTHONNOUSERSITE=1 python -m pytest ../tests/ -q
```
