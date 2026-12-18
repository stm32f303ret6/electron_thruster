#!/usr/bin/env python3
"""The literal stage registry: a visible, hand-maintained stage list.

Five groups share one contract and one runner:

- ``ladder``: the RZ concept-validation ladder -- self-contained rungs that
  validate each physics mechanism against theory in dependency order, up to the
  thruster's beam at a known body voltage (``capstone.emission``), all with the
  1.5 mm gun.  ``run_ladder.py`` runs this group by default.
- ``superseded``: the two old 4.7 mm rungs that ``emitter.short_gap`` and
  ``capstone.emission`` replace.  They and the ``characterization`` spokes stay
  until the new evidence is in (``model/simple_model.py`` and the paper figures
  still read them), then go.
- ``ladder_3d``: the 3D Cartesian transverse-field branch inside ``ladder/``
  (``1_boris_numerics`` -> ``2_transverse_thruster``).  Contains genuinely new
  3D physics (transverse B-field, prescribed lid beam, GPU Lorentz-force
  ledger), so it lives inside ``ladder/`` rather than ``characterization/``.
- ``characterization``: parameter-only thruster-characterization spokes off a
  ladder rung (voltage, geometry, plasma density, axial Bz off the RZ capstone;
  the gun emitting from rest off ``emitter.voltage_bracket``).  Every spoke
  sets ``code_stage`` to the ladder rung it executes, depends on that rung, and
  carries NO private simulation or analysis code -- only ``config.yaml``,
  ``acceptance.yaml``, ``README.md``, and curated ``reference_results/``.
- ``collection``: settled closed-cylinder current-collection calibration
  (``collection_model/``): ``fixed_bias_can`` owns the RZ closed-cylinder deck,
  and ``ion_mass_equivalence`` and ``slender_curve`` are parameter-only studies
  executing it verbatim via ``code_stage="collection.fixed_bias_can"``.

Keeping membership explicit (rather than globbing directories) means drift
becomes an error the tests catch, not a silent surprise.  ``run_ladder.py`` and
the repository tests read STAGES; nothing here imports a stage's WarpX code.

Stage ids are frozen once evidence is committed: every manifest and verdict
embeds them, so folders may move but ids never change.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PIC_ROOT = Path(__file__).resolve().parent
# Historical alias (pre-2026-08-11 layout put everything under
# validation_cases/); kept so older scripts fail loudly nowhere.
VALIDATION_ROOT = PIC_ROOT


@dataclass(frozen=True)
class Stage:
    id: str
    directory: Path
    requires: tuple[str, ...] = ()
    scenarios: tuple[str, ...] = ()     # empty means single-run stage
    group: str = "ladder"               # see the module docstring
    code_stage: str | None = None       # if set, executes that ladder stage's PIC/analysis code

    @property
    def path(self) -> Path:
        return PIC_ROOT / self.directory


STAGES: tuple[Stage, ...] = (
    # ---- RZ concept-validation ladder ----------------------------------
    Stage("emitter.negative_cathode",
          Path("ladder/electron_gun/1_negative_cathode")),
    Stage("emitter.holed_anode",
          Path("ladder/electron_gun/2_electron_gun"),
          requires=("emitter.negative_cathode",),
          scenarios=("A_low_current_small_hole",
                     "B_high_current_small_hole",
                     "C_high_current_big_hole")),
    Stage("emitter.short_gap",
          Path("ladder/electron_gun/3_short_gap"),
          requires=("emitter.holed_anode",),
          scenarios=("A_30v_floor",
                     "B_500v_ceiling",
                     "C_30v_headroom")),
    Stage("collector.thermal",
          Path("ladder/current_collection/1_thermal")),
    Stage("collector.biased_3v",
          Path("ladder/current_collection/2_biased_3v"),
          requires=("collector.thermal",)),
    Stage("collector.biased_10v",
          Path("ladder/current_collection/3_biased_10v"),
          requires=("collector.biased_3v",)),
    Stage("collector.floating",
          Path("ladder/current_collection/4_floating"),
          requires=("collector.thermal",)),
    Stage("capstone.two_node_laplace",
          Path("ladder/capstone/1_two_node_laplace")),
    Stage("capstone.emission",
          Path("ladder/capstone/2_emission"),
          requires=("emitter.short_gap", "collector.biased_10v",
                    "collector.floating", "capstone.two_node_laplace"),
          scenarios=("chipsat", "winged_median", "winged_peak")),

    # ---- superseded 4.7 mm rungs (removed once the new evidence is in) --
    Stage("emitter.voltage_bracket",
          Path("ladder/electron_gun/3_voltage_bracket"),
          requires=("emitter.holed_anode",),
          scenarios=("A_200v_anchor_drive",
                     "B_300v_ceiling_drive",
                     "C_ucurve_overperveance"),
          group="superseded"),
    Stage("capstone.floating_body",
          Path("ladder/capstone/2_chipsat_thruster"),
          requires=("emitter.holed_anode", "collector.biased_10v",
                    "collector.floating"),
          group="superseded"),

    # ---- 3D Cartesian transverse-field branch inside ladder/ -----------
    # New 3D physics (Cartesian grid, transverse Bx, prescribed lid exhaust,
    # GPU Lorentz-force ledger) lives inside ladder/, never characterization/.
    # Frozen stage ids are retained for committed manifest provenance.
    Stage("characterization.transverse_b_numerics",
          Path("ladder/magnetized_3d/1_boris_numerics"),
          requires=("capstone.emission",),
          scenarios=("gyro_1x", "gyro_10x", "exb_10x"),
          group="ladder_3d"),
    Stage("characterization.magnetized_transverse",
          Path("ladder/magnetized_3d/2_transverse_thruster"),
          requires=("capstone.emission",
                    "characterization.transverse_b_numerics"),
          scenarios=("b0_control", "transverse_1x", "transverse_10x"),
          group="ladder_3d"),

    # ---- parameter-only RZ characterization spokes ---------------------
    # Every spoke executes one ladder rung's exact code (the capstone, unless
    # noted) with only config.yaml and acceptance.yaml changed (zero new physics).
    Stage("capstone.high_thrust",
          Path("characterization/high_thrust"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("capstone.low_power",
          Path("characterization/low_power"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("characterization.slender_body",
          Path("characterization/slender_body"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("characterization.thin_plasma",
          Path("characterization/thin_plasma"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("characterization.magnetized_1x",
          Path("characterization/magnetized_1x"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("characterization.magnetized_10x",
          Path("characterization/magnetized_10x"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("characterization.350V_400km",
          Path("characterization/350V_400km"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("characterization.350V_400km_slender",
          Path("characterization/350V_400km_slender"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("characterization.500V_slender",
          Path("characterization/500V_slender"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("characterization.slender_450km_day",
          Path("characterization/slender_450km_day"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    Stage("characterization.slender_450km_night",
          Path("characterization/slender_450km_night"),
          requires=("capstone.floating_body",),
          group="characterization",
          code_stage="capstone.floating_body"),
    # Gun-only spoke: executes ladder/electron_gun/3_voltage_bracket's exact
    # code at the thruster gun's geometry, launching from rest.
    Stage("characterization.gun_from_rest",
          Path("characterization/gun_from_rest"),
          requires=("emitter.voltage_bracket",),
          scenarios=("A_200v_anchor_from_rest",
                     "B_500v_frontier_from_rest",
                     "C_200v_2x_headroom"),
          group="characterization",
          code_stage="emitter.voltage_bracket"),
    Stage("characterization.gun_floor_ceiling",
          Path("characterization/gun_floor_ceiling"),
          requires=("emitter.voltage_bracket",),
          scenarios=("A_50v_2x_floor_corner",
                     "B_500v_2x_ceiling_top"),
          group="characterization",
          code_stage="emitter.voltage_bracket"),
    Stage("characterization.gun_short_gap",
          Path("characterization/gun_short_gap"),
          requires=("emitter.voltage_bracket",),
          scenarios=("A_30v_4x_floor_corner",
                     "B_500v_4x_ceiling_top",
                     "C_30v_5x_headroom"),
          group="characterization",
          code_stage="emitter.voltage_bracket"),

    # ---- settled current-collection calibration (collection_model/) ----
    # Dedicated closed-cylinder deck (fixed_bias_can) + two parameter-only
    # studies (ion_mass_equivalence, slender_curve) executing it verbatim.
    Stage("collection.fixed_bias_can",
          Path("collection_model/fixed_bias_can"),
          requires=("collector.biased_10v",),
          group="collection"),
    Stage("collection.ion_mass_equivalence",
          Path("collection_model/ion_mass_equivalence"),
          requires=("collection.fixed_bias_can",),
          scenarios=("m25", "m100", "m400"),
          group="collection",
          code_stage="collection.fixed_bias_can"),
    Stage("collection.slender_curve",
          Path("collection_model/slender_curve"),
          requires=("collection.fixed_bias_can",
                    "collection.ion_mass_equivalence"),
          scenarios=("4p4V", "14V", "40V"),
          group="collection",
          code_stage="collection.fixed_bias_can"),
    Stage("collection.can_10x90_curve",
          Path("collection_model/can_10x90_curve"),
          requires=("collection.fixed_bias_can",
                    "collection.ion_mass_equivalence"),
          scenarios=("4p4V", "14V", "40V"),
          group="collection",
          code_stage="collection.fixed_bias_can"),
    Stage("collection.can_15x90_curve",
          Path("collection_model/can_15x90_curve"),
          requires=("collection.fixed_bias_can",
                    "collection.ion_mass_equivalence"),
          scenarios=("4p4V", "14V", "40V"),
          group="collection",
          code_stage="collection.fixed_bias_can"),
    Stage("collection.can_20x120_curve",
          Path("collection_model/can_20x120_curve"),
          requires=("collection.fixed_bias_can",
                    "collection.ion_mass_equivalence"),
          scenarios=("4p4V", "14V", "40V"),
          group="collection",
          code_stage="collection.fixed_bias_can"),
    Stage("collection.slender_450km_day_curve",
          Path("collection_model/slender_450km_day_curve"),
          requires=("collection.fixed_bias_can",
                    "collection.ion_mass_equivalence"),
          scenarios=("4p4V", "14V", "40V"),
          group="collection",
          code_stage="collection.fixed_bias_can"),
    Stage("collection.slender_450km_night_curve",
          Path("collection_model/slender_450km_night_curve"),
          requires=("collection.fixed_bias_can",
                    "collection.ion_mass_equivalence"),
          scenarios=("4p4V", "14V", "40V"),
          group="collection",
          code_stage="collection.fixed_bias_can"),
)

# Fast lookups used by the runner and the tests.
STAGE_BY_ID: dict[str, Stage] = {s.id: s for s in STAGES}
LADDER_STAGE_IDS: tuple[str, ...] = tuple(
    s.id for s in STAGES if s.group == "ladder")
LADDER_3D_STAGE_IDS: tuple[str, ...] = tuple(
    s.id for s in STAGES if s.group == "ladder_3d")
CHARACTERIZATION_STAGE_IDS: tuple[str, ...] = tuple(
    s.id for s in STAGES if s.group == "characterization")
COLLECTION_STAGE_IDS: tuple[str, ...] = tuple(
    s.id for s in STAGES if s.group == "collection")


def topological_order(stage_ids: list[str] | None = None) -> list[Stage]:
    """Return the requested stages (default: the RZ ladder group) in dependency
    order.

    Raises ValueError on an unknown id, a missing dependency, or a cycle.
    """
    wanted = (list(LADDER_STAGE_IDS) if stage_ids is None
              else list(stage_ids))
    for sid in wanted:
        if sid not in STAGE_BY_ID:
            raise ValueError(f"unknown stage id: {sid}")

    ordered: list[Stage] = []
    placed: set[str] = set()
    visiting: set[str] = set()

    def visit(sid: str) -> None:
        if sid in placed:
            return
        if sid in visiting:
            raise ValueError(f"dependency cycle involving {sid}")
        visiting.add(sid)
        stage = STAGE_BY_ID[sid]
        for dep in stage.requires:
            if dep not in STAGE_BY_ID:
                raise ValueError(f"stage {sid} requires unknown stage {dep}")
            visit(dep)
        visiting.discard(sid)
        placed.add(sid)
        ordered.append(stage)

    for sid in wanted:
        visit(sid)
    return ordered
