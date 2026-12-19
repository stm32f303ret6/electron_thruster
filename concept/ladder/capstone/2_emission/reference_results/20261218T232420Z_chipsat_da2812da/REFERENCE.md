# reference result — capstone.emission

Curated snapshot of a verified run+analysis. Read only for comparison;
its presence never makes a runner skip a run. The machine-readable
record is `metrics.json` + `verdict.json` here.

## Provenance

- **stage:** `capstone.emission`
- **verdict:** **PASS** (exit 0)
- **policy:** `capstone.emission.v2`  sha256 `ef8426008e232f63…`
- **analysis id:** `20261219T013814Z_ef842600`
- **git commit:** `1945bc3ff9cd733e2a88653fa929acdfa6641c6f` (dirty=False)
- **backend:** CUDA (GPU, NVIDIA A100), 1 MPI rank, seed 42
- **WarpX:** 26.5  |  **Python:** 3.12.3

## Runs

- `20261218T232420Z_chipsat_da2812da` (scenario `chipsat`)  case_sha256 `da2812daa9b73d26…`

## Gates

- [PASS] `chipsat_is_steady` — 1 >= 1
- [PASS] `chipsat_emits_the_commanded_current` — 0.999671 |x - 1| <= 0.02
- [PASS] `chipsat_launch_energy_is_right` — 0.00111607 <= 0.01
- [PASS] `chipsat_exhaust_energy_closes` — 0.000148566 <= 0.02
- [PASS] `chipsat_ledger_matches_dumps` — 1.10877e-10 <= 0.02
- [PASS] `chipsat_momentum_sanity` — 0.0200428 <= 1
- [PASS] `chipsat_beam_escapes` — 0.999956 >= 0.95
- [PASS] `chipsat_thrust_equation_holds` — 0.993982 in [0.95, 1.01]
