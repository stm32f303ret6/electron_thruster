"""Tests for pic_sims/collection_model/ (closed-cylinder deck + parameter-only studies)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

PIC_ROOT = Path(__file__).resolve().parents[1]
DECK_DIR = PIC_ROOT / "collection_model" / "fixed_bias_can"

if str(PIC_ROOT) not in sys.path:
    sys.path.insert(0, str(PIC_ROOT))

import ladder_contract as lc  # noqa: E402
from stages import COLLECTION_STAGE_IDS, STAGE_BY_ID  # noqa: E402


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_deck_helpers = _load_module("collection_fixed_bias_helpers_for_test",
                             DECK_DIR / "helpers.py")


def test_collection_model_layout_and_parameter_only_invariant():
    assert COLLECTION_STAGE_IDS == (
        "collection.fixed_bias_can",
        "collection.ion_mass_equivalence",
        "collection.slender_curve",
        "collection.can_10x90_curve",
        "collection.can_15x90_curve",
        "collection.can_20x120_curve",
        "collection.slender_450km_day_curve",
        "collection.slender_450km_night_curve",
    )
    deck = STAGE_BY_ID["collection.fixed_bias_can"]
    assert deck.code_stage is None

    for sid in ("collection.ion_mass_equivalence", "collection.slender_curve",
                "collection.can_10x90_curve",
                "collection.can_15x90_curve", "collection.can_20x120_curve",
                "collection.slender_450km_day_curve",
                "collection.slender_450km_night_curve"):
        stage = STAGE_BY_ID[sid]
        assert stage.code_stage == "collection.fixed_bias_can", sid
        for forbidden in ("simulation.py", "helpers.py", "analyze.py"):
            assert not (stage.path / forbidden).exists(), (
                f"{sid} must not define private {forbidden}")

    on_disk = {p.name for p in (PIC_ROOT / "collection_model").iterdir()
               if p.is_dir() and not p.name.startswith(".")}
    registered = {STAGE_BY_ID[sid].path.name for sid in COLLECTION_STAGE_IDS}
    assert on_disk == registered


def test_ion_mass_equivalence_scenarios_validate():
    stage = STAGE_BY_ID["collection.ion_mass_equivalence"]
    pol = lc.load_policy(stage.path / "acceptance.yaml")
    assert pol.stage_id == stage.id
    assert pol.evidence_kind == "numerical_equivalence"

    masses = {}
    study_hashes = set()
    for scn in stage.scenarios:
        cfg = _deck_helpers.load_config(
            stage.path / "config.yaml", scenario=scn, expected_stage_id=None)
        assert cfg.stage_id == stage.id
        assert cfg.bias == pytest.approx(14.0)
        assert cfg.supply_S_law <= 0.52
        masses[scn] = cfg.ion_mass_me
        study_hashes.add(lc.config_sha256(cfg.study_config()))
    assert masses == {"m25": 25.0, "m100": 100.0, "m400": 400.0}
    assert len(study_hashes) == 1

    joint_v = json.loads(
        (stage.path / "reference_results" / "joint_d0306b04" / "verdict.json").read_text())
    assert joint_v["status"] == lc.V_PASS


def test_slender_curve_scenarios_and_committed_evidence():
    stage = STAGE_BY_ID["collection.slender_curve"]
    pol = lc.load_policy(stage.path / "acceptance.yaml")
    assert pol.stage_id == stage.id

    biases = {}
    for scn in stage.scenarios:
        cfg = _deck_helpers.load_config(
            stage.path / "config.yaml", scenario=scn, expected_stage_id=None)
        assert cfg.stage_id == stage.id
        assert cfg.ion_mass_me == pytest.approx(25.0)
        assert cfg.supply_S_law <= 0.52
        biases[scn] = cfg.bias
    assert biases == {"4p4V": 4.4, "14V": 14.0, "40V": 40.0}

    ref_root = stage.path / "reference_results"
    verdicts = sorted(ref_root.glob("*/verdict.json"))
    assert len(verdicts) == 3
    for vp in verdicts:
        assert json.loads(vp.read_text())["status"] == lc.V_PASS


@pytest.mark.parametrize("sid,exp_r,exp_h", [
    ("collection.can_10x90_curve", 5.0e-3, 45.0e-3),
    ("collection.can_15x90_curve", 7.5e-3, 45.0e-3),
    ("collection.can_20x120_curve", 10.0e-3, 60.0e-3),
])
def test_scaled_can_curve_scenarios_validate(sid, exp_r, exp_h):
    stage = STAGE_BY_ID[sid]
    pol = lc.load_policy(stage.path / "acceptance.yaml")
    assert pol.stage_id == stage.id
    assert pol.evidence_kind == "calibration_curve"

    biases = {}
    for scn in stage.scenarios:
        cfg = _deck_helpers.load_config(
            stage.path / "config.yaml", scenario=scn, expected_stage_id=None)
        assert cfg.stage_id == stage.id
        assert cfg.body_radius == pytest.approx(exp_r)
        assert cfg.body_half_length == pytest.approx(exp_h)
        assert cfg.ion_mass_me == pytest.approx(25.0)
        biases[scn] = cfg.bias
    assert biases == {"4p4V": 4.4, "14V": 14.0, "40V": 40.0}


@pytest.mark.parametrize("sid,exp_n0,exp_te,exp_ti", [
    ("collection.slender_450km_day_curve", 1.433e12, 1678.0, 1289.0),
    ("collection.slender_450km_night_curve", 5.918e11, 1220.0, 1086.0),
])
def test_slender_450km_plasma_curves_validate(sid, exp_n0, exp_te, exp_ti):
    stage = STAGE_BY_ID[sid]
    pol = lc.load_policy(stage.path / "acceptance.yaml")
    assert pol.stage_id == stage.id
    assert pol.evidence_kind == "calibration_curve"

    biases = {}
    for scn in stage.scenarios:
        cfg = _deck_helpers.load_config(
            stage.path / "config.yaml", scenario=scn, expected_stage_id=None)
        assert cfg.stage_id == stage.id
        assert cfg.body_radius == pytest.approx(5.0e-3)
        assert cfg.body_half_length == pytest.approx(15.25e-3)
        assert cfg.n0 == pytest.approx(exp_n0)
        assert cfg.Te_K == pytest.approx(exp_te)
        assert cfg.Ti_K == pytest.approx(exp_ti)
        assert cfg.ion_mass_me == pytest.approx(25.0)
        assert cfg.cell == pytest.approx(0.5e-3)
        assert cfg.supply_S_law <= 0.52
        assert cfg.nu_ee == pytest.approx(1.0e6, rel=0.01)
        biases[scn] = cfg.bias
    assert biases == {"4p4V": 4.4, "14V": 14.0, "40V": 40.0}

    if sid == "collection.slender_450km_day_curve":
        joint_v = json.loads(
            (stage.path / "reference_results" / "joint_b1371582" / "verdict.json").read_text())
        assert joint_v["status"] == lc.V_PASS
    elif sid == "collection.slender_450km_night_curve":
        joint_v = json.loads(
            (stage.path / "reference_results" / "joint_3c9ad96d" / "verdict.json").read_text())
        assert joint_v["status"] == lc.V_PASS



