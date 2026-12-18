"""Analysis math and gate wiring on synthetic data (no WarpX/openPMD)."""

import io
from pathlib import Path

import numpy as np
import pytest

import analyze
import ladder_contract as lc
from helpers import scenario_names

STAGE_DIR = Path(__file__).resolve().parents[1]
POLICY = STAGE_DIR / "acceptance.yaml"
NAMES = scenario_names(STAGE_DIR / "config.yaml")

GOOD = dict(steady=1.0, eta=0.98, escape_fraction=0.99,
            emitted_over_commanded=1.0, launch_energy_error_over_V=0.002,
            exhaust_energy_error_over_drop=0.005, beam_ledger_error=0.001,
            f_net_over_f_beam=0.1)


def _ledger(rows):
    text = "step,t,I_escape\n" + "\n".join(
        f"{s},{t:.6e},{i:.6e}" for s, t, i in rows)
    return np.atleast_1d(np.genfromtxt(io.StringIO(text), delimiter=",",
                                       names=True))


def _verdict(scenario=None, **over):
    metrics = {}
    for n in NAMES:
        vals = dict(GOOD, **(over if n == scenario else {}))
        for k, v in vals.items():
            metrics[f"{n}__{k}"] = lc.Metric.measure(f"{n}__{k}", v, "-")
    return lc.evaluate_gates(metrics, lc.load_policy(POLICY))


def test_tail_mean_uses_only_the_steady_stretch_and_skips_nan():
    rows = [(k, k * 1e-9, 1.0 if k <= 50 else 3.0) for k in range(1, 101)]
    rows[-1] = (100, 100e-9, float("nan"))
    assert analyze.tail_mean(_ledger(rows), "I_escape", 40e-9) == pytest.approx(3.0)


def test_csv_charge_handles_a_short_last_window():
    dt, current = 5.0e-12, 3.4e-4
    d = _ledger([(s, s * dt, current) for s in (100, 200, 300, 360)])
    assert analyze.csv_charge(d, "I_escape", dt) == pytest.approx(
        current * 360 * dt, rel=1e-12)


def test_good_cohort_passes():
    v = _verdict()
    assert v.status == lc.V_PASS, v.detail


@pytest.mark.parametrize("scenario", NAMES)
@pytest.mark.parametrize("bad", [
    dict(steady=0.0), dict(emitted_over_commanded=0.9),
    dict(launch_energy_error_over_V=0.05),
    dict(exhaust_energy_error_over_drop=0.1), dict(beam_ledger_error=0.1),
    dict(f_net_over_f_beam=2.0),
])
def test_an_unusable_run_fails_in_every_scenario(scenario, bad):
    assert _verdict(scenario, **bad).status == lc.V_FAIL


@pytest.mark.parametrize("bad", [dict(eta=0.80), dict(escape_fraction=0.80)])
def test_claims_are_required_except_at_the_peak(bad):
    assert _verdict("chipsat", **bad).status == lc.V_FAIL
    assert _verdict("winged_median", **bad).status == lc.V_FAIL
    assert _verdict("winged_peak", **bad).status == lc.V_PASS


def test_nan_is_an_error_not_a_pass():
    v = _verdict("chipsat", eta=float("nan"))
    assert v.status == lc.V_ERROR and v.exit_code == 2


def test_every_gate_names_a_metric_the_analysis_emits():
    src = (STAGE_DIR / "analyze.py").read_text()
    for g in lc.load_policy(POLICY).gates:
        scn, _, key = g.metric_id.partition("__")
        assert scn in NAMES and f'"{key}": (' in src, g.metric_id
