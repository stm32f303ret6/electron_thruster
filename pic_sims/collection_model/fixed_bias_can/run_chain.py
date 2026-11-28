#!/usr/bin/env python3
"""Pause/resume driver for one collection.fixed_bias_can case.

A case is a chain of epochs (pic_sims/ARCHITECTURE.md, "Pause and resume").
Each epoch is one ``simulation.py --epoch-steps E [--parent DIR]`` process
and one immutable run directory.  This driver runs epochs back to back until
the case reaches max_steps, and stops cleanly when asked:

    python run_chain.py start  --config config.yaml --epoch-steps E
    python run_chain.py resume --config config.yaml --epoch-steps E
    python run_chain.py pause  --config config.yaml --epoch-steps E
    python run_chain.py status --config config.yaml --epoch-steps E

* Ctrl-C, SIGTERM (a normal shutdown) or SIGHUP (a closed terminal) on the
  driver is forwarded to the running epoch, which WarpX stops at the end of
  the current step and seals short (``sealed_by: pause``); the driver then
  exits without starting another epoch.  ``pause`` sends that SIGTERM from
  another shell.
* A hard stop (kill -9, power cut) leaves the running epoch unsealed; it is
  ignored by the chain and ``resume`` reruns it from its parent's checkpoint.
* Retention: after each sealed epoch, checkpoints older than the two newest
  epochs are deleted and a PRUNED note is left (the manifest is never edited).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

CASE_DIR = Path(__file__).resolve().parent
_pic_root = CASE_DIR  # walk up to pic_sims/ (ladder_contract, shared plumbing)
while not (_pic_root / "ladder_contract.py").is_file():
    _pic_root = _pic_root.parent
sys.path.insert(0, str(_pic_root))
sys.path.insert(0, str(CASE_DIR))

import ladder_contract as lc  # noqa: E402
from helpers import load_config  # noqa: E402

OUTPUTS_ROOT = CASE_DIR / "outputs"


def chain_of(cfg, epoch_steps: int) -> str:
    return lc.chain_id(lc.config_sha256(cfg.effective_config()), cfg.random_seed, epoch_steps)


def lock_path(cid: str) -> Path:
    return OUTPUTS_ROOT / f".{cid}.lock"


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def read_lock(cid: str) -> dict | None:
    p = lock_path(cid)
    if not p.is_file():
        return None
    info = json.loads(p.read_text())
    if not _alive(int(info.get("driver_pid", -1))):
        return None                                   # stale after a reboot/kill
    return info


def epochs(cid: str):
    try:
        return lc.load_chain(OUTPUTS_ROOT, cid)
    except lc.ContractError as exc:
        if "no COMPLETE epochs" in str(exc):
            return []
        raise


def prune(chain_runs, keep: int = 2) -> None:
    for ev in chain_runs[:-keep]:
        for ck in sorted(ev.diags_dir.glob("chk[0-9]*")):
            if ck.is_dir():
                shutil.rmtree(ck)
                (ev.dir / "PRUNED").write_text(
                    f"{ck.relative_to(ev.dir)} removed {lc._iso(lc.utc_now())}; sealed sha256 "
                    f"{ev.manifest['chain']['checkpoint_sha256']}\n")


def cmd_status(cfg, E: int, cid: str) -> int:
    runs = epochs(cid)
    lock = read_lock(cid)
    print(f"{cid}  scenario={cfg.scenario}  epoch_steps={E}  max_steps={cfg.max_steps}")
    for ev in runs:
        c = ev.manifest["chain"]
        print(f"  epoch {c['epoch_index']:3d}  {c['first_iteration']:>8d} -> "
              f"{ev.manifest['observed_final_iteration']:>8d}  sealed_by={c['sealed_by']:8s}"
              f"  {ev.run_id}{'  (checkpoint pruned)' if (ev.dir / 'PRUNED').exists() else ''}")
    done = runs[-1].manifest["observed_final_iteration"] if runs else 0
    print(f"  reached {done}/{cfg.max_steps} steps ({done * cfg.dt * 1e6:.3f} / "
          f"{cfg.t_end * 1e6:.3f} us); "
          f"{'RUNNING (driver pid %s, epoch pid %s)' % (lock['driver_pid'], lock.get('epoch_pid')) if lock else 'not running'}")
    return 0


def cmd_pause(cid: str) -> int:
    lock = read_lock(cid)
    if not lock:
        print("not running")
        return 1
    os.kill(int(lock["driver_pid"]), signal.SIGTERM)
    print(f"pause requested (SIGTERM to driver {lock['driver_pid']})")
    return 0


def cmd_run(cfg, cfg_path: Path, E: int, cid: str, fresh: bool) -> int:
    if read_lock(cid):
        print(f"{cid} is already running", file=sys.stderr)
        return 2
    runs = epochs(cid)
    if fresh and runs:
        print(f"{cid} already has {len(runs)} epochs; use resume", file=sys.stderr)
        return 2
    stop = {"flag": False}
    child: dict = {}

    def forward(signum, _frame):
        stop["flag"] = True
        if child.get("p") and child["p"].poll() is None:
            child["p"].send_signal(signal.SIGTERM)

    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, forward)
    OUTPUTS_ROOT.mkdir(exist_ok=True)
    lc.write_json_atomic(lock_path(cid), {"driver_pid": os.getpid(), "epoch_pid": None})
    try:
        while not stop["flag"]:
            runs = epochs(cid)
            done = runs[-1].manifest["observed_final_iteration"] if runs else 0
            if done >= cfg.max_steps:
                print(f"{cid}: complete ({done} steps, {len(runs)} epochs)")
                return 0
            cmd = [sys.executable, str(CASE_DIR / "simulation.py"), "--config", str(cfg_path),
                   "--epoch-steps", str(E)]
            if runs:
                cmd += ["--parent", str(runs[-1].dir)]
            print(f"[chain] {time.strftime('%FT%TZ', time.gmtime())} epoch {len(runs)} "
                  f"from step {done}", flush=True)
            p = subprocess.Popen(cmd, cwd=CASE_DIR, start_new_session=True)
            child["p"] = p
            lc.write_json_atomic(lock_path(cid), {"driver_pid": os.getpid(), "epoch_pid": p.pid})
            rc = p.wait()
            if rc != 0:
                print(f"[chain] epoch exited rc={rc}; resume reruns it from its parent",
                      flush=True)
                return rc
            runs = epochs(cid)
            prune(runs)
            if runs and runs[-1].manifest["chain"]["sealed_by"] == "pause":
                print("[chain] epoch sealed by pause; stopping", flush=True)
                return 0
        return 0
    finally:
        lock_path(cid).unlink(missing_ok=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("action", choices=("start", "resume", "pause", "status"))
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--epoch-steps", type=int, required=True)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    if a.epoch_steps % cfg.field_period:
        print(f"--epoch-steps must be a multiple of field_period={cfg.field_period}",
              file=sys.stderr)
        return 2
    cid = chain_of(cfg, a.epoch_steps)
    if a.action == "status":
        return cmd_status(cfg, a.epoch_steps, cid)
    if a.action == "pause":
        return cmd_pause(cid)
    return cmd_run(cfg, a.config, a.epoch_steps, cid, fresh=(a.action == "start"))


if __name__ == "__main__":
    raise SystemExit(main())
