"""Config parsing, supply bookkeeping and run-length rules (no WarpX)."""

import math
from dataclasses import replace
from pathlib import Path

import pytest
from scipy import constants as scc

from helpers import (ConfigError, cylinder_area, injecting_area, law_current,
                     load_config, thermal_flux)

STAGE_DIR = Path(__file__).resolve().parents[1]
CONFIGS = sorted((STAGE_DIR / "configs").glob("*.yaml"))


@pytest.mark.parametrize("path", CONFIGS + [STAGE_DIR / "config.yaml"], ids=lambda p: p.stem)
def test_every_shipped_config_loads_and_is_supply_sized(path):
    cfg = load_config(path)
    assert cfg.n_r % 8 == 0 and cfg.n_z % 8 == 0
    assert cfg.supply_S_law <= 0.52          # sized for S ~ 0.5 by the 800 ns law
    assert cfg.max_steps % cfg.field_period == 0
    assert cfg.field_period % cfg.ledger_period == 0
    assert cfg.t_end >= cfg.t_end_target - 1e-15
    assert cfg.t_end / cfg.t_cross >= cfg.ion_crossings - 1e-9


def test_thermal_flux_is_one_sided_maxwellian():
    g = thermal_flux(1.627e12, 1318.8, scc.m_e)
    assert g * scc.e == pytest.approx(1.470e-2, rel=2e-3)   # J_th [A/m^2]


def test_law_current_matches_plan_table():
    area = cylinder_area(5e-3, 15.25e-3)
    assert area == pytest.approx(11.15e-4, rel=1e-3)
    got = [law_current(1.627e12, 1318.8, area, V) * 1e3 for V in (4.4, 14, 25, 40)]
    assert got == pytest.approx([0.310, 0.858, 1.44, 2.18], rel=0.01)


def test_supply_margin_is_mirror_invariant():
    cfg = load_config(STAGE_DIR / "configs" / "mass_14V_m25.yaml")
    mir = replace(cfg, mirror=True)
    assert mir.inject_area == pytest.approx(cfg.inject_area / 2)
    assert mir.supply_S_law == pytest.approx(cfg.supply_S_law)
    assert injecting_area(0.08, 0.08, False) == pytest.approx(
        2 * math.pi * 0.08 * 0.16 + 2 * math.pi * 0.08 ** 2)


def test_planned_stage1_box_was_starved():
    # the original plan's big-body box (r_max 68 mm, z +-106 mm) and the law
    gamma = scc.e * thermal_flux(1.627e12, 1318.8, scc.m_e)
    cap = gamma * injecting_area(0.068, 0.106, False)
    assert cap * 1e3 == pytest.approx(1.76, rel=0.01)
    big = law_current(1.627e12, 1318.8, cylinder_area(18.69e-3, 57e-3), 40.0)
    assert big / cap > 15


def test_study_config_ignores_only_mass_mirror_and_length():
    a = load_config(STAGE_DIR / "configs" / "mass_14V_m400.yaml")
    b = load_config(STAGE_DIR / "configs" / "mass_14V_m25_mirror.yaml")
    assert a.study_config() == b.study_config()
    c = load_config(STAGE_DIR / "configs" / "mass_40V_m25_mirror.yaml")
    assert c.study_config() != b.study_config()


def test_validation_rejects_bad_grids(tmp_path):
    text = (STAGE_DIR / "configs" / "mass_14V_m25.yaml").read_text()
    bad = tmp_path / "bad.yaml"
    bad.write_text(text.replace("r_max: 80.0e-3", "r_max: 79.0e-3"))
    with pytest.raises(ConfigError, match="multiple"):
        load_config(bad)
    bad.write_text(text.replace("cell: 0.5e-3", "cell: 2.5e-3"))
    with pytest.raises(ConfigError, match="lambda_De"):
        load_config(bad)


def test_initial_fill_defaults_to_bulk_and_keeps_old_hashes():
    old = load_config(STAGE_DIR / "configs" / "mass_14V_m25_mirror.yaml")
    assert old.initial_fill == "bulk"
    assert "initial_fill" not in old.input_config()["numerics"]   # hash unchanged
    new = load_config(STAGE_DIR / "configs" / "start_14V_m25_mirror_empty.yaml")
    assert new.initial_fill == "empty"
    assert new.input_config()["numerics"]["initial_fill"] == "empty"
    # a start-up change is a different study: it must not join a bulk cohort
    assert new.study_config() != old.study_config()
    assert replace(new, initial_fill="bulk").study_config() == old.study_config()


def test_initial_fill_rejects_unknown_modes(tmp_path):
    text = (STAGE_DIR / "configs" / "start_14V_m25_mirror_empty.yaml").read_text()
    bad = tmp_path / "bad.yaml"
    bad.write_text(text.replace("initial_fill: empty", "initial_fill: half"))
    with pytest.raises(ConfigError, match="initial_fill"):
        load_config(bad)


def test_ee_collisions_default_off_and_rate_formula():
    from helpers import ee_collision_rate
    old = load_config(STAGE_DIR / "configs" / "start_14V_m25_mirror_empty.yaml")
    assert old.ee_coulomb_log is None and old.nu_ee == 0.0
    num = old.input_config()["numerics"]
    assert "ee_coulomb_log" not in num and "ee_ndt" not in num      # hash unchanged
    assert "nu_ee_thermal" not in old.effective_config()["derived"]
    # NRL nu_e for the capstone row at a physical lnL ~ 13: ~1.6e3 s^-1
    assert ee_collision_rate(1.627e12, 1318.8, 13.0) == pytest.approx(1.61e3, rel=0.02)
    on = replace(old, ee_coulomb_log=2430.0)
    assert on.nu_ee == pytest.approx(3.0e5, rel=0.02)
    assert on.input_config()["numerics"]["ee_coulomb_log"] == 2430.0
    assert on.study_config() != old.study_config()      # collisions are a different study
    on.validate()
    with pytest.raises(ConfigError, match="too coarse"):
        replace(old, ee_coulomb_log=1e7, ee_ndt=1000).validate()


def test_ee_correct_energy_default_off_and_needs_collisions():
    coll = load_config(STAGE_DIR / "configs" / "coll_14V_m25_mirror_empty_8x_nu1e6.yaml")
    assert coll.ee_correct_energy is False
    assert "ee_correct_energy" not in coll.input_config()["numerics"]   # hash unchanged
    on = replace(coll, ee_correct_energy=True)
    on.validate()
    assert on.input_config()["numerics"]["ee_correct_energy"] is True
    assert on.study_config() != coll.study_config()
    old = load_config(STAGE_DIR / "configs" / "start_14V_m25_mirror_empty.yaml")
    with pytest.raises(ConfigError, match="needs e-e collisions"):
        replace(old, ee_correct_energy=True).validate()
