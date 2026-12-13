"""Static controller-blindness tests for the G4 sequence executor (experiments/D28_g4_planner/seq_tour.py; P-181 R1).
Fast: no simulation. Complements the dynamic check (indep_check.py: corrupted audit readers leave every command
bit-identical), which cannot see a direct read of cube arrays inside control code.

- Every controller function (phase bodies, transits, IK/FK helpers, re-centre and fuse, the R2/A7d sample hook, the
  A2/I1 retry, the fault paths) never names a cube-state source (core, cubies, the oracle readout, the audit's contact
  forces or core-relative poses, the lattice residual, the stage records). Same forbidden set as the D26 tests.
- In the main operation loop, every `if` that stops the tour (`break`, or assigns rec["safe_stop"]) tests robot signals
  only: no cube-state source and no audit verdict (ok_oracle, ok_all, ok_* fields, observed moves).
- The online rules read monitor samples (apA, apB, padA_z, f) and B's own J7 encoder only.
- P-185 (record/runner interface): the audit-field helpers are never called from controller code and are called only
  on readings the tour already takes (obs0, obs1, turn_audit's obs); the runner-interface functions name no cube-state
  source; the field names are the ones criteria.py reads; seq_tour's and run.py's worker markers agree.
- P-185 interface tests that import seq_tour (no MuJoCo scene is built: checked by making every model loader raise)
  run in a subprocess, so seq_tour's sys.path and module names stay out of this test process: the seed guard (scored
  seed refused from run / the command line, admitted only by scored_tour inside a runner worker), the command-line
  file names, and the audit fields built from fake inputs.
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "experiments" / "D28_g4_planner" / "seq_tour.py"
RUNNER = REPO / "experiments" / "E9_scored_g4" / "run.py"
CRITERIA = REPO / "experiments" / "E9_scored_g4" / "criteria.py"
TWO_ARM = REPO / "experiments" / "D18_two_arm_m7" / "two_arm.py"
AUDIT_HELPERS = ["cubie_state", "audit_t0_fields", "audit_end_fields"]
RUNNER_IFACE = ["reset_phase", "simulation_started", "split_arrays", "write_outputs", "scored_tour"]
FORBIDDEN = {"core", "cubie", "cub", "ro", "observe", "poses", "tip_forces", "rel", "lattice_residual_deg", "dpose",
             "mark", "magnet_stats", "mark_stage", "infer_move", "obs", "obs0", "obs1", "expect", "turn_audit"}
AUDIT_VERDICTS = {"ok_oracle", "ok_all", "observed_move", "state_matches_expected", "missed_detections"}

CONTROLLER = ["nominal_A", "cube_from_A", "cube_from_B", "fuse", "b_receive", "p1", "h1", "h2_to", "h2", "h3", "h4",
              "h5", "back", "release_checked", "set_B_pads", "roll_B", "tau_now", "null_tau", "a_receive", "t1", "r1",
              "r2", "r4", "r5", "recentre", "z", "b_fk", "b_follow", "b_line", "tt_move", "turn", "turn_y", "tp", "ta",
              "tt", "tr_", "carry", "park", "on_sample", "step_hooked", "a7d_arm", "a7d_finish",
              "watch_arm", "watch_fired", "watch_finish", "a_separated",
              "a_empty", "move_A_watched"]                 # D42 (P2 / P4: tests/test_d42_carry_fixes.py)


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


# ---------------------------------------------------------------------------------------------------------------------
# P-185: record/runner interface (static)
# ---------------------------------------------------------------------------------------------------------------------
def _calls(node) -> set[str]:
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            out.add(f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else "")
    return out


def _literal(path: Path, name: str):
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def _run_fn(tree) -> ast.FunctionDef:
    return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run")


def test_p185_audit_helpers_and_runner_interface_are_module_level_not_controller():
    tree = _tree()
    F = _funcs(tree)
    top = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    for name in AUDIT_HELPERS + RUNNER_IFACE:
        assert name in top and name not in CONTROLLER, name
        assert len(F[name]) == 1, name
    for name in CONTROLLER:                          # no controller function calls an audit helper
        for fn in F[name]:
            bad = _calls(fn) & set(AUDIT_HELPERS)
            assert not bad, (name, fn.lineno, bad)
    for name in RUNNER_IFACE:                        # the runner interface names no cube-state source
        bad = _names(F[name][0]) & FORBIDDEN
        assert not bad, (name, bad)


def test_p185_audit_helpers_called_only_on_existing_readings():
    """audit_t0_fields / audit_end_fields take obs0, obs1 (or the void start's single reading); cubie_state is called in
    turn_audit on its own reading and inside the helpers. Every call sits in run, turn_audit or a helper."""
    tree = _tree()
    parents = {}
    for p in ast.walk(tree):
        for c in ast.iter_child_nodes(p):
            parents[c] = p

    def enclosing(n):
        while n in parents:
            n = parents[n]
            if isinstance(n, ast.FunctionDef):
                return n.name
        return None
    seen = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in AUDIT_HELPERS:
            fn = enclosing(n)
            seen.setdefault(n.func.id, []).append((fn, ast.unparse(n)))
            assert fn in ("run", "turn_audit", "audit_t0_fields", "audit_end_fields"), (fn, ast.unparse(n))
            if n.func.id in ("audit_t0_fields", "audit_end_fields"):
                assert [ast.unparse(a) for a in n.args][0] == "arm", ast.unparse(n)
                assert ast.unparse(n.args[1]) in ("obs0", "obs1", "obs_v"), ast.unparse(n)
    assert sorted(a for _, a in seen["audit_t0_fields"]) == ["audit_t0_fields(arm, obs0)", "audit_t0_fields(arm, obs_v)"]
    assert sorted(a for _, a in seen["audit_end_fields"]) == ["audit_end_fields(arm, obs1)",
                                                              "audit_end_fields(arm, obs_v)"]
    assert ("turn_audit", "cubie_state(obs.state if obs.valid else None)") in seen["cubie_state"]


def test_p185_nothing_steps_after_the_end_reading():
    """sim_time_s is read with the magnet counters after obs1: no step, phase or forward call follows obs1 in run."""
    run = _run_fn(_tree())
    body = run.body
    i1 = next(i for i, s in enumerate(body) if isinstance(s, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == "obs1" for t in s.targets))
    for s in body[i1:]:
        bad = _calls(s) & {"step", "run_phase", "mj_step", "mj_forward", "ctrl_step", "move_A", "move"}
        assert not bad, (s.lineno, bad)
    src = [ast.unparse(s) for s in body[i1:]]
    i_mag = next(i for i, s in enumerate(src) if "'magnets': arm.magnet_stats()" in s)
    i_end = next(i for i, s in enumerate(src) if s == "rec.update(audit_end_fields(arm, obs1))")
    assert i_end == i_mag + 1, src                   # read right after the magnet counters, before the arrays


def test_p185_t0_fields_follow_obs0_directly():
    run = _run_fn(_tree())
    src = [ast.unparse(s) for s in run.body]
    i0 = src.index("obs0 = ro.observe(d)")
    assert src[i0 + 1] == "rec.update(audit_t0_fields(arm, obs0))"


def _returned_keys(fn) -> set[str]:
    keys = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Return) and isinstance(n.value, ast.Dict):
            keys |= {k.value for k in n.value.keys if isinstance(k, ast.Constant)}
    return keys


def _record_reads(path: Path) -> set[str]:
    """String keys a module reads from a record: rec.get("k"), rec["k"], r["k"]."""
    out = set()
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get"
                and isinstance(n.func.value, ast.Name) and n.func.value.id in ("rec", "r") and n.args
                and isinstance(n.args[0], ast.Constant)):
            out.add(n.args[0].value)
        elif (isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id in ("rec", "r")
              and isinstance(n.slice, ast.Constant)):
            out.add(n.slice.value)
    return out


def test_p185_record_field_names_match_criteria():
    F = _funcs(_tree())
    produced = _returned_keys(F["audit_t0_fields"][0]) | _returned_keys(F["audit_end_fields"][0])
    assert produced == {"model_audit", "t0_solved", "t0_observed_state", "sim_time_s", "numerical_failures",
                        "final_observed_state"}, produced
    reads = _record_reads(CRITERIA)
    assert {"sim_time_s", "model_audit", "t0_solved", "numerical_failures"} <= reads & produced, reads & produced
    # criteria's model-audit keys are the keys two_arm.model_audit returns (the G2 audit, reused unchanged)
    crit_keys = set(_literal(CRITERIA, "MODEL_AUDIT_KEYS"))
    ta = next(n for n in ast.parse(TWO_ARM.read_text(encoding="utf-8")).body
              if isinstance(n, ast.FunctionDef) and n.name == "model_audit")
    assert crit_keys <= _returned_keys(ta), (crit_keys, _returned_keys(ta))


def test_p185_worker_marker_and_guard_defaults():
    assert _literal(SRC, "RUNNER_ENV") == _literal(RUNNER, "RUNNER_ENV")
    tree = _tree()
    ann = [n for n in tree.body if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", None) == "SCORED_SEEDS"]
    assert len(ann) == 1 and ast.unparse(ann[0].value) == "frozenset()"
    setters = {fn.name for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef)
               for g in ast.walk(fn) if isinstance(g, ast.Global) and "SCORED_SEEDS" in g.names}
    assert setters == {"scored_tour"}, setters
    (sc,) = _funcs(tree)["scored_tour"]
    assert "RUNNER_ENV" in _names(sc) and "environ" in _names(sc)


# ---------------------------------------------------------------------------------------------------------------------
# P-185: record/runner interface (imports seq_tour in a subprocess; every MuJoCo model loader raises, nothing steps)
# ---------------------------------------------------------------------------------------------------------------------
_PROBE = r'''
import json, os, sys
from pathlib import Path
import mujoco


def _boom(*a, **k):
    raise RuntimeError("MuJoCo model load attempted")


for _n in ("from_xml_string", "from_xml_path", "from_binary_path"):
    setattr(mujoco.MjModel, _n, staticmethod(_boom))
mujoco.MjSpec.compile = _boom
sys.path.insert(0, sys.argv[1])
tmp = Path(sys.argv[2])
import numpy as np
import seq_tour as ST
from rubiknetic.cube_logic import SOLVED, CubieCube, parse

out = {}


def outcome(fn):
    try:
        fn()
        return "ok"
    except BaseException as e:  # noqa: BLE001
        return type(e).__name__ + ": " + str(e)[:200]


missing = str(tmp / "no_plan.json")
assert ST.RUNNER_ENV not in os.environ
ST.reset_phase()
out["started_after_reset"] = ST.simulation_started()
out["run_scored_seed"] = outcome(lambda: ST.run(33000, "c1", missing))
out["run_dev_seed"] = outcome(lambda: ST.run(28145, "c1", missing))
out["scored_tour_no_env"] = outcome(lambda: ST.scored_tour(33000, "c1", missing, scored_seeds=[33000]))
out["seeds_after_no_env"] = sorted(ST.SCORED_SEEDS)
os.environ[ST.RUNNER_ENV] = str(tmp)
out["scored_tour_env"] = outcome(lambda: ST.scored_tour(33000, "c1", missing, scored_seeds=[33000, 33001]))
out["seeds_after_env"] = sorted(ST.SCORED_SEEDS)
out["scored_tour_env_unlisted"] = outcome(lambda: ST.scored_tour(33002, "c1", missing, scored_seeds=[33000]))
out["scored_tour_env_none"] = outcome(lambda: ST.scored_tour(33000, "c1", missing))
out["seeds_after_none"] = sorted(ST.SCORED_SEEDS)
out["fault_without_op"] = outcome(lambda: ST.scored_tour(28145, "c1", missing, fault="TF1"))
del os.environ[ST.RUNNER_ENV]
out["started_at_end"] = ST.simulation_started()

# command line (main), development and scored seed: same file names as before P-185
for args in (["--seed", "33000", "--tag", "t"], ["--seed", "28145"]):
    sys.argv = ["seq_tour.py", "--plan", missing, "--out", str(tmp / "cli")] + args
    ST.main()
out["cli_files"] = sorted(p.name for p in (tmp / "cli").iterdir())
out["cli_errors"] = {p.name: json.loads(p.read_text())["harness_error"].split(":")[0]
                     for p in (tmp / "cli").iterdir()}
out["started_after_cli"] = ST.simulation_started()

# split_arrays / write_outputs (the arrays main stored before P-185: trace {tr, phases}, signals {**sig})
w = tmp / "w"
w.mkdir()
tr = np.arange(6.0).reshape(3, 2)
rec = {"seed": 28145, "_trace": tr, "_signals": {"t": np.arange(3.0), "apB": np.ones(3)}}
arr = ST.split_arrays(rec)
out["split_keys"] = {k: sorted(v) for k, v in arr.items()}
out["rec_keys_after_split"] = sorted(rec)
ST.write_outputs(w, "28145_x", rec, arr)
out["w_files"] = sorted(p.name for p in w.iterdir())
z = np.load(w / "trace_28145_x.npz")
out["trace_npz"] = [sorted(z.files), bool(np.array_equal(z["tr"], tr)), list(z["phases"]) == list(ST.HO.PHASES)]
out["signals_npz"] = sorted(np.load(w / "signals_28145_x.npz").files)
out["split_empty"] = ST.split_arrays({"seed": 1})


# audit fields from fake inputs
class Obs:
    def __init__(self, valid, state):
        self.valid, self.state = valid, state


class Arm:
    model_audit = {"actuators_on_cube": [], "equalities_on_cube": [], "tendons_on_cube": [], "gravcomp_on_cube": [],
                   "n_cube_bodies": 27}

    class sim:
        numerical_failures = ["nan at step 3"]

    class d:
        time = 123.4565


moved = SOLVED.apply_all(parse("R U F' D2"))
t0 = ST.audit_t0_fields(Arm(), Obs(True, SOLVED))
t0m = ST.audit_t0_fields(Arm(), Obs(True, moved))
t0i = ST.audit_t0_fields(Arm(), Obs(False, None))
end = ST.audit_end_fields(Arm(), Obs(True, moved))
endi = ST.audit_end_fields(Arm(), Obs(False, None))
rebuilt = CubieCube(**{k: tuple(v) for k, v in end["final_observed_state"].items()})
out["t0"] = t0
out["t0_solved"] = [t0["t0_solved"], t0m["t0_solved"], t0i["t0_solved"], t0i["t0_observed_state"]]
out["end"] = end
out["endi_state"] = endi["final_observed_state"]
out["rebuilt_equal"] = rebuilt == moved and CubieCube(**{k: tuple(v) for k, v in t0["t0_observed_state"].items()}) \
    == SOLVED
out["json_roundtrip"] = json.loads(json.dumps(end)) == end
out["cubie_none"] = ST.cubie_state(None)
print("PROBE " + json.dumps(out, default=str))
'''


def _probe(tmp: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if k != _literal(SRC, "RUNNER_ENV")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    r = subprocess.run([sys.executable, "-c", _PROBE, str(SRC.parent), str(tmp)], capture_output=True, text=True,
                       env=env, timeout=300)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    line = next(x for x in r.stdout.splitlines() if x.startswith("PROBE "))
    return json.loads(line[len("PROBE "):])


_CACHE: dict = {}


def _p(tmp_path_factory) -> dict:
    if "p" not in _CACHE:
        _CACHE["p"] = _probe(tmp_path_factory.mktemp("seq_tour_probe"))
    return _CACHE["p"]


def test_p185_seed_guard(tmp_path_factory):
    p = _p(tmp_path_factory)
    assert p["started_after_reset"] is False
    assert p["run_scored_seed"].startswith("AssertionError")                 # run: scored seed refused
    assert p["run_dev_seed"].startswith("FileNotFoundError")                 # dev seed passes the guard (plan read)
    assert p["scored_tour_no_env"].startswith("RuntimeError: scored seeds are accepted only in an E9 runner worker")
    assert p["seeds_after_no_env"] == []
    assert p["scored_tour_env"].startswith("FileNotFoundError")              # admitted inside a runner worker
    assert p["seeds_after_env"] == [33000, 33001]
    assert p["scored_tour_env_unlisted"].startswith("AssertionError")        # only the manifest's seeds
    assert p["scored_tour_env_none"].startswith("AssertionError")            # no scored list: SEEDS_OK only
    assert p["seeds_after_none"] == []
    assert p["fault_without_op"].startswith("ValueError")
    assert p["started_at_end"] is False                                      # nothing reached a control step


def test_p185_command_line_file_names(tmp_path_factory):
    p = _p(tmp_path_factory)
    assert p["cli_files"] == ["tour_28145.json", "tour_33000_t.json"]        # no arrays: both stopped before a step
    assert p["cli_errors"] == {"tour_33000_t.json": "AssertionError", "tour_28145.json": "FileNotFoundError"}
    assert p["started_after_cli"] is False
    assert p["split_keys"] == {"trace": ["phases", "tr"], "signals": ["apB", "t"]}
    assert p["rec_keys_after_split"] == ["seed"]
    assert p["w_files"] == ["signals_28145_x.npz", "tour_28145_x.json", "trace_28145_x.npz"]
    assert p["trace_npz"] == [["phases", "tr"], True, True]
    assert p["signals_npz"] == ["apB", "t"]
    assert p["split_empty"] == {}


def test_p185_audit_fields_from_fake_inputs(tmp_path_factory):
    p = _p(tmp_path_factory)
    assert set(p["t0"]) == {"model_audit", "t0_solved", "t0_observed_state"}
    assert set(p["t0"]["model_audit"]) >= {"actuators_on_cube", "equalities_on_cube", "tendons_on_cube",
                                           "gravcomp_on_cube"}
    assert p["t0_solved"] == [True, False, False, None]
    assert set(p["end"]) == {"sim_time_s", "numerical_failures", "final_observed_state"}
    assert p["end"]["sim_time_s"] == 123.4565 and p["end"]["numerical_failures"] == ["nan at step 3"]
    st = p["end"]["final_observed_state"]
    assert [len(st[k]) for k in ("cp", "co", "ep", "eo")] == [8, 8, 12, 12]
    assert p["endi_state"] is None and p["cubie_none"] is None
    assert p["rebuilt_equal"] is True and p["json_roundtrip"] is True
