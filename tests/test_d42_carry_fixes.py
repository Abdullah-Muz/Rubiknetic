"""Tests of the D40 carry-RCA fixes (D42; approved P1, P2, P4). Fast: no simulation, no MuJoCo model is built.

- P1 (experiments/D28_g4_planner/compile.py): unwind_to / _grasp_continuous_with_app on synthetic joint vectors and on
  s28149's op 13 numbers; continuity_violations / continuity_fail on synthetic op lists and on the committed pilot plans
  seq_528149 (rejected at op 14, J3, 2 pi) and seq_528145 (continuous); compile() runs the check and both grasp
  candidate sites unwind (static).
- P2 / P4 (experiments/D28_g4_planner/seq_tour.py), imported in a subprocess with every MuJoCo model loader raising (as
  tests/test_d28_seq_tour_static.py): align_start, carry_segment_T, carry_loss_update and carry_audit on synthetic
  inputs; the carry rule on recorded D10 monitor samples (experiments/D42_carry_fixes/fixtures/carry_signals.npz:
  s28149 carry 3 fires at 280.0555 s, the held carries with the clean extremes do not fire).
- Static: the new controller code names no cube-state source, the carry rule and the A-empty test read monitor
  samples only, the carry audit is called only from the main loop's audit path, and the new stops test robot signals.
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
SEQ = D28 / "seq_tour.py"
COMP = D28 / "compile.py"
PLANS = D28 / "results" / "compiled" / "pilot_d10"
FIX = REPO / "experiments" / "D42_carry_fixes" / "fixtures" / "carry_signals.npz"
TWO_PI = 2 * np.pi
FORBIDDEN = {"core", "cubie", "cub", "ro", "observe", "poses", "tip_forces", "rel", "lattice_residual_deg", "dpose",
             "mark", "magnet_stats", "mark_stage", "infer_move", "obs", "obs0", "obs1", "expect", "turn_audit"}

sys.path.insert(0, str(D28))
try:
    import compile as CP  # noqa: E402
except Exception as ex:  # noqa: BLE001  (mujoco / D22 / D26 modules unavailable)
    CP = None
    _CP_ERR = repr(ex)

needs_cp = pytest.mark.skipif(CP is None, reason="compile.py not importable")


# ---- P1: compiler ---------------------------------------------------------------------------------------------------
@needs_cp
def test_unwind_to_moves_only_the_wrapped_joints_by_whole_turns():
    q = np.array([3.0, -3.0, -3.1, 2.0, 3.1, 1.0, -3.1])
    ref = np.array([-3.2, 3.2, 3.15, -2.0, -3.1, -1.0, 3.1])
    u = CP.unwind_to(q, ref)
    assert np.allclose(u - q, [-TWO_PI, 0, TWO_PI, 0, -TWO_PI, 0, TWO_PI])     # J2/J4/J6 never move
    assert np.all(np.abs(u - ref)[[0, 2, 4, 6]] <= np.pi)


@needs_cp
def test_unwind_to_keeps_exact_values_when_no_turn_is_needed():
    q = np.array([0.1234567890123, -0.0, 3.1, -1.0, -3.14, 0.5, 2.9])
    u = CP.unwind_to(q, q + 0.3)
    assert u.tobytes() == q.tobytes()                # bit-identical: continuous plans compile to the same bytes


@needs_cp
def test_s28149_op13_grasp_is_unwound_to_its_approach_pose():
    p = json.loads((PLANS / "seq_528149.json").read_text(encoding="utf-8"))
    c = p["ops"][13]["plan"]["chosen"]
    assert c["q_app"][2] == pytest.approx(3.13770, abs=1e-5) and c["q_grasp"][2] == pytest.approx(-3.12720, abs=1e-5)
    qg = CP._grasp_continuous_with_app(c["q_grasp"], c["q_app"])
    assert qg[2] == pytest.approx(c["q_grasp"][2] + TWO_PI) and abs(qg[2] - c["q_app"][2]) < 0.05
    assert np.array_equal(np.delete(qg, 2), np.delete(np.array(c["q_grasp"]), 2))


@needs_cp
def test_unwound_grasp_outside_the_joint_limits_is_dropped():
    q_app = np.zeros(7)
    q_app[2] = 6.2
    assert CP._grasp_continuous_with_app([0, 0, 0.1, 0, 0, 0, 0], q_app) is None      # 0.1 + 2 pi > JLIM
    assert CP._grasp_continuous_with_app([0, 0, -0.2, 0, 0, 0, 0], q_app)[2] == pytest.approx(TWO_PI - 0.2)


def _ar(q_start, wps, q_app, q_grasp):
    return {"op": "a_receive", "plan": {"qA_start": list(q_start), "chosen": {"waypoints": [list(w) for w in wps],
                                                                              "q_app": list(q_app),
                                                                              "q_grasp": list(q_grasp)}}}


def _carry(wps):
    return {"op": "carry", "plan": {"chosen": {"waypoints": [list(w) for w in wps]}}}


def _vec(**kw):
    v = np.zeros(7)
    for k, x in kw.items():
        v[int(k[1:]) - 1] = x
    return v


@needs_cp
def test_continuity_flags_a_carry_after_a_wrapped_grasp():
    q0 = np.zeros(7)
    app, grasp = _vec(j3=3.1377), _vec(j3=-3.1272)                   # s28149 op 13: the same posture 2 pi apart
    ops = [{"op": "turn", "plan": {"chosen": {}}}, _ar(q0, [q0, app], app, grasp),
           _carry([grasp, grasp + 0.05, grasp + 0.1])]
    v = CP.continuity_violations(ops, q0)
    assert [(x["op"], x["kind"], x["joint"]) for x in v] == [(2, "carry", 3)]
    assert v[0]["dev_rad"] == pytest.approx(TWO_PI, abs=1e-12)        # run-time J3 = -3.1272 + 2 pi vs -3.1272
    f = CP.continuity_fail(v)
    assert f["kind"] == "continuity" and "J3" in f["why"] and "P1" in f["why"] and f["op"] == 2
    # the P1 compiler's version: q_grasp unwound to q_app and the carry chained from it -> continuous
    g2 = CP.unwind_to(grasp, app)
    ops2 = ops[:1] + [_ar(q0, [q0, app], app, g2), _carry([g2, g2 + 0.05])]
    assert CP.continuity_violations(ops2, q0) == [] and CP.continuity_fail([]) is None


@needs_cp
def test_continuity_tolerance_is_0p2_rad_on_every_joint():
    q0 = np.zeros(7)
    assert CP.CONTINUITY_TOL == 0.2
    assert CP.continuity_violations([_carry([_vec(j2=0.19), _vec(j2=0.3)])], q0) == []
    v = CP.continuity_violations([_carry([_vec(j2=0.21), _vec(j2=0.3)])], q0)
    assert [(x["joint"], round(x["dev_rad"], 2)) for x in v] == [(2, 0.21)]


@needs_cp
def test_continuity_checks_transit_start_and_end_and_chains_carries():
    q0 = np.zeros(7)
    app = _vec(j1=1.0)
    bad_start = _ar(_vec(j4=0.5), [q0, app], app, app)                 # transit planned from another posture
    assert [x["check"][:13] for x in CP.continuity_violations([bad_start], q0)] == ["transit start"]
    bad_end = _ar(q0, [q0, _vec(j1=0.7)], app, app)                    # transit ends 0.3 rad short of q_app
    assert [x["check"][:11] for x in CP.continuity_violations([bad_end], q0)] == ["transit end"]
    c1, c2 = _carry([q0, _vec(j6=0.4)]), _carry([_vec(j6=0.4), _vec(j6=0.8)])
    assert CP.continuity_violations([c1, c2], q0) == []
    assert CP.continuity_violations([c1, _carry([q0, q0])], q0)[0]["op"] == 1


@needs_cp
def test_committed_pilot_plans_528149_rejected_528145_continuous():
    def q_start(name):
        ops = json.loads((PLANS / name).read_text(encoding="utf-8"))["ops"]
        return ops, ops[0]["nomA"]["q"]
    ops45, q0 = q_start("seq_528145.json")
    assert ops45[0]["op"] != "carry"                 # so its first nomA is A's start posture
    assert CP.continuity_violations(ops45, q0) == []
    ops49, _ = q_start("seq_528149.json")
    v = CP.continuity_violations(ops49, q0)
    assert [(x["op"], x["kind"], x["joint"]) for x in v] == [(14, "carry", 3)]
    assert v[0]["dev_rad"] == pytest.approx(TWO_PI, abs=1e-3)


def test_compiler_runs_the_check_and_unwinds_both_candidate_sites():
    tree = ast.parse(COMP.read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Compiler")
    fns = {f.name: f for f in cls.body if isinstance(f, ast.FunctionDef)}
    src = ast.unparse(fns["compile"])
    assert "continuity_fail(continuity_violations(res['ops'], qA))" in src
    for name, n in (("transit", 2), ("turn_y", 1)):
        calls = [c for c in ast.walk(fns[name]) if isinstance(c, ast.Call)
                 and getattr(c.func, "id", None) == "_grasp_continuous_with_app"]
        assert len(calls) == n, (name, len(calls))
        keys = [ast.unparse(k) for d in ast.walk(fns[name]) if isinstance(d, ast.Dict) for k in d.keys if k]
        assert "'q_grasp'" in keys
        # every candidate's q_grasp is the unwound qg, never the raw IK solution
        for d in ast.walk(fns[name]):
            if isinstance(d, ast.Dict) and any(ast.unparse(k) == "'q_grasp'" for k in d.keys if k) \
                    and any(ast.unparse(k) == "'gid'" for k in d.keys if k) \
                    and not any(ast.unparse(k) == "'path'" for k in d.keys if k):
                v = d.values[[ast.unparse(k) if k else None for k in d.keys].index("'q_grasp'")]
                assert ast.unparse(v) == "qg", (name, ast.unparse(d))


def test_no_assert_in_the_changed_scored_path_functions():
    for path, names in ((COMP, {"unwind_to", "_grasp_continuous_with_app", "continuity_violations",
                                "continuity_fail"}),
                        (SEQ, {"align_start", "carry_segment_T", "carry_rule_state", "carry_loss_update",
                               "carry_rule_log", "carry_audit"})):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for fn in (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names):
            assert not [n for n in ast.walk(fn) if isinstance(n, ast.Assert)], (path.name, fn.name)


# ---- P2 / P4: executor helpers (subprocess; no model) ---------------------------------------------------------------
_PROBE = r'''
import json, sys
import numpy as np
import mujoco


def _boom(*a, **k):
    raise RuntimeError("MuJoCo model load attempted")


for _n in ("from_xml_string", "from_xml_path", "from_binary_path"):
    setattr(mujoco.MjModel, _n, staticmethod(_boom))
mujoco.MjSpec.compile = _boom
sys.path.insert(0, sys.argv[1])
import seq_tour as ST

plans, fix = sys.argv[2], sys.argv[3]
out = {}
TP = 2 * np.pi

# align_start on s28149 op 14: A's commanded joints = op 13's grasp reached from q_app (local IK), the path as compiled
p = json.load(open(plans + "/seq_528149.json"))
c13, w14 = p["ops"][13]["plan"]["chosen"], p["ops"][14]["plan"]["chosen"]["waypoints"]
q_rt = np.array(c13["q_grasp"], float)
q_rt[2] += TP
g = ST.align_start(q_rt, w14)
W0 = np.array(w14, float)
out["s49"] = {"shift": g["shift_rad"], "ok": g["ok"], "dev": g["start_dev_rad"], "shifted": g["shifted"],
              "first_step_unshifted": float(np.abs(W0[1] - q_rt).max()),
              "first_step": float(np.abs(g["waypoints"][1] - q_rt).max()),
              "cols_equal_except_j3": bool(np.array_equal(np.delete(g["waypoints"], 2, 1), np.delete(W0, 2, 1))),
              "j3_shift": float(np.max(np.abs(g["waypoints"][:, 2] - W0[:, 2] - TP)))}
# continuous path: unchanged values; small offset: ok; 0.3 rad on J2: stop; whole turn + 0.25 residual: no shift, stop
W = np.cumsum(np.full((5, 7), 0.01), axis=0) + np.array([0.3, -0.2, 1.0, 1.2, -1.0, 0.8, 2.0])
g = ST.align_start(W[0] + 0.05, W.tolist())
out["cont"] = [g["shifted"], g["ok"], bool(np.asarray(g["waypoints"]).tobytes() == W.tobytes()), round(g["start_dev_rad"], 6)]
q = W[0].copy(); q[1] += 0.3
g = ST.align_start(q, W.tolist())
out["j2_off"] = [g["shifted"], g["ok"], g["joint"]]
q = W[0].copy(); q[4] += TP + 0.25
g = ST.align_start(q, W.tolist())
out["turn_plus_residual"] = [g["shifted"], g["ok"], g["joint"]]
q = W[0].copy(); q[6] -= TP
g = ST.align_start(q, W.tolist())
out["neg_turn"] = [g["shifted"], g["ok"], g["shift_rad"][6] / TP]
Wl = W.copy(); Wl[:, 0] = np.linspace(-0.2, -0.3, 5)
q = Wl[0].copy(); q[0] += TP                              # shifted column would reach 2 pi - 0.2 ... still inside
g = ST.align_start(q, Wl.tolist())
out["limit_inside"] = [g["shifted"], g["ok"]]
Wl[:, 0] = np.linspace(-0.005, 0.02, 5)                    # shifted by +2 pi: 2 pi + 0.02 > JLIM
q = Wl[0].copy(); q[0] += TP
g = ST.align_start(q, Wl.tolist())
out["limit_outside"] = [g["shifted"], g["ok"]]

# carry_segment_T
nom = ST.CARRY_T / 36
z = np.zeros(7)
out["seg"] = {"nom": nom, "small_first": ST.carry_segment_T(z, z + 0.1, True),
              "big_first": ST.carry_segment_T(z, z + 6.29, True), "later_0p4": ST.carry_segment_T(z, z + 0.4, False),
              "later_0p6": ST.carry_segment_T(z, z + 0.6, False), "first_0p2": ST.carry_segment_T(z, z + 0.2, True),
              "rate_max": ST.CARRY_RATE_MAX, "transit": ST.TRANSIT_RATE}

# carry_loss_update on synthetic samples
band = tuple(ST.SG.THRESHOLDS[ST.SG.ACTIVE]["band"]["apA"])
out["band"] = band


def run(seq):
    st = ST.carry_rule_state()
    for i, (ap, f, tr) in enumerate(seq):
        ST.carry_loss_update(st, {"t": i * 0.005, "apA": ap, "f": np.array(f, float), "track_mm": tr}, band)
    return st


base = [(55.7, [0, 0, -1.0], 2.0)] * 25
out["rule_clean"] = run(base)["fired"]
out["rule_one_out"] = run(base + [(54.9, [0, 0, -1.0], 2.0)] + base)["fired"]
f = run(base + [(54.9, [0, 0, -1.0], 2.0), (54.8, [0, 0, -1.0], 2.0)])["fired"]
out["rule_two_out"] = [f["sample"], f["why"]]
f = run(base + [(55.7, [0, 5.1, -1.0], 2.0)])["fired"]
out["rule_ft_5p1"] = None if f is None else [f["sample"], f["why"]]
out["rule_ft_4p9"] = run(base + [(55.7, [0, 4.9, -1.0], 2.0)])["fired"]
out["rule_ft_in_ref_window"] = run([(55.7, [0, 9.0, -1.0], 2.0)] + base)["fired"]
f = run(base + [(55.7, [0, 0, -1.0], 10.1)])["fired"]
out["rule_track"] = [f["sample"], f["why"]]
out["rule_track_10"] = run(base + [(55.7, [0, 0, -1.0], 10.0)])["fired"]
st = run(base + [(54.9, [0, 0, -1.0], 2.0), (54.8, [0, 0, -1.0], 2.0), (55.7, [0, 0, -1.0], 30.0)])
out["rule_keeps_first"] = [st["fired"]["sample"], st["n"], st["track_max_mm"]]
out["rule_log_keys"] = sorted(ST.carry_rule_log(st))

# recorded D10 samples
z = np.load(fix)
meta = json.loads(str(z["meta"]))
rec = {}
for name in meta["carries"]:
    st = ST.carry_rule_state()
    for i in range(len(z[name + "|t"])):
        ST.carry_loss_update(st, {"t": float(z[name + "|t"][i]), "apA": float(z[name + "|apA"][i]),
                                  "f": z[name + "|f"][i], "track_mm": float(z[name + "|track_mm"][i])}, band)
    rec[name] = {"fired": st["fired"], "apA_min": st["apA_min"], "apA_max": st["apA_max"], "dF": st["dF_max_N"],
                 "track": st["track_max_mm"], "n": st["n"]}
out["recorded"] = rec

# carry_audit
ok = {"unsupported_steps": 0, "robot_cube_nonpad": 0, "arm_arm": 0, "robot_table": 0, "robot_stand": 0,
      "robot_block": 0, "cube_stand": 0, "pen_cubie": 0.05}
out["audit_clean"] = ST.carry_audit([ok, ok, ok], 0.5)
out["audit_lost"] = ST.carry_audit([ok, {**ok, "unsupported_steps": 13445, "arm_arm": 1, "pen_cubie": 0.38}], 0.5)
out["audit_stand"] = ST.carry_audit([{**ok, "robot_stand": 1}, {**ok, "cube_stand": 2}], 0.5)
out["audit_missing"] = ST.carry_audit([{k: v for k, v in ok.items() if k != "arm_arm"}], 0.5)
out["audit_pen"] = ST.carry_audit([{**ok, "pen_cubie": 0.6}], 0.5)
out["consts"] = {"tol": ST.START_TOL_RAD, "ap_n": ST.CARRY_AP_N, "ft": ST.CARRY_FT_N, "track": ST.CARRY_TRACK_MM,
                 "ref": ST.CARRY_FT_REF_N, "empty": ST.A_EMPTY_MM, "known": list(ST.KNOWN_STOPS),
                 "start_stop": ST.START_STOP, "carry_stop": ST.CARRY_STOP}
print("PROBE " + json.dumps(out, default=float))
'''

_CACHE: dict = {}


def _p() -> dict:
    if "p" not in _CACHE:
        env = {k: v for k, v in os.environ.items() if k != "E9_SCORED_G4_RESULTS"}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        r = subprocess.run([sys.executable, "-c", _PROBE, str(D28), str(PLANS), str(FIX)], capture_output=True,
                           text=True, env=env, timeout=300)
        assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
        _CACHE["p"] = json.loads(next(x for x in r.stdout.splitlines() if x.startswith("PROBE "))[len("PROBE "):])
    return _CACHE["p"]


needs_probe = pytest.mark.skipif(CP is None or not FIX.exists(), reason="seq_tour dependencies or fixture missing")


@needs_probe
def test_p2_guard_shifts_s28149_op14_by_one_turn_on_j3():
    s = _p()["s49"]
    assert s["shifted"] and s["ok"] and s["shift"][2] == pytest.approx(TWO_PI)
    assert [x for i, x in enumerate(s["shift"]) if i != 2] == [0.0] * 6
    assert s["first_step_unshifted"] == pytest.approx(6.292, abs=2e-3)      # what the D10 tour commanded in 0.167 s
    assert s["first_step"] < 0.1 and s["dev"] < 0.05                        # after the shift: an ordinary carry start
    assert s["cols_equal_except_j3"] and s["j3_shift"] < 1e-12


@needs_probe
def test_p2_guard_leaves_continuous_paths_and_stops_on_offsets():
    p = _p()
    assert p["cont"] == [False, True, True, 0.05]                            # values unchanged, bit for bit
    assert p["j2_off"] == [False, False, 2]                                  # 0.3 rad on J2: SAFE_STOP
    assert p["turn_plus_residual"] == [False, False, 5]                      # a turn + 0.25 rad: not a whole turn
    assert p["neg_turn"] == [True, True, -1.0]
    assert p["limit_inside"] == [True, True] and p["limit_outside"] == [False, False]
    c = p["consts"]
    assert c["tol"] == 0.2 and c["start_stop"] == "carry/transit start discontinuity"
    assert c["known"] == ["A2/I1 failed", "carry/transit start discontinuity"]


@needs_probe
def test_p2_carry_speed_cap_only_above_the_cap():
    s = _p()["seg"]
    assert s["nom"] == 6.0 / 36 and s["transit"] == 0.8 and s["rate_max"] == pytest.approx(3.0)
    assert s["small_first"] == s["nom"]                                      # 0.1 rad < 0.8 rad/s x 0.167 s
    assert s["big_first"] == pytest.approx(6.29 / 0.8)                       # the s28149 whip would take 7.9 s
    assert s["first_0p2"] == pytest.approx(0.25)
    assert s["later_0p4"] == s["nom"]                                        # planned segments < 0.5 rad: never capped
    assert s["later_0p6"] == pytest.approx(0.2)


@needs_probe
def test_p4_rule_on_synthetic_samples():
    p = _p()
    assert tuple(p["band"]) == (55.01, 56.51)
    assert p["rule_clean"] is None and p["rule_one_out"] is None
    assert p["rule_two_out"] == [27, ["A aperture out of band"]]
    assert p["rule_ft_5p1"] == [26, ["B F/T change"]] and p["rule_ft_4p9"] is None
    assert p["rule_ft_in_ref_window"] is None                                # the reference window is not judged
    assert p["rule_track"] == [26, ["B tracking error"]] and p["rule_track_10"] is None
    assert p["rule_keeps_first"] == [27, 28, 30.0]
    assert p["rule_log_keys"] == ["apA_max_mm", "apA_min_mm", "dF_max_N", "f_ref_N", "fired", "samples",
                                  "track_max_mm"]
    c = p["consts"]
    assert (c["ap_n"], c["ft"], c["track"], c["ref"], c["empty"]) == (2, 5.0, 10.0, 20, 45.0)
    assert c["carry_stop"] == "carry loss suspected"


@needs_probe
def test_p4_rule_on_recorded_d10_carries():
    rec = _p()["recorded"]
    lost = rec.pop("lost_s28149_c3")
    assert lost["fired"]["t"] == pytest.approx(280.0555, abs=1e-6) and lost["fired"]["sample"] == 30
    assert lost["fired"]["why"] == ["A aperture out of band"] and lost["fired"]["t"] <= 280.06
    assert len(rec) >= 3
    for name, r in rec.items():                     # the held carries holding each clean extreme: silent, with margin
        assert r["fired"] is None, name
        assert 55.01 + 0.5 < r["apA_min"] and r["apA_max"] < 56.51 - 0.5, name
        assert r["dF"] < 1.0 and r["track"] < 5.0 and r["n"] >= 1398, name


@needs_probe
def test_p4_carry_audit_checks():
    p = _p()
    assert p["audit_clean"] == []
    assert p["audit_lost"] == ["ok_support", "ok_no_arm_arm"]
    assert p["audit_stand"] == ["ok_no_stand_block"]
    assert p["audit_missing"] == ["ok_no_arm_arm"]
    assert p["audit_pen"] == ["ok_penetration_cubie"]


# ---- static: controller blindness of the new code ------------------------------------------------------------------
def _tree():
    return ast.parse(SEQ.read_text(encoding="utf-8"))


def _names(node) -> set[str]:
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            out.add(n.value)
    return out


def _funcs(tree) -> dict:
    out: dict = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef):
            out.setdefault(n.name, []).append(n)
    return out


def _sample_keys(fn, var):
    return {n.slice.value for n in ast.walk(fn) if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name)
            and n.value.id == var and isinstance(n.slice, ast.Constant)}


def test_new_controller_code_never_names_cube_state():
    F = _funcs(_tree())
    for name in ("align_start", "carry_segment_T", "carry_rule_state", "carry_loss_update", "carry_rule_log",
                 "a_empty", "move_A_watched", "carry", "turn", "a_receive"):
        assert name in F, name
        for fn in F[name]:
            assert not _names(fn) & FORBIDDEN, (name, _names(fn) & FORBIDDEN)


def test_carry_rule_and_a_empty_read_monitor_samples_only():
    F = _funcs(_tree())
    (rule,) = F["carry_loss_update"]
    assert _sample_keys(rule, "s") == {"apA", "f", "track_mm", "t"}
    assert not {n.attr for n in ast.walk(rule) if isinstance(n, ast.Attribute)} & {"xpos", "xquat", "contact",
                                                                                     "sensordata", "qpos"}
    (ae,) = F["a_empty"]
    keys = {n.slice.value for n in ast.walk(ae) if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant)
            and isinstance(n.slice.value, str)}
    assert keys == {"apA"}
    (on,) = F["on_sample"]
    assert "carry_loss_update" in {getattr(c.func, "id", None) for c in ast.walk(on) if isinstance(c, ast.Call)}


def test_carry_audit_called_only_in_the_main_loop_audit_path():
    tree = _tree()
    calls = []
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "carry_audit":
            fn = n
            while fn in parents and not isinstance(fn, ast.FunctionDef):
                fn = parents[fn]
            calls.append(fn.name)
            # its result feeds missed_detections only: the statement after it appends, never stops
            stmt = n
            while not isinstance(stmt, ast.Assign):
                stmt = parents[stmt]
            assert ast.unparse(stmt.targets[0]) == "failed"
    assert calls == ["run"]
    run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run")
    ifs = [n for n in ast.walk(run) if isinstance(n, ast.If) and ast.unparse(n.test) == "failed"]
    assert len(ifs) == 1
    body = ast.unparse(ifs[0])
    assert "missed_detections" in body and "break" not in body and "safe_stop" not in body


def test_new_stops_set_the_existing_record_fields():
    src = ast.unparse(_tree())
    assert src.count("'state': 'KNOWN' if stop in KNOWN_STOPS else 'UNKNOWN'") == 3     # b_receive, a_receive, carry
    assert "return (out, 'A2/I1 failed (A separated)' if sep else 'A2/I1 failed (A empty)')" in src
