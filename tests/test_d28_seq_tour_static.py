"""Static controller-blindness tests for the G4 sequence executor (experiments/D28_g4_planner/seq_tour.py; P-181 R1).
Fast: no simulation. Complements the dynamic check (indep_check.py: corrupted audit readers leave every command
bit-identical), which cannot see a direct read of cube arrays inside control code.

- Every controller function (phase bodies, transits, IK/FK helpers, re-centre and fuse, the R2/A7d sample hook, the
  A2/I1 retry, the fault paths) never names a cube-state source (core, cubies, the oracle readout, the audit's contact
  forces or core-relative poses, the lattice residual, the stage records). Same forbidden set as the D26 tests.
- In the main operation loop, every `if` that stops the tour (`break`, or assigns rec["safe_stop"]) tests robot signals
  only: no cube-state source and no audit verdict (ok_oracle, ok_all, ok_* fields, observed moves).
- The online rules read monitor samples (apA, apB, padA_z, f) and B's own J7 encoder only.
"""
from __future__ import annotations

import ast
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "experiments" / "D28_g4_planner" / "seq_tour.py"
FORBIDDEN = {"core", "cubie", "cub", "ro", "observe", "poses", "tip_forces", "rel", "lattice_residual_deg", "dpose",
             "mark", "magnet_stats", "mark_stage", "infer_move", "obs", "obs0", "obs1", "expect", "turn_audit"}
AUDIT_VERDICTS = {"ok_oracle", "ok_all", "observed_move", "state_matches_expected", "missed_detections"}

CONTROLLER = ["nominal_A", "cube_from_A", "cube_from_B", "fuse", "b_receive", "p1", "h1", "h2_to", "h2", "h3", "h4",
              "h5", "back", "release_checked", "set_B_pads", "roll_B", "tau_now", "null_tau", "a_receive", "t1", "r1",
              "r2", "r4", "r5", "recentre", "z", "b_fk", "b_follow", "b_line", "tt_move", "turn", "turn_y", "tp", "ta",
              "tt", "tr_", "carry", "park", "on_sample", "step_hooked", "a7d_arm", "a7d_finish",
              "watch_arm", "watch_fired", "watch_finish", "a_separated"]


def _tree():
    return ast.parse(SRC.read_text(encoding="utf-8"))


def _names(node) -> set[str]:
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            out.add(n.value)                         # subscripts like pm["ok_oracle"]
    return out


def _funcs(tree) -> dict[str, list[ast.AST]]:
    out: dict[str, list[ast.AST]] = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.setdefault(n.name, []).append(n)     # nested helpers share names (tp/ta/tt/tr_ in turn and turn_y)
    return out


def test_controller_functions_never_name_cube_state():
    F = _funcs(_tree())
    for name in CONTROLLER:
        assert name in F, name
        for fn in F[name]:
            bad = _names(fn) & FORBIDDEN
            assert not bad, (name, fn.lineno, bad)


def _main_loop(tree) -> ast.For:
    run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run")
    loops = [n for n in ast.walk(run) if isinstance(n, ast.For) and isinstance(n.iter, ast.Call)
             and getattr(n.iter.func, "id", None) == "enumerate" and _names(n.iter) >= {"ops"}]
    assert len(loops) == 1, len(loops)
    return loops[0]


def _stops(body) -> bool:
    for n in body:
        for m in ast.walk(n):
            if isinstance(m, ast.Break):
                return True
            if isinstance(m, ast.Assign) and any("safe_stop" in _names(t) for t in m.targets):
                return True
    return False


def test_stop_decisions_use_robot_signals_only():
    loop = _main_loop(_tree())
    stops = [n for n in ast.walk(loop) if isinstance(n, ast.If) and _stops(n.body)]
    assert stops, "no stop decisions found"
    for n in stops:
        bad = _names(n.test) & (FORBIDDEN | AUDIT_VERDICTS)
        assert not bad, (n.lineno, ast.unparse(n.test), bad)
    # the variables those tests read are built from robot signals only (jam_stop, R2, b_receive's stop reason)
    for n in ast.walk(loop):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ("robot", "stop") for t in n.targets):
            bad = _names(n.value) & (FORBIDDEN | AUDIT_VERDICTS)
            assert not bad, (n.lineno, ast.unparse(n.value), bad)


def test_turn_stop_reads_jam_stop_and_r2_only():
    loop = _main_loop(_tree())
    robot = [n for n in ast.walk(loop) if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == "robot" for t in n.targets)]
    assert len(robot) == 1
    assert {"jam_stop", "R2", "fired"} <= _names(robot[0].value)


def test_online_rules_read_monitor_samples_and_b_encoder_only():
    F = _funcs(_tree())
    (on_sample,) = F["on_sample"]
    subs = {n.slice.value for n in ast.walk(on_sample)
            if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id == "s"
            and isinstance(n.slice, ast.Constant)}
    assert subs <= {"apA", "apB", "padA_z", "f", "t"}, subs
    attrs = {n.attr for n in ast.walk(on_sample) if isinstance(n, ast.Attribute)}
    assert not attrs & {"xquat", "xpos", "contact", "geom_xpos", "sensordata"}, attrs
    assert "qB" in attrs                             # B's own J7 encoder for the R2 freeze


def test_p184_a_separated_reads_monitor_sample_only():
    F = _funcs(_tree())
    (fn,) = F["a_separated"]
    subs = {n.slice.value for n in ast.walk(fn)
            if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)}
    assert {"apA", "padA_z"} <= subs and subs <= {"apA", "padA_z", "a7e_sep_ap_vert_mm", "a7e_sep_ap_mm"}, subs
