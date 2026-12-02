#!/usr/bin/env python3
"""Analysis for collection.fixed_bias_can runs and parameter-only cohorts.

Reads COMPLETE run evidence and computes:

* the collected electron/ion current of the FULL body (mirror runs x2), its
  steady mean over the last ``steady_window_frac`` and a block error;
* settledness: the late linear slope of the current, expressed as the
  relative drift per ion crossing (t_cross = r_max / c_s);
* supply: S = I_body / I_inj (the injection ceiling of the simulated faces),
  the measured injection rate against the analytic one, and the outflow
  deficit of each open face;
* field checks on the late frames: far-field density, the potential just
  inside the open faces (in kTe/e), and repelled ions against
  n0 * exp(-e*phi/kTi);
* the bound-electron census (E = KE - e*phi < 0).

Immutable analysis output; strict JSON; exit 0 all required gates pass /
1 a gate fails / 2 analysis error.

    python analyze.py --run outputs/<run-id> [--policy acceptance.yaml]
    python analyze.py --runs outputs/<r1> outputs/<r2> ... --policy acceptance.yaml
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy import constants as scc

CASE_DIR = Path(__file__).resolve().parent
_pic_root = CASE_DIR  # walk up to pic_sims/ (ladder_contract, shared plumbing)
while not (_pic_root / "ladder_contract.py").is_file():
    _pic_root = _pic_root.parent
sys.path.insert(0, str(_pic_root))
sys.path.insert(0, str(CASE_DIR))

import ladder_contract as lc  # noqa: E402
from helpers import ELECTRONS, IONS, Config, load_config  # noqa: E402

DEFAULT_POLICY = CASE_DIR / "acceptance.yaml"
RESULTS_ROOT = CASE_DIR / "results"


# ======================================================================
# raw evidence
# ======================================================================

def read_csv(path: Path) -> dict[str, np.ndarray]:
    with open(path) as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return {}
    return {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}


def first_iteration(ev: lc.LoadedRun) -> int:
    """Where this run's ledger intervals start (0, or the epoch's first step)."""
    chain = ev.manifest.get("chain")
    return int(chain["first_iteration"]) if chain else 0


def read_ledger(evs) -> dict[str, np.ndarray]:
    """Ledger rows of one run or of a chain's epochs, concatenated, with each
    row's interval length ``tau`` taken from step differences (a pause can
    close an interval early)."""
    parts = []
    for ev in evs:
        led = read_csv(Path(ev.diags_dir) / "ledger.csv")
        led["step_prev"] = np.concatenate([[first_iteration(ev)], led["step"][:-1]])
        parts.append(led)
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def ledger_currents(cfg: Config, led: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Per-interval currents [A].  Body currents are FULL-body equivalents;
    face currents are for the simulated domain."""
    tau = ((led["step"] - led["step_prev"]) * cfg.dt if "step_prev" in led
           else cfg.ledger_period * cfg.dt)
    out = {"t": led["t_s"]}
    for key, arr in led.items():
        if key in ("step", "t_s", "step_prev") or key.startswith("phi_"):
            continue
        I = arr * scc.e / tau
        if key.endswith("_eb"):
            I = I / cfg.sim_fraction
        out[key] = I
    return out


def reduced_particle_weight(diags: Path, species: str) -> tuple[np.ndarray, np.ndarray]:
    """(step, total weight) of one species from the ParticleNumber reduced diag."""
    path = diags / "reducedfiles" / "particle_number.txt"
    with open(path) as fh:
        header = fh.readline().strip().lstrip("#").split()
    import warnings
    with warnings.catch_warnings():          # a short paused epoch may hold no row
        warnings.simplefilter("ignore", UserWarning)
        data = np.loadtxt(path, comments="#", ndmin=2)
    if data.size == 0:
        return np.zeros(0), np.zeros(0)
    names = [h.split("]", 1)[-1].split("(")[0] for h in header]
    col = next(i for i, n in enumerate(names) if n == f"{species}_weight")
    return data[:, 0], data[:, col]


# ======================================================================
# statistics
# ======================================================================

def window_mask(t: np.ndarray, frac: float, t_end: float) -> np.ndarray:
    return t > (1.0 - frac) * t_end


def block_mean(x: np.ndarray, n_blocks: int = 10) -> tuple[float, float]:
    """Mean and block-standard-error (blocks absorb autocorrelation)."""
    if x.size == 0:
        return float("nan"), float("nan")
    blocks = [b.mean() for b in np.array_split(x, n_blocks) if b.size]
    err = (float(np.std(blocks, ddof=1) / math.sqrt(len(blocks)))
           if len(blocks) > 1 else float("nan"))
    return float(x.mean()), err


def late_slope(t: np.ndarray, x: np.ndarray, n_bins: int = 20) -> tuple[float, float]:
    """OLS slope and its standard error on bin means (bins absorb the
    short-time autocorrelation of the per-interval currents)."""
    n_bins = max(3, min(n_bins, len(t) // 2))
    tb = np.array([b.mean() for b in np.array_split(t, n_bins)])
    xb = np.array([b.mean() for b in np.array_split(x, n_bins)])
    A = np.vstack([tb - tb.mean(), np.ones_like(tb)]).T
    coef, res, *_ = np.linalg.lstsq(A, xb, rcond=None)
    dof = max(len(tb) - 2, 1)
    resid = xb - A @ coef
    s2 = float(resid @ resid) / dof
    se = math.sqrt(s2 / float(((tb - tb.mean()) ** 2).sum()))
    return float(coef[0]), se


# ======================================================================
# fields
# ======================================================================

def field_rz(ts, field, iteration):
    F, info = ts.get_field(field=field, iteration=iteration, m="all", theta=0.0)
    r, z = np.asarray(info.r), np.asarray(info.z)
    raxis = next(k for k, v in dict(info.axes).items() if v == "r")
    if raxis == 1:
        F = F.T
    pos = r >= 0
    return F[pos], r[pos], z


def outside_body(cfg: Config, R, Z, pad_cells: float = 1.5) -> np.ndarray:
    pad = pad_cells * cfg.cell
    return ~((R < cfg.body_radius + pad) & (np.abs(Z) < cfg.body_half_length + pad))


def field_checks(cfg: Config, frames) -> dict:
    """Late-frame field metrics, averaged over the given (series, iteration)
    frames (they may come from several epochs of a chain)."""
    phis, nes, nis = [], [], []
    for ts, it in frames:
        phi, r, z = field_rz(ts, "phi", it)
        rho_e, _, _ = field_rz(ts, "rho_electrons", it)
        rho_i, _, _ = field_rz(ts, "rho_ions", it)
        phis.append(phi); nes.append(np.abs(rho_e) / scc.e); nis.append(rho_i / scc.e)
    phi = np.mean(phis, axis=0); ne = np.mean(nes, axis=0); ni = np.mean(nis, axis=0)
    R, Z = np.meshgrid(r, z, indexing="ij")

    # containment: max |phi| three cells inside each open face
    inset = 3
    edges = [np.abs(phi[-1 - inset, :]).max(), np.abs(phi[:, -1 - inset]).max()]
    if not cfg.mirror:
        edges.append(np.abs(phi[:, inset]).max())
    edge = float(max(edges))

    # far shell: the outer 15-30 % of the domain in both r and z, volume-weighted
    far = ((R > 0.70 * cfg.r_max) & (R < 0.85 * cfg.r_max)
           & (np.abs(Z) < 0.85 * cfg.z_half)) | \
          ((np.abs(Z) > 0.70 * cfg.z_half) & (np.abs(Z) < 0.85 * cfg.z_half)
           & (R < 0.85 * cfg.r_max))
    wv = np.where(far, R, 0.0)
    n_e_far = float((ne * wv).sum() / wv.sum())
    n_i_far = float((ni * wv).sum() / wv.sum())

    # Boltzmann ions: bin cells by phi in kTi units over [0.25, 3] kTi/e,
    # excluding the body, the axis cell column and the outer 3 cells.
    ok = (outside_body(cfg, R, Z) & (R > 2 * cfg.cell)
          & (R < cfg.r_max - 3 * cfg.cell) & (np.abs(Z) < cfg.z_half - 3 * cfg.cell))
    x = phi / cfg.kTi_eV
    edges_b = np.linspace(0.25, 3.0, 12)
    centers, ratios, counts = [], [], []
    for lo, hi in zip(edges_b[:-1], edges_b[1:]):
        m = ok & (x >= lo) & (x < hi)
        if m.sum() < 20:
            continue
        wv_b = R[m]
        nbar = float((ni[m] * wv_b).sum() / wv_b.sum())
        xbar = float((x[m] * wv_b).sum() / wv_b.sum())
        centers.append(xbar)
        ratios.append(nbar / (cfg.n0 * math.exp(-xbar)))
        counts.append(int(m.sum()))
    ratios = np.array(ratios)
    boltz_mean = float(ratios.mean()) if ratios.size else float("nan")
    boltz_maxdev = float(np.abs(ratios - 1.0).max()) if ratios.size else float("nan")
    return dict(phi=phi, ne=ne, ni=ni, r=r, z=z, edge=edge, n_e_far=n_e_far,
                n_i_far=n_i_far, boltz_x=np.array(centers), boltz_ratio=ratios,
                boltz_counts=counts, boltz_mean=boltz_mean, boltz_maxdev=boltz_maxdev)


# ======================================================================
# metrics
# ======================================================================

def compute_metrics(cfg: Config, evidence):
    """``evidence``: one COMPLETE run, or the ordered epochs of a chain."""
    from openpmd_viewer import OpenPMDTimeSeries

    evs = list(evidence) if isinstance(evidence, (list, tuple)) else [evidence]
    M: dict[str, lc.Metric] = {}
    led = read_ledger(evs)
    cur = ledger_currents(cfg, led)
    t = cur["t"]
    t_end = float(t[-1])          # = cfg.t_end for a finished run or chain
    win = window_mask(t, cfg.steady_window_frac, t_end)
    window = {"start_s": float(t[win][0]), "end_s": float(t[win][-1])}

    Ie, Ie_err = block_mean(cur[f"{ELECTRONS}_eb"][win])
    Ii, Ii_err = block_mean(cur[f"{IONS}_eb"][win])
    M["electron_current_A"] = lc.Metric.measure(
        "electron_current_A", Ie, "A", uncertainty=Ie_err, sample_count=int(win.sum()),
        window=window, source="ledger: electrons absorbed on the EB (full body)")
    M["ion_current_A"] = lc.Metric.measure(
        "ion_current_A", Ii, "A", uncertainty=Ii_err, window=window,
        source="ledger: ions absorbed on the EB (full body)")
    M["electron_current_over_oml"] = lc.Metric.measure(
        "electron_current_over_oml", Ie / cfg.I_oml_e, "-", window=window,
        source="I_e / I_th(1+chi)")
    M["electron_current_over_law800"] = lc.Metric.measure(
        "electron_current_over_law800", Ie / cfg.I_law_e, "-", window=window,
        source="I_e / the mission model's 800 ns law (beta=0.705, alpha=0.8931)")

    # settledness: slope over the last 2x the steady window
    late = window_mask(t, min(2 * cfg.steady_window_frac, 0.8), t_end)
    slope, slope_se = late_slope(t[late], cur[f"{ELECTRONS}_eb"][late])
    drift = slope * cfg.t_cross / Ie
    M["settle_drift_per_crossing"] = lc.Metric.measure(
        "settle_drift_per_crossing", drift, "-",
        uncertainty=slope_se * cfg.t_cross / Ie,
        source="late OLS slope of I_e x t_cross / I_e (t_cross = r_max/c_s)")
    M["settle_drift_per_crossing_abs"] = lc.Metric.measure(
        "settle_drift_per_crossing_abs", abs(drift), "-",
        source="|settle_drift_per_crossing|")

    # supply
    S = Ie * cfg.sim_fraction / cfg.I_inj_e
    M["supply_S"] = lc.Metric.measure(
        "supply_S", S, "-", window=window,
        source="I_body(simulated part) / e*Gamma_th*A_injecting_faces")
    pn = [reduced_particle_weight(Path(ev.diags_dir), ELECTRONS) for ev in evs]
    steps_n = np.concatenate([p[0] for p in pn]); W_e = np.concatenate([p[1] for p in pn])
    keep = np.concatenate([[True], np.diff(steps_n) > 0])     # drop restart duplicates
    steps_n, W_e = steps_n[keep], W_e[keep]
    t_n = steps_n * cfg.dt
    dWdt = np.gradient(W_e, t_n) * scc.e                       # A
    dWdt_i = np.interp(t, t_n, dWdt)
    loss = sum(cur[k] for k in cur if k.startswith(f"{ELECTRONS}_") and not k.endswith("_eb"))
    loss = loss + cur[f"{ELECTRONS}_eb"] * cfg.sim_fraction
    inj_meas, _ = block_mean((dWdt_i + loss)[win])
    M["injection_measured_over_analytic"] = lc.Metric.measure(
        "injection_measured_over_analytic", inj_meas / cfg.I_inj_e, "-", window=window,
        source="(dN_e/dt + all electron losses) / e*Gamma_th*A_inj")
    faces = {"x_hi": 2 * math.pi * cfg.r_max * (cfg.z_half - cfg.z_lo),
             "z_hi": math.pi * cfg.r_max ** 2}
    if not cfg.mirror:
        faces["z_lo"] = math.pi * cfg.r_max ** 2
    for f, A in faces.items():
        out_f, _ = block_mean(cur[f"{ELECTRONS}_{f}"][win])
        M[f"face_{f}_outflow_over_inflow"] = lc.Metric.measure(
            f"face_{f}_outflow_over_inflow", out_f / (scc.e * cfg.flux_e * A), "-",
            window=window, source=f"electron outflow through {f} / its injection")

    # omega_pe ringing of the box, from the far midplane probe
    phi_far = led["phi_far_V"]
    M["phi_far_mean_over_kTe"] = lc.Metric.measure(
        "phi_far_mean_over_kTe", float(phi_far[win].mean()) / cfg.kTe_eV, "-",
        window=window, source="mean phi at (r = r_max/2, z = 0) / (kTe/e)")
    M["phi_far_rms_over_kTe"] = lc.Metric.measure(
        "phi_far_rms_over_kTe", float(phi_far[win].std()) / cfg.kTe_eV, "-",
        window=window, source="rms phi fluctuation at (r_max/2, 0) / (kTe/e): the ringing")

    # fields: time-averaged frames (each the mean over its output period)
    frames = []
    for ev in evs:
        ts = OpenPMDTimeSeries(os.path.join(ev.diags_dir, "fields_avg"), check_all_files=False)
        frames += [(ts, it) for it in ts.iterations if it > first_iteration(ev)]
    its = [it for _, it in frames]
    fc = field_checks(cfg, frames[-4:])
    M["edge_phi_over_kTe"] = lc.Metric.measure(
        "edge_phi_over_kTe", fc["edge"] / cfg.kTe_eV, "-",
        source="max |phi| 3 cells inside the open faces / (kTe/e), last 4 averaged frames")
    M["far_density_e_over_n0"] = lc.Metric.measure(
        "far_density_e_over_n0", fc["n_e_far"] / cfg.n0, "-",
        source="volume-weighted n_e in the outer shell / n0")
    M["quasineutrality"] = lc.Metric.measure(
        "quasineutrality", abs(fc["n_e_far"] - fc["n_i_far"]) / cfg.n0, "-",
        source="outer-shell |n_e - n_i| / n0")
    M["boltzmann_ratio_mean"] = lc.Metric.measure(
        "boltzmann_ratio_mean", fc["boltz_mean"], "-",
        source="mean over phi bins (0.25-3 kTi/e) of n_i / (n0 exp(-e phi/kTi))")
    M["boltzmann_ratio_maxdev"] = lc.Metric.measure(
        "boltzmann_ratio_maxdev", fc["boltz_maxdev"], "-",
        source="max |n_i/(n0 exp(-e phi/kTi)) - 1| over the phi bins")

    cens = [read_csv(Path(ev.diags_dir) / "census.csv") for ev in evs]
    cen = {k: np.concatenate([c[k] for c in cens if c]) for k in cens[0]}
    bound_frac = float(cen["w_bound"][-1] / cen["w_total"][-1])
    bound_sheath = (float(cen["w_bound_sheath"][-1] / cen["w_sheath"][-1])
                    if cen["w_sheath"][-1] > 0 else 0.0)
    M["bound_electron_fraction"] = lc.Metric.measure(
        "bound_electron_fraction", bound_frac, "-",
        source="census: weight with KE - e*phi < 0 / all electrons, last frame")
    M["bound_fraction_in_sheath"] = lc.Metric.measure(
        "bound_fraction_in_sheath", bound_sheath, "-",
        source="census: bound / all electrons where phi > kTe/e, last frame")
    M["bound_fraction_instantaneous"] = lc.Metric.measure(
        "bound_fraction_instantaneous", float(cen["w_bound_inst"][-1] / cen["w_total"][-1]),
        "-", source="census against the instantaneous phi (ringing-contaminated)")
    M["run_ion_crossings"] = lc.Metric.measure(
        "run_ion_crossings", t_end / cfg.t_cross, "-", source="last ledger time / t_cross")
    M["fraction_of_planned_run"] = lc.Metric.measure(
        "fraction_of_planned_run", t_end / cfg.t_end, "-",
        source="last ledger time / planned t_end (1 for a finished run or chain)")

    extra = dict(cur=cur, win=win, late=late, slope=slope, Ie=Ie, Ie_err=Ie_err,
                 fc=fc, cen=cen, its=its, t_n=t_n, W_e=W_e)
    return M, extra


# ======================================================================
# figures + CSV
# ======================================================================

def write_outputs(analysis, cfg: Config, M, extra) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figs = analysis.figures_dir
    cur, win = extra["cur"], extra["win"]
    t_us = cur["t"] * 1e6
    keys = [k for k in cur if k != "t"]
    with open(analysis.dir / "current.csv", "w") as fh:
        fh.write("t_us," + ",".join(f"I_{k}_A" for k in keys) + "\n")
        for i in range(len(t_us)):
            fh.write(f"{t_us[i]:.6f}," + ",".join(f"{cur[k][i]:.6e}" for k in keys) + "\n")

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 7.5), sharex=True)
    Ie = cur[f"{ELECTRONS}_eb"]
    nb = max(1, len(Ie) // 200)
    tb = t_us[: len(Ie) // nb * nb].reshape(-1, nb).mean(1)
    Ieb = Ie[: len(Ie) // nb * nb].reshape(-1, nb).mean(1)
    a1.plot(tb, Ieb * 1e3, color="tab:blue", lw=1.2, label="collected I_e (full body)")
    a1.axhline(cfg.I_law_e * 1e3, color="tab:green", ls="--",
               label=f"800 ns law {cfg.I_law_e*1e3:.3f} mA")
    a1.axhline(cfg.I_inj_e / cfg.sim_fraction * 1e3, color="tab:red", ls=":",
               label=f"injection ceiling {cfg.I_inj_e/cfg.sim_fraction*1e3:.3f} mA")
    a1.axhline(extra["Ie"] * 1e3, color="k", lw=0.8,
               label=f"steady {extra['Ie']*1e3:.4f} mA")
    a1.axvspan(t_us[win][0], t_us[-1], color="0.9")
    a1.set_ylabel("current [mA]"); a1.grid(alpha=0.3); a1.legend(fontsize=8)
    a1.set_title(f"{cfg.scenario}: {cfg.bias:+.0f} V, mi={cfg.ion_mass_me:.0f} me, "
                 f"t_cross={cfg.t_cross*1e6:.2f} us")
    for k in keys:
        if k.startswith(ELECTRONS) and not k.endswith("_eb"):
            y = cur[k][: len(Ie) // nb * nb].reshape(-1, nb).mean(1)
            a2.plot(tb, y * 1e3, lw=1, label=f"electron outflow {k.split('_', 1)[1]}")
    a2.set_ylabel("outflow [mA]"); a2.set_xlabel("time [us]"); a2.grid(alpha=0.3)
    a2.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(figs / "current.png", dpi=140); plt.close(fig)

    fc = extra["fc"]
    fig, axs = plt.subplots(1, 3, figsize=(16, 5))
    p0 = axs[0].pcolormesh(fc["z"] * 1e3, fc["r"] * 1e3, fc["phi"], shading="auto",
                           cmap="viridis")
    fig.colorbar(p0, ax=axs[0], label="phi [V]")
    axs[0].set_title("phi (last 4 frames)"); axs[0].set_xlabel("z [mm]"); axs[0].set_ylabel("r [mm]")
    p1 = axs[1].pcolormesh(fc["z"] * 1e3, fc["r"] * 1e3, fc["ne"] / cfg.n0, shading="auto",
                           cmap="inferno", vmin=0, vmax=1.5)
    fig.colorbar(p1, ax=axs[1], label="n_e / n0")
    axs[1].set_title("electron density"); axs[1].set_xlabel("z [mm]")
    xs = np.linspace(0, 3.2, 50)
    axs[2].semilogy(xs, np.exp(-xs), "k--", label="exp(-e phi / kTi)")
    if fc["boltz_ratio"].size:
        axs[2].semilogy(fc["boltz_x"], fc["boltz_ratio"] * np.exp(-fc["boltz_x"]), "o",
                        color="tab:orange", label="n_i / n0 (binned cells)")
    axs[2].set_xlabel("e phi / kTi"); axs[2].set_ylabel("n_i / n0"); axs[2].legend(fontsize=8)
    axs[2].grid(alpha=0.3, which="both"); axs[2].set_title("repelled ions vs Boltzmann")
    fig.tight_layout(); fig.savefig(figs / "fields.png", dpi=130); plt.close(fig)

    cen = extra["cen"]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(cen["t_s"] * 1e6, cen["w_bound"] / cen["w_total"], "-o", ms=3,
            label="bound / all electrons")
    with np.errstate(divide="ignore", invalid="ignore"):
        ax.plot(cen["t_s"] * 1e6, np.where(cen["w_sheath"] > 0,
                                           cen["w_bound_sheath"] / cen["w_sheath"], 0),
                "-s", ms=3, label="bound / electrons in sheath (phi > kTe)")
    ax.set_yscale("log"); ax.set_xlabel("time [us]"); ax.set_ylabel("fraction")
    ax.grid(alpha=0.3, which="both"); ax.legend(fontsize=8)
    ax.set_title(f"bound-electron census  [{cfg.scenario}]")
    fig.tight_layout(); fig.savefig(figs / "census.png", dpi=130); plt.close(fig)


def _compute_curve_cohort(members):
    """Aggregate a multi-bias collection-curve cohort (per-scenario metrics +
    power-law fit I = beta*A*j_th*(1+chi)^alpha)."""
    rows = []
    M: dict[str, lc.Metric] = {}
    for ev in members:
        cfg = load_config(ev.dir / "config_used.yaml", expected_stage_id=None)
        m, extra = compute_metrics(cfg, [ev])
        scn = ev.scenario or cfg.scenario or ev.run_id
        rows.append(dict(ev=ev, cfg=cfg, scn=scn, M=m, extra=extra,
                         I=m["electron_current_A"].value,
                         dI=m["electron_current_A"].uncertainty or 0.0))
        for k, metric in m.items():
            M[f"{scn}__{k}"] = lc.Metric(
                id=f"{scn}__{k}", value=metric.value, unit=metric.unit,
                status=metric.status, uncertainty=metric.uncertainty,
                window=metric.window, source=metric.source)

    def _worst(key):
        vals = [r["M"][key].value for r in rows if r["M"][key].usable]
        return max(vals) if vals else float("nan")

    M["members_drift_max"] = lc.Metric.measure(
        "members_drift_max", _worst("settle_drift_per_crossing_abs"), "-",
        source="worst member |late drift per ion crossing|")
    M["members_supply_S_max"] = lc.Metric.measure(
        "members_supply_S_max", _worst("supply_S"), "-",
        source="worst member supply margin")
    M["members_oml_max"] = lc.Metric.measure(
        "members_oml_max", _worst("electron_current_over_oml"), "-",
        source="worst member I_e / I_OML")
    inj_devs = [abs(r["M"]["injection_measured_over_analytic"].value - 1.0)
                for r in rows if r["M"]["injection_measured_over_analytic"].usable]
    M["members_injection_maxdev"] = lc.Metric.measure(
        "members_injection_maxdev", max(inj_devs) if inj_devs else float("nan"), "-",
        source="worst member |injection_measured_over_analytic - 1|")

    # Power-law fit across distinct biases sharing plasma row
    chis = np.array([r["cfg"].chi for r in rows], dtype=float)
    Is = np.array([r["I"] for r in rows], dtype=float)
    j0 = scc.e * rows[0]["cfg"].flux_e
    if len(rows) >= 2 and np.ptp(chis) > 0:
        x = np.log1p(chis)
        y = np.log(Is)
        alpha, b = np.polyfit(x, y, 1)
        betaA = math.exp(float(b)) / j0
        resid_pct = 100.0 * (np.exp(np.polyval([alpha, b], x)) - Is) / Is
        M["curve_alpha"] = lc.Metric.measure(
            "curve_alpha", float(alpha), "-",
            source="OLS slope of ln(I_e) vs ln(1 + chi)")
        M["curve_betaA_cm2"] = lc.Metric.measure(
            "curve_betaA_cm2", float(betaA * 1e4), "cm^2",
            source="OLS prefactor beta*A = exp(b)/j_th")
        M["curve_max_resid_pct"] = lc.Metric.measure(
            "curve_max_resid_pct", float(np.max(np.abs(resid_pct))), "%",
            source="max |fit - measured| / measured across biases")
    return M, rows


def _write_curve_outputs(analysis, rows, M) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows_sorted = sorted(rows, key=lambda r: r["cfg"].bias)
    with open(analysis.dir / "curve.csv", "w") as fh:
        fh.write("scenario,bias_V,chi,I_e_mA,dI_e_mA,supply_S,drift_per_crossing\n")
        for r in rows_sorted:
            c = r["cfg"]
            fh.write(f"{r['scn']},{c.bias:.3f},{c.chi:.2f},{r['I']*1e3:.6f},"
                     f"{r['dI']*1e3:.6f},{r['M']['supply_S'].value:.5f},"
                     f"{r['M']['settle_drift_per_crossing'].value:+.5f}\n")

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    biases = np.array([r["cfg"].bias for r in rows_sorted])
    Is = np.array([r["I"] * 1e3 for r in rows_sorted])
    dIs = np.array([r["dI"] * 1e3 for r in rows_sorted])
    ax.errorbar(biases, Is, yerr=dIs, fmt="o", ms=6, capsize=3, label="PIC settled")
    if "curve_alpha" in M and M["curve_alpha"].usable:
        c0 = rows_sorted[0]["cfg"]
        Vg = np.geomspace(biases.min() * 0.8, biases.max() * 1.15, 120)
        j0 = scc.e * c0.flux_e
        alpha = M["curve_alpha"].value
        betaA = M["curve_betaA_cm2"].value * 1e-4
        Ifit = betaA * j0 * (1.0 + Vg / c0.kTe_eV) ** alpha * 1e3
        ax.plot(Vg, Ifit, "-", label=f"fit: alpha={alpha:.3f}, betaA={betaA*1e4:.2f} cm^2")
    ax.set_xlabel("bias [V]"); ax.set_ylabel("collected I_e [mA]")
    ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax.set_title("settled closed-cylinder current collection curve")
    fig.tight_layout(); fig.savefig(analysis.figures_dir / "collection_curve.png", dpi=140)
    plt.close(fig)


# ======================================================================
# driver
# ======================================================================

def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="fixed-bias can analysis")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--run", type=Path, help="a COMPLETE run directory")
    g.add_argument("--runs", type=Path, nargs="+",
                   help="COMPLETE run directories of a multi-scenario cohort")
    g.add_argument("--chain", help="a chain id (run_chain.py status prints it): "
                                   "analyze its COMPLETE epochs as one run")
    ap.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    ap.add_argument("--results-dir", type=Path, default=RESULTS_ROOT,
                    help="root directory for immutable analysis directories")
    return ap.parse_args(argv)


def _print_verdict(verdict: lc.Verdict, M) -> None:
    print("\n" + "=" * 76)
    print(f"GATES  [{verdict.stage_id}]  policy {verdict.policy_id}")
    for g in verdict.gates:
        print(f"[{g.status:4s}] {g.id}: {g.detail}")
    print("-" * 76)
    for k, m in M.items():
        unc = f" +- {m.uncertainty:.3g}" if m.uncertainty is not None else ""
        print(f"  {k:36s} {m.value!s:>14}{unc} {m.unit}")
    print(f"VERDICT: {verdict.status} (exit {verdict.exit_code}) -- {verdict.detail}")
    print("=" * 76)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        policy = lc.load_policy(args.policy)
        if args.runs:
            members = lc.load_complete_runs(args.runs)
            lc.check_cohort(members, stage_id=policy.stage_id)
        else:
            evs = ([lc.load_complete_runs([args.run])[0]] if args.run else
                   lc.load_chain(CASE_DIR / "outputs", args.chain))
            evidence = evs[-1]
            cfg = load_config(evidence.dir / "config_used.yaml",
                              expected_stage_id=None)
            if policy.stage_id != cfg.stage_id or evidence.stage_id != cfg.stage_id:
                raise lc.ContractError("stage mismatch between policy, run and config")
    except (lc.ContractError, OSError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return lc.EXIT_ERROR

    if args.runs:
        analysis = lc.begin_analysis(members, policy, results_root=args.results_dir,
                                     analyzer_source=__file__)
        print(f"ANALYSIS_ID={analysis.analysis_id}", flush=True)
        try:
            if policy.evidence_kind == "numerical_equivalence":
                import compare_mass
                M, rows = compare_mass.cohort_metrics(members)
                verdict = lc.evaluate_gates(M, policy)
                lc.write_metrics(analysis, M)
                lc.write_verdict(analysis, verdict)
                compare_mass.write_outputs(analysis, rows, M)
            else:
                M, rows = _compute_curve_cohort(members)
                verdict = lc.evaluate_gates(M, policy)
                lc.write_metrics(analysis, M)
                lc.write_verdict(analysis, verdict)
                _write_curve_outputs(analysis, rows, M)
            lc.complete_analysis(analysis, verdict)
            _print_verdict(verdict, M)
            print(f"analysis -> {analysis.dir}")
            return verdict.exit_code
        except BaseException as exc:  # noqa: BLE001
            lc.fail_analysis(analysis, exc)
            print(f"[ERROR] analysis failed: {exc!r}", file=sys.stderr)
            raise

    analysis = lc.begin_analysis(evs, policy, results_root=args.results_dir,
                                 analyzer_source=__file__)
    print(f"ANALYSIS_ID={analysis.analysis_id}", flush=True)
    try:
        M, extra = compute_metrics(cfg, evs)
        verdict = lc.evaluate_gates(M, policy)
        lc.write_metrics(analysis, M)
        lc.write_verdict(analysis, verdict)
        write_outputs(analysis, cfg, M, extra)
        lc.complete_analysis(analysis, verdict)
        _print_verdict(verdict, M)
        print(f"analysis -> {analysis.dir}")
        return verdict.exit_code
    except BaseException as exc:  # noqa: BLE001
        lc.fail_analysis(analysis, exc)
        print(f"[ERROR] analysis failed: {exc!r}", file=sys.stderr)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
