#!/usr/bin/env python3
"""Day-weighted thrust scheduling vs instantaneous drag matching.

Three ways to fly the same station-keeping years (same orbits, same
PIC-calibrated laws, the body's own collection calibration):

  A. instantaneous  (mission_model.py): thrust = drag in every 5-min row at
     the least beam power, no voltage cap.  Night rows, where the thin plasma
     lifts the float, can demand kV drives.
  B. reactive       (altitude_hold.py): drive capped at the tested 500 V; the
     craft falls behind when a row cannot be matched and catches up at full
     capability as soon as it can.  Never climbs above target in advance.
  C. scheduled      (this script): drive capped at 500 V; each orbit
     (ascending node to ascending node) must deliver that orbit's drag
     impulse plus any deficit carried from the previous orbit, and the thrust
     is placed in the rows where it costs the least beam power.  Thin night
     plasma lifts the float, so night thrust usually costs more and moves to
     the day; where the dayside already carries most of the drag, the cheapest
     plan instead flattens the thrust profile.  Either way no row needs more
     than the cap, and the altitude swings by metres within the orbit and
     returns to target at its end.  An orbit whose impulse
     exceeds its full-capability total runs flat out and carries the rest.

Cost model for C: per row, the least power for each thrust level up to the
row's 500 V capability, from a (V, I) grid with the self-consistent float
(V - phi >= KE_MIN_V, I <= 1.46 I_CL(V)); marginal costs are made
non-decreasing (conservative) and filled cheapest-first.  The reported
power of the chosen thrust is then recomputed with mission_model's own
operating-point solver, so A, B and C use the same power accounting.

Run:  python model/thrust_scheduling.py [--jobs 14] [--out model/results]
"""
from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np

import altitude_hold as AH
import mission_model as M
import scale_analysis as S

REPO = M.REPO
CASES = REPO / "orbit_sims" / "validation_cases"
V_CAP = M.V_TESTED_MAX_V
NV, NI = 24, 32          # (V, I) grid for the per-row cost curve
K = 40                   # thrust levels per row (fractions of the row's capability)
BLOCK = 8192             # rows per block when building cost curves
BIG = 1.0e7              # row offset for the flattened searchsorted [nN]


def _rows(case_dir: Path) -> dict:
    rows = list(csv.DictReader(open(case_dir / "results" / "station_keeping.csv")))
    t = [datetime.fromisoformat(r["timestamp_utc"]) for r in rows]
    ut_h = np.array([x.hour + x.minute / 60.0 + x.second / 3600.0 for x in t])
    lon = np.array([float(r["longitude_deg"]) for r in rows])
    return dict(
        lat=np.array([float(r["latitude_deg"]) for r in rows]),
        alt=np.array([float(r["altitude_km"]) for r in rows]),
        n=np.array([float(r["electron_density_m3"]) for r in rows]),
        Te=np.array([float(r["electron_temperature_K"]) for r in rows]),
        F=np.array([float(r["drag_N"]) for r in rows]) * 1e9,
        day=((ut_h + lon / 15.0) % 24.0 >= 6.0) & ((ut_h + lon / 15.0) % 24.0 < 18.0),
        dt=(t[1] - t[0]).total_seconds(),
    )


def cost_curves(cal, n, Te, body):
    """Per row: capability F_max [nN] and least power P[k] [mW] at T_k = F_max*k/K."""
    R = len(n)
    G = NV * NI
    Vg = np.geomspace(M.V_FLOOR_V, V_CAP, NV)
    fr = np.geomspace(0.01, 1.0, NI)
    Pg = np.empty(G)
    Fmax = np.zeros(R)
    Plev = np.zeros((R, K + 1))
    for s in range(0, R, BLOCK):
        e = min(R, s + BLOCK)
        B = e - s
        Fg = np.empty((B, G))
        j = 0
        for V in Vg:
            esc = float(cal.esc_of_V(V))
            I_cap = M.R_EMIT * float(M.i_cl_mA(V))
            for f in fr:
                I = I_cap * f
                phi = cal.phi_of_Iesc(esc * I * 1e-3, n[s:e], Te[s:e], body=body)
                Fg[:, j] = np.where(V - phi >= M.KE_MIN_V, cal.thrust_nN(I, V, phi), 0.0)
                Pg[j] = V * I
                j += 1
        order = np.argsort(Fg, axis=1)
        Fs = np.take_along_axis(Fg, order, axis=1)
        Ps = Pg[order]
        P_suffix = np.minimum.accumulate(Ps[:, ::-1], axis=1)[:, ::-1]  # min P with F >= Fs[j]
        fmax = Fs[:, -1]
        T = fmax[:, None] * (np.arange(K + 1) / K)[None, :]
        off = (np.arange(B) * BIG)[:, None]
        pos = np.searchsorted((Fs + off).ravel(), (T + off).ravel(), side="left").reshape(B, K + 1)
        pos = np.minimum(pos, (np.arange(B) * G)[:, None] + G - 1)
        P_at = P_suffix.ravel()[pos]
        P_at[:, 0] = 0.0
        Plev[s:e] = P_at
        Fmax[s:e] = fmax
    return Fmax, Plev


def orbit_segments(lat):
    """Index ranges from one ascending node to the next."""
    nodes = np.flatnonzero((lat[:-1] < 0.0) & (lat[1:] >= 0.0)) + 1
    edges = np.concatenate([[0], nodes, [len(lat)]])
    return [(int(a), int(b)) for a, b in zip(edges[:-1], edges[1:]) if b > a]


def schedule(F, Fmax, Plev, segments):
    """Cheapest-first thrust per row so each orbit delivers its drag impulse (+carry)."""
    dT = Fmax / K
    m = np.diff(Plev, axis=1) / np.maximum(dT[:, None], 1e-12)
    m = np.maximum.accumulate(m, axis=1)          # non-decreasing marginal cost (conservative)
    T = np.zeros_like(F)
    carry = 0.0
    short = 0
    for s, e in segments:
        J = float(F[s:e].sum()) + carry
        cap = float(Fmax[s:e].sum())
        if J >= cap:
            T[s:e] = Fmax[s:e]
            carry = J - cap
            short += 1
            continue
        carry = 0.0
        mm = m[s:e].ravel()
        size = np.repeat(dT[s:e], K)
        order = np.argsort(mm, kind="stable")
        cs = np.cumsum(size[order])
        j = int(np.searchsorted(cs, J, side="left"))
        take = np.zeros_like(mm)
        take[order[:j]] = 1.0
        if j < len(order):
            prev = cs[j - 1] if j > 0 else 0.0
            take[order[j]] = (J - prev) / max(size[order[j]], 1e-12)
        T[s:e] = (take * size).reshape(e - s, K).sum(axis=1)
    return T, short


def run_case(cal, case_dir: Path) -> dict:
    meta = AH.case_meta(case_dir)
    body = M.case_body(case_dir / "results" / "station_keeping.csv")
    d = _rows(case_dir)
    F, n, Te = d["F"], d["n"], d["Te"]
    Fmax, Plev = cost_curves(cal, n, Te, body)
    segs = orbit_segments(d["lat"])
    T, short = schedule(F, Fmax, Plev, segs)

    # exact power of the scheduled thrust (same solver as A and B)
    P = np.zeros_like(F)
    V = np.full_like(F, np.nan)
    on = T > 1e-9
    op = M.operating_point(cal, T[on], n[on], Te[on], vmax=V_CAP, body=body)
    P_on = op["P_mW"].copy()
    V_on = op["V"].copy()
    miss = ~np.isfinite(P_on)                 # grid edge: fall back to the cost curve
    if miss.any():
        lev = np.clip(T[on][miss] / np.maximum(Fmax[on][miss], 1e-12) * K, 0, K)
        rows_on = np.flatnonzero(on)[miss]
        P_on[miss] = [np.interp(x, np.arange(K + 1), Plev[r]) for x, r in zip(lev, rows_on)]
        V_on[miss] = V_CAP
    P[on] = P_on
    V[on] = V_on

    a = S.R_EARTH + d["alt"] * 1e3
    k = 2.0 * a / (meta["mass"] * np.sqrt(S.MU_EARTH / a)) * d["dt"] * 1e-9   # m per nN per row
    offset = np.cumsum(k * (T - F))
    return dict(
        case=AH.case_id(case_dir), geometry=case_dir.parent.name, body=body,
        orbit=AH.orbit_family(meta["inc"]), epoch=meta["start"][:4], alt_km=meta["alt"],
        drag_mean_nN=float(F.mean()), orbits=len(segs), short_orbits=short,
        C=dict(V_cap_V=V_CAP, P_mean_mW=float(P.mean()), P_p99_mW=float(np.percentile(P, 99)),
               P_max_mW=float(P.max()), V_p99_V=float(np.nanpercentile(V, 99)),
               V_max_V=float(np.nanmax(V)), max_dip_m=float(max(0.0, -offset.min())),
               max_rise_m=float(max(0.0, offset.max())),
               day_share_pct=100.0 * float(T[d["day"]].sum() / max(T.sum(), 1e-12)),
               fallback_rows=int(miss.sum())),
        A_day_share_pct=100.0 * float(F[d["day"]].sum() / F.sum()),
    )


def _model_csv(case: str) -> dict:
    geom, name = case.split("/")
    rows = list(csv.DictReader(open(REPO / "model" / "results" / f"{geom}__{name}_model.csv")))
    P = np.array([float(r["P_mW"]) if r["P_mW"] else np.nan for r in rows])
    V = np.array([float(r["V_V"]) if r["V_V"] else np.nan for r in rows])
    return dict(P_mean_mW=float(np.nanmean(P)), P_p99_mW=float(np.nanpercentile(P, 99)),
                V_p99_V=float(np.nanpercentile(V, 99)), V_max_V=float(np.nanmax(V)),
                over_cap_pct=100.0 * float(np.nanmean(V > V_CAP)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REPO / "model" / "results")
    ap.add_argument("--jobs", type=int, default=8)
    args = ap.parse_args()

    cal = M.Calibration()
    sk = sorted(p.parent.parent for p in CASES.glob("*/*/results/station_keeping.csv"))
    hold = {h["case"]: h for h in json.loads((args.out / "altitude_hold.json").read_text())["holds"]}
    res = []
    with ProcessPoolExecutor(args.jobs) as pool:
        for r in pool.map(run_case, [cal] * len(sk), sk):
            r["A"] = _model_csv(r["case"])
            h = hold[r["case"]]["vcap"]
            r["B"] = dict(P_mean_mW=h["P_mean_mW"], P_p99_mW=h["P_p99_mW"], max_dip_m=h["max_dip_m"])
            res.append(r)
            print(f"{r['case']:46s} P mean A/B/C {r['A']['P_mean_mW']:7.1f} / {r['B']['P_mean_mW']:7.1f}"
                  f" / {r['C']['P_mean_mW']:7.1f} mW | V max A/C {r['A']['V_max_V']:5.0f} / "
                  f"{r['C']['V_max_V']:3.0f} V | dip B/C {r['B']['max_dip_m']:7.0f} / "
                  f"{r['C']['max_dip_m']:7.0f} m", flush=True)

    ORB = {"eq": "near-equatorial 0.5°", "iss": "ISS 51.6°", "sso": "sun-synchronous 10:30"}
    L = ["# Thrust scheduling: instantaneous matching vs day-weighted orbits\n",
         "Generated by `model/thrust_scheduling.py`. The same station-keeping years flown",
         "three ways, with the same PIC-calibrated laws and power accounting:\n",
         "- **A, instantaneous** (`mission_model.py`): thrust = drag in every 5-min row at",
         "  the least power, no voltage cap. Night rows (thin plasma, high float) can",
         "  demand kV drives.",
         f"- **B, reactive** (`altitude_hold.py`): drive capped at {V_CAP:.0f} V; falls behind",
         "  when a row cannot be matched, catches up at full capability.",
         f"- **C, scheduled** (this script): drive capped at {V_CAP:.0f} V; each orbit delivers",
         "  its own drag impulse (plus any carried deficit), placing thrust where it costs",
         "  the least power. Thin night plasma lifts the float, so night thrust usually",
         "  costs more and moves to the day; where the dayside already carries most of the",
         "  drag, the cheapest plan flattens the thrust profile instead. Altitude swings",
         "  by metres within the orbit and returns to target at its end.\n",
         "Drag itself is higher on the dayside (atmospheric bulge); what peaks at night is",
         "the voltage needed per nN. `thrust by day` is the share of the year's impulse",
         "delivered between 06:00 and 18:00 local solar time. A has no dip by",
         "construction; B's peak voltage is the cap by construction.\n"]
    for geom in sorted({r["geometry"] for r in res}):
        for orb in ("eq", "iss", "sso"):
            for ep in ("2024", "2019"):
                rows = sorted((r for r in res if r["geometry"] == geom and r["orbit"] == orb
                               and r["epoch"] == ep), key=lambda r: r["alt_km"])
                if not rows:
                    continue
                L += [f"## `{geom}` — {ORB[orb]}, {ep} "
                      f"({'solar maximum' if ep == '2024' else 'solar minimum'})\n",
                      "| altitude | drag mean (nN) | thrust by day: A → C | mean power A / B / C (mW) "
                      "| p99 power A / B / C (mW) | peak voltage A / C (V) | rows > "
                      f"{V_CAP:.0f} V in A | max dip B / C (m) |",
                      "|---|---|---|---|---|---|---|---|"]
                for r in rows:
                    A, B, C = r["A"], r["B"], r["C"]
                    L.append(
                        f"| {r['alt_km']:.0f} km | {r['drag_mean_nN']:.2f} "
                        f"| {r['A_day_share_pct']:.0f} % → {C['day_share_pct']:.0f} % "
                        f"| {A['P_mean_mW']:.1f} / {B['P_mean_mW']:.1f} / {C['P_mean_mW']:.1f} "
                        f"| {A['P_p99_mW']:.0f} / {B['P_p99_mW']:.0f} / {C['P_p99_mW']:.0f} "
                        f"| {A['V_max_V']:.0f} / {C['V_max_V']:.0f} "
                        f"| {A['over_cap_pct']:.1f} % "
                        f"| {B['max_dip_m']:.0f} / {C['max_dip_m']:.0f} |")
                L.append("")
    L += ["Dips above ~5 km mean the thrust ceiling cannot keep up (the deficit keeps",
          "growing and the no-feedback estimate understates it): read them as \"does not",
          "hold\", not as a dip size.\n"]
    (args.out / "THRUST_SCHEDULING.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    with open(args.out / "thrust_scheduling.json", "w") as fh:
        json.dump(dict(v_cap=V_CAP, cases=res), fh, indent=2)
    print(f"\nwrote {args.out / 'THRUST_SCHEDULING.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
