#!/usr/bin/env python3
"""Drag of the craft from momentum.csv (can_flow_b.py v2), by the rule fixed in README.md before the run.

    python analyze_drag.py [reference_results/bare_14V_flow_B_drag]      # from future_work/can_20x120_flow_b

Force on the half craft along x (the flow), from the momentum of the half box:
    F = P_in - P_walls + Fext_e + wall - d(P_box)/dt
P_in from run.json (the injected faces), the rest from momentum.csv; whole craft = 2 F.
Window: the last half ion crossing, error from 8 block values (as analyze.py).  Last crossing: the same
over the last crossing.  Flight model (mission_analysis/scripts/ionfly.py): ion drag
D = q_ram * x * 4.45 cm2/V * phi, q_ram = 1.339e-6 Pa * n / 1e12, x = 0.36 from the 2D run (38 cm2 at 40 V).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from analyze import dedup

HERE = Path(__file__).resolve().parent
X_2D, AREA_PER_V = 0.36, 4.45e-4          # flights: ion drag area = x * 4.45 cm2 per volt
SURVIVES, FALLS = 4.0, 6.0                 # f = 1.73, 80 % converter, 1986-92: in orbit at 4x, falls at 6x


def flight_drag_nN(bias, n0):
    return 1.339e-6 * n0 / 1e12 * X_2D * AREA_PER_V * bias * 1e9


def band(r):
    if math.isnan(r):
        return "not available yet"
    return ("at or below the flights' ion drag: the flights are on the safe side" if r <= 1 else
            f"above the flights' value but inside the margin (<= {SURVIVES:g}x): with f = 1.73 the can stays up"
            if r <= SURVIVES else
            f"between the last flight that stays up ({SURVIVES:g}x) and the first that falls ({FALLS:g}x): fly it"
            if r < FALLS else "beyond the margin: the can falls")


def balance(M, R, idx):
    """(force [nN], number error / injected) of the half box over ledger rows idx (consecutive),
    with the box state taken at the row before idx[0]."""
    a, b = idx[0] - 1, idx[-1]
    dt = M["t_s"][b] - M["t_s"][a]
    dP = sum(M[f"{s}_P_box_kgms"][b] - M[f"{s}_P_box_kgms"][a] for s in "ie") / dt * 1e9
    F = (R["P_in_i_nN"] + R["P_in_e_nN"] - (M["i_P_walls_nN"][idx] + M["e_P_walls_nN"][idx]).mean()
         + M["Fext_e_nN"][idx].mean() + M["wall_nN"][idx].mean() - dP)
    dn = []
    for s in "ie":
        n_in = R[f"N_in_{s}_per_s"]
        out = (M[f"{s}_N_walls_per_s"][idx] + M[f"{s}_N_eb_per_s"][idx]).mean()
        dn.append((n_in - out - (M[f"{s}_N_box"][b] - M[f"{s}_N_box"][a]) / dt) / n_in)
    return F, dn


def parts(M, R, idx):
    """Whole-craft split [nN]: ions, electrons (with the B force), wall stress; and momentum brought by hits."""
    a, b = idx[0] - 1, idx[-1]
    dt = M["t_s"][b] - M["t_s"][a]
    out = {}
    for s, name in (("i", "ions"), ("e", "electrons")):
        dP = (M[f"{s}_P_box_kgms"][b] - M[f"{s}_P_box_kgms"][a]) / dt * 1e9
        out[name] = 2 * (R[f"P_in_{s}_nN"] - M[f"{s}_P_walls_nN"][idx].mean() - dP)
    out["electrons"] += 2 * M["Fext_e_nN"][idx].mean()
    out["of which B on electrons"] = 2 * M["Fext_e_nN"][idx].mean()
    out["wall stress"] = 2 * M["wall_nN"][idx].mean()
    out["hits (ions + electrons)"] = 2 * (M["i_P_eb_nN"][idx] + M["e_P_eb_nN"][idx]).mean()
    return out


def main():
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "reference_results" / "bare_14V_flow_B_drag"
    R = json.loads((run / "run.json").read_text())
    M = dedup(np.genfromtxt(run / "momentum.csv", delimiter=",", names=True))
    c, t, steps = R["crossing_s"], M["t_s"], M["step"]
    gaps = np.flatnonzero(np.diff(steps) != np.diff(steps).min())
    done = t[-1] / c
    D = flight_drag_nN(R["bias"], R["n0"])
    print(f"{run.name}: {R['bias']:g} V, B {R['B_T']*1e6:.0f} uT, {done:.2f} of {R['crossings']:g} crossings"
          + ("  (PARTIAL: run not finished)" if steps[-1] < R["steps"] else "")
          + (f"  (ledger gaps after steps {steps[gaps].tolist()})" if gaps.size else ""))
    print(f"injected into the half box: ions {R['P_in_i_nN']:.2f} nN, electrons {R['P_in_e_nN']:.3f} nN; "
          f"flight model at {R['bias']:g} V: {D:.2f} nN (whole craft)")

    win = np.flatnonzero(t >= t[-1] - 0.5 * c)
    win = win[win > 0]
    F, dn = balance(M, R, win)
    blocks = [balance(M, R, b)[0] for b in np.array_split(win, 8) if b.size]
    err = np.std(blocks, ddof=1) / math.sqrt(len(blocks)) if len(blocks) == 8 else float("nan")
    last = np.flatnonzero(t >= t[-1] - c)
    last = last[last > 0]
    FL = balance(M, R, last)[0]
    for name, v, e in (("window", F, err), ("last crossing", FL, None)):
        r = 2 * v / D
        print(f"{name:14s}: whole craft {2*v:6.2f} nN" + (f" +- {2*e:.2f}" if e is not None else "")
              + f"  = {r:.2f}x the flights' ion drag  -> {band(r)}")
    print("number balance in the window (in - out - change) / in: ions %+.4f, electrons %+.4f" % tuple(dn))
    print("window by part, whole craft [nN]: " + ", ".join(f"{k} {v:.2f}" for k, v in parts(M, R, win).items()))
    q = []
    for a_ in np.arange(0, done - 0.25 + 1e-9, 0.25):
        idx = np.flatnonzero((t / c > a_) & (t / c <= a_ + 0.25))
        idx = idx[idx > 0]
        q.append(2 * balance(M, R, idx)[0] if idx.size else float("nan"))
    print("history, whole craft per quarter crossing [nN]: " + " ".join(f"{v:.2f}" for v in q))


if __name__ == "__main__":
    main()
