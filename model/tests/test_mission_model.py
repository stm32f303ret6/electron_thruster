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
    assert cal.kappa == pytest.approx(0.8063, abs=1e-3)
    assert cal.alpha == pytest.approx(0.8931, abs=1e-3)
    assert cal.alpha_body["squat"] == cal.alpha


def test_phi_of_Iesc_is_monotonic_and_inverts_slender_curve():
    cal = M.Calibration()
    Is = np.array([s["I_e_A"] for s in cal.slender_curve])
    biases = np.array([s["bias_V"] for s in cal.slender_curve])
    phis = cal.phi_of_Iesc(Is, cal.n0, cal.Te0_K, body="slender")
    assert np.all(np.diff(phis) > 0)
    assert np.allclose(phis, biases, rtol=0.02)

    # Settled floats at the 200 V and 350 V full-gun slender currents exceed 800 ns snapshots
    assert cal.phi_pred_slender_gun[0] == pytest.approx(11.4, abs=0.4)
    assert cal.phi_pred_slender_gun[1] == pytest.approx(38.1, abs=0.8)


def test_case_body_recognizes_slender_orbit_cases():
    csvs = sorted((M.REPO / "orbit_sims" / "validation_cases" / "slender_can")
                  .glob("*/results/station_keeping.csv"))
    assert len(csvs) == 8
    for p in csvs:
        assert M.case_body(p) == "slender"
