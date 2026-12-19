# concept architecture: the stage contract

Distilled from the executed refactor spec (`ARCHITECTURE_REFACTOR_PLAN.md`,
817 lines, preserved in git history). This file states what applies now.

## Core architectural rules

1. **Ladder rungs are self-contained (`ladder/`).** Every rung that introduces
   or validates a distinct piece of physics (electron gun, current collection,
   two-node Laplace, RZ thrust capstone, 3D Cartesian magnetized branch)
   is a self-contained folder with its own `simulation.py`, `helpers.py`,
   `analyze.py`, `config.yaml`, `acceptance.yaml`, `tests/`, and curated
   `reference_results/`. Physics duplication across distinct ladder rungs is
   deliberate so a reviewer can read one rung folder and see its whole model.
2. **Parameter-only studies carry no code.** A study that only changes
   parameters sets `code_stage` to the stage whose exact scripts it runs, and
   holds only `config.yaml` and `acceptance.yaml`. Private `simulation.py`,
   `helpers.py` or `analyze.py` are forbidden there, enforced by
   `run_ladder.py --check`. A study that needs new physics is its own stage.
3. **Settled current-collection calibration (`collection_model/`).** Dedicated
   closed-cylinder fixed-bias calibration kept separate from concept
   validation (`ladder/`):
   `fixed_bias_can/` owns the RZ closed-cylinder deck (`simulation.py`,
   `helpers.py`, `analyze.py`, `compare_mass.py`, `tests/`), while
   `ion_mass_equivalence/`, `slender_curve/`, `slender_450km_day_curve/`,
   `slender_450km_night_curve/`, `can_10x90_curve/`, `can_15x90_curve/`, and
   `can_20x120_curve/` are parameter-only studies executing it verbatim
   (`code_stage="collection.fixed_bias_can"`).
4. **Shared plumbing lives in `ladder_contract.py`.** Run IDs, immutable
   run/analysis directories, pause/resume epoch chains, manifests, canonical
   config hashing, and gate evaluation live in one unit-tested module with zero
   physics, zero pywarpx, and zero plotting.

## Layout

```text
concept/
|-- ladder_contract.py             # shared plumbing (unit-tested once)
|-- stages.py                      # literal stage registry (ids, paths, deps, group, code_stage)
|-- run_ladder.py                  # subprocess orchestration + cross-stage checks
|-- cross_stage.py                 # config-consistency checks between stages
|-- tests/                         # contract, registry & collection tests
|-- ladder/                        # self-contained validation rungs & new-physics branches
|   |-- electron_gun/              # 1_negative_cathode, 2_electron_gun, 3_short_gap
|   |-- current_collection/        # 1_thermal, 2_biased_3v, 3_biased_10v, 4_floating
|   |-- capstone/                  # 1_two_node_laplace, 2_emission
|   `-- magnetized_3d/             # 1_boris_numerics, 2_transverse_thruster (3D Cartesian)
`-- collection_model/              # settled closed-cylinder collection calibration (8 stages)
    |-- fixed_bias_can/            # RZ closed-cylinder deck (+14 V anchor)
    |-- ion_mass_equivalence/      # parameter-only: 25 / 100 / 400 me proof
    |-- slender_curve/             # parameter-only: Ø10x30.5 (4.4 / 14 / 40 V)
    |-- slender_450km_day_curve/   # parameter-only: Ø10x30.5, 450 km 2024 day plasma
    |-- slender_450km_night_curve/ # parameter-only: Ø10x30.5, 450 km 2024 night plasma
    |-- can_10x90_curve/           # parameter-only: Ø10x90 (4.4 / 14 / 40 V)
    |-- can_15x90_curve/           # parameter-only: Ø15x90 (4.4 / 14 / 40 V)
    `-- can_20x120_curve/          # parameter-only: Ø20x120 (4.4 / 14 / 40 V)
```

1. The RZ ladder (`group="ladder"`) is a DAG terminating at `capstone.emission`. The stages of the earlier 4.7 mm gun are at the git tag `old-gun-4.7mm`.
2. The 3D transverse-B branch (`group="ladder_3d"`) lives inside `ladder/magnetized_3d/` with an explicit DAG edge `1_boris_numerics` → `2_transverse_thruster`.
3. Collection-model studies (`group="collection"`) live under `collection_model/`: `fixed_bias_can` owns the code; the other seven set `code_stage="collection.fixed_bias_can"`.
4. `run_ladder.py` runs `ladder` by default; pass `--group ladder_3d`, `--group collection`, `--group all`, or `--stages ...`.
5. Stage ids embedded in committed manifests are frozen. Folders may move, ids never change.

- **Ladder folders** hold: `README.md`, `config.yaml`, `acceptance.yaml`, `simulation.py`, `helpers.py`, `analyze.py`, optional `viz/`, `tests/`, git-ignored `outputs/` and `results/`, and committed `reference_results/`.
- **Parameter-only folders** hold: `README.md`, `config.yaml`, `acceptance.yaml`, git-ignored `outputs/` and `results/`, and committed `reference_results/`. No private physics scripts.

## Immutable run lifecycle

1. Run id, e.g. `20260801T183045Z_a81d19c2`: UTC stamp + first 8 hex chars of the
   canonical SHA-256 of the effective config (scenario name optional).
2. States: `NEW -> RUNNING -> COMPLETE | FAILED | INVALID`. COMPLETE is
   written atomically only after artifact and final-iteration checks. A
   COMPLETE run is immutable; rerunning always creates a new run id; never
   write into an existing run directory. An interrupted run is FAILED and
   rerun. A stage that opts into pause/resume (`collection.fixed_bias_can` via
   `run_chain.py`) splits long runs into sealed epochs (`chain_id`,
   `epoch_seed`, `tree_sha256` checkpoint hash, `load_chain`), so an
   interruption loses at most one epoch.
3. Manifest (`manifest.json`, strict JSON, never NaN/Inf): run/stage ids,
   status, timestamps, `case_sha256`, `git_commit` + `git_dirty`, versions,
   seed, expected/observed final iteration, artifact paths+sizes.
   `begin_run` copies `simulation.py`/`helpers.py` (from the `code_stage`
   folder for parameter-only studies) into `sources_used/` so every run is
   reconstructible regardless of git state.
4. Analyses are immutable too. Each gets its own id and directory
   (`results/<run>/<analysis>/` with `analysis_manifest.json`,
   `acceptance_used.yaml`, `metrics.json`, `verdict.json`, figures).
   Re-analysis never overwrites.
5. Retention: deleting anything under `outputs/` or `results/` is always
   safe. Nothing committed points into them; `reference_results/` carries its
   own copies.

## Gates, verdicts, policy discipline

Gates are `PASS`/`FAIL`/`ERROR`/`SKIP`. A stage passes only if every required
gate passes. An empty policy or a missing/duplicated/non-finite required gate
is ERROR, never PASS. Analyzer exit codes: 0 = all required pass, 1 = valid
evidence but gate(s) fail, 2 = analysis error / missing evidence / invalid
policy.

Policy discipline is enforced by git and by the author, not by machinery:

1. Changing any tolerance requires a new `policy_id`.
2. Every verdict records the policy id and the SHA-256 of the policy file used.
3. Old verdicts are never reinterpreted.
4. A tolerance tuned by looking at a run makes that run calibration. A claim of
   independent validation needs a fresh run under the pre-existing policy.
5. Evidence kinds are explicit in each `acceptance.yaml` (an OML upper-bound
   sanity check is not an "analytic validation").

## Status and open items

Milestone A (structural integrity): done. All ladder rungs are self-contained,
parameter-only studies run the code of their `code_stage`, the immutable lifecycle is enforced, and fail-open paths are closed.

Milestone B (scientific remediation): open. Kept visible on purpose:

- stationarity (C6): steady means are windowed averages with reported slopes,
  no formal stationarity gate (the 6 µs 3D settled pair adds a formal slope gate)
- Child–Langmuir scope (C8): planar C-L is a rough scale for the holed gun
- consistent energy ensembles (C9) in the electron-gun comparisons
- maximum-principle wording (C10) in the negative-cathode docs
- convergence (C12): quantitative claims come from one grid / ppc / domain / seed
  unless a stage says otherwise

Non-goal: no cross-rung simulation framework. Duplication between distinct
code-owning decks is deliberate; parameter-only sweeps (`collection_model/`) execute their
declared `code_stage` directly so parameter sweeps cannot drift or introduce
hidden physics.
