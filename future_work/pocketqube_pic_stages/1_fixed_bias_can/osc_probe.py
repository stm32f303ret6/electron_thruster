#!/usr/bin/env python3
"""Oscillation read-out for one run (README, "Box test").

Reads diags/ledger.csv (probe potentials every ledger_period steps) and the
instantaneous field frames, and prints:
  - SD of phi_far_V and phi_near_V in 0.5 us bins (quiet level, onset);
  - onset time per probe: start of the first 0.5 us bin after 2 us whose SD
    exceeds the probe's threshold (near 0.12 V, far 0.3 V).  The decision
    uses the near probe (r = body radius + 2 Debye lengths, z = 0), which
    sits at the same place in every box;
  - spectral peak of phi_far over [t_ref + 2 us, t_end] as f / f_pe(n0),
    with t_ref the earlier of the two onsets;
  - where the field-frame SD of phi (frames from t_ref + 2 us on) peaks and
    how far its half maximum reaches, in mm and as fractions of the box;
  - mean collected electron current in 2 us bins and over 4-8 us.

Usage: python osc_probe.py outputs/<run_id>
       python osc_probe.py chain_<id>      (a pause/resume chain: its COMPLETE epochs)
"""
import sys
from pathlib import Path

import numpy as np
import scipy.constants as scc
import yaml

CASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CASE_DIR))
sys.path.insert(0, str(CASE_DIR.parents[2] / "pic_sims"))

ONSET_V = {"far": 0.3, "near": 0.12}   # ~10x / ~4.5x the quiet SD (2-7 us)
                                       # of the 128 mm 40 V run
BIN = 0.5e-6


def run_dirs(arg: str) -> list[Path]:
    """One run directory, or the ordered epoch directories of a chain."""
    if arg.startswith("chain_"):
        import ladder_contract as lc
        return [Path(ev.dir) for ev in lc.load_chain(CASE_DIR / "outputs", arg)]
    return [Path(arg)]


def main(arg: str) -> None:
    dirs = run_dirs(arg)
    run = dirs[-1]
    cfg = yaml.safe_load((run / "config_used.yaml").read_text())
    n0 = cfg["plasma"]["n0"]
    r_max, z_half = cfg["geometry"]["r_max"], cfg["geometry"]["z_half"]
    f_pe = np.sqrt(n0 * scc.e**2 / (scc.epsilon_0 * scc.m_e)) / (2 * np.pi)
    led = np.concatenate([np.atleast_1d(np.genfromtxt(d / "diags" / "ledger.csv", delimiter=",",
                                                      names=True)) for d in dirs])
    t, far, near = led["t_s"], led["phi_far_V"], led["phi_near_V"]
    print(f"{arg if len(dirs) > 1 else run.name} ({len(dirs)} dir): r_max {r_max*1e3:.0f} mm, t_end {t[-1]*1e6:.2f} us, "
          f"f_pe {f_pe/1e6:.2f} MHz")

    edges = np.arange(0.0, t[-1] + BIN, BIN)
    onset = {"far": None, "near": None}
    print("bin_us   sd_far_V  sd_near_V")
    for a, b in zip(edges[:-1], edges[1:]):
        m = (t >= a) & (t < b)
        if m.sum() < 4:
            continue
        sd = {"far": far[m].std(), "near": near[m].std()}
        print(f"{a*1e6:5.1f}  {sd['far']:8.3f}  {sd['near']:8.3f}")
        for k in onset:
            if onset[k] is None and a >= 2e-6 and sd[k] > ONSET_V[k]:
                onset[k] = a
    for k in ("near", "far"):
        if onset[k] is None:
            print(f"ONSET_{k} none (SD never above {ONSET_V[k]} V after 2 us)")
        else:
            print(f"ONSET_{k} t_on = {onset[k]*1e6:.1f} us")
    found = [v for v in onset.values() if v is not None]
    if found:
        t_ref = min(found)
        m = t >= t_ref + 2e-6
        if m.sum() > 64:
            x = far[m] - far[m].mean()
            dt = np.median(np.diff(t[m]))
            spec = np.abs(np.fft.rfft(x * np.hanning(x.size)))**2
            f = np.fft.rfftfreq(x.size, dt)
            k = np.argmax(spec[1:]) + 1
            print(f"PEAK {f[k]/1e6:.2f} MHz = {f[k]/f_pe:.3f} f_pe "
                  f"(resolution {1/(x.size*dt)/1e6:.2f} MHz); "
                  f"far RMS {x.std():.2f} V")
        else:
            print(f"PEAK not read: t_ref + 2 us = {(t_ref+2e-6)*1e6:.1f} us leaves too few samples")
        frames_sd(dirs, t_ref + 2e-6, r_max, z_half)

    # collected electron current: ledger electrons_eb is the weight collected
    # per ledger interval (analyze.ledger_currents), full body = / sim_fraction
    w = led["electrons_eb"]
    sim_fraction = 0.5 if cfg["geometry"].get("mirror") else 1.0
    tau = np.diff(np.concatenate([[0.0], t]))
    wins = [(4e-6, 8e-6)] + [(x, x + 2e-6) for x in np.arange(0, t[-1] - 1e-9, 2e-6)]
    for a, b in wins:
        m = (t > a) & (t <= b)
        if m.sum() < 2:
            continue
        I = w[m].sum() * scc.e / tau[m].sum() / sim_fraction
        print(f"I {a*1e6:4.1f}-{b*1e6:4.1f} us: {I*1e3:.4f} mA")

def frames_sd(dirs: list[Path], t0: float, r_max: float, z_half: float) -> None:
    """SD of phi over the frames from t0 on: where it peaks and how far its
    half-maximum reaches outward along r (at the peak's z) and along z (at
    the peak's r)."""
    from openpmd_viewer import OpenPMDTimeSeries
    from analyze import field_rz
    phis, seen = [], set()
    for d in dirs:
        ts = OpenPMDTimeSeries(str(d / "diags" / "fields"), check_all_files=False)
        for it, tt in zip(ts.iterations, ts.t):
            if tt >= t0 and it not in seen:     # a pause frame is not repeated
                seen.add(it)
                phi, r, z = field_rz(ts, "phi", it)
                phis.append(phi)
    if len(phis) < 3:
        print(f"MAP too few frames after {t0*1e6:.1f} us ({len(phis)})")
        return
    sd = np.std(np.array(phis), axis=0)          # shape (r, z)
    i, j = np.unravel_index(np.argmax(sd), sd.shape)
    half = 0.5 * sd[i, j]
    ri = np.where(sd[:, j] > half)[0]
    zj = np.where(sd[i, :] > half)[0]
    print(f"MAP {len(phis)} frames from {t0*1e6:.1f} us: max SD {sd[i, j]:.2f} V at "
          f"r {r[i]*1e3:.0f} mm ({r[i]/r_max:.2f} r_max), z {z[j]*1e3:.0f} mm "
          f"({z[j]/z_half:.2f} z_half); half-max along r {r[ri.min()]*1e3:.0f}-"
          f"{r[ri.max()]*1e3:.0f} mm (outer edge {r[ri.max()]/r_max:.2f} r_max), "
          f"along z {z[zj.min()]*1e3:.0f}-{z[zj.max()]*1e3:.0f} mm "
          f"(outer edge {z[zj.max()]/z_half:.2f} z_half)")


if __name__ == "__main__":
    main(sys.argv[1])
