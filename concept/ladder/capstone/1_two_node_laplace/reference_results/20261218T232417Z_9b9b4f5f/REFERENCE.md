# reference result — capstone.two_node_laplace

Curated snapshot of a verified run+analysis. Read only for comparison;
its presence never makes a runner skip a run. The machine-readable
record is `metrics.json` + `verdict.json` here.

## Provenance

- **stage:** `capstone.two_node_laplace`
- **verdict:** **PASS** (exit 0)
- **policy:** `capstone.two_node_laplace.v3`  sha256 `cf064ed00a8a3611…`
- **analysis id:** `20261219T012357Z_cf064ed0`
- **git commit:** `1945bc3ff9cd733e2a88653fa929acdfa6641c6f` (dirty=False)
- **backend:** CUDA (GPU, NVIDIA A100), 1 MPI rank, seed 42
- **WarpX:** 26.5  |  **Python:** 3.12.3

## Runs

- `20261218T232417Z_9b9b4f5f`  case_sha256 `9b9b4f5f6cec3f97…`

## Gates

- [PASS] `body_potential_imposed` — 0 <= 1
- [PASS] `cathode_potential_imposed` — 0 <= 1
- [PASS] `maximum_principle_holds` — 0 <= 0.1
- [PASS] `matches_independent_solver` — 1.95607 <= 4
- [PASS] `per_step_rewrite_idempotent` — 0 <= 0.001
