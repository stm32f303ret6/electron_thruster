"""Unit tests for orbit_sims: axial-only drag model, strict config, and geometry-grouped cases."""

import math
import sys
from pathlib import Path

import pytest
import yaml

ORBIT_ROOT = Path(__file__).resolve().parents[1]
if str(ORBIT_ROOT) not in sys.path:
    sys.path.insert(0, str(ORBIT_ROOT))

import config as config_mod  # noqa: E402
import held  # noqa: E402
import spacecraft as sc_mod  # noqa: E402

CASES_DIR = ORBIT_ROOT / "validation_cases"


def test_axial_drag_includes_ram_cap_and_grazing_wall():
    craft = sc_mod.from_dims(
        radius_m=0.005, height_m=0.030, mass_kg=0.010,
        cd=2.2, cr=1.2, altitude_km=450.0, sigma_t=0.9,
    )
    ram = math.pi * 0.005 ** 2
    lateral = 2.0 * math.pi * 0.005 * 0.030
    cd_side = sc_mod.grazing_cd(0.9, 1000.0, 16.0, 450.0)
    assert craft.ram_area_m2 == pytest.approx(ram)
    assert craft.lateral_area_m2 == pytest.approx(lateral)
    assert craft.reference_area_m2 == pytest.approx(ram + (cd_side / 2.2) * lateral)
    assert craft.reference_area_m2 > 1.3 * ram
    assert craft.meta["orientation"] == "axial"


def test_config_rejects_lateral_or_rotation_key(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text(yaml.safe_dump({
        "spacecraft": {
            "mass_kg": 0.010,
            "cylinder_radius_m": 0.005,
            "cylinder_height_m": 0.030,
            "rotation": "lateral",
        }
    }))
    with pytest.raises(SystemExit):
        config_mod.load(p)


def check_slender(cfg):
    assert cfg.orbit.inclination_deg == pytest.approx(0.5)
    assert cfg.spacecraft.cylinder_radius_m == pytest.approx(0.005)
    assert cfg.spacecraft.cylinder_height_m == pytest.approx(0.030)
    assert cfg.spacecraft.wing_span_m == 0.0
    assert cfg.spacecraft.mass_kg == pytest.approx(0.010)
    assert cfg.spacecraft.cd == pytest.approx(2.2)
    assert sc_mod.build(cfg).ram_area_m2 == pytest.approx(math.pi * 0.005 ** 2)


def test_each_held_orbit_is_stored_once():
    """2019 and 2024 at four altitudes; the other years of 1986-2025 come from solar_cycle_runs.py."""
    for d in CASES_DIR.iterdir():
        if d.is_dir() and d.name != "held":
            assert not [p.name for p in d.iterdir() if "station_keeping" in p.name], d.name
    for alt in (400, 450, 500, 550):
        for year in (2019, 2024):
            name = f"{alt}km_station_keeping_{year}"
            cfg = config_mod.load(CASES_DIR / "held" / name / "inputs" / "config.yaml")
            check_slender(cfg)
            assert cfg.mission.thruster == "cancel"
            assert cfg.orbit.initial_altitude_km == alt
            assert str(cfg.mission.start_utc).startswith(str(year))


def test_free_fall_cases_per_craft():
    grid = {"slender_can": (400, 450, 500, 550), "can_10x30_winged": (400, 450, 500, 550),
            "can_10x90_winged": (450,), "can_20x120_winged": (450, 500)}
    assert sorted(p.name for p in CASES_DIR.iterdir() if p.is_dir()) == sorted([*grid, "held"])
    for craft, alts in grid.items():
        names = {p.name for p in (CASES_DIR / craft).iterdir() if p.is_dir()}
        assert names == {f"{alt}km_free_fall_{y}" for alt in alts for y in (2019, 2024)}, craft
        for name in names:
            cfg = config_mod.load(CASES_DIR / craft / name / "inputs" / "config.yaml")
            assert cfg.mission.thruster == "off"
            if craft == "slender_can":
                check_slender(cfg)
            else:
                assert cfg.spacecraft.wing_span_m > 0.0
                built = sc_mod.build(cfg)
                assert built.reference_area_m2 > built.ram_area_m2


def test_held_drag_scales_with_the_craft():
    """Ratios measured between separate held runs of each can at 450 km in 2024."""
    assert held.drag_ratio(450, 2024, "slender_can") == 1.0
    for craft, measured in (("can_10x30_winged", 2.71352), ("can_10x90_winged", 5.25447),
                            ("can_20x120_winged", 13.82725)):
        assert held.drag_ratio(450, 2024, craft) == pytest.approx(measured, rel=2e-4)


def test_winged_midwing_drag():
    craft = sc_mod.from_dims(
        radius_m=0.0075, height_m=0.090, mass_kg=0.0328,
        cd=2.2, cr=1.2, altitude_km=500.0, sigma_t=0.9,
        wing_span_m=0.040, wing_chord_m=0.080, wing_thickness_m=0.00045,
    )
    ram = math.pi * 0.0075 ** 2 + 0.040 * 0.00045
    par = 2.0 * math.pi * 0.0075 * 0.090 + 2.0 * 0.040 * 0.080
    cd_side = sc_mod.grazing_cd(0.9, 1000.0, 16.0, 500.0)
    assert craft.ram_area_m2 == pytest.approx(ram)
    assert craft.lateral_area_m2 == pytest.approx(par)
    assert craft.reference_area_m2 == pytest.approx(ram + (cd_side / 2.2) * par)
    assert craft.meta["shape"] == "winged_cylinder"
