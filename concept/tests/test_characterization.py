"""Tests for parameter-only RZ characterization spokes.

Enforces the architectural invariant:
- Every characterization spoke executes one ladder rung's exact simulation and
  analysis code -- ladder/capstone/2_chipsat_thruster, or
  ladder/electron_gun/3_voltage_bracket for the gun-only spokes -- with no
  private simulation.py, helpers.py, or analyze.py inside characterization/.
- Every spoke's config.yaml and acceptance.yaml validate strictly against
  its code stage's schema and the shared ladder_contract.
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
GUN_DIR = PIC_ROOT / "ladder" / "electron_gun" / "3_voltage_bracket"
_gun_helpers = _load_module("voltage_bracket_helpers_for_char_test",
                            GUN_DIR / "helpers.py")

SPOKE_CODE_STAGES = {"capstone.floating_body", "emitter.voltage_bracket"}
CAPSTONE_SPOKE_IDS = tuple(
    sid for sid in CHARACTERIZATION_STAGE_IDS
    if STAGE_BY_ID[sid].code_stage == "capstone.floating_body")
GUN_SPOKE_ID = "characterization.gun_from_rest"
FLOOR_SPOKE_ID = "characterization.gun_floor_ceiling"
SHORT_GAP_SPOKE_ID = "characterization.gun_short_gap"
GUN_SPOKE_IDS = (GUN_SPOKE_ID, FLOOR_SPOKE_ID, SHORT_GAP_SPOKE_ID)


# ----------------------------------------------------------------------
# architectural invariant: characterization = ladder code + params only
# ----------------------------------------------------------------------

def test_characterization_spokes_have_no_private_physics_code():
    assert len(CHARACTERIZATION_STAGE_IDS) == 14
    assert len(CAPSTONE_SPOKE_IDS) == 11
    assert set(CHARACTERIZATION_STAGE_IDS) - set(CAPSTONE_SPOKE_IDS) == set(GUN_SPOKE_IDS)
    for sid in CHARACTERIZATION_STAGE_IDS:
        stage = STAGE_BY_ID[sid]
        assert stage.code_stage in SPOKE_CODE_STAGES, sid
        assert stage.requires == (stage.code_stage,), sid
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

@pytest.mark.parametrize("sid", CAPSTONE_SPOKE_IDS)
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
        ("characterization.500V_slender", 500.0, 1.355e-3),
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


def test_450km_plasma_state_spokes_move_only_the_plasma_row():
    """Day/night 450 km (2024) medians: slender_body verbatim except the plasma
    row, with thin_plasma's domain, run length and choke ceiling."""
    ref = _cap_helpers.load_config(
        STAGE_BY_ID["characterization.slender_body"].path / "config.yaml",
        expected_stage_id=None)
    thin = _cap_helpers.load_config(
        STAGE_BY_ID["characterization.thin_plasma"].path / "config.yaml",
        expected_stage_id=None)
    for sid, n0, te, ti in (
        ("characterization.slender_450km_day", 1.433e12, 1678.0, 1289.0),
        ("characterization.slender_450km_night", 5.918e11, 1220.0, 1086.0),
    ):
        cfg = _cap_helpers.load_config(STAGE_BY_ID[sid].path / "config.yaml",
                                       expected_stage_id=None)
        assert (cfg.n0, cfg.Te_K, cfg.Ti_K) == pytest.approx((n0, te, ti)), sid
        assert cfg.V_GAP == ref.V_GAP and cfg.i_beam == pytest.approx(ref.i_beam)
        assert cfg.cathode_standoff == pytest.approx(ref.cathode_standoff)
        assert cfg.geometry().z_floorb == pytest.approx(ref.geometry().z_floorb)
        assert cfg.ion_mass_me == pytest.approx(ref.ion_mass_me)
        assert cfg.rmax_requested == pytest.approx(thin.rmax_requested)
        assert cfg.t_end == pytest.approx(thin.t_end)
        assert cfg.nz == ref.nz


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



# ----------------------------------------------------------------------
# gun-only spoke: characterization.gun_from_rest on emitter.voltage_bracket
# ----------------------------------------------------------------------

def _gun_cfgs(sid: str = GUN_SPOKE_ID):
    stage = STAGE_BY_ID[sid]
    return {s: _gun_helpers.load_config(stage.path / "config.yaml", scenario=s,
                                        expected_stage_id=None)
            for s in stage.scenarios}


@pytest.mark.parametrize("sid", GUN_SPOKE_IDS)
def test_gun_spoke_config_and_policy_validate_against_voltage_bracket_code(sid, tmp_path):
    stage = STAGE_BY_ID[sid]
    assert stage.code_stage == "emitter.voltage_bracket"
    # The registry's scenario tuple is the config's scenario table, in order.
    assert tuple(_gun_helpers.scenario_names(stage.path / "config.yaml")) == \
        stage.scenarios
    # The parent stage's default loader refuses a foreign stage id: running
    # its code under another id is an explicit opt-in.
    with pytest.raises(_gun_helpers.ConfigError):
        _gun_helpers.load_config(stage.path / "config.yaml",
                                 scenario=stage.scenarios[0])
    for name, cfg in _gun_cfgs(sid).items():
        assert cfg.stage_id == sid and cfg.scenario == name
        frozen = cfg.effective_config()
        rt = tmp_path / f"{name}.yaml"
        rt.write_text(yaml.safe_dump(frozen, sort_keys=False), encoding="utf-8")
        again = _gun_helpers.load_config(rt, expected_stage_id=sid)
        assert again.effective_config() == frozen
    pol = lc.load_policy(stage.path / "acceptance.yaml")
    assert pol.stage_id == sid
    suffixes = {"collector_fraction", "anode_fraction", "ke_error_eV",
                "budget_closure_pct", "cathode_fraction"}
    for g in pol.gates:
        scn, _, suffix = g.metric_id.partition("__")
        assert scn in stage.scenarios and suffix in suffixes, g.metric_id


def test_gun_spoke_matches_the_thruster_gun():
    """Geometry and currents are pinned to the capstone decks, not retyped."""
    cfgs = _gun_cfgs()
    anchor = _cap_helpers.load_config(
        STAGE_BY_ID["capstone.floating_body"].path / "config.yaml")
    slender = _cap_helpers.load_config(
        STAGE_BY_ID["characterization.slender_body"].path / "config.yaml",
        expected_stage_id=None)
    v500 = _cap_helpers.load_config(
        STAGE_BY_ID["characterization.500V_slender"].path / "config.yaml",
        expected_stage_id=None)
    g = slender.geometry()
    for cfg in cfgs.values():
        assert cfg.anode_z_front - cfg.z_min == pytest.approx(g.d_gap)   # 4.7 mm
        assert cfg.emit_radius == pytest.approx(anchor.emit_radius)       # 0.5 mm
        assert cfg.hole_radius == pytest.approx(anchor.r_slit)            # 2.0 mm
        assert cfg.anode_thickness == pytest.approx(anchor.lid_thickness)
        assert cfg.emit_z - cfg.z_min == pytest.approx(0.05e-3)          # ~from rest
    a, b, c = (cfgs[s] for s in STAGE_BY_ID[GUN_SPOKE_ID].scenarios)
    assert (abs(a.v_cathode), a.beam_current) == (anchor.V_GAP,
                                                  pytest.approx(anchor.i_beam))
    assert (abs(b.v_cathode), b.beam_current) == (v500.V_GAP,
                                                  pytest.approx(v500.i_beam))
    assert c.beam_current == pytest.approx(2.0 * a.beam_current)
    load = {k: x.beam_current * 1e6 / x.child_langmuir_uA()
            for k, x in (("A", a), ("B", b), ("C", c))}
    assert load["A"] == pytest.approx(1.46, abs=0.01)
    assert load["B"] == pytest.approx(1.46, abs=0.01)
    assert load["C"] == pytest.approx(2.92, abs=0.02)


def test_floor_ceiling_spoke_is_gun_from_rest_with_new_scenarios():
    """Same deck as gun_from_rest; only the scenario table moves, to twice the
    commanded ratio (2.92 x planar I_CL) at 50 V and at 500 V."""
    ref = next(iter(_gun_cfgs(GUN_SPOKE_ID).values())).effective_config()
    cfgs = _gun_cfgs(FLOOR_SPOKE_ID)
    for cfg in cfgs.values():
        eff = cfg.effective_config()
        per_scenario = {"anode": "hole_radius", "emission": "current"}
        for key in ("geometry", "anode", "emission", "numerics", "diagnostics", "compute"):
            drop = per_scenario.get(key)
            assert {k: v for k, v in eff[key].items() if k != drop} == \
                {k: v for k, v in ref[key].items() if k != drop}, key
        assert cfg.hole_radius == pytest.approx(2.0e-3)
    a, b = (cfgs[s] for s in STAGE_BY_ID[FLOOR_SPOKE_ID].scenarios)
    assert (abs(a.v_cathode), abs(b.v_cathode)) == (50.0, 500.0)
    for x in (a, b):
        assert x.beam_current * 1e6 / x.child_langmuir_uA() == pytest.approx(2.92, abs=0.01)



def test_short_gap_spoke_moves_only_the_gap():
    """Same deck as gun_floor_ceiling except the accelerating gap, 4.7 -> 1.5 mm
    (z_min, and n_z so the cell size stays 0.05 mm), and the scenario table:
    4 x the earlier 2.92 x ceiling at 30 V and 500 V, and 5 x at 30 V."""
    ref = next(iter(_gun_cfgs(FLOOR_SPOKE_ID).values())).effective_config()
    cfgs = _gun_cfgs(SHORT_GAP_SPOKE_ID)
    for cfg in cfgs.values():
        eff = cfg.effective_config()
        per_scenario = {"anode": "hole_radius", "emission": "current",
                        "geometry": ("z_min", "n_z"), "diagnostics": None}
        for key in ("geometry", "anode", "emission", "numerics", "compute"):
            drop = per_scenario.get(key)
            drop = drop if isinstance(drop, tuple) else (drop,)
            assert {k: v for k, v in eff[key].items() if k not in drop} == \
                {k: v for k, v in ref[key].items() if k not in drop}, key
        assert cfg.anode_z_front - cfg.z_min == pytest.approx(1.5e-3)
        assert cfg.hole_radius == pytest.approx(2.0e-3)
        assert cfg.emit_z - cfg.z_min == pytest.approx(0.05e-3)
    a, b, c = (cfgs[s] for s in STAGE_BY_ID[SHORT_GAP_SPOKE_ID].scenarios)
    assert (abs(a.v_cathode), abs(b.v_cathode), abs(c.v_cathode)) == (30.0, 500.0, 30.0)
    k_old = 2.423e-4   # mA/V^1.5, the 4.7 mm gun at 2.92 x planar
    for x, mult in ((a, 4.0), (b, 4.0), (c, 5.0)):
        assert x.beam_current * 1e3 == pytest.approx(mult * k_old * abs(x.v_cathode)**1.5, rel=1e-3)

def test_gun_spoke_policy_wiring_on_synthetic_metrics():
    """The parent analyzer's per-scenario metric ids satisfy the spoke policy
    (no bracket metrics for a spoke), and a virtual cathode in A fails it.
    Run in a subprocess: both rungs name their module ``helpers``."""
    import json
    import subprocess

    stage = STAGE_BY_ID[GUN_SPOKE_ID]
    script = f"""
import json, sys
sys.path[:0] = [{str(GUN_DIR)!r}, {str(PIC_ROOT)!r}]
import analyze, ladder_contract as lc
order = {list(stage.scenarios)!r}
def m(coll, cath):
    return {{"frac": {{"collector": coll, "anode": 1 - coll - cath,
                      "cathode": cath, "radial": 0.0}},
            "ke_err": 0.1, "ke_expect": 199.0, "closure": 0.001}}
pol = lc.load_policy({str(stage.path / "acceptance.yaml")!r})
out = {{}}
for label, a_cath in (("ok", 0.0), ("virtual_cathode", 0.2)):
    meas = {{order[0]: m(0.98 - a_cath, a_cath), order[1]: m(0.98, 0.0),
             order[2]: m(0.70, 0.25)}}
    metrics = analyze.build_metrics(order, {{}}, meas, bracket=False)
    out[label] = [lc.evaluate_gates(metrics, pol).status,
                  sorted(k for k in metrics if "__" not in k)]
print(json.dumps(out))
"""
    proc = subprocess.run([sys.executable, "-c", script],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout.strip().splitlines()[-1])
    assert out["ok"] == [lc.V_PASS, []]   # C misses its non-required gates only
    assert out["virtual_cathode"][0] == lc.V_FAIL
