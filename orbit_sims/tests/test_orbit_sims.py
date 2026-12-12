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


def test_slender_can_cases_cover_400_450_500_550_both_modes_and_epochs():
    geoms = sorted(p.name for p in CASES_DIR.iterdir() if p.is_dir())
    assert geoms == [
        "can_10x30_winged",
        "can_10x90_winged",
        "slender_can",
    ]

    slender_dir = CASES_DIR / "slender_can"
    expected = {
        f"{alt}km_{mode}_{year}"
        for alt in (400, 450, 500, 550)
        for mode in ("station_keeping", "free_fall")
        for year in ("2024", "2019")
    }
    actual = {p.name for p in slender_dir.iterdir() if p.is_dir()}
    assert actual == expected

    for name in sorted(actual):
        cfg_path = slender_dir / name / "inputs" / "config.yaml"
        cfg = config_mod.load(cfg_path)
        assert cfg.orbit.inclination_deg == pytest.approx(0.5)
        assert cfg.spacecraft.cylinder_radius_m == pytest.approx(0.005)
        assert cfg.spacecraft.cylinder_height_m == pytest.approx(0.030)
        assert cfg.spacecraft.wing_span_m == 0.0
        assert cfg.spacecraft.mass_kg == pytest.approx(0.010)
        assert cfg.spacecraft.cd == pytest.approx(2.2)
        if "free_fall" in name:
            assert cfg.mission.thruster == "off"
        else:
            assert cfg.mission.thruster == "cancel"
        craft = sc_mod.build(cfg)
        assert craft.ram_area_m2 == pytest.approx(math.pi * 0.005 ** 2)


def test_winged_midwing_drag_and_cases():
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

    expected = {
        "can_10x30_winged": {
            f"{alt}km_{mode}_{year}"
            for alt in (400, 450, 500, 550)
            for mode in ("station_keeping", "free_fall")
            for year in ("2024", "2019")
        },
        "can_10x90_winged": {  # 450 km only
            f"450km_{mode}_{year}"
            for mode in ("station_keeping", "free_fall")
            for year in ("2024", "2019")
        },
    }
    for geom, names in expected.items():
        gdir = CASES_DIR / geom
        actual = {p.name for p in gdir.iterdir() if p.is_dir()}
        assert actual == names, geom
        for name in sorted(actual):
            cfg = config_mod.load(gdir / name / "inputs" / "config.yaml")
            assert cfg.spacecraft.wing_span_m > 0.0
            assert cfg.spacecraft.wing_chord_m > 0.0
            assert cfg.spacecraft.wing_thickness_m > 0.0
            c = sc_mod.build(cfg)
            assert c.reference_area_m2 > c.ram_area_m2
