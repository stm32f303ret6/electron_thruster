"""Config, geometry, thrust equation and stop rule of capstone.emission."""

import math
from pathlib import Path

import numpy as np
import pytest
import yaml

from helpers import (
    ConfigError, SteadyState, load_config, scenario_names, thrust_nN,
)

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
NAMES = ["chipsat", "winged_median", "winged_peak"]


def _mutated(tmp_path, mutate):
    raw = yaml.safe_load(CONFIG.read_text())
    mutate(raw)
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(raw, sort_keys=False))
    return p


# ---- scenarios -------------------------------------------------------

def test_scenarios_and_operating_points():
    assert scenario_names(CONFIG) == NAMES
    got = {n: load_config(CONFIG, n) for n in NAMES}
    assert [(c.V_GAP, round(c.i_beam * 1e3, 3), c.phi_body)
            for c in got.values()] == [
        (200.0, 0.342, 11.5), (261.0, 2.6, 64.0), (500.0, 10.8, 231.0)]
    assert [round(c.gun_load, 2) for c in got.values()] == [0.12, 0.64, 1.0]
    assert [round(c.f_ideal_nN, 1) for c in got.values()] == [15.8, 123.1, 597.3]


def test_scenario_must_be_picked_and_known():
    for name in (None, "nope"):
        with pytest.raises(ConfigError):
            load_config(CONFIG, name)


def test_frozen_config_roundtrips(tmp_path):
    cfg = load_config(CONFIG, "winged_peak")
    p = tmp_path / "config_used.yaml"
    p.write_text(yaml.safe_dump(cfg.effective_config(), sort_keys=False))
    again = load_config(p)
    assert again.effective_config() == cfg.effective_config()
    assert (again.dt, again.max_steps) == (cfg.dt, cfg.max_steps)
    with pytest.raises(ConfigError):
        load_config(p, "chipsat")


# ---- derived numbers -------------------------------------------------

def test_grid_is_shared_and_dt_follows_the_supply():
    for n in NAMES:
        cfg = load_config(CONFIG, n)
        assert (cfg.nr, cfg.nz) == (200, 608)
        assert cfg.cfl == pytest.approx(0.3, rel=1e-6)
        assert cfg.wpe * cfg.dt < 0.2
        assert cfg.max_steps % cfg.diag_period == 0
        # scrape dumps empty a GPU buffer: often, and always on a field dump
        assert cfg.diag_period % cfg.scrape_period == 0
        assert cfg.scrape_period < 1000


def test_launch_velocity_carries_the_launch_energy():
    cfg = load_config(CONFIG, "chipsat")
    assert 0.5 * 9.1093837e-31 * cfg.v_launch**2 / 1.602176634e-19 == \
        pytest.approx(cfg.launch_energy_eV)


def test_thrust_equation_matches_the_flight_model():
    # model/simple_model.py: F[nN] = 3.3721 * I[mA] * sqrt(V - phi)
    assert thrust_nN(1.0, 101.0, 1.0) == pytest.approx(33.721, rel=1e-4)


# ---- geometry --------------------------------------------------------

def test_short_gap_planes():
    g = load_config(CONFIG, "chipsat").geometry()
    assert g.d_gap == pytest.approx(1.5e-3)
    assert g.zlidb == pytest.approx(0.1e-3)
    assert g.zfloort == pytest.approx(-1.4e-3)
    assert g.z_emit == pytest.approx(-1.1e-3)


def test_regions_classify_and_are_disjoint():
    g = load_config(CONFIG, "chipsat").geometry()
    # cathode centre, lid, wall, raised floor annulus, bottom cap, sealed cavity
    r = np.array([0.0005, 0.003, 0.0048, 0.0030, 0.0005, 0.0005])
    z = np.array([-0.0015, 0.0003, -0.010, -0.0016, -0.0298, -0.015])
    m = g.regions(r, z)
    assert m["cathode"].tolist() == [True] + [False] * 5
    assert m["lid"].tolist() == [False, True] + [False] * 4
    assert m["wall"].tolist() == [False, False, True] + [False] * 3
    assert m["floor_ann"].tolist() == [False, False, False, True, True, False]


# ---- rejected configs ------------------------------------------------

@pytest.mark.parametrize("change", [
    lambda r: r["scenarios"][0].update(cathode_offset=200.0),
    lambda r: r["scenarios"][0].update(phi_body=250.0),
    lambda r: r["scenarios"][0].update(i_beam=4.0e-3),       # above the gun limit
    lambda r: r["scenarios"][0].update(launch_energy_eV=150.0),
    lambda r: r["scenarios"][0].update(bogus=1.0),
    lambda r: r["scenarios"].append(dict(r["scenarios"][0])),  # duplicate name
    lambda r: r["run"].update(t_end=2.0e-7),                 # no room to settle
    lambda r: r["geometry"].pop("cathode_standoff"),
    lambda r: r.update(probe={"enabled": True}),
    lambda r: r.update(stage_id="capstone.floating_body"),
])
def test_bad_configs_are_rejected(tmp_path, change):
    with pytest.raises(ConfigError):
        load_config(_mutated(tmp_path, change), "chipsat")


# ---- stop rule -------------------------------------------------------

def _feed(cfg, thrust, t_end=1.0e-6, win=5.0e-10):
    """Time at which the rule fires for thrust(t), or None."""
    rule = SteadyState(cfg)
    for k in range(1, int(round(t_end / win)) + 1):
        t = k * win
        f = thrust(t)
        if rule.add(t, f, f / 4.6e-5, win):
            return t
    return None


def test_flat_beam_stops_after_the_hold():
    cfg = load_config(CONFIG, "chipsat")
    t = _feed(cfg, lambda t: 15e-9 if t > cfg.t_on else 0.0)
    # one window to compare against, then four flat ones
    assert t == pytest.approx(cfg.t_on + 250e-9, abs=2e-9)


def test_drifting_beam_does_not_stop():
    cfg = load_config(CONFIG, "chipsat")
    assert _feed(cfg, lambda t: 15e-9 * (1.0 + 0.2 * t / 1e-6)) is None


def test_a_jump_restarts_the_hold():
    cfg = load_config(CONFIG, "chipsat")
    t_jump = cfg.t_on + 200e-9
    t = _feed(cfg, lambda t: 15e-9 if t < t_jump else 14e-9)
    assert t is not None and t > t_jump + cfg.steady_hold


def test_dead_beam_never_counts_as_steady():
    assert _feed(load_config(CONFIG, "chipsat"), lambda t: 0.0) is None
    assert math.isfinite(load_config(CONFIG, "chipsat").t_end)
