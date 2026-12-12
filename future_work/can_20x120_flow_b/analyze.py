#!/usr/bin/env python3
"""The numbers of README.md, from the raw outputs, by the rule fixed there before the run.

    python analyze.py [reference_results/bare_14V_flow_B]      # from future_work/can_20x120_flow_b

Current = electrons on the can + wing backs + wing rims (the insulated cell face is not counted), as the
no-flow reference books it.  Reference: ../winged_can_3d/reference_results/d20_bare_<bias>V, mean from 7 us on.
Window: the last half ion crossing, error from 8 block means.  Last crossing: mean of the last four
quarter-crossing means.  Works on an unfinished run too (then marked partial).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REFS = HERE.parent / "winged_can_3d" / "reference_results"      # d20_bare_<bias>V: no flow, no field
METHOD_HIGH = 1.20          # the ISS check: this method read 13-27 % high


def collected(L):
    return L["e_can_mA"] + L["e_back_mA"] + L["e_rim_mA"]


def dedup(L):
    """After a restart from a checkpoint the ledger is appended to, so a step can appear more than once.
    Keep each step's last row (the segment that continues through the checkpoints), in step order."""
    _, first_in_reversed = np.unique(L["step"][::-1], return_index=True)
    keep = len(L) - 1 - first_in_reversed
    return L[keep[np.argsort(L["step"][keep])]]


def reference(bias):
    L = np.genfromtxt(REFS / f"d20_bare_{bias:g}V" / "ledger.csv", delimiter=",", names=True)
    return collected(L)[L["t_s"] >= 7e-6].mean()


def band(f):
    if math.isnan(f):
        return "not available yet"
    return ("f >= 1.0: the model does not overestimate at this voltage" if f >= 1.0 else
            "0.85 <= f < 1.0: the model slightly overestimates" if f >= 0.85 else
            "f < 0.85: the model overestimates by more than the craft's margin")


def main():
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "reference_results" / "bare_14V_flow_B"
    R = json.loads((run / "run.json").read_text())
    L = dedup(np.genfromtxt(run / "ledger.csv", delimiter=",", names=True))
    c, t = R["crossing_s"], L["t_s"]
    I = collected(L)
    done = t[-1] / c
    partial = L["step"][-1] < R["steps"]
    ref = reference(R["bias"])
    print(f"{run.name}: {R['bias']:g} V, B {R['B_T']*1e6:.0f} uT, {done:.2f} of {R['crossings']:g} crossings"
          + ("  (PARTIAL: run not finished)" if partial else ""))
    print(f"reference (no flow, no field): {ref:.3f} mA")

    k = t >= t[-1] - 0.5 * c
    b = np.array([v.mean() for v in np.array_split(I[k], 8)])
    win, err = I[k].mean(), b.std(ddof=1) / math.sqrt(8)
    q = [I[(t / c > a) & (t / c <= a + 0.25)].mean() for a in np.arange(0, done - 0.25 + 1e-9, 0.25)]
    last = float(np.mean(q[-4:])) if len(q) >= 4 else float("nan")
    for name, v in (("window", win), ("last crossing", last)):
        f = v / ref
        print(f"{name:14s}: {v:.3f} mA" + (f" +- {err:.3f}" if name == "window" else "")
              + f"  f = {f:.2f}  (f / {METHOD_HIGH} = {f / METHOD_HIGH:.2f})  -> {band(f)}")
    print("history (quarter crossings): " + " ".join(f"{v:.3f}" for v in q))
    parts = {p: L[f"e_{p}_mA"][k].mean() for p in ("can", "back", "rim", "front")}
    print("window by part, mA: " + ", ".join(f"{p} {v:.3f}" for p, v in parts.items())
          + f"; ram half {L['e_ram_mA'][k].mean():.3f}; ions {sum(L[f'i_{p}_mA'][k].mean() for p in parts)*1e3:.1f} uA")
    log = run / "log_extract.txt"                        # committed runs; a new run has outputs/<run>.log
    if not log.exists():
        log = run.parent / f"{run.name}.log"
    if log.exists():
        for line in log.read_text().splitlines():
            if "upstream" in line or "finished" in line:
                print(line)


if __name__ == "__main__":
    main()
