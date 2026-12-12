#!/usr/bin/env python3
"""Recompute every number of REPORT.md from reference_results/ (ledgers, run.json, log extracts, digitized sweeps).

    python analyze.py            # from spacecraft/collection/iss_probe

Window: the last half ion crossing of each run.  Error: standard error of 8 block means.
Drift: change of the block means across the window, per ion crossing (settling check).
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy import constants as scc

from iss_probe import RADIUS, SWEEPS

HERE = Path(__file__).resolve().parent
D2 = HERE.parents[1] / "ion_drag" / "reference_results"
D3 = HERE / "reference_results"
PASS_BAND = 0.30


def window(run, col="Ie_mA", frac=0.5):
    L = np.genfromtxt(run / "ledger.csv", delimiter=",", names=True)
    R = json.loads((run / "run.json").read_text())
    c = R.get("crossing_s")
    t = L["t_s"]
    k = t >= t[-1] - frac * c if c else t >= 0.75 * t[-1]
    x = L[col][k]
    b = np.array([v.mean() for v in np.array_split(x, 8)])
    slope = np.polyfit(np.arange(8), b, 1)[0] * 8 / max(frac, 1e-9) / max(b.mean(), 1e-30)   # relative, per crossing
    return x.mean(), b.std(ddof=1) / math.sqrt(8), slope, t[-1], c, R


def measured():
    o = np.loadtxt(HERE / "wlp_fig4_digitized.txt")
    out = {}
    for sw, col in (("s1", 1), ("s2", 2)):
        v = 40 - SWEEPS[sw]["vsc"]
        m = np.abs(o[:, 0] - v) <= 2.0
        out[sw] = (v, np.nanmean(o[m, col]), np.nanstd(o[m, col]))
    return out


def theory(sw, phi=40.0):
    s = SWEEPS[sw]
    kte = scc.k * s["te"] / scc.e
    ith = scc.e * s["n"] * math.sqrt(scc.k * s["te"] / (2 * math.pi * scc.m_e)) * 4 * math.pi * RADIUS**2
    phi1 = scc.e * s["B"] ** 2 * RADIUS**2 / (8 * scc.m_e)
    lam = math.sqrt(scc.epsilon_0 * scc.k * s["te"] / (s["n"] * scc.e**2))
    rl = math.sqrt(scc.k * s["te"] / scc.m_e) / (scc.e * s["B"] / scc.m_e)
    return dict(I_th=ith * 1e3, OML=ith * (1 + phi / kte) * 1e3, PM=0.5 * ith * (1 + math.sqrt(phi / phi1)) * 1e3,
                lam_mm=lam * 1e3, R_over_lam=RADIUS / lam, rLe_mm=rl * 1e3, R_over_rLe=RADIUS / rl, phi_over_Te=phi / kte)


def history(run, n_per_crossing=4):
    """Mean current in quarter-crossing blocks: the settling record."""
    L = np.genfromtxt(run / "ledger.csv", delimiter=",", names=True)
    c = json.loads((run / "run.json").read_text())["crossing_s"]
    t = L["t_s"] / c
    edges = np.arange(0, t[-1] + 1e-9, 1 / n_per_crossing)
    return [L["Ie_mA"][(t > a) & (t <= a + 1 / n_per_crossing)].mean() for a in edges[:-1]]


def containment(run):
    """Mean potential (last 20 % of the run) one cell inside each boundary, and along B above the probe centre.

    The boundaries are held at 0 V; a potential well above Te next to them means the box truncates the
    probe's potential structure."""
    f = run / "phi_mean.npz"
    if not f.exists():
        return None
    d = np.load(f)
    xy, xz, lo, h = d["xy"], d["xz"], d["lo"], float(d["d"])
    R = json.loads((run / "run.json").read_text())
    te = scc.k * R["Te_K"] / scc.e
    ix = int(round(-lo[0] / h))
    face = dict(x_lo=np.abs(xy[1]).max(), x_hi=np.abs(xy[-2]).max(), y_lo=np.abs(xy[:, 1]).max(),
                y_hi=np.abs(xy[:, -2]).max(), z_top=np.abs(xz[:, -2]).max())
    if lo[2] < 0:
        face["z_bottom"] = np.abs(xz[:, 1]).max()
    nz, k0 = xz.shape[1] - 1, int(round(-lo[2] / h))             # k0: the probe centre (0 with the mirror plane)
    hz = nz - k0
    along_b = {f"{(k - k0) / hz:.2f}": float(xz[ix, k]) for k in (k0 + hz // 4, k0 + hz // 2, k0 + 3 * hz // 4, nz - 1)}
    return te, face, along_b


def upstream(log):
    return [ln.strip() for ln in log.read_text(errors="replace").splitlines() if "upstream" in ln or "finished" in ln]


def main():
    meas = measured()
    print("== Measured at +40 V vs plasma (digitized Fig. 4, +-2 V)")
    for sw, (v, i, sd) in meas.items():
        th = theory(sw)
        print(f"  {sw}: sweep {v:.2f} V -> {i:.3f} mA (sd {sd:.3f}); pass band {i*(1-PASS_BAND):.3f}-{i*(1+PASS_BAND):.3f} mA; "
              f"I/PM {i/th['PM']:.2f}, I/OML {i/th['OML']:.3f}")
        print("      theory: " + ", ".join(f"{k} {v:.4g}" for k, v in th.items()))

    print("\n== Can runs (2D RZ, +40 V, no magnetic field) for reference")
    for name in ("d20_0V_m400", "d20_40V_m400", "d20_40V_m1836"):
        run = D2 / name
        if (run / "ledger.csv").exists():
            m, e, s, T, c, _ = window(run)
            print(f"  {name:16s} Ie {m:.3f} +- {e:.3f} mA, drift {s*100:+.1f} %/crossing, t_end {T*1e6:.1f} us")

    print("\n== ISS probe runs")
    rows = [("2D flow, no B", "s1", D2 / "iss_s1_40V_flow"), ("2D flow, no B", "s2", D2 / "iss_s2_40V_flow"),
            ("2D no flow, no B, ions 25 me", "s1", D2 / "iss_s1_40V_noflow_m25"),
            ("3D flow + B (the test)", "s1", D3 / "s1_40V_B"), ("3D flow + B (the test)", "s2", D3 / "s2_40V_B"),
            ("3D flow, no B (control)", "s1", D3 / "s1_40V_noB"),
            ("3D flow + B, probe at 0 V (drift check)", "s1", D3 / "s1_0V_B"),
            ("3D flow + B, cell 1.5", "s1", D3 / "s1_40V_B_c15"),
            ("3D flow + B, cell 1.5, box 1.5x", "s1", D3 / "s1_40V_B_c15_big"),
            ("3D flow + B, box 0.55x", "s1", D3 / "s1_40V_B_box48"),
            ("3D flow + B, box 0.55x, no collisions", "s1", D3 / "s1_40V_B_box48_nocoll"),
            ("3D flow + B, box 0.55x, B at 75.1 deg, full box", "s1", D3 / "s1_40V_B_box48_a75"),
            ("3D flow + B, box 0.55x, ions 1836 me", "s1", D3 / "s1_40V_B_box48_m1836"),
            ("3D flow + B, box 0.55x, 32 particles per cell", "s1", D3 / "s1_40V_B_box48_ppc32"),
            ("3D flow + B, box 0.55x, 2 particles per cell", "s1", D3 / "s1_40V_B_box48_ppc2"),
            ("3D flow + B, box 0.55x", "s2", D3 / "s2_40V_B_box48"),
            ("3D flow + B, cell 1.5", "s2", D3 / "s2_40V_B_c15")]
    for label, sw, run in rows:
        if not (run / "ledger.csv").exists():
            print(f"  {label:48s} {sw}: not run")
            continue
        log = run / "log_extract.txt"
        if log.exists() and "finished at step" not in log.read_text(errors="replace"):
            print(f"  {label:48s} {sw}: running or stopped early (no 'finished' line in the log)")
            continue
        m, e, s, T, c, R = window(run)
        i_meas = meas[sw][1]
        extra = ""
        if "Ie_ram_mA" in open(run / "ledger.csv").readline():
            ram, pole = window(run, "Ie_ram_mA")[0], window(run, "Ie_pole_mA")[0]
            extra = f", ram half {ram/m:.2f}, within 45 deg of B {pole/m:.2f}"
        verdict = "PASS" if abs(m / i_meas - 1) <= PASS_BAND else "FAIL"
        print(f"  {label:48s} {sw}: Ie {m:.4f} +- {e:.4f} mA = {m/i_meas:.2f}x measured [{verdict} if this were the test], "
              f"drift {s*100:+.1f} %/crossing, t_end {T*1e6:.1f} us" + (f" = {T/c:.2f} crossings" if c else " (no flow: last quarter)") + extra)
        if run.parent == D3:
            print("      history (quarter crossings): " + " ".join(f"{v:.3f}" for v in history(run)))
            cc = containment(run)
            if cc:
                te, face, along_b = cc
                print("      |phi| one cell inside the 0 V walls [V]: " + ", ".join(f"{k} {v:.2f}" for k, v in face.items())
                      + f"  (Te = {te:.3f} V)")
                print("      phi along B above the probe centre (z / height): "
                      + ", ".join(f"{k}: {v:.2f}" for k, v in along_b.items()))
        log = run / "log_extract.txt"
        if log.exists():
            for ln in upstream(log):
                print("      " + ln)


if __name__ == "__main__":
    main()
