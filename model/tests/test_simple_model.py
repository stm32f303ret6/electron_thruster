"""Unit tests for model/simple_model.py."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

MODEL_DIR = Path(__file__).resolve().parents[1]
if str(MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_DIR))

import simple_model as S  # noqa: E402


@pytest.fixture(scope="module")
def col():
    return S.Collection()


def test_thrust_constant_is_the_electron_momentum_energy_relation():
    assert S.C_THRUST == pytest.approx(3.3721, abs=1e-4)


def _planar_mA_per_V15(gap, spot=0.5e-3):
    return ((4.0 / 9.0) * S.EPS0 * math.sqrt(2.0 * S.QE / S.ME) / gap**2
            * math.pi * spot**2 * 1e3)


def test_ceiling_is_the_short_gap_gun_at_119_times_planar_child_langmuir():
    # 1.5 mm gap (characterization.gun_short_gap): 1.19 x its planar I_CL,
    # which is 4 x the earlier 4.7 mm gun's 2.92 x planar.
    assert S.K_EMIT == pytest.approx(1.19 * _planar_mA_per_V15(1.5e-3), rel=1e-3)
    assert S.K_EMIT == pytest.approx(4 * 2.92 * _planar_mA_per_V15(4.7e-3), rel=1e-3)
    assert S.V_FLOOR == 30.0


def test_closed_form_is_half_thrust_times_exhaust_speed():
    F_nN, V = 10.0, 200.0
    v = math.sqrt(2.0 * S.QE * V / S.ME)
    assert float(S.power_closed_form_mW(F_nN, V)) == pytest.approx(0.5 * F_nN * 1e-9 * v * 1e3,
                                                                   rel=1e-9)


def test_collection_fitted_on_day_and_night_only(col):
    assert [p["curve"] for p in col.train] == ["slender_450km_day_curve"] * 3 + \
        ["slender_450km_night_curve"] * 3
    assert all(p["curve"] == "slender_curve" for p in col.test)
    assert col.alpha0 == pytest.approx(0.7375, abs=2e-3)
    assert col.p == pytest.approx(-0.2195, abs=5e-3)
    assert col.betaA * 1e4 == pytest.approx(9.237, abs=0.05)
    assert max(abs(r) for r in col.residuals_pct(col.train)) < 2.5


def test_collection_predicts_the_held_out_capstone_curve(col):
    assert max(abs(r) for r in col.residuals_pct(col.test)) < 3.5


def test_alpha_is_held_below_the_thinnest_calibrated_plasma(col):
    a_min = float(col.alpha(col.x_min))
    assert float(col.alpha(0.3)) == pytest.approx(a_min)
    assert float(col.alpha(2.5)) < a_min


def _brute_force_P(col, F, n, Te, r):
    """Independent check, parametrized the other way (by voltage): on a fine V grid, bisect the rising branch of F(I) = C I sqrt(V - phi(I))
    below the ceiling for the current that delivers F; P = min V*I."""
    V = np.geomspace(S.V_FLOOR, 6000.0, 4000)
    kTe = S.KB * Te / S.QE
    I0 = col.betaA * float(S.j_the(n, Te)) * 1e3            # mA
    inv_a = 1.0 / float(col.alpha(r / float(S.debye_m(n, Te))))

    def thrust(I):
        phi = kTe * np.maximum((I / I0) ** inv_a - 1.0, 0.0)
        return S.C_THRUST * I * np.sqrt(np.maximum(V - phi, 0.0))

    I_top = S.K_EMIT * V**1.5
    frac = np.geomspace(1e-6, 1.0, 600)[:, None]
    Fg = np.array([thrust(f * I_top) for f in frac[:, 0]])  # (600, nV)
    hi = I_top * frac[np.argmax(Fg, axis=0), 0]             # peak of the rising branch
    ok = thrust(hi) >= F
    lo = np.zeros_like(V)
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        below = thrust(mid) < F
        lo = np.where(below, mid, lo)
        hi = np.where(below, hi, mid)
    return float(np.min(np.where(ok, V * hi, np.inf)))


@pytest.mark.parametrize("F, n, Te", [
    (10.0, 1.4e12, 1678.0),      # day-like, ceiling side
    (1.0, 5.9e11, 1220.0),       # night-like, low drag
    (40.0, 1.6e12, 1300.0),      # high drag
])
def test_explicit_solver_matches_brute_force_and_obeys_the_laws(col, F, n, Te):
    r = 5e-3
    op = S.operating_point(col, np.array([F]), np.array([n]), np.array([Te]), r)
    V, I, phi, P = (float(op[k][0]) for k in ("V", "I_mA", "phi_V", "P_mW"))
    assert V >= S.V_FLOOR and I <= S.K_EMIT * V**1.5 * (1 + 1e-12)
    assert S.C_THRUST * I * math.sqrt(V - phi) == pytest.approx(F, rel=1e-9)
    assert float(col.current_A(phi, n, Te, r)) * 1e3 == pytest.approx(I, rel=1e-6)
    assert P == pytest.approx(_brute_force_P(col, F, n, Te, r), rel=0.01)


def test_only_the_slender_body_is_accepted(tmp_path):
    """Uses the committed inputs: free-fall results are not in git."""
    cases = S.REPO / "orbit_sims" / "validation_cases"

    def radius(case):
        config = (cases / case / "inputs" / "config.yaml").read_text()
        (tmp_path / "config_used.yaml").write_text(config)
        return S.body_radius(tmp_path / "station_keeping.csv")

    assert radius("held/500km_station_keeping_2024") == pytest.approx(5e-3)
    with pytest.raises(ValueError, match="not the slender body"):
        radius("can_10x90_winged/450km_free_fall_2024")


def test_a_missing_orbit_run_stops_the_sweep_and_names_the_case(tmp_path):
    made, absent = (tmp_path / "held" / f"{h}km_station_keeping_2024" / "results" / "station_keeping.csv"
                    for h in (400, 450))
    made.parent.mkdir(parents=True)
    made.touch()
    (made.parent / "config_used.yaml").touch()
    S.require_missions([made])
    with pytest.raises(SystemExit) as stop:
        S.require_missions([made, absent])
    assert "held/450km_station_keeping_2024" in str(stop.value)
    assert "held/400km" not in str(stop.value)


def test_capability_at_500V_matches_a_fine_current_scan(col):
    r, V = 5e-3, 500.0
    n, Te = np.array([1.4e12, 5.9e11, 2.0e11]), np.array([1678.0, 1220.0, 1100.0])
    F, I_lim = S.capability(col, n, Te, r, V_max=V)
    lnI0, inv_a, kTe = S._row_law(col, n, Te, r)
    I = S.K_EMIT * V**1.5 * np.geomspace(1e-6, 1.0, 20000)[:, None]
    phi = kTe * np.maximum(np.exp((np.log(I * 1e-3) - lnI0) * inv_a) - 1.0, 0.0)
    Fb = (S.C_THRUST * I * np.sqrt(np.maximum(V - phi, 0.0))).max(axis=0)
    assert F == pytest.approx(Fb, rel=2e-3)
    phi_lim = S._phi(I_lim, lnI0, inv_a, kTe)
    assert S.C_THRUST * I_lim * np.sqrt(V - phi_lim) == pytest.approx(F, rel=1e-12)
    assert np.all(I_lim <= S.K_EMIT * V**1.5 * (1 + 1e-12))


def test_orbit_segments_split_at_ascending_nodes():
    t = np.arange(0, 3 * 18) + 0.5                      # 3 orbits of 18 rows, phase offset
    lat = np.sin(2 * np.pi * (t + 4) / 18)
    segs = S.orbit_segments(lat)
    assert segs[0][0] == 0 and segs[-1][1] == lat.size
    assert all(b == c for (_, b), (c, _) in zip(segs[:-1], segs[1:]))
    assert [b - a for a, b in segs[1:-1]] == [18, 18]
    assert all(lat[a - 1] < 0 <= lat[a] for a, _ in segs[1:])


def test_schedule_matches_drag_where_it_can_and_refills_within_the_orbit():
    F = np.array([1.0, 1.0, 5.0, 1.0, 1.0, 1.0])
    F_lim = np.array([3.0, 2.0, 2.0, 2.0, 2.0, 2.0])
    T, short = S.schedule(F, F_lim, [(0, 3), (3, 6)])
    assert short == 0
    assert np.all(T <= F_lim + 1e-12)
    assert T[:3].sum() == pytest.approx(F[:3].sum())     # orbit 1 delivers its own impulse
    assert T[2] == pytest.approx(2.0)                     # the peak row runs at its limit
    assert T[:2] == pytest.approx([1.0 + 3.0 * 2 / 3, 1.0 + 3.0 * 1 / 3])  # by spare thrust
    assert T[3:] == pytest.approx(F[3:])                  # orbit 2 untouched


def test_schedule_carries_what_an_orbit_cannot_take():
    F = np.array([3.0, 3.0, 1.0, 1.0])
    F_lim = np.full(4, 2.0)
    T, short = S.schedule(F, F_lim, [(0, 2), (2, 4)])
    assert short == 1
    assert T[:2] == pytest.approx([2.0, 2.0])
    assert T[2:] == pytest.approx([2.0, 2.0])             # 2 nN-rows carried, then paid back
    assert T.sum() == pytest.approx(F.sum())


def test_fly_stays_under_the_cap_and_delivers_the_thrust(col):
    r, cap = 5e-3, 500.0
    n, Te = np.array([1.4e12, 5.9e11, 2.0e11]), np.array([1678.0, 1220.0, 1100.0])
    F_lim, I_lim = S.capability(col, n, Te, r, V_max=cap)
    T = np.array([0.5, 0.999, 1.0]) * F_lim               # mid-range, near and at the limit
    op = S.fly(col, T, I_lim, n, Te, r, cap)
    assert np.all(op["V"] <= cap * (1 + 1e-12))
    assert np.all(np.isfinite(op["P_mW"]))
    F_out = S.C_THRUST * op["I_mA"] * np.sqrt(op["V"] - op["phi_V"])
    assert np.all(F_out >= T * (1 - 1e-9))
    assert F_out == pytest.approx(T, rel=5e-3)


def test_altitude_offset_is_the_circular_orbit_drift():
    alt, m, dt = np.full(4, 450.0), 0.01, 300.0
    off = S.altitude_offset_m(np.full(4, 11.0), np.full(4, 10.0), alt, m, dt)
    a = S.R_EARTH + 450e3
    step = 2 * a / (m * math.sqrt(S.MU_EARTH / a)) * 1e-9 * dt
    assert off == pytest.approx(step * np.arange(1, 5))
