#!/usr/bin/env python3
"""
simple_model.py -- the simplified mission model for the slender body

Isolated from model/mission_model.py: it imports nothing from it and changes
nothing in it.  Requires only numpy.

LAWS
  thrust      F = C * I * sqrt(V - phi)        C = sqrt(2 m_e / e) = 3.3721 nN/(mA sqrt(eV))
              No fitted gun constant.  kappa = 1 is energy conservation for an
              electron leaving the cathode at rest; all of the beam is taken to
              escape (the PIC runs measure 96-99 %, plus ~1 % divergence and
              energy spread: this law is 2-5 % optimistic on thrust per current).
  ceiling     I <= K_EMIT * V^1.5              K_EMIT = 9.692e-4 mA/V^1.5
              The 1.5 mm-gap gun (0.5 mm spot): 1.19 x its planar
              Child-Langmuir current, 68 % of Lau's 2D patch limit, and 4 x the
              earlier 4.7 mm-gap ceiling (2.423e-4, 2.92 x planar).  The gun
              transmits it from rest at 30 V and at 500 V with no cathode
              return (characterization.gun_short_gap; vacuum gun only, the
              1.5 mm gap is not yet run in the full floating thruster).
  collection  I = betaA * j_the(n, Te) * (1 + chi)^alpha(x)
              chi = e phi / kTe,  x = r / lambda_D,
              alpha(x) = ALPHA0 * (max(x, x_min) / X_REF)^P
              Fitted to the two settled 450 km curves (2024 day and night
              medians, 6 points).  slender_curve (capstone row, r/lambda_D 2.54)
              is held out as the test.  Below the thinnest calibrated plasma
              (x_min = 1.60) alpha is held at its x_min value: the measured trend
              would keep raising it, so holding it is the conservative side.
  operating   per row, the least P = V*I that delivers the thrust, with V >= 30 V
  point       and the ceiling.  Explicit in the current:
                  phi(I) from the collection law,  V(I) = phi + (F / (C I))^2,  P = V I
              scanned on a fine log grid of I: no fixed-point iteration.
  schedule    thrust = drag in every row, but never above what the supply cap
              (500 V) delivers in that row.  The clipped impulse is added to the
              same orbit's other rows in proportion to their spare thrust at the
              cap; what the orbit cannot take carries to the next orbit.
  closed form (phi << V)  P = F sqrt(V) / C = F v / 2, the jet power.

USAGE
  python model/simple/simple_model.py              # calibration + validation only
  python model/simple/simple_model.py --all        # sweep the bare slender_can -> results/
  Options: --vcap V (supply cap of the schedule, default 500),
           --write-rows (per-row CSVs, gitignored), --out DIR
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path

import numpy as np

# ----------------------------------------------------------------------
# Physics constants (SI) and the two fixed gun numbers
# ----------------------------------------------------------------------
QE = 1.602176634e-19
ME = 9.1093837015e-31
KB = 1.380649e-23
EPS0 = 8.8541878128e-12

C_THRUST = math.sqrt(2.0 * ME / QE) * 1e6      # 3.3721 nN per (mA sqrt(eV))
K_EMIT = 9.692e-4                               # mA / V^1.5: 1.5 mm gap, 1.19 x planar (gun_short_gap)

V_FLOOR = 30.0       # lowest supply voltage: the 1.5 mm gun transmits K_EMIT at 30 V (gun_short_gap)
V_TESTED = 500.0     # top of the PIC-tested supply voltage: the default cap of the schedule
I_GRID_MA = np.geomspace(1e-5, 20.0, 4000)     # 0.36 % steps: P resolved to < 0.4 %

MU_EARTH = 3.986004418e14    # m^3/s^2 (same as orbit_sims/constants.py)
R_EARTH = 6378137.0          # m

# The slender body (Ø10 x 30.5 mm closed cylinder, L/r = 6.1).
SLENDER_R = (4.5e-3, 5.5e-3)
SLENDER_LR = (5.0, 7.0)

REPO = Path(__file__).resolve().parents[2]
COLLECTION = REPO / "pic_sims" / "collection_model"
TRAIN_CURVES = ("slender_450km_day_curve", "slender_450km_night_curve")
TEST_CURVE = "slender_curve"
X_REF = 2.0          # reference r/lambda_D of the alpha law (between night 1.60 and day 2.12)

CHAR = REPO / "pic_sims" / "characterization"
CAP = REPO / "pic_sims" / "ladder" / "capstone"
# Full gun-in-can runs, read only by validate() to check C against the PIC thrust.
GUN_RUNS = [
    (CHAR / "low_power", "20260804T230218Z_0adb478f"),
    (CAP / "2_chipsat_thruster", "20260801T142601Z_2f822a95"),
    (CHAR / "high_thrust", "20260804T154756Z_b854dcbe"),
    (CHAR / "slender_body", "20260806T011847Z_5670e54c"),
    (CHAR / "350V_400km_slender", "20260817T133815Z_79f4ca11"),
    (CHAR / "500V_slender", "20261130T024224Z_cf5819c3"),
]


def _num(key: str, text: str, path: Path) -> float:
    m = re.search(rf"^\s*{key}:\s*(-?[0-9.eE+-]+)", text, re.MULTILINE)
    if not m:
        raise ValueError(f"{key} not found in {path}")
    return float(m.group(1))


def j_the(n, Te_K):
    """One-sided thermal electron flux density [A/m^2]."""
    return QE * np.asarray(n) * np.sqrt(KB * np.asarray(Te_K) / (2.0 * math.pi * ME))


def debye_m(n, Te_K):
    return np.sqrt(EPS0 * KB * np.asarray(Te_K) / (np.asarray(n) * QE**2))


# ----------------------------------------------------------------------
# Collection law: fitted at import from the committed settled curves
# ----------------------------------------------------------------------
def load_curve(name: str) -> list[dict]:
    pts = []
    for run in sorted((COLLECTION / name / "reference_results").glob("2026*")):
        cfg_path = run / "config_used.yaml"
        cfg = cfg_path.read_text()
        met = {m["id"]: m for m in json.loads((run / "metrics.json").read_text())["metrics"]}
        n, Te, r = (_num(k, cfg, cfg_path) for k in ("n0", "Te_K", "radius"))
        bias = _num("bias", cfg, cfg_path)
        pts.append(dict(curve=name, bias_V=bias, n=n, Te_K=Te, r=r,
                        x=r / float(debye_m(n, Te)), chi=bias * QE / (KB * Te),
                        j=float(j_the(n, Te)), I_A=float(met["electron_current_A"]["value"])))
    if len(pts) != 3:
        raise ValueError(f"{name}: expected 3 settled runs, found {len(pts)}")
    return pts


class Collection:
    """I = betaA * j_the * (1 + chi)^alpha(x),  alpha(x) = alpha0 * (max(x, x_min) / X_REF)^p."""

    def __init__(self):
        self.train = [p for c in TRAIN_CURVES for p in load_curve(c)]
        self.test = load_curve(TEST_CURVE)
        x = np.array([p["x"] for p in self.train])
        lc = np.log1p([p["chi"] for p in self.train])
        y = np.log([p["I_A"] / p["j"] for p in self.train])
        # For a fixed exponent p the law is linear in (ln betaA, alpha0): scan p.
        best = None
        for p in np.linspace(-1.0, 0.5, 3001):
            A = np.column_stack([np.ones_like(x), (x / X_REF) ** p * lc])
            coef, *_ = np.linalg.lstsq(A, y, rcond=None)
            sse = float(np.sum((A @ coef - y) ** 2))
            if best is None or sse < best[0]:
                best = (sse, p, coef)
        _, self.p, (ln_bA, self.alpha0) = best
        self.betaA = math.exp(ln_bA)
        self.x_min = float(x.min())
        self.x_max_tested = max(self.x_min, float(x.max()), *(q["x"] for q in self.test))
        allpts = self.train + self.test
        self.chi_range = (min(q["chi"] for q in allpts), max(q["chi"] for q in allpts))

    def alpha(self, x):
        return self.alpha0 * (np.maximum(x, self.x_min) / X_REF) ** self.p

    def current_A(self, phi_V, n, Te_K, r):
        chi = np.asarray(phi_V) * QE / (KB * np.asarray(Te_K))
        x = r / debye_m(n, Te_K)
        return self.betaA * j_the(n, Te_K) * (1.0 + chi) ** self.alpha(x)

    def residuals_pct(self, pts):
        return [100.0 * (float(self.current_A(q["bias_V"], q["n"], q["Te_K"], q["r"])) / q["I_A"] - 1.0)
                for q in pts]


# ----------------------------------------------------------------------
# Per-row operating point and capability
# ----------------------------------------------------------------------
def _row_law(col: Collection, n, Te, r):
    """Per row: ln(betaA j), 1/alpha, kTe [eV] -- so phi(I) is one exp per grid point."""
    return (np.log(col.betaA * j_the(n, Te)), 1.0 / col.alpha(r / debye_m(n, Te)),
            KB * np.asarray(Te) / QE)


def _phi(I_mA, lnI0, inv_a, kTe):
    return kTe * np.maximum(np.exp((np.log(I_mA * 1e-3) - lnI0) * inv_a) - 1.0, 0.0)


def _flags(col: Collection, V, phi, n, Te, r, no_sol) -> dict:
    x = r / debye_m(n, Te)
    chi = phi / (KB * np.asarray(Te) / QE)
    lo, hi = col.chi_range
    return dict(
        no_solution=no_sol,
        gun_extrapolated=(V > V_TESTED) & ~no_sol,
        collection_extrapolated=((x < col.x_min) | (x > col.x_max_tested)
                                 | (chi < lo) | (chi > hi)) & ~no_sol,
    )


def operating_point(col: Collection, F_nN, n, Te, r, vmax: float | None = None) -> dict:
    """Least beam power V*I per row that delivers F with V >= V_FLOOR, I <= K V^1.5."""
    F = np.asarray(F_nN, dtype=float)
    lnI0, inv_a, kTe = _row_law(col, n, Te, r)
    P = np.full(F.shape, np.inf); V = np.full(F.shape, np.nan)
    I = np.full(F.shape, np.nan); phi = np.full(F.shape, np.nan)
    vtop = np.inf if vmax is None else float(vmax)
    for Ig in I_GRID_MA:
        ph = _phi(Ig, lnI0, inv_a, kTe)
        Vg = ph + (F / (C_THRUST * Ig)) ** 2
        Pg = Vg * Ig
        upd = (Vg >= V_FLOOR) & (Vg <= vtop) & (Ig <= K_EMIT * Vg ** 1.5) & (Pg < P)
        P[upd] = Pg[upd]; V[upd] = Vg[upd]; I[upd] = Ig; phi[upd] = ph[upd]
    no_sol = ~np.isfinite(P)
    return dict(V=V, I_mA=I, phi_V=phi, P_mW=np.where(no_sol, np.nan, P),
                flags=_flags(col, V, phi, n, Te, r, no_sol))


def capability(col: Collection, n, Te, r, V_max: float = V_TESTED, n_pts: int = 600):
    """Largest thrust per row with V <= V_max and I <= K V^1.5: the limit the schedule clips to.

    At a fixed current, thrust C I sqrt(V - phi(I)) rises with V, so the best
    voltage is V_max itself: a 1-D scan over I up to the ceiling K V_max^1.5.
    Returns (F_nN, I_mA) of that point; its power is V_max * I.
    """
    lnI0, inv_a, kTe = _row_law(col, n, Te, r)
    F_best = np.zeros(np.shape(n))
    I_best = np.zeros(np.shape(n))
    for Ig in K_EMIT * V_max**1.5 * np.geomspace(1e-5, 1.0, n_pts):
        dV = V_max - _phi(Ig, lnI0, inv_a, kTe)
        Fg = C_THRUST * Ig * np.sqrt(np.maximum(dV, 0.0))
        upd = Fg > F_best
        F_best[upd] = Fg[upd]
        I_best[upd] = Ig
    return F_best, I_best


# ----------------------------------------------------------------------
# Thrust schedule: match drag, clip at the supply cap, refill within the orbit
# ----------------------------------------------------------------------
def orbit_segments(lat) -> list[tuple[int, int]]:
    """Row ranges from one ascending node to the next (first and last are partial orbits)."""
    lat = np.asarray(lat, dtype=float)
    nodes = np.flatnonzero((lat[:-1] < 0.0) & (lat[1:] >= 0.0)) + 1
    edges = np.concatenate([[0], nodes, [lat.size]])
    return [(int(a), int(b)) for a, b in zip(edges[:-1], edges[1:]) if b > a]


def schedule(F, F_lim, segments) -> tuple[np.ndarray, int]:
    """Thrust per row: the drag, never above the row's limit F_lim.

    In each orbit the clipped impulse (plus any carried from the previous orbit)
    is added to the rows in proportion to their spare thrust F_lim - T.  If the
    orbit has less spare thrust than it needs, every row runs at its limit and
    the rest carries to the next orbit.  Rows are equally spaced in time, so
    impulse is a plain sum.  Returns (T, orbits that end short).
    """
    F = np.asarray(F, dtype=float)
    F_lim = np.asarray(F_lim, dtype=float)
    T = np.minimum(F, F_lim)
    carry, short = 0.0, 0
    for s, e in segments:
        need = float(np.sum(F[s:e] - T[s:e])) + carry
        if need <= 0.0:
            carry = 0.0
            continue
        room = F_lim[s:e] - T[s:e]
        R = float(room.sum())
        if need > R:
            T[s:e] = F_lim[s:e]
            carry = need - R
            short += 1
        else:
            T[s:e] += need * room / R
            carry = 0.0
    return T, short


def fly(col: Collection, T, I_lim, n, Te, r, v_cap: float = V_TESTED) -> dict:
    """Least-power operating point of the scheduled thrust with V <= v_cap.

    Rows the current scan cannot resolve under the cap (thrust within its 0.36 %
    step of the limit) take the limit point itself, V = v_cap and I = I_lim,
    which delivers the limit thrust >= T: slightly conservative on power.
    """
    op = operating_point(col, T, n, Te, r, vmax=v_cap)
    miss = op["flags"]["no_solution"]
    if miss.any():
        lnI0, inv_a, kTe = _row_law(col, n[miss], Te[miss], r)
        op["I_mA"][miss] = I_lim[miss]
        op["V"][miss] = v_cap
        op["phi_V"][miss] = _phi(I_lim[miss], lnI0, inv_a, kTe)
        op["P_mW"][miss] = v_cap * I_lim[miss]
        op["flags"] = _flags(col, op["V"], op["phi_V"], n, Te, r, np.zeros_like(miss))
    op["at_limit"] = miss
    return op


def altitude_offset_m(T, F, alt_km, mass_kg: float, dt_s: float):
    """Semi-major-axis offset from target, accumulated row by row.

    Near-circular orbit: da/dt = 2 a (T - F) / (m v).  The orbit runs cancel drag
    exactly, so this is the drift the schedule adds on top of them.
    """
    a = R_EARTH + np.asarray(alt_km, dtype=float) * 1e3
    v = np.sqrt(MU_EARTH / a)
    return np.cumsum(2.0 * a / (mass_kg * v) * (np.asarray(T) - np.asarray(F)) * 1e-9 * dt_s)


def power_closed_form_mW(F_nN, V):
    """phi << V limit: P = F sqrt(V) / C (= F v / 2)."""
    return np.asarray(F_nN, dtype=float) * np.sqrt(np.asarray(V, dtype=float)) / C_THRUST


def min_voltage_closed_form(F_nN):
    """Lowest V whose ceiling delivers F with phi neglected: F = C K V^2."""
    return np.sqrt(np.asarray(F_nN, dtype=float) / (C_THRUST * K_EMIT))


# ----------------------------------------------------------------------
# Validation: held-out collection curve, and C against the PIC gun runs
# ----------------------------------------------------------------------
def gun_check() -> list[dict]:
    out = []
    for stage, run in GUN_RUNS:
        cfg_path = stage / "config.yaml"
        cfg = cfg_path.read_text()
        vals = {m["id"]: m["value"] for m in json.loads(
            (stage / "reference_results" / run / "metrics.json").read_text())["metrics"]}
        I = _num("i_beam", cfg, cfg_path) * 1e3
        esc = vals["escape_fraction_pct"] / 100.0
        cF = vals["f_beam_nN"] / (I * math.sqrt(vals["exhaust_ke_mean_eV"]))
        out.append(dict(stage=stage.name, V=abs(_num("cathode_offset", cfg, cfg_path)),
                        esc=esc, cF=cF, ratio=cF / (C_THRUST * esc)))
    return out


def report(col: Collection) -> str:
    tr, te = col.residuals_pct(col.train), col.residuals_pct(col.test)
    L = ["SIMPLIFIED MODEL -- constants",
         f"  thrust     C      = {C_THRUST:.4f} nN/(mA sqrt(eV))   (sqrt(2 m_e/e); kappa = 1, escape = 1)",
         f"  ceiling    K_EMIT = {K_EMIT:.4e} mA/V^1.5             (1.5 mm gap: 1.19 x planar Child-Langmuir)",
         f"  collection alpha(x) = {col.alpha0:.4f} * (max(x, {col.x_min:.2f}) / {X_REF:g})^{col.p:+.4f},"
         f"  betaA = {col.betaA*1e4:.3f} cm^2",
         f"             alpha at night (x {col.x_min:.2f}) {float(col.alpha(col.x_min)):.4f}, "
         f"day (x {col.train[0]['x']:.2f}) {float(col.alpha(col.train[0]['x'])):.4f}, "
         f"capstone (x {col.test[0]['x']:.2f}) {float(col.alpha(col.test[0]['x'])):.4f}",
         "", "VALIDATION",
         "  collection, fitted on 450 km day + night (current residual, model vs PIC):"]
    for q, r_ in zip(col.train, tr):
        L.append(f"    {q['curve']:27s} {q['bias_V']:5.1f} V  x {q['x']:.2f}  "
                 f"I {q['I_A']*1e3:.4f} mA  {r_:+.2f} %")
    L.append(f"  collection, held-out test ({TEST_CURVE}, never fitted):")
    for q, r_ in zip(col.test, te):
        L.append(f"    {q['curve']:27s} {q['bias_V']:5.1f} V  x {q['x']:.2f}  "
                 f"I {q['I_A']*1e3:.4f} mA  {r_:+.2f} %")
    L.append("  thrust: PIC c_F = F/(I sqrt(KE)) against C * escape "
             "(the remainder is divergence and energy spread):")
    for g in gun_check():
        L.append(f"    {g['stage']:20s} {g['V']:4.0f} V  escape {100*g['esc']:.2f} %  "
                 f"c_F {g['cF']:.4f}  c_F/(C esc) {g['ratio']:.4f}")
    return "\n".join(L)


# ----------------------------------------------------------------------
# Mission sweep
# ----------------------------------------------------------------------
def body_radius(csv_path: Path) -> float:
    cfg_path = csv_path.parent / "config_used.yaml"
    cfg = cfg_path.read_text()
    r = _num("cylinder_radius_m", cfg, cfg_path)
    lr = _num("cylinder_height_m", cfg, cfg_path) / r
    if not (SLENDER_R[0] <= r <= SLENDER_R[1] and SLENDER_LR[0] <= lr <= SLENDER_LR[1]):
        raise ValueError(f"{cfg_path}: r = {r*1e3:.2f} mm, L/r = {lr:.2f} is not the slender body")
    return r


def _pct(a, q):
    return float(np.percentile(a, q)) if a.size else float("nan")


def load_mission(csv_path: Path) -> dict:
    """One station_keeping.csv and the run parameters the schedule needs."""
    cfg_path = csv_path.parent / "config_used.yaml"
    cfg = cfg_path.read_text()
    rows = list(csv.DictReader(open(csv_path)))
    col = lambda k: np.array([float(x[k]) for x in rows])
    return dict(rows=rows, r=body_radius(csv_path), mass_kg=_num("mass_kg", cfg, cfg_path),
                dt_s=_num("output_step_s", cfg, cfg_path),
                F=col("drag_N") * 1e9, n=col("electron_density_m3"),
                Te=col("electron_temperature_K"), lat=col("latitude_deg"), alt=col("altitude_km"))


def sweep(col: Collection, csv_path: Path, out: Path, v_cap=V_TESTED, write_rows=False) -> dict:
    m = load_mission(csv_path)
    F, n, Te, r = m["F"], m["n"], m["Te"], m["r"]
    match = operating_point(col, F, n, Te, r)                  # reference: thrust = drag, V free
    F_lim, I_lim = capability(col, n, Te, r, V_max=v_cap)
    segs = orbit_segments(m["lat"])
    T, short = schedule(F, F_lim, segs)
    op = fly(col, T, I_lim, n, Te, r, v_cap)
    off = altitude_offset_m(T, F, m["alt"], m["mass_kg"], m["dt_s"])
    P, V, phi = op["P_mW"], op["V"], op["phi_V"]
    case = csv_path.parents[1]
    name = f"{case.parent.name}/{case.name}"
    if write_rows:
        out.mkdir(parents=True, exist_ok=True)
        with open(out / f"{case.parent.name}__{case.name}_simple.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["timestamp_utc", "drag_nN", "thrust_nN", "limit_nN", "V_V", "I_mA",
                        "phi_V", "P_mW", "altitude_offset_m", "collection_extrapolated"])
            for i, row in enumerate(m["rows"]):
                w.writerow([row["timestamp_utc"], f"{F[i]:.4f}", f"{T[i]:.4f}", f"{F_lim[i]:.3f}",
                            f"{V[i]:.2f}", f"{op['I_mA'][i]:.5f}", f"{phi[i]:.3f}",
                            f"{P[i]:.4f}", f"{off[i]:.3f}",
                            int(op["flags"]["collection_extrapolated"][i])])
    Fm = float(F.mean())
    return dict(
        mission=name, rows=len(F), v_cap_V=v_cap, orbits=len(segs),
        drag_mean_nN=Fm, drag_max_nN=float(F.max()),
        P_mean_mW=float(P.mean()), P_median_mW=_pct(P, 50), P_p99_mW=_pct(P, 99),
        P_max_mW=float(P.max()),
        P_closed_form_mean_drag_mW=float(power_closed_form_mW(
            Fm, max(float(min_voltage_closed_form(Fm)), V_FLOOR))),
        V_median=_pct(V, 50), V_p99=_pct(V, 99), V_max=float(V.max()),
        phi_median_V=_pct(phi, 50), phi_p99_V=_pct(phi, 99),
        rows_clipped_pct=100.0 * float((F > F_lim).mean()),
        rows_at_limit_pct=100.0 * float(op["at_limit"].mean()),
        orbits_short=short,
        dip_max_m=float(max(0.0, -off.min())), rise_max_m=float(max(0.0, off.max())),
        collection_extrapolated_pct=100.0 * float(op["flags"]["collection_extrapolated"].mean()),
        matched_P_mean_mW=float(np.nanmean(match["P_mW"])),
        matched_V_max=float(np.nanmax(match["V"])),
        matched_rows_over_cap_pct=100.0 * float((match["V"] > v_cap).mean()),
    )


def summary_markdown(col: Collection, sums: list[dict]) -> str:
    vcap = sums[0]["v_cap_V"]
    ref = REPO / "model" / "results" / "mission_summary.json"
    cur = ({s["mission"]: s["P_mean_mW"] for s in json.loads(ref.read_text())}
           if ref.is_file() else {})
    L = ["# Simplified model: mission sweep (bare slender_can)", "",
         "Generated by `python model/simple/simple_model.py --all`. Laws and constants in",
         "`model/simple/README.md`.", "",
         f"Schedule: thrust = drag in every row, never above what {vcap:g} V delivers in that row;",
         "the clipped impulse goes to the same orbit's other rows in proportion to their spare",
         "thrust, and what the orbit cannot take carries to the next orbit. P, V and phi are for",
         "the scheduled thrust. `rows clipped`: drag above the row's limit. `dip / rise`: largest",
         "semi-major-axis offset from target over the year. `orbits short`: orbits that ran at",
         "the limit and carried a deficit. `thrust = drag, V free`: the same rows matched with no",
         "cap, for comparison. The last column is `model/mission_model.py`'s P mean.",
         "",
         f"Collection: alpha(x) = {col.alpha0:.4f} (max(x, {col.x_min:.2f})/{X_REF:g})^{col.p:+.4f}, "
         f"betaA = {col.betaA*1e4:.3f} cm^2, x = r/lambda_D.",
         "",
         "| mission | drag mean / max (nN) | P mean / median / p99 / max (mW) "
         "| closed-form P at mean drag (mW) | V median / p99 / max (V) | phi median / p99 (V) "
         "| rows clipped | max dip / rise (m) | orbits short | rows collection extrapolated "
         f"| thrust = drag, V free: P mean (mW) / V max (V) / rows > {vcap:g} V "
         "| mission_model P mean (mW) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in sums:
        c = cur.get(s["mission"])
        L.append(
            f"| {s['mission']} | {s['drag_mean_nN']:.2f} / {s['drag_max_nN']:.1f} "
            f"| {s['P_mean_mW']:.3g} / {s['P_median_mW']:.3g} / {s['P_p99_mW']:.3g} / {s['P_max_mW']:.3g} "
            f"| {s['P_closed_form_mean_drag_mW']:.3g} "
            f"| {s['V_median']:.0f} / {s['V_p99']:.0f} / {s['V_max']:.0f} "
            f"| {s['phi_median_V']:.1f} / {s['phi_p99_V']:.0f} "
            f"| {s['rows_clipped_pct']:.2f} % | {s['dip_max_m']:.1f} / {s['rise_max_m']:.1f} "
            f"| {s['orbits_short']} | {s['collection_extrapolated_pct']:.0f} % "
            f"| {s['matched_P_mean_mW']:.3g} / {s['matched_V_max']:.0f} / {s['matched_rows_over_cap_pct']:.2f} % "
            f"| {'' if c is None else f'{c:.3g}'} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="simplified slender-body mission model")
    ap.add_argument("--all", action="store_true", help="sweep every bare slender_can station-keeping case")
    ap.add_argument("--mission", type=Path, help="one station_keeping.csv")
    ap.add_argument("--vcap", type=float, default=V_TESTED, help="supply cap of the schedule [V]")
    ap.add_argument("--write-rows", action="store_true")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results")
    args = ap.parse_args(argv)

    col = Collection()
    print(report(col))
    if args.mission:
        paths = [args.mission]
    elif args.all:
        paths = sorted((REPO / "orbit_sims" / "validation_cases" / "slender_can")
                       .glob("*_station_keeping_*/results/station_keeping.csv"))
    else:
        return
    sums = []
    for p in paths:
        s = sweep(col, p, args.out, v_cap=args.vcap, write_rows=args.write_rows)
        sums.append(s)
        print(f"{s['mission']:45s} P mean {s['P_mean_mW']:8.3f} mW  V max {s['V_max']:4.0f}  "
              f"clipped {s['rows_clipped_pct']:5.2f} %  dip {s['dip_max_m']:6.1f} m  "
              f"short orbits {s['orbits_short']}", flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "SUMMARY.md").write_text(summary_markdown(col, sums))
    (args.out / "summary.json").write_text(json.dumps(sums, indent=2))
    print(f"summary -> {args.out / 'SUMMARY.md'}")


if __name__ == "__main__":
    main()
