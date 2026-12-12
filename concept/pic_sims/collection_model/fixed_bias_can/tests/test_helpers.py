"""Unit tests for collection.fixed_bias_can helpers and policies (no WarpX)."""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from scipy import constants as scc

import ladder_contract as lc
from helpers import (
    ConfigError,
    STAGE_ID,
    cylinder_area,
    ee_collision_rate,
    injecting_area,
    law_current,
    load_config,
    thermal_flux,
)

STAGE_DIR = Path(__file__).resolve().parents[1]


def test_default_config_loads_and_is_supply_sized():
    cfg = load_config(STAGE_DIR / "config.yaml")
    assert cfg.stage_id == STAGE_ID
    assert cfg.n_r % 8 == 0 and cfg.n_z % 8 == 0
    assert cfg.supply_S_law <= 0.52
    assert cfg.max_steps % cfg.field_period == 0
    assert cfg.field_period % cfg.ledger_period == 0
    assert cfg.t_end >= cfg.t_end_target - 1e-15
    assert cfg.t_end / cfg.t_cross >= cfg.ion_crossings - 1e-9


def test_acceptance_policies_match_stage_id():
    for fname in ("acceptance.yaml", "acceptance_mass.yaml"):
        pol = lc.load_policy(STAGE_DIR / fname)
        assert pol.stage_id == STAGE_ID
        assert len(pol.gates) > 0


def test_thermal_flux_is_one_sided_maxwellian():
    g = thermal_flux(1.627e12, 1318.8, scc.m_e)
    assert g * scc.e == pytest.approx(1.470e-2, rel=2e-3)


def test_law_current_matches_slender_sizing_table():
    area = cylinder_area(5e-3, 15.25e-3)
    assert area == pytest.approx(11.15e-4, rel=1e-3)
    got = [law_current(1.627e12, 1318.8, area, V) * 1e3 for V in (4.4, 14, 25, 40)]
    assert got == pytest.approx([0.310, 0.858, 1.44, 2.18], rel=0.01)


def test_supply_margin_is_mirror_invariant():
    cfg = load_config(STAGE_DIR / "config.yaml")
    full = replace(cfg, mirror=False)
    assert cfg.inject_area == pytest.approx(full.inject_area / 2)
    assert cfg.supply_S_law == pytest.approx(full.supply_S_law)
    assert injecting_area(0.08, 0.08, False) == pytest.approx(
        2 * math.pi * 0.08 * 0.16 + 2 * math.pi * 0.08 ** 2)


def test_study_config_ignores_only_mass_mirror_and_length():
    a = load_config(STAGE_DIR / "config.yaml")
    b = replace(a, ion_mass_me=400.0, mirror=False, t_min=23e-6, ion_crossings=2.0)
    assert a.study_config() == b.study_config()
    c = replace(a, bias=40.0)
    assert c.study_config() != a.study_config()


def test_validation_rejects_bad_grids(tmp_path):
    text = (STAGE_DIR / "config.yaml").read_text()
    bad = tmp_path / "bad.yaml"
    bad.write_text(text.replace("r_max: 80.0e-3", "r_max: 79.0e-3"))
    with pytest.raises(ConfigError, match="multiple"):
        load_config(bad)
    bad.write_text(text.replace("cell: 0.5e-3", "cell: 2.5e-3"))
    with pytest.raises(ConfigError, match="lambda_De"):
        load_config(bad)


def test_initial_fill_and_optional_keys_preserve_hash_invariants(tmp_path):
    cfg = load_config(STAGE_DIR / "config.yaml")
    assert cfg.initial_fill == "empty"
    assert cfg.input_config()["numerics"]["initial_fill"] == "empty"

    bulk = replace(cfg, initial_fill="bulk", ee_coulomb_log=None, ee_correct_energy=False)
    bulk.validate()
    num = bulk.input_config()["numerics"]
    assert "initial_fill" not in num
    assert "ee_coulomb_log" not in num
    assert "ee_correct_energy" not in num
    assert "nu_ee_thermal" not in bulk.effective_config()["derived"]
    assert bulk.study_config() != cfg.study_config()

    bad = tmp_path / "bad_fill.yaml"
    bad.write_text((STAGE_DIR / "config.yaml").read_text().replace(
        "initial_fill: empty", "initial_fill: half"))
    with pytest.raises(ConfigError, match="initial_fill"):
        load_config(bad)


def test_ee_collisions_and_energy_correction_validation():
    cfg = load_config(STAGE_DIR / "config.yaml")
    assert ee_collision_rate(1.627e12, 1318.8, 13.0) == pytest.approx(1.61e3, rel=0.02)
    assert cfg.nu_ee == pytest.approx(1.0e6, rel=0.02)
    assert cfg.input_config()["numerics"]["ee_correct_energy"] is True
    with pytest.raises(ConfigError, match="too coarse"):
        replace(cfg, ee_coulomb_log=1e7, ee_ndt=1000).validate()
    with pytest.raises(ConfigError, match="needs e-e collisions"):
        replace(cfg, ee_coulomb_log=None, ee_correct_energy=True).validate()


def test_multi_scenario_study_resolution(tmp_path):
    base = yaml.safe_load((STAGE_DIR / "config.yaml").read_text())
    base["stage_id"] = "collection.test_study"
    base["scenarios"] = [
        {"name": "m25", "plasma": {"ion_mass_me": 25.0}},
        {"name": "m400", "plasma": {"ion_mass_me": 400.0}},
    ]
    p = tmp_path / "study.yaml"
    p.write_text(yaml.safe_dump(base, sort_keys=False))
    c25 = load_config(p, scenario="m25", expected_stage_id=None)
    c400 = load_config(p, scenario="m400", expected_stage_id=None)
    assert c25.ion_mass_me == 25.0 and c400.ion_mass_me == 400.0
    assert c25.scenario == "m25" and c400.scenario == "m400"
    with pytest.raises(ConfigError, match="requires --scenario"):
        load_config(p, expected_stage_id=None)


def test_committed_reference_result_passes():
    ref = (STAGE_DIR / "reference_results"
           / "20261122T220908Z_coll_14V_m25_mirror_empty_8x_nu1e6_ec_6002e179")
    verdict = json.loads((ref / "verdict.json").read_text())
    assert verdict["status"] == lc.V_PASS
    cfg = load_config(ref / "config_used.yaml", expected_stage_id=None)
    assert cfg.bias == pytest.approx(14.0)
    assert cfg.ion_mass_me == pytest.approx(25.0)
