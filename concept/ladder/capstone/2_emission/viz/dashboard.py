#!/usr/bin/env python3
"""The chipsat run in four panels: beam density, beam fates, thrust, supply power.

    python dashboard.py --run ../outputs/<run> --png out.png     # last field dump
    python dashboard.py --run ../outputs/<run> --gif out.gif     # every field dump (25 ns apart)

Needs the run's local field dumps.  Supply power is V * I while the gun is on.
"""
import argparse
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

CASE = Path(__file__).resolve().parents[1]
for p in (CASE, *CASE.parents):
    if (p / "ladder_contract.py").is_file():
        sys.path[:0] = [str(CASE), str(p)]
        break
import ladder_contract as lc  # noqa: E402
from analyze import field_rz, load_ledger  # noqa: E402
from helpers import E, load_config  # noqa: E402


class Dashboard:
    def __init__(self, run: Path):
        from openpmd_viewer import OpenPMDTimeSeries
        ev = lc.load_run(run)
        self.cfg = cfg = load_config(ev.dir / "config_used.yaml")
        self.ts = OpenPMDTimeSeries(os.path.join(str(ev.diags_dir), "fields"), check_all_files=False)
        d = load_ledger(ev.diags_dir)
        self.t = d["t"] * 1e9
        on = d["t"] > cfg.t_on
        self.curves = {"escaped": d["pct_escape"], "returned": d["pct_body"] + d["pct_cathode"],
                       "thrust": d["F_beam_N"] * 1e9, "power": np.where(on, cfg.V_GAP * cfg.i_beam * 1e3, 0.0)}

    def density(self, it):
        rho, r, z = field_rz(self.ts, "rho_beam_electrons", it)
        n = np.abs(rho) / E
        return np.vstack([n[::-1], n]) / 1e13, np.r_[-r[::-1], r] * 1e3, z * 1e3

    def figure(self, title=None, figsize=(7.0, 4.6)):
        cfg, g, t = self.cfg, self.cfg.geometry(), self.t
        self.fig, ax = plt.subplots(2, 2, figsize=figsize)
        (a, b), (c, d) = ax
        n, r, z = self.density(self.ts.iterations[-1])
        self.im = a.imshow(n, origin="lower", extent=[z[0], z[-1], r[0], r[-1]], aspect="auto", cmap="inferno",
                           vmin=0, vmax=np.percentile(n, 99.5))
        self.fig.colorbar(self.im, ax=a, shrink=0.9, pad=0.02).set_label("$n_{\\rm beam}$ [$10^{13}$ m$^{-3}$]")
        for z0, z1, r0, r1 in ((g.z_bot, g.z_top, g.r_in, g.r_p), (g.z_floorb, g.zfloort, g.r_cath_out, g.r_p),
                               (g.zlidb, g.z_top, g.r_slit, g.r_p), (g.z_floorb, g.zfloort, 0, g.r_cath),
                               (g.z_bot, g.z_bot + g.tfloor, 0, g.r_p)):
            for lo in (r0, -r1):
                a.add_patch(Rectangle((z0 * 1e3, lo * 1e3), (z1 - z0) * 1e3, (r1 - r0) * 1e3, fc="0.75", ec="none", zorder=6))
        a.set(xlabel="z [mm]", ylabel="r [mm], mirrored")
        self.head = a.set_title("", loc="left")
        self.lines = {}
        for x, key, color, lab in ((b, "escaped", "tab:green", "escaped"), (b, "returned", "tab:red", "returned to the craft"),
                                   (c, "thrust", "tab:blue", "simulation"), (d, "power", "tab:red", None)):
            self.lines[key], = x.plot(t, self.curves[key], color=color, lw=1.1, label=lab)
        c.axhline(cfg.f_ideal_nN, color="k", ls="--", lw=0.8, label=f"$CI\\sqrt{{V-\\varphi}}$ = {cfg.f_ideal_nN:.1f} nN")
        b.set(ylim=(-2, 105), ylabel="beam fraction [%]"); b.legend(loc="center right")
        c.set(ylim=(0, 1.25 * cfg.f_ideal_nN), ylabel="thrust [nN]"); c.legend(loc="lower right")
        d.set(ylim=(0, 1.3 * cfg.V_GAP * cfg.i_beam * 1e3), ylabel="beam power $VI$ [mW]")
        for x, s in ((b, "(b) beam fates"), (c, "(c) thrust"), (d, "(d) beam-supply power")):
            x.set_title(s, loc="left"); x.set(xlim=(0, t[-1]), xlabel="time [ns]"); x.grid(alpha=0.3, lw=0.4)
        if title:
            self.fig.suptitle(title, fontweight="bold")
        self.fig.tight_layout(pad=0.5)
        return self.fig

    def show(self, it):
        now = it * self.cfg.dt * 1e9
        self.im.set_data(self.density(it)[0])
        self.head.set_text(f"(a) beam electron density, {now:.0f} ns")
        for k, line in self.lines.items():
            line.set_data(self.t[self.t <= now + 1e-6], self.curves[k][self.t <= now + 1e-6])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--png", type=Path)
    ap.add_argument("--gif", type=Path)
    a = ap.parse_args()
    dash = Dashboard(a.run)
    if a.png:
        plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "legend.fontsize": 8,
                             "font.family": "serif", "mathtext.fontset": "cm"})
        fig = dash.figure(); dash.show(dash.ts.iterations[-1])
        for k, line in dash.lines.items():
            line.set_data(dash.t, dash.curves[k])
        fig.savefig(a.png, dpi=300, facecolor="white"); plt.close(fig); print("wrote", a.png)
    if a.gif:
        from matplotlib.animation import FuncAnimation, PillowWriter
        plt.rcParams.update(matplotlib.rcParamsDefault)
        its = list(dash.ts.iterations)
        fig = dash.figure("Chipsat thruster, 200 V", (9.5, 6.4))
        FuncAnimation(fig, dash.show, frames=its + its[-1:] * 6).save(a.gif, writer=PillowWriter(fps=4), dpi=110)
        plt.close(fig); print("wrote", a.gif)


if __name__ == "__main__":
    main()
