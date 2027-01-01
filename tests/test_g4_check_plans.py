"""Tests for experiments/E9_scored_g4/pilot_r2/check_plans.py gate G6: recorded clearances against the compiler's
acceptance rules (G4 freeze-edit proposal E1C, readiness gap G2 option C, run at the freeze step with R-30 A).
JSON only: no MuJoCo, no compiling, no controller import. The synthetic plans are test values, not registered draws;
the committed round-2 pilot (PR2) and D10 plan files are read, never written.
"""
from __future__ import annotations

import argparse
import ast
import importlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
R = importlib.import_module("experiments.E9_scored_g4.run")
CHECK_PLANS = REPO / "experiments" / "E9_scored_g4" / "pilot_r2" / "check_plans.py"
PR2_CHECK = REPO / "experiments" / "E9_scored_g4" / "pilot_r2" / "plan_check.json"
COMPILED = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled"
PR2_PLANS = COMPILED / "pilot_r2"
D10_PLANS = COMPILED / "pilot_d10"
TOUR_PLAN_SRC = REPO / "experiments" / "D26_handoff_pilot" / "tour_plan.py"     # read as text, never imported
TRANSIT_SRC = REPO / "experiments" / "D26_handoff_pilot" / "transit.py"         # read as text, never imported
COMPILE_SRC = REPO / "experiments" / "D28_g4_planner" / "compile.py"            # read as text, never imported
PR2_SEEDS, D10_SEEDS = "28151-28162", "28145-28150"


def _load():
    """check_plans.py imports `run` and `make_trials` as top-level names from its own folders. Another test file may
    have left modules of those names in sys.modules (E8's run.py, pilot_d10's make_trials.py), so the load binds this
    runner and check_plans' own make_trials, then restores sys.path and sys.modules."""
    saved_path, saved = list(sys.path), {k: sys.modules.get(k) for k in ("run", "make_trials")}
    sys.modules["run"] = R
    sys.modules.pop("make_trials", None)
    try:
        spec = importlib.util.spec_from_file_location("g4_check_plans", CHECK_PLANS)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path[:] = saved_path
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return mod


CP = _load()
G6 = "G6 recorded clearances below the compiler's rules: "


def _const(path: Path, name: str) -> float:
    """A module-level `NAME = <literal>` read from source (the D26 modules are not imported here)."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} not found in {path}")


def _qa0() -> list:
    qs = CP.start_postures(sorted(D10_PLANS.glob("seq_*.json")))
    assert len(qs) == 1, qs
    return list(next(iter(qs)))


def _plan(draw: int, q0) -> dict:
    """A synthetic plan passing G1-G6: A receive (transit q0 -> q_app, grasp), B receive, a turn without a transit
    (chosen has no score_m, as 30 of the 72 PR2 turn ops), a turn with a transit, a carry from A's grasp posture."""
    qa = [x + 0.1 for x in q0]
    qg = [x + 0.15 for x in q0]
    return {"meta": {"seed": draw, "moves": R.scramble_string(draw), "allowed": "tag"},
            "carry_stand_gate_mm": 10.0, "steps": [], "fail": None,
            "ops": [{"op": "a_receive", "nomA": {"kind": "fk", "q": list(q0)}, "A_gid": "a:n+x:0",
                     "plan": {"qA_start": list(q0),
                              "chosen": {"q_app": qa, "q_grasp": qg, "waypoints": [list(q0), qa],
                                         "clear_m": 0.0109, "score_m": 0.0159}}},
                    {"op": "b_receive", "A_gid": "a:n+x:0", "plan": {"ok": True}},
                    {"op": "turn", "move": "U", "plan": {"chosen": {"q_grasp": qg}}},
                    {"op": "turn", "move": "R", "plan": {"chosen": {"q_grasp": qg, "clear_m": 0.0147,
                                                                    "score_m": 0.0258}}},
                    {"op": "carry", "plan": {"chosen": {"waypoints": [qg, [x + 0.2 for x in q0]],
                                                        "clear_m": 0.0147}}}]}


def _args(**over):
    return argparse.Namespace(**{"allowed_tag": "tag", "gate_mm": 10.0, "tol": 0.2, **over})


# ---- the copied constants and the compiler's criterion ------------------------------------------------------------------
def test_g6_constants_are_copies_of_the_compiler_thresholds():
    assert CP.CARRY_MIN_CLEAR_M == _const(TOUR_PLAN_SRC, "CARRY_MIN_CLEAR") == 0.010
    assert CP.TRANSIT_MIN_CLEAR_M == _const(TRANSIT_SRC, "MIN_CLEAR") == 0.015
    src = COMPILE_SRC.read_text(encoding="utf-8")
    # the compiler accepts a transit on score_m (not clear_m) and a carry on clear_m: G6 checks the same quantities
    assert 'r["score_m"] >= TT.MIN_CLEAR' in src and 'results[0]["score_m"] >= TT.MIN_CLEAR' in src
    assert 'r["clear_m"] >= TP.CARRY_MIN_CLEAR' in src


# ---- synthetic plans --------------------------------------------------------------------------------------------------
def test_synthetic_plan_passes_every_gate():
    q0 = [0.0] * 7
    p = _plan(900001, q0)
    assert CP.clearance_problems(p["ops"]) == []
    row = CP.check_plan(p, 900001, q0, _args(), {})
    assert row["gates_failed"] == [] and row["carries"] == 1 and row["turns"] == 2 and row["handoffs"] == 2


CASES = [  # (name, op index, edit, expected G6 finding or None)
    ("carry_at_threshold", 4, lambda o: o["plan"]["chosen"].update(clear_m=0.010), None),
    ("carry_below", 4, lambda o: o["plan"]["chosen"].update(clear_m=0.0099),
     {"op": 4, "kind": "carry", "clear_m": 0.0099}),
    ("carry_no_clear_m", 4, lambda o: o["plan"]["chosen"].pop("clear_m"), {"op": 4, "kind": "carry", "clear_m": None}),
    ("carry_clear_m_text", 4, lambda o: o["plan"]["chosen"].update(clear_m="0.02"),
     {"op": 4, "kind": "carry", "clear_m": "0.02"}),
    ("carry_no_chosen", 4, lambda o: o["plan"].update(chosen=None), {"op": 4, "kind": "carry", "clear_m": None}),
    ("a_receive_at_threshold", 0, lambda o: o["plan"]["chosen"].update(score_m=0.015), None),
    ("a_receive_below", 0, lambda o: o["plan"]["chosen"].update(score_m=0.0149),
     {"op": 0, "kind": "a_receive", "score_m": 0.0149}),
    ("a_receive_no_score_m", 0, lambda o: o["plan"]["chosen"].pop("score_m"),
     {"op": 0, "kind": "a_receive", "score_m": None}),
    ("a_receive_clear_m_low_is_not_a_finding", 0, lambda o: o["plan"]["chosen"].update(clear_m=0.001), None),
    ("turn_below", 3, lambda o: o["plan"]["chosen"].update(score_m=0.0149),
     {"op": 3, "kind": "turn", "score_m": 0.0149}),
    ("turn_without_transit_is_not_checked", 2, lambda o: o["plan"]["chosen"].update(clear_m=0.0), None),
    ("b_receive_not_ok", 1, lambda o: o["plan"].update(ok=False), {"op": 1, "kind": "b_receive", "ok": False}),
    ("b_receive_ok_missing", 1, lambda o: o["plan"].pop("ok"), {"op": 1, "kind": "b_receive", "ok": None}),
    ("b_receive_ok_text", 1, lambda o: o["plan"].update(ok="true"), {"op": 1, "kind": "b_receive", "ok": "true"}),
]


@pytest.mark.parametrize("name,i,edit,finding", CASES, ids=[c[0] for c in CASES])
def test_g6_flags_each_value_below_the_compiler_rule_and_nothing_else(name, i, edit, finding):
    q0 = [0.0] * 7
    p = _plan(900001, q0)
    edit(p["ops"][i])
    assert CP.clearance_problems(p["ops"]) == ([] if finding is None else [finding])
    fails = CP.check_plan(p, 900001, q0, _args(), {})["gates_failed"]
    assert fails == ([] if finding is None else [G6 + str([finding])]), fails


def test_g6_reports_every_failing_op_in_order():
    q0 = [0.0] * 7
    p = _plan(900001, q0)
    p["ops"][4]["plan"]["chosen"]["clear_m"] = 0.005
    p["ops"][0]["plan"]["chosen"]["score_m"] = 0.01
    p["ops"][1]["plan"]["ok"] = False
    assert [(b["op"], b["kind"]) for b in CP.clearance_problems(p["ops"])] == [(0, "a_receive"), (1, "b_receive"),
                                                                              (4, "carry")]


def test_main_exit_code_follows_g6_on_synthetic_plan_files(tmp_path, capsys):
    """End to end through main(): a plan folder with one synthetic plan (draw = seed + DRAW_OFFSET, A's start posture
    = the D10 plans' qA0, so the posture stays unique); exit 0, then exit 1 with the G6 finding in the report."""
    seed = 1
    draw = seed + R.DRAW_OFFSET
    p = _plan(draw, _qa0())
    (tmp_path / f"seq_{draw}.json").write_text(json.dumps(p), encoding="utf-8")
    argv = ["--seeds", str(seed), "--plans", str(tmp_path), "--allowed-tag", "tag", "--out", str(tmp_path / "o.json")]
    assert CP.main(argv) == 0
    assert json.loads((tmp_path / "o.json").read_text(encoding="utf-8"))["n_failing"] == 0
    p["ops"][4]["plan"]["chosen"]["clear_m"] = 0.009
    (tmp_path / f"seq_{draw}.json").write_text(json.dumps(p), encoding="utf-8")
    assert CP.main(argv) == 1
    res = json.loads((tmp_path / "o.json").read_text(encoding="utf-8"))
    assert res["n_failing"] == 1
    assert res["per_seed"][str(seed)]["gates_failed"] == [G6 + str([{"op": 4, "kind": "carry", "clear_m": 0.009}])]
    assert "G6 recorded clearances" in capsys.readouterr().out


# ---- committed plans (JSON only) -------------------------------------------------------------------------------------
def _committed():
    files = sorted(PR2_PLANS.glob("seq_*.json")) + sorted(D10_PLANS.glob("seq_*.json"))
    assert len(files) == 18, files
    return [(f, json.loads(f.read_text(encoding="utf-8"))) for f in files]


def test_committed_plans_meet_g6_but_not_a_literal_clear_m_rule():
    """The E1 finding: every committed PR2 and D10 plan meets G6, and every one has a transit op (A receive or turn)
    whose chosen clear_m is below 15 mm while its score_m is at least 15 mm, so a check of clear_m >= 15 mm (the
    candidate's earlier §3.3 (2) wording) would refuse all 18."""
    for f, p in _committed():
        assert CP.clearance_problems(p["ops"]) == [], f.name
        low = [i for i, o in enumerate(p["ops"]) if o["op"] in ("a_receive", "turn")
               and isinstance((o.get("plan") or {}).get("chosen"), dict) and "score_m" in o["plan"]["chosen"]
               and o["plan"]["chosen"]["clear_m"] < CP.TRANSIT_MIN_CLEAR_M <= o["plan"]["chosen"]["score_m"]]
        assert low, f.name


def test_committed_pr2_plans_pass_g1_to_g6_and_reproduce_the_recorded_gate(tmp_path):
    """The 12 PR2 plans pass every gate with the defaults, and every row equals the committed plan_check.json (written
    before G6 existed): G6 adds no finding and changes no reported count."""
    out = tmp_path / "pc.json"
    assert CP.main(["--seeds", PR2_SEEDS, "--plans", str(PR2_PLANS), "--out", str(out)]) == 0
    res = json.loads(out.read_text(encoding="utf-8"))
    ref = json.loads(PR2_CHECK.read_text(encoding="utf-8"))
    assert res["n_plans"] == 12 and res["n_failing"] == 0
    for k in ("per_seed", "totals", "qA0", "n_failing", "allowed_tag", "gate_mm", "excluded_ranks", "tol_rad"):
        assert res[k] == ref[k], k


def test_committed_d10_plans_fail_only_their_known_gates_never_g6(tmp_path):
    """The D10 plans predate G-1 c: every one fails G2 (tag k8-x56, no stand gate); 528146 and 528147 use the rank-8
    edge (G3); 528146 (op 28) and 528149 (ops 13, 20) have the D40 2 pi wrap mismatch (G4), and 528149's carry at op 14
    starts 2 pi from A's posture on J3 (G5); none fails G6."""
    out = tmp_path / "d10.json"
    assert CP.main(["--seeds", D10_SEEDS, "--plans", str(D10_PLANS), "--out", str(out)]) == 1
    rows = json.loads(out.read_text(encoding="utf-8"))["per_seed"]
    gates = {int(s): sorted({g.split(" ", 1)[0] for g in r["gates_failed"]}) for s, r in rows.items()}
    assert gates == {28145: ["G2"], 28146: ["G2", "G3", "G4"], 28147: ["G2", "G3"], 28148: ["G2"], 28149: ["G2", "G4", "G5"],
                     28150: ["G2"]}, gates


def test_loading_check_plans_leaves_sys_path_and_modules_as_they_were():
    before_path, before_run = list(sys.path), sys.modules.get("run")
    mod = _load()
    assert list(sys.path) == before_path and sys.modules.get("run") is before_run
    assert mod.R is R and mod.parse_seeds("3,1-2") == [1, 2, 3]
