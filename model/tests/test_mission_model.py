"""Unit tests for model/mission_model.py (settled closed-cylinder slender calibration)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

MODEL_DIR = Path(__file__).resolve().parents[1]
if str(MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_DIR))

import mission_model as M  # noqa: E402


def test_slender_settled_collection_fit_from_committed_evidence():
    cal = M.Calibration()
    assert len(cal.slender_curve) == 3
    assert [s["bias_V"] for s in cal.slender_curve] == [4.4, 14.0, 40.0]

    assert cal.alpha_body["slender"] == pytest.approx(0.7039, abs=1e-3)
    assert cal.betaA_body["slender"] * 1e4 == pytest.approx(8.905, abs=0.05)
    assert np.max(np.abs(cal.fit_resid_pct_slender)) < 2.0

    lo, hi = cal.chi_range["slender"]
    assert lo == pytest.approx(38.7, abs=0.5)
    assert hi == pytest.approx(352.0, abs=1.0)


def test_gun_constants_and_squat_anchors_preserved():
    cal = M.Calibration()
    assert cal.cF == pytest.approx(3.2675, abs=1e-3)
    assert cal.kappa_measured == pytest.approx(0.8063, abs=1e-3)
    assert cal.alpha == pytest.approx(0.8931, abs=1e-3)
    assert cal.alpha_body["squat"] == cal.alpha


def test_mission_kappa_is_launch_corrected_and_pic_kappa_stays_available():
    """Mission kappa = 1.0 (cathode emission); --kappa-measured restores the PIC
    value; nothing else in the calibration depends on the choice."""
    cal = M.Calibration()
    pic = M.Calibration(launch_corrected=False)
    assert M.KAPPA_LAUNCH_CORRECTED == 1.0
    assert cal.kappa == M.KAPPA_LAUNCH_CORRECTED and cal.launch_corrected
    assert pic.kappa == pytest.approx(cal.kappa_measured) and not pic.launch_corrected
    assert (cal.cF, cal.alpha, cal.betaA) == (pic.cF, pic.alpha, pic.betaA)
    # Same current, voltage and float: thrust rises by sqrt(1 / kappa_measured).
    ratio = cal.thrust_nN(0.342, 200.0, 17.0) / pic.thrust_nN(0.342, 200.0, 17.0)
    assert ratio == pytest.approx((1.0 / cal.kappa_measured) ** 0.5)
    assert ratio == pytest.approx(1.114, abs=0.002)
    # The closed-form validation keeps comparing like with like (PIC kappa).
    assert M.closed_form_report(cal).count("|") == M.closed_form_report(pic).count("|")
    rep_cal = M.closed_form_report(cal)
    rep_pic = M.closed_form_report(pic)
    tables = lambda r: r[r.index("| V |"):]
    assert tables(rep_cal) == tables(rep_pic)


def test_phi_of_Iesc_is_monotonic_and_inverts_slender_curve():
    cal = M.Calibration()
    Is = np.array([s["I_e_A"] for s in cal.slender_curve])
    biases = np.array([s["bias_V"] for s in cal.slender_curve])
    phis = cal.phi_of_Iesc(Is, cal.n0, cal.Te0_K, body="slender")
    assert np.all(np.diff(phis) > 0)
    assert np.allclose(phis, biases, rtol=0.02)

    # Settled floats at the 200 V, 350 V, and 500 V full-gun slender currents exceed 800 ns snapshots
    assert cal.phi_pred_slender_gun[0] == pytest.approx(11.4, abs=0.4)
    assert cal.phi_pred_slender_gun[1] == pytest.approx(38.1, abs=0.8)
    assert cal.phi_pred_slender_gun[2] == pytest.approx(81.6, abs=1.5)


def test_500v_slender_gun_closure_and_envelope():
    assert M.V_TESTED_MAX_V == pytest.approx(500.0)
    cal = M.Calibration()
    s500 = next(s for s in cal.slender if s["stage"] == "characterization.500V_slender")
    assert s500["V"] == pytest.approx(500.0)
    assert s500["I_mA"] == pytest.approx(1.355)
    assert s500["esc"] > 0.99
    assert s500["F_nN"] == pytest.approx(86.93, abs=0.2)

    kappa_500 = s500["KE_eV"] / (s500["V"] - s500["phi_V"])
    cF_500 = s500["F_nN"] / (s500["I_mA"] * np.sqrt(s500["KE_eV"]))
    assert kappa_500 == pytest.approx(cal.kappa_measured, rel=0.01)
    assert cF_500 == pytest.approx(cal.cF, rel=0.02)

    # Closed-form report validates all 5 frontier points up to 500 V
    rep = M.closed_form_report(cal)
    assert "500V_slender" in rep
    assert "at 500 V" in rep


def test_case_body_recognizes_slender_orbit_cases():
    csvs = sorted((M.REPO / "orbit_sims" / "validation_cases" / "slender_can")
                  .glob("*/results/station_keeping.csv"))
    assert len(csvs) == 8
    for p in csvs:
        assert M.case_body(p) == "slender"


def test_scaled_can_curves_and_radius_aware_case_body():
    cal = M.Calibration()
    assert cal.alpha_body["can_15x90"] == pytest.approx(0.5809, abs=1e-3)
    assert cal.betaA_body["can_15x90"] * 1e4 == pytest.approx(40.644, abs=0.1)
    assert np.max(np.abs(cal.fit_resid_pct_extra["can_15x90"])) < 1.0

    assert cal.alpha_body["can_20x120"] == pytest.approx(0.5562, abs=1e-3)
    assert cal.betaA_body["can_20x120"] * 1e4 == pytest.approx(64.927, abs=0.1)
    assert np.max(np.abs(cal.fit_resid_pct_extra["can_20x120"])) < 1.0

    # Monotonic alpha drop as r/lambda_D increases (2.54 -> 3.82 -> 5.09)
    assert cal.alpha_body["slender"] > cal.alpha_body["can_15x90"] > cal.alpha_body["can_20x120"]

    for geom, exp_body in [
        ("can_10x30_winged", "slender"),
        ("can_15x90_winged", "can_15x90"),
        ("can_20x120_winged", "can_20x120"),
    ]:
        csvs = sorted((M.REPO / "orbit_sims" / "validation_cases" / geom)
                      .glob("*/results/station_keeping.csv"))
        assert len(csvs) == 8, geom
        for p in csvs:
            assert M.case_body(p) == exp_body
