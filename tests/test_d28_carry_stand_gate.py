"""Static tests of the P-188 G-1 c carry stand gate in experiments/D28_g4_planner/compile.py (Compiler.carry): the 10 mm
threshold, D35's no-hull measure, the selection and its fail reasons on synthetic clearances, carry-only scope, and the
planner allowed set without greedy rank 8. No MuJoCo model is built; skipped if the compiler is not importable."""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
SRC = D28 / "compile.py"
COV = D28 / "results" / "coverage_coax_L6.json"
sys.path.insert(0, str(D28))
try:
    import compile as CP  # noqa: E402
except Exception as ex:  # noqa: BLE001  (mujoco / D22 / D26 modules unavailable)
    pytest.skip(f"compile.py not importable: {ex!r}", allow_module_level=True)

RANK8 = ("reorient", "A", "COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z")
MIN = CP.TP.CARRY_MIN_CLEAR


def cand(clear_m, stand_m, q_end=0.0, ik=True, step=0.1, sense=0):
    """A Compiler.carry candidate as carry() builds it (only the keys the selection reads)."""
    return {"gid": "g", "sense": sense, "ik": ik, "clear_m": clear_m, "max_step_rad": step,
            "q_end": [q_end] * 7, "stand_clear_no_hull_m": stand_m}


def ss(a_nh, b, a_hull=-0.0044, depths=("c1", "straddle")):
    """D33 stand_sweep output (the keys the measure reads), one value set per depth."""
    return {d: {"robot_stand_A_m": a_hull, "robot_stand_A_no_hull_m": x, "robot_stand_B_m": y, "cube_stand_m": 0.011}
            for d, x, y in zip(depths, a_nh, b)}


# ---- threshold and measure ------------------------------------------------------------------------------------------
def test_threshold_is_10_mm():
    assert CP.CARRY_STAND_GATE_MM == 10.0


def test_compiler_default_gate_is_the_constant():
    import inspect
    assert inspect.signature(CP.Compiler.__init__).parameters["stand_gate_mm"].default == CP.CARRY_STAND_GATE_MM


def test_measure_is_d35_no_hull_min_over_depths_and_arms():
    # D35 analyze: robot no hull = min(A no hull, B) where B for a carry is stand_sweep's robot_stand_B_m; min over depths
    assert CP.carry_stand_clear_m(ss((0.030, 0.012), (0.060, 0.060))) == 0.012
    assert CP.carry_stand_clear_m(ss((0.030, 0.040), (0.060, 0.025))) == 0.025
    assert CP.carry_stand_clear_m(ss((0.0009,), (0.060,), depths=("c1",))) == 0.0009


def test_measure_ignores_finger_hulls():
    # the hull value (-4.4 mm for rank 8 and edge 6, D35) never enters the gate measure
    assert CP.carry_stand_clear_m(ss((0.0532, 0.0535), (0.060, 0.060), a_hull=-0.5)) == 0.0532


# ---- selection on synthetic clearances ------------------------------------------------------------------------------
def test_gate_off_is_the_legacy_selection():
    res = [cand(0.012, 0.001, 0.0), cand(0.020, 0.001, 1.0, sense=1), cand(0.005, 0.050, 2.0)]
    ch, alts, fail = CP.select_carry(res, None)
    assert ch is res[1] and fail is None
    assert [a["q_end"][0] for a in alts] == [1.0, 0.0]


def test_threshold_inclusive_and_strictly_below_rejected():
    g = CP.CARRY_STAND_GATE_MM / 1e3
    ch, _, fail = CP.select_carry([cand(0.020, g)], CP.CARRY_STAND_GATE_MM)
    assert ch is not None and fail is None
    ch, _, fail = CP.select_carry([cand(0.020, g - 1e-9)], CP.CARRY_STAND_GATE_MM)
    assert ch is None and fail is not None


def test_gate_picks_the_best_passing_branch():
    res = [cand(0.030, 0.0012, 0.0), cand(0.015, 0.0318, 1.0, sense=1)]   # clearer branch fails the stand gate
    ch, alts, fail = CP.select_carry(res, CP.CARRY_STAND_GATE_MM)
    assert ch is res[1] and fail is None
    assert [a["q_end"][0] for a in alts] == [1.0]                          # the failing branch is not an alternative


def test_all_branches_below_the_gate_fail_with_the_gate_reason():
    res = [cand(0.030, 0.00087, 0.0), cand(0.025, 0.00122, 1.0, sense=1)]
    ch, alts, fail = CP.select_carry(res, CP.CARRY_STAND_GATE_MM)
    assert ch is None and alts == []
    assert fail.startswith("no carry above CARRY_STAND_GATE_MM")
    assert "1.22 mm" in fail and "10.0 mm" in fail and "no hull" in fail


def test_clearance_failure_keeps_its_reason_before_the_gate():
    # no branch passes CARRY_MIN_CLEAR: the legacy reason, whatever the stand clearance
    res = [cand(MIN - 1e-4, 0.050), cand(0.020, 0.050, step=0.6), {"gid": "g", "sense": 1, "ik": False}]
    for gate in (None, CP.CARRY_STAND_GATE_MM):
        ch, alts, fail = CP.select_carry(res, gate)
        assert ch is None and alts == [] and fail == "no carry above CARRY_MIN_CLEAR"


def test_unmeasured_candidates_need_no_stand_value():
    # carry() measures the stand only for branches that pass CARRY_MIN_CLEAR and the step limit
    res = [cand(MIN - 1e-4, None), cand(0.020, 0.040, 1.0)]
    ch, _, fail = CP.select_carry(res, CP.CARRY_STAND_GATE_MM)
    assert ch is res[1] and fail is None


# ---- carry-only scope (static source scan) --------------------------------------------------------------------------
def _compiler_methods():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Compiler")
    return {f.name: f for f in cls.body if isinstance(f, ast.FunctionDef)}


def _names(fn):
    return {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)} | \
           {n.attr for n in ast.walk(fn) if isinstance(n, ast.Attribute)}


GATE_NAMES = {"carry_stand_clear", "select_carry", "stand_gate_mm", "CARRY_STAND_GATE_MM", "carry_stand_clear_m",
              "_stand_scene"}


def test_gate_is_used_by_carry_only():
    m = _compiler_methods()
    users = {name for name, fn in m.items() if _names(fn) & GATE_NAMES}
    # __init__ stores the value, carry applies it, carry_stand_clear measures, compile records it in the plan
    assert users == {"__init__", "carry", "carry_stand_clear", "compile"}
    for other in ("transit", "b_receive", "turn_x", "turn_y", "turn_sweep", "sweep_A", "sweep_B", "_dfs"):
        assert not (_names(m[other]) & GATE_NAMES), other
    assert {"carry_stand_clear", "select_carry"} <= _names(m["carry"])


def test_measure_reuses_d33_stand_sweep():
    # D35's carry measure is D33 precheck.stand_sweep in D33's StandScene; the compiler calls it, no re-derivation
    fn = _compiler_methods()["carry_stand_clear"]
    assert {"stand_sweep", "StandScene", "carry_stand_clear_m"} <= _names(fn)


def test_no_assert_added_in_gate_code():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    fns = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
           and n.name in ("carry", "carry_stand_clear", "select_carry", "carry_stand_clear_m", "_precheck")]
    assert len(fns) == 5
    assert not any(isinstance(n, ast.Assert) for f in fns for n in ast.walk(f))


# ---- the planner's allowed set (D35 §4: P-184 (1) minus rank 8) -------------------------------------------------------
@pytest.mark.skipif(not COV.exists(), reason="coverage_coax_L6.json missing")
def test_allowed_set_without_rank_8():
    import compile_batch as CB
    cov = json.loads(COV.read_text(encoding="utf-8"))
    greedy = [tuple(int(x) if x.isdigit() else x for x in e) for e, _ in cov["greedy_order"]]
    assert greedy[7] == RANK8
    x56, x568 = CB.allowed_set(8, (5, 6)), CB.allowed_set(8, (5, 6, 8))
    assert x56 - x568 == {RANK8} and x568 < x56
