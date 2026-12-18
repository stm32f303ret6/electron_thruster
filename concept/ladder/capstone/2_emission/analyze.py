#!/usr/bin/env python3
"""Cohort analysis for capstone.emission: does the thrust equation hold?

Reads one COMPLETE run per scenario (body held, beam on until steady), averages
the last ``steady_hold`` of each, and gives

    eta = F / (C * I_emitted * sqrt(V - phi))

split into the escaping fraction and the rest (beam spread, energy).  The gates
check that the run is usable: steady, the commanded current was emitted, the
launch energy matches the potential it stands for, the exhaust energy closes,
and the ledger agrees with the raw dumps.  Exit 0 all required gates pass /
1 a gate fails / 2 analysis error.

    python analyze.py --runs outputs/<A> outputs/<B> outputs/<C> --policy acceptance.yaml
"""

from __future__ import annotations

import argparse
import glob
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
from helpers import (  # noqa: E402
    AMB_E, AMB_I, BEAM, ME, STAGE_ID, Config, ConfigError, load_config,
    scenario_names, thrust_nN,
)

DEFAULT_CONFIG = CASE_DIR / "config.yaml"
DEFAULT_POLICY = CASE_DIR / "acceptance.yaml"
RESULTS_ROOT = CASE_DIR / "results"

E = scc.e


# ======================================================================
# evidence readers
# ======================================================================

def load_ledger(diags: Path):
    """The per-window CSV ledger written by simulation.py's observer."""
    path = diags / "contactor_log.csv"
    if not path.exists():
        raise lc.ContractError(f"no {path} in the run evidence")
    d = np.atleast_1d(np.genfromtxt(path, delimiter=",", names=True))
    if d.size == 0:
        raise lc.ContractError(f"{path} has no data rows")
    return d


def tail_mean(d, col: str, hold: float) -> float:
    """Mean of ``col`` over the last ``hold`` seconds (the steady stretch)."""
    t = np.atleast_1d(d["t"])
    v = np.atleast_1d(d[col])[t > t[-1] - hold]
    v = v[np.isfinite(v)]
    return float(v.mean()) if v.size else float("nan")


def field_rz(ts, field, iteration):
    """Reconstruct the (r>=0, z) half-plane, robust to axis order."""
    F, info = ts.get_field(field=field, iteration=iteration, m="all", theta=0.0)
    r, z = np.asarray(info.r), np.asarray(info.z)
    raxis = next(k for k, v in dict(info.axes).items() if v == "r")
    if raxis == 1:
        F = F.T
    pos = r >= 0
    return F[pos], r[pos], z


def edge_phi(ts, iteration, inset: int = 3) -> float:
    """Max |phi| a few cells inside the three open boundaries (containment)."""
    phi, r, z = field_rz(ts, "phi", iteration)
    return float(max(np.abs(phi[-1 - inset, :]).max(),
                     np.abs(phi[:, inset]).max(),
                     np.abs(phi[:, -1 - inset]).max()))


def scraped_weight_totals(diags: Path) -> dict:
    """Total scraped real-particle weight per (species, boundary) over the whole
    run, from the openPMD scrape dumps."""
    import openpmd_api as io

    out: dict[tuple[str, str], float] = {}
    for sub in sorted(glob.glob(os.path.join(str(diags), "scrape",
                                             "particles_at_*"))):
        if not glob.glob(os.path.join(sub, "*.h5")):
            continue
        bnd = os.path.basename(sub).replace("particles_at_", "")
        series = io.Series(os.path.join(sub, "openpmd_%T.h5"),
                           io.Access.read_only)
        for it in series.iterations:
            parts = series.iterations[it].particles
            for name in (BEAM, AMB_E, AMB_I):
                if name not in parts:
                    continue
                wh = parts[name]["weighting"][io.Mesh_Record_Component.SCALAR]
                dw = wh.load_chunk()
                series.flush()
                w = np.asarray(dw) * wh.unit_SI
                if w.size:
                    out[(name, bnd)] = out.get((name, bnd), 0.0) + float(w.sum())
        series.close()
    return out


def csv_charge(d, col: str, dt: float) -> float:
    """Reconstruct the cumulative charge [C] behind a CSV current column.

    Each row records acc/win over its window, so I*win re-sums to the exact
    accumulated charge; window lengths come from the step-column differences."""
    steps = np.atleast_1d(d["step"]).astype(float)
    I = np.atleast_1d(d[col])
    wins = np.diff(np.concatenate([[0.0], steps])) * dt
    return float(np.nansum(I * wins))


def scenario_metrics(cfg: Config, evidence: lc.LoadedRun):
    from openpmd_viewer import OpenPMDTimeSeries

    diags, name = evidence.diags_dir, cfg.scenario
    d = load_ledger(diags)
    stop = lc.read_json_strict(diags / "stop.json")
    s = {k: tail_mean(d, k, cfg.steady_hold) for k in (
        "I_emit", "I_escape", "I_side", "I_cathode", "I_body", "I_amb_e",
        "I_amb_i", "F_beam_N", "F_net_N", "beam_escape_KE_mean",
        "dphi_launch_V")}
    drop = cfg.V_GAP - cfg.phi_body
    f_nN, i_mA = s["F_beam_N"] * 1e9, s["I_emit"] * 1e3
    eta = f_nN / thrust_nN(i_mA, cfg.V_GAP, cfg.phi_body)
    escape = s["I_escape"] / s["I_emit"]
    # energy an electron leaves with: the drop, plus the launch energy beyond
    # the potential it stands for, plus the thermal spread: m*s^2 from the two
    # transverse axes, 1.5*m*s^2 from the flux-weighted normal one (v_L >> s).
    ke_expect = (drop + cfg.launch_energy_eV - s["dphi_launch_V"]
                 + 2.5 * ME * cfg.rms_velocity**2 / E)

    ts = OpenPMDTimeSeries(os.path.join(str(diags), "fields"),
                           check_all_files=False)
    totals = scraped_weight_totals(diags)
    q_dump = E * sum(totals.get((BEAM, b), 0.0) for b in ("zhi", "zlo", "xhi"))
    q_csv = csv_charge(d, "I_escape", cfg.dt)

    rows = {
        "steady": (1.0 if stop["reason"] == "steady" else 0.0, "-",
                   f"stop.json: {stop['reason']} at {stop['t_ns']:.0f} ns"),
        "eta": (eta, "-", "F / (C I_emit sqrt(V - phi)), steady stretch"),
        "escape_fraction": (escape, "-", "I_escape / I_emit"),
        "thrust_nN": (f_nN, "nN", "z-momentum of the beam leaving the domain"),
        "emitted_over_commanded": (s["I_emit"] / cfg.i_beam, "-",
                                   "emitted / commanded current"),
        "launch_energy_error_over_V": (
            abs(cfg.launch_energy_eV - s["dphi_launch_V"]) / cfg.V_GAP, "-",
            f"|{cfg.launch_energy_eV:g} eV - skipped potential "
            f"{s['dphi_launch_V']:.2f} V| / V, beam on"),
        "exhaust_energy_error_over_drop": (
            abs(s["beam_escape_KE_mean"] - ke_expect) / drop, "-",
            f"KE {s['beam_escape_KE_mean']:.2f} eV vs {ke_expect:.2f} eV "
            "from the potentials"),
        "beam_ledger_error": (
            abs(q_csv - q_dump) / q_dump if q_dump > 0 else float("nan"), "-",
            "escaped beam charge: ledger vs openPMD dumps"),
        "f_net_over_f_beam": (abs(s["F_net_N"]) / abs(s["F_beam_N"]), "-",
                              "momentum landing on the craft / beam thrust"),
        # reported only
        "cathode_return_fraction": (s["I_cathode"] / s["I_emit"], "-",
                                    "beam back on the cathode (REPORTED)"),
        "side_exit_fraction": (s["I_side"] / s["I_emit"], "-",
                               "beam leaving through r = rmax (REPORTED)"),
        "exhaust_ke_eV": (s["beam_escape_KE_mean"], "eV", "(REPORTED)"),
        "collected_current_mA": ((s["I_amb_e"] - s["I_amb_i"]) * 1e3, "mA",
                                 "ambient current on the held body (REPORTED; "
                                 "not settled, see collection_model/)"),
        "edge_phi_max_V": (edge_phi(ts, ts.iterations[-1]), "V",
                           "|phi| just inside the open boundary (REPORTED)"),
        "stop_time_ns": (float(stop["t_ns"]), "ns", "(REPORTED)"),
    }
    metrics = {f"{name}__{k}": lc.Metric.measure(f"{name}__{k}", v, u, source=src)
               for k, (v, u, src) in rows.items()}
    return metrics, dict(d=d, stop=stop, values={k: v[0] for k, v in rows.items()})


# ======================================================================
# figures
# ======================================================================

def write_outputs(analysis, order, cfgs, extra):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figs = analysis.figures_dir
    for name in order:
        cfg, x = cfgs[name], extra[name]
        d, t_ns = x["d"], np.atleast_1d(x["d"]["t"]) * 1e9
        fig, (a, b) = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
        a.plot(t_ns, d["F_beam_N"] * 1e9, color="tab:green", label="thrust")
        a.axhline(cfg.f_ideal_nN, color="k", ls="--", lw=0.9,
                  label=f"equation, eta = 1: {cfg.f_ideal_nN:.1f} nN")
        a.set_ylabel("thrust [nN]"); a.legend(); a.grid(alpha=0.3)
        a.set_title(f"{name}: {cfg.V_GAP:.0f} V, {cfg.i_beam*1e3:.3g} mA, body "
                    f"held at {cfg.phi_body:g} V  (eta = {x['values']['eta']:.3f})")
        for col, lab in (("I_emit", "emitted"), ("I_escape", "leaves the domain"),
                         ("I_body", "lands on the body"), ("I_cathode", "returns to the cathode")):
            b.plot(t_ns, d[col] * 1e3, label=lab)
        b.set_xlabel("time [ns]"); b.set_ylabel("beam current [mA]")
        b.legend(); b.grid(alpha=0.3)
        for ax in (a, b):
            ax.axvline(cfg.t_on * 1e9, color="k", lw=0.8, ls=":")
            ax.axvspan(t_ns[-1] - cfg.steady_hold * 1e9, t_ns[-1],
                       color="tab:green", alpha=0.08)
        fig.tight_layout(); fig.savefig(figs / f"beam_{name}.png", dpi=130)
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    load = [cfgs[n].gun_load for n in order]
    ax.plot(load, [extra[n]["values"]["eta"] for n in order], "o-", label="eta")
    ax.plot(load, [extra[n]["values"]["escape_fraction"] for n in order], "s--",
            label="escaping fraction")
    for n, x in zip(order, load):
        ax.annotate(n, (x, extra[n]["values"]["eta"]), xytext=(4, -14),
                    textcoords="offset points", fontsize=8)
    ax.set_xlabel("gun load, I / (K V$^{1.5}$)"); ax.set_ylabel("fraction")
    ax.set_title("Thrust efficiency against gun load")
    ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(figs / "eta_vs_load.png", dpi=130)
    plt.close(fig)


# ======================================================================
# driver
# ======================================================================

def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="thruster emission analysis")
    ap.add_argument("--runs", type=Path, nargs="+", required=True,
                    help="one COMPLETE run directory per scenario")
    ap.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    ap.add_argument("--results-dir", type=Path, default=RESULTS_ROOT,
                    help="directory under which results/<cohort>/ is created")
    return ap.parse_args(argv)


def _print_verdict(verdict: lc.Verdict, order, cfgs, extra) -> None:
    print("\n" + "=" * 72)
    print(f"{'scenario':15s} {'V':>5s} {'I mA':>7s} {'phi':>6s} {'load':>5s} "
          f"{'F nN':>8s} {'eq. nN':>8s} {'escape':>7s} {'eta':>6s}")
    for n in order:
        c, v = cfgs[n], extra[n]["values"]
        print(f"{n:15s} {c.V_GAP:5.0f} {c.i_beam*1e3:7.3f} {c.phi_body:6.1f} "
              f"{c.gun_load:5.2f} {v['thrust_nN']:8.2f} {c.f_ideal_nN:8.2f} "
              f"{v['escape_fraction']:7.4f} {v['eta']:6.4f}")
    print("=" * 72)
    print(f"VALIDATION GATES  [{verdict.stage_id}]  policy {verdict.policy_id}")
    for g in verdict.gates:
        print(f"[{g.status:4s}] {g.id}\n       {g.detail}")
    print("=" * 72)
    print(f"VERDICT: {verdict.status}  (exit {verdict.exit_code}) -- {verdict.detail}")


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        policy = lc.load_policy(args.policy)
        if policy.stage_id != STAGE_ID:
            raise lc.ContractError(f"policy is for {policy.stage_id}")
        order = scenario_names(DEFAULT_CONFIG)
        cohort = lc.load_complete_runs(args.runs)
        lc.check_cohort(cohort, stage_id=STAGE_ID, require_scenarios=order)
        by_name = {r.scenario: r for r in cohort}
        cfgs = {n: load_config(by_name[n].dir / "config_used.yaml") for n in order}
    except (lc.ContractError, ConfigError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return lc.EXIT_ERROR

    analysis = lc.begin_analysis(cohort, policy, results_root=args.results_dir,
                                 analyzer_source=__file__)
    print(f"ANALYSIS_ID={analysis.analysis_id}", flush=True)
    try:
        metrics, extra = {}, {}
        for n in order:
            m, extra[n] = scenario_metrics(cfgs[n], by_name[n])
            metrics.update(m)
        verdict = lc.evaluate_gates(metrics, policy)
        lc.write_metrics(analysis, metrics)
        lc.write_verdict(analysis, verdict)
        write_outputs(analysis, order, cfgs, extra)
        lc.complete_analysis(analysis, verdict)
        _print_verdict(verdict, order, cfgs, extra)
        print(f"analysis -> {analysis.dir}")
        return verdict.exit_code
    except BaseException as exc:  # noqa: BLE001
        lc.fail_analysis(analysis, exc)
        print(f"[ERROR] analysis failed: {exc!r}", file=sys.stderr)
        return lc.EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
