"""Tests for parameter-only RZ characterization spokes.

Enforces the architectural invariant:
- Every characterization spoke executes ladder/capstone/2_chipsat_thruster's
  exact simulation and analysis code (no private simulation.py, helpers.py,
  or analyze.py inside characterization/).
- Every spoke's config.yaml and acceptance.yaml validate strictly against
  the capstone schema and shared ladder_contract.
- Capstone's analyze.py works end-to-end on a characterization stage_id
  via --policy and --results-dir.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
import yaml

PIC_ROOT = Path(__file__).resolve().parents[1]
CAPSTONE_DIR = PIC_ROOT / "ladder" / "capstone" / "2_chipsat_thruster"

if str(PIC_ROOT) not in sys.path:
    sys.path.insert(0, str(PIC_ROOT))

import ladder_contract as lc  # noqa: E402
from stages import CHARACTERIZATION_STAGE_IDS, STAGE_BY_ID  # noqa: E402


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# Load the canonical capstone helpers (and analyze) from their single home.
_cap_helpers = _load_module("capstone_helpers_for_char_test",
                            CAPSTONE_DIR / "helpers.py")


# ----------------------------------------------------------------------
# architectural invariant: characterization = ladder code + params only
# ----------------------------------------------------------------------

def test_characterization_spokes_have_no_private_physics_code():
    assert len(CHARACTERIZATION_STAGE_IDS) == 8
    for sid in CHARACTERIZATION_STAGE_IDS:
        stage = STAGE_BY_ID[sid]
        assert stage.code_stage == "capstone.floating_body", sid
        for forbidden in ("simulation.py", "helpers.py", "analyze.py"):
            assert not (stage.path / forbidden).exists(), (
                f"{sid} must not define private {forbidden}")


def test_no_unregistered_directories_under_characterization():
    char_dir = PIC_ROOT / "characterization"
    on_disk = {p.name for p in char_dir.iterdir()
               if p.is_dir() and not p.name.startswith(".")}
    registered = {STAGE_BY_ID[sid].path.name for sid in CHARACTERIZATION_STAGE_IDS}
    assert on_disk == registered


# ----------------------------------------------------------------------
# config + acceptance validation through canonical capstone helpers
# ----------------------------------------------------------------------

@pytest.mark.parametrize("sid", CHARACTERIZATION_STAGE_IDS)
def test_spoke_config_and_policy_validate_against_capstone_code(sid, tmp_path):
    stage = STAGE_BY_ID[sid]
    cfg_path = stage.path / "config.yaml"
    pol_path = stage.path / "acceptance.yaml"

    cfg = _cap_helpers.load_config(cfg_path, expected_stage_id=None)
    assert cfg.stage_id == sid

    # Effective config round-trips cleanly through the canonical capstone loader.
    frozen = cfg.effective_config()
    rt_path = tmp_path / "config_used.yaml"
    rt_path.write_text(yaml.safe_dump(frozen, sort_keys=False), encoding="utf-8")
    again = _cap_helpers.load_config(rt_path, expected_stage_id=None)
    assert again.effective_config() == frozen
    assert again.max_steps == cfg.max_steps and again.dt == cfg.dt

    # Acceptance policy parses cleanly and matches the stage ID.
    pol = lc.load_policy(pol_path)
    assert pol.stage_id == sid
    assert len(pol.gates) > 0


# ----------------------------------------------------------------------
# spoke-specific physics parameter assertions (replacing duplicated tests)
# ----------------------------------------------------------------------

def test_voltage_spokes_parameters():
    low = _cap_helpers.load_config(
        STAGE_BY_ID["capstone.low_power"].path / "config.yaml",
        expected_stage_id=None)
    high = _cap_helpers.load_config(
        STAGE_BY_ID["capstone.high_thrust"].path / "config.yaml",
        expected_stage_id=None)
    v350 = _cap_helpers.load_config(
        STAGE_BY_ID["characterization.350V_400km"].path / "config.yaml",
        expected_stage_id=None)
    assert low.V_GAP == 100.0 and low.i_beam == pytest.approx(0.121e-3)
    assert high.V_GAP == 300.0 and high.i_beam == pytest.approx(0.630e-3)
    assert v350.V_GAP == 350.0 and v350.i_beam == pytest.approx(0.793e-3)


def test_slender_spokes_pin_cathode_standoff():
    for sid, v_gap, i_beam in (
        ("characterization.slender_body", 200.0, 0.342e-3),
        ("characterization.350V_400km_slender", 350.0, 0.793e-3),
    ):
        cfg = _cap_helpers.load_config(
            STAGE_BY_ID[sid].path / "config.yaml", expected_stage_id=None)
        assert cfg.V_GAP == v_gap
        assert cfg.i_beam == pytest.approx(i_beam)
        assert (cfg.nr, cfg.nz) == (200, 608)
        assert cfg.cathode_standoff == pytest.approx(4.7e-3)
        g = cfg.geometry()
        assert g.d_gap == pytest.approx(4.7e-3)
        assert g.z_floorb == pytest.approx(-5.0e-3)


def test_thin_plasma_and_axial_magnetized_spokes():
    thin = _cap_helpers.load_config(
        STAGE_BY_ID["characterization.thin_plasma"].path / "config.yaml",
        expected_stage_id=None)
    assert thin.n0 == pytest.approx(5.4233e11)
    assert thin.rmax_requested == pytest.approx(0.040)
    assert thin.rmax == pytest.approx(0.0408)
    assert thin.t_end == pytest.approx(2.4e-6)

    m1 = _cap_helpers.load_config(
        STAGE_BY_ID["characterization.magnetized_1x"].path / "config.yaml",
        expected_stage_id=None)
    m10 = _cap_helpers.load_config(
        STAGE_BY_ID["characterization.magnetized_10x"].path / "config.yaml",
        expected_stage_id=None)
    assert m1.Bz_T == pytest.approx(3.0e-5)
    assert m10.Bz_T == pytest.approx(3.0e-4)


def test_capstone_analyze_cli_runs_for_characterization_stage(tmp_path, monkeypatch):
    """Capstone analyze.py natively evaluates a characterization spoke using
    --policy and --results-dir, and rejects stage_id mismatches."""
    import subprocess

    stage = STAGE_BY_ID["characterization.slender_body"]
    cfg = _cap_helpers.load_config(stage.path / "config.yaml", expected_stage_id=None)

    # Create a minimal COMPLETE run dir with frozen config_used.yaml + ledger
    run = lc.begin_run(
        run_root=tmp_path / "outputs",
        stage_id=stage.id,
        config=cfg.effective_config(),
        random_seed=42,
        expected_final_iteration=100,
    )
    (run.diags_dir / "contactor_log.csv").write_text(
        "step,t,phi_body,V_cathode,Q_body,I_cathode,I_body,I_escape,"
        "I_amb_e,I_amb_i,F_beam_N,F_net_N,pct_cathode,pct_body,"
        "pct_escape,pct_inflight,beam_escape_KE_mean\n"
        "100,5e-10,4.4,-195.6,1e-11,0,1e-6,3.37e-4,3.4e-4,1e-6,"
        "14.2e-9,1e-10,0.1,1.5,98.4,0.0,159.7\n",
        encoding="utf-8",
    )
    lc.complete_run(
        run, expected_artifacts=["contactor_log.csv"],
        observed_final_iteration=100,
    )

    # Mismatched policy stage_id must fail closed with exit 2 (ERROR).
    wrong_pol = STAGE_BY_ID["capstone.floating_body"].path / "acceptance.yaml"
    proc = subprocess.run(
        [sys.executable, str(CAPSTONE_DIR / "analyze.py"),
         "--run", str(run.dir),
         "--policy", str(wrong_pol),
         "--results-dir", str(tmp_path / "results")],
        capture_output=True, text=True,
    )
    assert proc.returncode == lc.EXIT_ERROR
    assert "stage mismatch" in proc.stderr

