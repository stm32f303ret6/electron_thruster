#!/usr/bin/env python3
"""Cohort analysis: is the settled collected current independent of the ion
mass (and of the midplane mirror)?

Members must be COMPLETE runs of one study (same body, bias, domain, cell,
plasma row, seed: helpers.Config.study_config); they may differ only in
ion_mass_me, the mirror flag and the run length.  Per member it reuses
analyze.compute_metrics.  Cohort metrics:

* mass_dev_max       max |I_m / I_ref - 1| within each mirror group, with
                     I_ref the heaviest member of the group
* mass_dev_sigma     the same differences in units of the combined block error
* mirror_dev_max     max |I_mirror / I_full - 1| over same-mass pairs
* members_drift_max  the worst member's |settle drift per ion crossing|
* boltzmann / bound-electron metrics, worst member

    python compare_mass.py --runs outputs/<a> outputs/<b> ... [--policy acceptance_mass.yaml]
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np

CASE_DIR = Path(__file__).resolve().parent
_pic_root = CASE_DIR  # walk up to pic_sims/ (ladder_contract, shared plumbing)
while not (_pic_root / "ladder_contract.py").is_file():
    _pic_root = _pic_root.parent
sys.path.insert(0, str(_pic_root))
sys.path.insert(0, str(CASE_DIR))

import ladder_contract as lc  # noqa: E402
from analyze import compute_metrics  # noqa: E402
from helpers import ELECTRONS, load_config  # noqa: E402

DEFAULT_POLICY = CASE_DIR / "acceptance_mass.yaml"
RESULTS_ROOT = CASE_DIR / "results"


def cohort_metrics(members):
    rows = []
    for ev in members:
        cfg = load_config(ev.dir / "config_used.yaml", expected_stage_id=None)
        M, extra = compute_metrics(cfg, [ev])
        rows.append(dict(ev=ev, cfg=cfg, M=M, extra=extra,
                         I=M["electron_current_A"].value,
                         dI=M["electron_current_A"].uncertainty or 0.0))
    C: dict[str, lc.Metric] = {}

    devs, sigs, detail = [], [], []
    for mirror in (False, True):
        grp = [r for r in rows if r["cfg"].mirror == mirror]
        if len(grp) < 2:
            continue
        ref = max(grp, key=lambda r: r["cfg"].ion_mass_me)
        for r in grp:
            if r is ref:
                continue
            d = r["I"] / ref["I"] - 1.0
            s = abs(r["I"] - ref["I"]) / math.hypot(r["dI"], ref["dI"])
            devs.append(abs(d)); sigs.append(s)
            detail.append(f"{r['cfg'].scenario} vs {ref['cfg'].scenario}: {d:+.4f} ({s:.1f} sigma)")
    C["mass_dev_max"] = (lc.Metric.measure("mass_dev_max", max(devs), "-",
                                           source="; ".join(detail))
                         if devs else lc.Metric.error("mass_dev_max", "-",
                                                      source="needs >= 2 members per mirror group"))
    if sigs:
        C["mass_dev_sigma_max"] = lc.Metric.measure("mass_dev_sigma_max", max(sigs), "-",
                                                    source="|dI| / combined block error")

    mdev, mdet = [], []
    for r in rows:
        if not r["cfg"].mirror:
            continue
        for f in rows:
            if (not f["cfg"].mirror) and f["cfg"].ion_mass_me == r["cfg"].ion_mass_me:
                d = r["I"] / f["I"] - 1.0
                mdev.append(abs(d)); mdet.append(f"{r['cfg'].scenario}/{f['cfg'].scenario}: {d:+.4f}")
    C["mirror_dev_max"] = (lc.Metric.measure("mirror_dev_max", max(mdev), "-", source="; ".join(mdet))
                           if mdev else lc.Metric.error("mirror_dev_max", "-",
                                                        source="no same-mass mirror/full pair"))

    def worst(key, fn=max):
        vals = [r["M"][key].value for r in rows if r["M"][key].usable]
        return fn(vals) if vals else float("nan")

    C["members_drift_max"] = lc.Metric.measure(
        "members_drift_max", worst("settle_drift_per_crossing_abs"), "-",
        source="worst member |late drift per ion crossing|")
    C["members_supply_S_max"] = lc.Metric.measure(
        "members_supply_S_max", worst("supply_S"), "-", source="worst member supply margin")
    C["members_boltzmann_maxdev"] = lc.Metric.measure(
        "members_boltzmann_maxdev", worst("boltzmann_ratio_maxdev"), "-",
        source="worst member max |n_i/(n0 exp(-e phi/kTi)) - 1|")
    C["members_bound_sheath_max"] = lc.Metric.measure(
        "members_bound_sheath_max", worst("bound_fraction_in_sheath"), "-",
        source="worst member bound fraction inside the sheath")
    bounds = [r["M"]["bound_fraction_in_sheath"].value for r in rows]
    C["bound_sheath_spread"] = lc.Metric.measure(
        "bound_sheath_spread", max(bounds) - min(bounds), "-",
        source="max - min bound-in-sheath fraction across masses (trapping vs mass)")
    return C, rows


def write_outputs(analysis, rows, C) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    with open(analysis.dir / "members.csv", "w") as fh:
        fh.write("scenario,ion_mass_me,mirror,I_e_mA,dI_e_mA,I_over_law800,drift_per_crossing,"
                 "supply_S,boltzmann_maxdev,bound_in_sheath,t_end_us,t_cross_us\n")
        for r in rows:
            c, M = r["cfg"], r["M"]
            fh.write(f"{c.scenario},{c.ion_mass_me:g},{c.mirror},{r['I']*1e3:.6f},"
                     f"{r['dI']*1e3:.6f},{M['electron_current_over_law800'].value:.5f},"
                     f"{M['settle_drift_per_crossing'].value:+.5f},{M['supply_S'].value:.5f},"
                     f"{M['boltzmann_ratio_maxdev'].value:.4f},"
                     f"{M['bound_fraction_in_sheath'].value:.5f},{c.t_end*1e6:.3f},"
                     f"{c.t_cross*1e6:.3f}\n")

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 8), sharex=True)
    for r in sorted(rows, key=lambda r: -r["cfg"].ion_mass_me):
        c, cur = r["cfg"], r["extra"]["cur"]
        x = cur["t"] / c.t_cross
        y = cur[f"{ELECTRONS}_eb"]
        nb = max(1, len(y) // 150)
        n = len(y) // nb * nb
        lab = f"{c.ion_mass_me:g} me{' mirror' if c.mirror else ''}"
        a1.plot(x[:n].reshape(-1, nb).mean(1), y[:n].reshape(-1, nb).mean(1) * 1e3,
                lw=1.2, label=f"{lab}: {r['I']*1e3:.4f} +- {r['dI']*1e3:.4f} mA")
        cen = r["extra"]["cen"]
        a2.plot(cen["t_s"] / c.t_cross, cen["w_bound_sheath"] / np.maximum(cen["w_sheath"], 1),
                "-o", ms=3, label=lab)
    c0 = rows[0]["cfg"]
    a1.axhline(c0.I_law_e * 1e3, color="k", ls="--", lw=0.8, label="800 ns law")
    a1.set_ylabel("collected I_e [mA]"); a1.grid(alpha=0.3); a1.legend(fontsize=8)
    a1.set_title(f"ion-mass test: {c0.bias:+.0f} V, r_max={c0.r_max*1e3:.0f} mm "
                 f"(time in ion crossings, t/t_cross ~ t/sqrt(mi))")
    a2.set_yscale("log"); a2.set_ylabel("bound / sheath electrons")
    a2.set_xlabel("t / t_cross  (t_cross = r_max / c_s)"); a2.grid(alpha=0.3, which="both")
    a2.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(analysis.figures_dir / "mass_collapse.png", dpi=140)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ion-mass / mirror cohort analysis")
    ap.add_argument("--runs", type=Path, nargs="+", required=True)
    ap.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    ap.add_argument("--results-dir", type=Path, default=RESULTS_ROOT)
    args = ap.parse_args(argv)
    try:
        members = lc.load_complete_runs(args.runs)
        policy = lc.load_policy(args.policy)
        lc.check_cohort(members, stage_id=policy.stage_id)
    except (lc.ContractError, OSError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return lc.EXIT_ERROR
    analysis = lc.begin_analysis(members, policy, results_root=args.results_dir,
                                 analyzer_source=__file__)
    print(f"ANALYSIS_ID={analysis.analysis_id}", flush=True)
    try:
        C, rows = cohort_metrics(members)
        verdict = lc.evaluate_gates(C, policy)
        lc.write_metrics(analysis, C)
        lc.write_verdict(analysis, verdict)
        write_outputs(analysis, rows, C)
        lc.complete_analysis(analysis, verdict)
        print("=" * 76)
        for r in rows:
            c = r["cfg"]
            print(f"  {c.scenario:24s} mi={c.ion_mass_me:5g} mirror={c.mirror!s:5s} "
                  f"I={r['I']*1e3:.5f} +- {r['dI']*1e3:.5f} mA  "
                  f"drift={r['M']['settle_drift_per_crossing'].value:+.4f}/crossing")
        for g in verdict.gates:
            print(f"[{g.status:4s}] {g.id}: {g.detail}")
        for k, m in C.items():
            print(f"  {k:28s} {m.value!s:>12}  {m.source or ''}")
        print(f"VERDICT: {verdict.status} (exit {verdict.exit_code})")
        print(f"analysis -> {analysis.dir}")
        return verdict.exit_code
    except BaseException as exc:  # noqa: BLE001
        lc.fail_analysis(analysis, exc)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
