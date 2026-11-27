# pic_sims architecture: the stage contract

Distilled from the executed refactor spec (`ARCHITECTURE_REFACTOR_PLAN.md`,
817 lines, preserved in git history). The spec holds the full rationale, the
C1–C12 critical-bug register the implementation closed, and the migration
phases. This file states what applies now.

## The two decisions

1. Each stage is a self-contained folder with its own complete PIC
   simulation script, configuration, physics helpers, analysis, animation,
   and tests. Physics duplication between stages is deliberate: a reviewer
   must be able to read one folder and see the whole model.
2. Zero shared physics. The only shared code is `ladder_contract.py`:
   run IDs, immutable run/analysis directories, manifests, canonical config
   hashing, gate evaluation. No physics, no pywarpx, no plotting.

## Layout

```text
pic_sims/
|-- ladder_contract.py         # the one shared module; unit-tested once
|-- stages.py                  # literal stage registry (ids, paths, deps, group)
|-- run_ladder.py              # subprocess orchestration + cross-stage checks
|-- cross_stage.py             # config-consistency checks between stages
|-- tests/                     # contract + registry tests
|-- ladder/                    # validation rungs, ending at the 200 V anchor
|   |-- electron_gun/  current_collection/  capstone/
`-- characterization/ # spokes off the anchor; no spoke depends on a spoke
```

1. The ladder is a DAG that terminates at `capstone.floating_body` (the anchor).
2. Characterization spokes each require only the anchor.
3. `run_ladder.py` runs the ladder group by default; spokes run via `--stages`.
4. Stage ids embedded in committed manifests are frozen. Folders may move, ids never change.

Every stage folder holds: `README.md`, `config.yaml` (stage root, no inputs/ dir),
`acceptance.yaml`, `simulation.py`, `helpers.py`, `analyze.py`, optional
`animate.py`/`viz/`, `tests/`, generated `outputs/` and `results/` (both
git-ignored at the repo root), and committed curated `reference_results/`.
Stages import `ladder_contract` (found by walking up to `pic_sims/`) and
nothing else outside their folder.

## Immutable run lifecycle

1. Run id, e.g. `20260801T183045Z_a81d19c2`: UTC stamp + first 8 hex chars of the
   canonical SHA-256 of the effective config (scenario name optional).
2. States: `NEW -> RUNNING -> COMPLETE | FAILED | INVALID`. COMPLETE is
   written atomically only after artifact and final-iteration checks. A
   COMPLETE run is immutable; rerunning always creates a new run id; never
   write into an existing run directory. An interrupted run is FAILED and
   rerun. A stage that opts into pause/resume makes each epoch its own run,
   so an interruption fails and reruns one epoch, not the whole simulation
   (next section).
3. Manifest (`manifest.json`, strict JSON, never NaN/Inf): run/stage ids,
   status, timestamps, `case_sha256`, `git_commit` + `git_dirty`, versions,
   seed, expected/observed final iteration, artifact paths+sizes.
   `begin_run` copies `simulation.py`/`helpers.py` into `sources_used/` so any
   run is reconstructible regardless of git state. An ignored `LATEST` file is
   interactive convenience only; code must verify the manifest it names.
4. Analyses are immutable too. Each gets its own id and directory
   (`results/<run>/<analysis>/` with `analysis_manifest.json`,
   `acceptance_used.yaml`, `metrics.json`, `verdict.json`, figures).
   Re-analysis never overwrites.
5. Retention: deleting anything under `outputs/` or `results/` is always
   safe. Nothing committed points into them; `reference_results/` carries its
   own copies.

## Pause and resume: epoch chains

Changed 2026-11-21. The original design had no checkpoint/restart, which was
acceptable while a run took minutes to hours. Runs now take most of a day,
and campaigns take days (`../future_work/POCKETQUBE_CAN_PLAN.md`: 4–8 days of
compute), so a simulation must survive a pause, a reboot or a crash. The
requirement: stop at any moment, continue later, and lose at most the epoch
in progress. Every finished epoch is kept and never rerun.

The run contract above holds unchanged; only the length of a run changes.

1. An epoch is a run. A simulation is cut into epochs of fixed simulated
   length, each with its own run id and directory. COMPLETE is written
   atomically only after the epoch's checkpoint and data verify, and a
   COMPLETE epoch is immutable.
2. A chain is a linked list of epochs. Each manifest adds a `chain` record:
   `chain_id` (hash of `case_sha256`, base seed and the epoch length, not
   the epoch count, so extending a chain keeps its id), `epoch_index`,
   `parent_run_id`, `parent_checkpoint_sha256`, `first_iteration`,
   `epoch_seed`, and at completion `sealed_by` (`schedule` or `pause`) and
   `checkpoint_sha256`.
3. Hard stop (power cut, crash, `kill -9`): the epoch in progress never
   reaches COMPLETE and is rerun from its parent's checkpoint. Sealed epochs
   are untouched.
4. Soft pause (Ctrl-C, SIGTERM from a normal shutdown, SIGHUP from a closed
   terminal): WarpX's own `warpx.break_signals = INT TERM HUP` stops the loop
   at the end of the current step, and `dump_last_timestep` flushes the
   checkpoint and every diagnostic at that step. The epoch is sealed short
   (`sealed_by: pause`); no steps are lost. (A Python-level handler would not
   work: AMReX installs its backtrace-and-abort handler on SIGINT by default.)
5. Seeds: each epoch runs with `epoch_seed = H(base_seed, epoch_index)`
   (`ladder_contract.epoch_seed`), because WarpX does not restore the RNG
   state from a checkpoint and a fixed seed would replay the injection noise.
6. The checkpoint is hashed over its whole tree (`ladder_contract.tree_sha256`)
   before COMPLETE is written; the child epoch re-hashes it before restarting.
   Epoch boundaries are whole multiples of the field-output period, so no
   time-averaged frame spans two epochs. A deck with Python-side state
   (charge pump Q, reservoir bank, ledgers) seals that state with the
   checkpoint, through WarpX's `onbreaksignal` callback for a pause.
7. Analysis takes a chain (`ladder_contract.load_chain`) and walks the
   parents. It refuses a gap, an overlap, a duplicate index, or a parent
   checkpoint whose hash does not match; FAILED/RUNNING epochs are ignored.
8. Retention: keep the two newest checkpoints of a running chain and the last
   one of a finished chain. Older checkpoints may be pruned (anything under
   `outputs/` is safe to delete); a pruned checkpoint leaves a `PRUNED` note
   in its epoch directory, and the COMPLETE manifest is never edited. Data
   files are never pruned.
9. Where the code lives: the chain lifecycle in `ladder_contract.py` (it is
   lifecycle, not physics; unit-tested in `tests/test_ladder_contract.py`),
   the orchestration in a chain runner (`start`, `resume`, `pause`,
   `status`, one WarpX case at a time). A stage deck adds only the
   checkpoint diagnostic, the restart argument, the break signals and the
   seed rule.
10. Adoption: a stage opts in per run (`--epoch-steps`). A deck becomes
   restartable only after it passes a restart-equivalence check (straight
   versus chained, forced kill, soft pause). A restart is not assumed
   bit-identical, so the physics comparisons are statistical. Committed
   reference results keep their single-run provenance.

Status (2026-11-21): implemented. The chain lifecycle is in
`ladder_contract.py` (`chain_id`, `epoch_seed`, `tree_sha256`, `load_chain`,
`begin_run(chain=...)`, `complete_run(seal=...)`), with unit tests. The
first deck to use it is `pocketqube.fixed_bias_can`
(`../future_work/pocketqube_pic_stages/1_fixed_bias_can/`: `simulation.py
--epoch-steps/--parent`, `run_chain.py`, `analyze.py --chain`). A smoke
chain verified the mechanics: 5 epochs, a SIGTERM pause sealed at step 989,
a resume, a seed per epoch, contiguous ledgers, retention, injection closing
to 1.002 across epochs, and a `kill -9` epoch ignored with a stale lock. The
statistical restart-equivalence check (chained against straight on a
production case) is queued. The committed floating decks adopt it when they
are next rerun, with their Python-side state in the seal. Until then they
run as before: interrupted means FAILED and rerun.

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

Milestone A (structural integrity): done. All stages self-contained,
immutable lifecycle enforced, fail-open paths closed (plan items C1–C5, C7,
C11 have regression tests in `tests/` and the per-stage suites).

Milestone B (scientific remediation): open. Kept visible on purpose:

- stationarity (C6): steady means are windowed averages with reported
  slopes, no formal stationarity gate
- Child–Langmuir scope (C8): planar C-L is a rough scale for the holed
  gun, not a located reflection threshold
- consistent energy ensembles (C9) in the electron-gun comparisons
- maximum-principle wording (C10) in the negative-cathode docs
- convergence (C12): quantitative claims come from one grid / ppc / domain
  / seed unless a stage says otherwise

Non-goal, restated so nobody "fixes" it: no shared simulation framework. The
duplication is what lets a reviewer read one folder. (Checkpoint/restart was
also a non-goal until 2026-11-21; see "Pause and resume" above.)
