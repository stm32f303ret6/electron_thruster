"""Config parsing, scenario selection and hashing for the 1.5 mm gun."""

import math
from pathlib import Path

import pytest
import yaml
from scipy import constants as scc

import ladder_contract as lc
from helpers import STAGE_ID, ConfigError, load_config, scenario_names

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
NAMES = ["A_30v_floor", "B_500v_ceiling", "C_30v_headroom"]
K_EMIT = 9.692e-4   # mA/V^1.5, the limit model/simple_model.py uses


def test_stage_id_and_scenarios():
    assert STAGE_ID == "emitter.short_gap"
    assert scenario_names(CONFIG) == NAMES


@pytest.mark.parametrize("name", [None, "Z_nope"])
def test_a_known_scenario_must_be_selected(name):
    with pytest.raises(ConfigError):
        load_config(CONFIG, scenario=name)


def test_gun_dimensions_and_currents():
    a, b, c = (load_config(CONFIG, scenario=n) for n in NAMES)
    for cfg in (a, b, c):
        assert cfg.anode_z_front - cfg.z_min == pytest.approx(1.5e-3)
        assert cfg.hole_radius == pytest.approx(2.0e-3)
        assert cfg.emit_radius == pytest.approx(0.5e-3)
        assert cfg.emit_z - cfg.z_min == pytest.approx(0.05e-3)   # close to rest
    for cfg, volts, factor in ((a, 30.0, 1.0), (b, 500.0, 1.0), (c, 30.0, 1.25)):
        assert cfg.v_cathode == -volts
        assert cfg.beam_current * 1e3 == pytest.approx(
            factor * K_EMIT * volts**1.5, rel=1e-3)


def test_geometry_matches_the_thruster():
    thruster = yaml.safe_load((CONFIG.parents[2] / "capstone" / "2_emission"
                               / "config.yaml").read_text())["geometry"]
    cfg = load_config(CONFIG, scenario=NAMES[0])
    assert cfg.anode_z_front - cfg.z_min == pytest.approx(thruster["cathode_standoff"])
    assert cfg.hole_radius == pytest.approx(thruster["r_slit"])
    assert cfg.emit_radius == pytest.approx(thruster["emit_radius"])
    assert cfg.anode_thickness == pytest.approx(thruster["lid_thickness"])


def test_study_hash_shared_and_effective_hash_distinct():
    cfgs = [load_config(CONFIG, scenario=n) for n in NAMES]
    assert len({lc.config_sha256(c.study_config()) for c in cfgs}) == 1
    assert len({lc.config_sha256(c.effective_config()) for c in cfgs}) == 3


def test_frozen_config_roundtrips(tmp_path):
    cfg = load_config(CONFIG, scenario=NAMES[1])
    p = tmp_path / "config_used.yaml"
    p.write_text(yaml.safe_dump(cfg.effective_config(), sort_keys=False))
    again = load_config(p)
    assert again.effective_config() == cfg.effective_config()
    assert again.v_cathode == -500.0 and again.study_config() is None
    with pytest.raises(ConfigError):
        load_config(p, scenario=NAMES[0])


def test_foreign_stage_id_rejected(tmp_path):
    raw = yaml.safe_load(CONFIG.read_text())
    raw["stage_id"] = "emitter.voltage_bracket"
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(raw, sort_keys=False))
    with pytest.raises(ConfigError):
        load_config(p, scenario=NAMES[0])


def test_time_step_resolves_the_fastest_beam():
    b = load_config(CONFIG, scenario=NAMES[1])
    v = math.sqrt(2.0 * scc.e * abs(b.v_cathode) / scc.m_e) + 4.0 * b.rms_velocity
    assert b.time_step * v / min(b.d_r, b.d_z) < 0.5
