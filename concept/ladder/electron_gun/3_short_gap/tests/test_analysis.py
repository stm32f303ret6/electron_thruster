"""Analysis math and gate wiring on synthetic cohorts (no WarpX/openPMD)."""

from pathlib import Path

import numpy as np
import pytest
from scipy import constants as scc

import analyze
import ladder_contract as lc
from helpers import scenario_names

STAGE_DIR = Path(__file__).resolve().parents[1]
POLICY = STAGE_DIR / "acceptance.yaml"
ORDER = scenario_names(STAGE_DIR / "config.yaml")


def _meas(coll, anode=0.0, cathode=0.0, ke_err=0.0, closure=0.0):
    return {"frac": {"collector": coll, "anode": anode, "cathode": cathode,
                     "radial": 0.0},
            "ke_err": ke_err, "ke_expect": 29.0, "closure": closure}


def _verdict(a, b, c):
    metrics = analyze.build_metrics(ORDER, {}, dict(zip(ORDER, (a, b, c))))
    return lc.evaluate_gates(metrics, lc.load_policy(POLICY))


def test_ke_eV_roundtrip():
    p = np.sqrt(2 * scc.m_e * 99.0 * scc.e)
    assert analyze.ke_eV(np.array([0.0]), np.array([0.0]),
                         np.array([p]))[0] == pytest.approx(99.0, rel=1e-4)


def test_full_transmission_passes():
    v = _verdict(_meas(1.0), _meas(1.0), _meas(1.0))
    assert v.status == lc.V_PASS, v.detail


@pytest.mark.parametrize("bad", [
    dict(coll=0.95, anode=0.05),          # beam lands on the lid
    dict(coll=0.98, cathode=0.02),        # space charge sends it back
    dict(coll=1.0, ke_err=2.0),
    dict(coll=1.0, closure=0.5),
])
def test_a_defect_at_either_voltage_fails(bad):
    assert _verdict(_meas(**bad), _meas(1.0), _meas(1.0)).status == lc.V_FAIL
    assert _verdict(_meas(1.0), _meas(**bad), _meas(1.0)).status == lc.V_FAIL


def test_voltage_dependent_transmission_fails():
    # both pass the 96 % floor, but 3 points apart: not flat in voltage
    assert _verdict(_meas(0.965), _meas(0.995), _meas(1.0)).status == lc.V_FAIL


def test_headroom_point_is_reported_not_required():
    v = _verdict(_meas(1.0), _meas(1.0), _meas(0.60, cathode=0.28))
    assert v.status == lc.V_PASS
    assert {g.id for g in v.gates if g.status == lc.GATE_FAIL} == {
        "C_headroom_collector_transmits", "C_headroom_no_space_charge_return"}


def test_nonfinite_metric_is_an_error():
    v = _verdict(_meas(float("nan")), _meas(1.0), _meas(1.0))
    assert v.status == lc.V_ERROR and v.exit_code == 2
