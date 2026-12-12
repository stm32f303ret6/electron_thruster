"""Energy bookkeeping for the kappa = 0.81 launch-plane explanation, from committed runs only.

An electron born at potential phi_L leaves the domain (phi ~ 0 at the open edge) with
KE = e(0 - phi_L). The cathode sits at phi_c = phi_body - V, so

    (V - phi_body) - KE  =  phi_L - phi_c      (the "skipped" potential)

This script reads, for every committed gun-in-can run with saved field maps, the measured
exhaust KE and float (contactor_log.csv, last 20 % of the run) and the potential at the beam
launch plane (beam_electrons.surface_flux_pos) from the run's own last field dump,
area-averaged over the emission spot (r <= emit_radius). If the launch offset accounts for
the deficit, a beam emitted at cathode potential has KE = e(V - phi), i.e. kappa ~ 1.

No simulation is run. Usage, from the repository root:

    python concept/launch_deficit_check.py
"""

import csv
import glob
import os
import re

import h5py
import numpy as np
import yaml

STAGES = sorted(glob.glob("concept/pic_sims/characterization/*/")) + [
    "concept/pic_sims/ladder/capstone/2_chipsat_thruster/"
]
MIN_T_END_S = 0.5e-6  # skip smoke runs
TAIL_FRACTION = 0.2


def _find(d, key):
    if isinstance(d, dict):
        for k, v in d.items():
            if k == key:
                return v
            found = _find(v, key)
            if found is not None:
                return found
    return None


def _launch_potential(h5_path, z_emit, emit_radius):
    f = h5py.File(h5_path, "r")
    it = list(f["data"].keys())[-1]
    mp = f.attrs.get("meshesPath", b"fields/")
    mp = mp.decode() if isinstance(mp, bytes) else mp
    ph = f["data"][it][mp]["phi"]
    a = np.array(ph[0] if ph.ndim == 3 else ph)  # RZ mode 0
    labels = [x.decode() if isinstance(x, bytes) else x for x in ph.attrs["axisLabels"]]
    dx, off, pos = ph.attrs["gridSpacing"], ph.attrs["gridGlobalOffset"], ph.attrs["position"]
    if labels[0] == "r":
        a, dx, off, pos = a.T, dx[::-1], off[::-1], pos[::-1]
    z = off[0] + (np.arange(a.shape[0]) + pos[0]) * dx[0]
    r = off[1] + (np.arange(a.shape[1]) + pos[1]) * dx[1]
    prof = np.array([np.interp(z_emit, z, a[:, j]) for j in range(a.shape[1])])
    inside = r <= emit_radius + 1e-12
    w = np.maximum(r[inside], 0.25 * dx[1])  # area weight; flux is uniform over the spot
    return float((prof[inside] * w).sum() / w.sum()), float(dx[0])


def check_run(out_dir):
    paths = {
        "cfg": f"{out_dir}/config_used.yaml",
        "inputs": f"{out_dir}/diags/used_inputs.txt",
        "log": f"{out_dir}/diags/contactor_log.csv",
    }
    h5s = sorted(
        glob.glob(f"{out_dir}/diags/fields/openpmd_*.h5"),
        key=lambda p: int(re.findall(r"(\d+)\.h5", p)[0]),
    )
    if not h5s or not all(os.path.exists(p) for p in paths.values()):
        return None
    rows = list(csv.DictReader(open(paths["log"])))
    if not rows or float(rows[-1]["t"]) < MIN_T_END_S:
        return None
    tail = rows[int(len(rows) * (1 - TAIL_FRACTION)):]
    ke = [float(r["beam_escape_KE_mean"]) for r in tail if r["beam_escape_KE_mean"] not in ("", "nan")]
    if not ke:
        return None
    cfg = yaml.safe_load(open(paths["cfg"]))
    v_supply = -float(_find(cfg, "cathode_offset"))
    emit_radius = float(_find(cfg, "emit_radius"))
    txt = open(paths["inputs"]).read()
    z_emit = float(re.search(r"beam_electrons\.surface_flux_pos\s*=\s*([-\d.eE+]+)", txt).group(1))
    phi_body = float(np.mean([float(r["phi_body"]) for r in tail]))
    ke_mean = float(np.mean(ke))
    phi_launch, dz = _launch_potential(h5s[-1], z_emit, emit_radius)
    skipped = phi_launch - (phi_body - v_supply)
    deficit = (v_supply - phi_body) - ke_mean
    return {
        "run": out_dir.split("/pic_sims/")[-1].replace("/outputs/", ":")[:48],
        "V": v_supply, "dz_mm": dz * 1e3, "t_end_ns": float(rows[-1]["t"]) * 1e9,
        "phi": phi_body, "KE": ke_mean, "deficit": deficit, "skipped": skipped,
        "residual": ke_mean + skipped - (v_supply - phi_body),
    }


def main():
    print(
        f"{'run':48s} {'V':>4s} {'dz':>5s} {'t_end':>6s} {'phi':>6s} {'KE':>6s} "
        f"{'deficit':>7s} {'skipped':>7s} {'def/skip':>8s} {'resid':>6s}"
    )
    for stage in STAGES:
        for out_dir in sorted(glob.glob(f"{os.path.abspath(stage)}/outputs/*/")):
            res = check_run(out_dir.rstrip("/"))
            if res is None:
                continue
            print(
                f"{res['run']:48s} {res['V']:4.0f} {res['dz_mm']:5.2f} {res['t_end_ns']:6.0f} "
                f"{res['phi']:6.1f} {res['KE']:6.1f} {res['deficit']:7.1f} {res['skipped']:7.1f} "
                f"{res['deficit'] / res['skipped']:8.3f} {res['residual']:+6.1f}"
            )


if __name__ == "__main__":
    main()
