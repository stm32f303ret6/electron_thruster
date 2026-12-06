# Cloud GPU Compute Capacity & Agent Guide

This document records the verified cloud GPU capacity available through the user's Google account, how it compares to the local workstation in [`SETUP.md`](SETUP.md), and how AI agents should provision, build, and run WarpX simulations remotely without wasting compute units or violating the repository's evidence contract.

---

## 1. Verified Account Capacity (checked 2026-12-05)

Queried directly against Google Colab (`/tun/m/ccu-info` and `/tun/m/assign` preflight) and Google Cloud Resource Manager / Billing APIs:

| Platform / Resource | Status | Details |
|---|---|---|
| **Local GPU** ([`SETUP.md`](SETUP.md) §1) | **Available** | NVIDIA GeForce RTX 3060, 12,288 MiB (`AMReX_CUDA_ARCH=8.6`), free, local |
| **Google Colab Compute Units** | **Active (`200.00` CUs)** | Pay-as-you-go / subscription pool; check live balance anytime with `colab usage` |
| **Colab Eligible GPUs** | **`A100`, `G4`, `L4`, `T4`** | Verified HTTP 200 on `/tun/m/assign` preflight |
| **Colab `H100`** | **Ineligible (`HTTP 400`)** | Listed in `ineligibleGpus: ["H100"]` on current tier — **do not pass `--gpu H100`** |
| **Colab Eligible TPUs** | `V6E1`, `V5E1` | Not usable by WarpX (`WarpX_COMPUTE=CUDA`) |
| **Google Cloud (GCP) VMs** | **Not configured** | `0` active GCP projects, `0` linked billing accounts (`a3-highgpu-1g` H100 unavailable) |

---

## 2. Which GPU to Pick for WarpX (`DOUBLE` Precision)

Every PIC stage in [`SETUP.md`](SETUP.md) §3 requires **double precision** for both fields and particles (`-DWarpX_PRECISION=DOUBLE -DWarpX_PARTICLE_PRECISION=DOUBLE`) plus embedded-boundary electrostatic multigrid (`-DWarpX_EB=ON`). Consumer and workstation GPUs throttle FP64 to 1:64 of FP32 throughput, whereas datacenter HPC GPUs (`A100`) have native 1:2 FP64 hardware:

| Target | `colab` Flag | `AMReX_CUDA_ARCH` | VRAM & Bandwidth | FP64 Throughput | ~Colab Burn Rate | Best Use Case |
|---|---|---|---|---|---|---|
| **Local RTX 3060** | *(local)* | `8.6` | 12 GiB · 360 GB/s | ~0.2 TFLOPS (1:64) | 0 CU/hr | Default free runs (`gpu_arena_bytes` ≤ 9 GB), short stages, parallel local + cloud work |
| **Colab `A100`** | `--gpu A100` | **`8.0`** | 40 or 80 GB HBM2e · 1.6–2.0 TB/s | **~9.7 TFLOPS (1:2 HPC)** | ~11–12 CU/hr (~16–18 h on 200 CUs) | **Primary fast runner.** ~48× local FP64 compute + ~5× memory bandwidth; 6–9 h local stages drop to ~1–1.5 h |
| **Colab `G4`** (RTX PRO 6000 Blackwell) | `--gpu G4` | **`12.0`** *(CUDA ≥ 12.8)* | **96 GB GDDR7** · ~1.8 TB/s | ~2.0 TFLOPS (1:64) | ~6.5 CU/hr (~30 h on 200 CUs) | **High-VRAM / lower-burn option.** ~10× local FP64 + ~5× bandwidth + 96 GB VRAM for large 3D (`magnetized_3d`) or fine-grid arenas |
| **Colab `L4` / `T4`** | `--gpu L4` / `T4` | `8.9` / `7.5` | 24 GB / 16 GB · ~300 GB/s | ~0.25–0.4 TFLOPS | ~2–4 CU/hr | Only useful to offload a second cheap stage in parallel while local RTX 3060 is occupied |

---

## 3. CLI Setup & Authentication (`google-colab-cli`)

Google's official CLI ([`googlecolab/google-colab-cli`](https://github.com/googlecolab/google-colab-cli)) provisions and controls Colab VMs directly from the terminal.

### Environment isolation rule
**Never** install `google-colab-cli` into `warpx-cpu-mpich-dev` or `tudat-sk` ([`SETUP.md`](SETUP.md) §2). Keep it in a standalone tool environment:

```bash
# Create or reuse a dedicated user-local venv if `colab` is not on PATH:
/home/rsc/miniforge3/bin/python -m venv ~/.local/share/colab-cli-venv
~/.local/share/colab-cli-venv/bin/pip install -U google-colab-cli
export PATH="$HOME/.local/share/colab-cli-venv/bin:$PATH"
```

### Credentials status
* **Already authenticated:** The user's OAuth2 token (`--auth=oauth2`, the default) is stored in the local Linux OS keyring (`service="google-colab-cli"`, `username="oauth_token"`).
* **Read-only verification (0 CUs spent):**
  ```bash
  colab usage      # prints compute-unit balance, hourly burn rate, active assignments
  colab sessions   # lists active remote VMs
  ```
* **Agent gotchas:**
  * Do **not** run `colab auth` to fix CLI authentication — `colab auth` injects *VM-side* GCP credentials inside a running kernel and hangs without an interactive TTY.
  * Never run bare `colab repl`, bare `colab ssh` (without `-- <cmd>`), or `colab drivemount` from an automated agent; they require an interactive TTY.
  * If OAuth ever needs re-authorization, run `PYTHONUNBUFFERED=1 colab usage`, give the printed `https://accounts.google.com/o/oauth2/auth?...` URL to the user, and pass their authorization code to stdin.

---

## 4. Building & Caching WarpX for Colab (Do Not Compile on Paid GPUs Repeatedly)

WarpX in this repo requires a custom C++ CUDA build (`WarpX_DIMS="3;RZ"`, `WarpX_EB=ON`, `DOUBLE` precision) pinned to WarpX commit `eba7343d7` (`26.05-62-geba7343d7`, [`SETUP.md`](SETUP.md) §3) — PyPI wheels do not match this configuration. Compiling from scratch takes ~15–25 minutes.

### Recommended two-step build & cache strategy
1. **Cross-compile on a cheap CPU Colab VM (or once per CUDA arch):**
   `nvcc` from `env/environment-warpx.yml` (CUDA 13.1) can compile device code for `A100` (`8.0`) and `G4` (`12.0`) without a physical GPU attached:
   ```bash
   colab new -s warpx-build   # CPU VM (~0.07–0.1 CU/hr instead of ~12 CU/hr on A100)
   ```
   Inside the VM, build against the exact WarpX commit (`eba7343d7`) using the [`SETUP.md`](SETUP.md) §3 CMake invocation with:
   ```cmake
   -DAMReX_CUDA_ARCH="8.0;12.0"
   ```
   *(Building `"8.0;12.0"` produces a single binary/wheel that runs natively on both Colab `A100` and Colab `G4`.)*
2. **Cache the built environment / wheel:**
   Pack the built conda environment (`conda-pack`) or save the compiled `pywarpx` + `pyamrex` wheels (`pip wheel` / `build/` artifacts) locally (`colab download`) so subsequent GPU sessions install in ~1–2 minutes instead of recompiling C++/CUDA.
3. **Stop the build VM immediately:**
   ```bash
   colab stop -s warpx-build
   ```

---

## 5. Running Stages on Colab While Respecting the Evidence Contract

Any run intended as citeable repo evidence **must** obey [`SETUP.md`](SETUP.md) §6–§7:

1. **Clean git tree & exact WarpX pin ([`SETUP.md`](SETUP.md) §3, §7.4):**
   * `manifest.json` records `git_commit`, `git_dirty`, and `warpx_version`.
   * Commit locally first, push or bundle via `git archive` / clean `git clone` onto the Colab VM so `git_dirty` is `false`. Never `scp`/upload a dirty working tree for production runs.
2. **Check compute-unit runway before launching ([`SETUP.md`](SETUP.md) §7.2):**
   * Interrupted runs are `FAILED` evidence and **cannot be resumed** (no checkpoint path by design).
   * Always check `colab usage` before launching a stage: ensure `current_balance >= 1.5 * expected_hours * burn_rate` (~12 CU/hr for `A100`, ~6.5 CU/hr for `G4`).
3. **Verify VRAM before setting `compute.gpu_arena_bytes` ([`SETUP.md`](SETUP.md) §6):**
   * Colab `A100` allocates either 40 GB or 80 GB depending on pool availability; `G4` allocates 96 GB.
   * Check VRAM right after provisioning:
     ```bash
     colab new -s pic-a100 --gpu A100
     echo '!nvidia-smi --query-gpu=name,memory.total --format=csv' | colab exec -s pic-a100
     ```
   * Keep `compute.gpu_arena_bytes` comfortably below total VRAM (e.g., ≤ 32 GB on 40 GB A100, ≤ 65 GB on 80 GB A100, ≤ 80 GB on 96 GB G4). Never run two WarpX simulations concurrently on one GPU.
4. **Non-interactive execution & live monitoring:**
   * Launch via `colab exec -s pic-a100 -f ...` or `colab ssh -s pic-a100 -- bash -lc '...'`.
   * Run `analyze.py --run outputs/<run-id>` on the VM (or locally after download) to verify `verdict.json` exits `0`.
5. **Download complete outputs, then ALWAYS tear down the VM:**
   ```bash
   # Tar outputs/<run-id> on the VM, download locally, verify, then stop the VM:
   colab download -s pic-a100 /content/run_outputs.tar.gz ./run_outputs.tar.gz
   colab stop -s pic-a100
   colab sessions   # confirm 0 active sessions so compute units do not drain idle
   ```
