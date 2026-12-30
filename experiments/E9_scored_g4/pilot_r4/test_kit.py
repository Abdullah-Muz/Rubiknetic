"""Tests of practice round 4's kit. No simulation, no MuJoCo model. The way through the whole round (test_whole_way*) flies made-up records in a throwaway clone and needs a git that works under Linux."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
K = "experiments/E9_scored_g4/pilot_r4"
sys.path.insert(0, str(HERE))


def load(name):
    spec = importlib.util.spec_from_file_location(f"pr4_kit_{name}", HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


S, RL, G, GA, PA, TR, RD = (load(n) for n in ("starts", "round_list", "gaps_aimed", "gaps_after", "proof_run_a", "turn_reading", "reading"))


# ---- the rule for starts ---------------------------------------------------------------------------------------------------------
def begin(k=2, boot="b1"):
    return {"what": "begin", "k": k, "boot": boot, "kernel_last": ""}


def end(exit, ctrl_c=False, records=3, mine=0, others=0):
    return {"what": "end", "exit": exit, "ctrl_c": ctrl_c, "records": records, "kills_ours": mine, "kills_others": others}


BROKEN = "INTERRUPTED after 17170 s: BrokenProcessPool: A process in the process pool was terminated abruptly. Resume with the same command.\nstart2 exit 3\n"


@pytest.mark.parametrize("b, e, log, boot, want", [
    (begin(), end(0), "complete: 9", "b1", "complete"),
    (begin(1), end(3, records=1), "start 1: ...\nstart1 exit 3\n", "b1", "planned"),
    (begin(1), end(3, records=0), BROKEN, "b1", "inside"),
    (begin(), end(2), "REFUSED", "b1", "refused"),
    (begin(), None, "RECORD PR4/s28173", "b2", "outside: restart"),
    (begin(), None, "RECORD PR4/s28173", "b1", "outside: window"),
    (begin(), end(130, True), "", "b1", "outside: by hand"), (begin(), end(143), "", "b1", "outside: by hand"), (begin(), end(129), "", "b1", "outside: by hand"),
    (begin(), end(3, mine=1), BROKEN, "b1", "outside: memory"),
    (begin(), end(3), "INTERRUPTED after 21600 s: low memory before tour PR4/s28175: free 1.2 < ...", "b1", "outside: no memory"),
    (begin(), end(137), "", "b1", "outside: killed"),
    (begin(), end(3, others=1), BROKEN, "b1", "not known"),
    (begin(), end(1, others=1), "Traceback (most recent call last)", "b1", "inside"),
    (begin(), end(3), BROKEN, "b1", "inside"), (begin(), end(1), "Traceback (most recent call last)", "b1", "inside"), (begin(), end(139), "", "b1", "inside")])
def test_the_cause_of_a_break_needs_no_judgement(b, e, log, boot, want):
    assert S.cause(b, e, log, boot) == want


REAL = [m[0] for m in re.finditer(r"Out of memory: Killed process \d+ \(python\)[^\"]*", (REPO / "experiments/D36_pilot_report/results/pr3_pilot_final_v8_pr3_check.json").read_text())]                        # kernel lines quoted in round 3's report


def notes(*processes, line=None, seen=100.0):
    """What the launcher has noted: (name, kB, last seen, gone, ours); and one real kernel line of round 3."""
    m = S.KILL.search(line or REAL[0])
    return {"kills": [{"at": 1.0, "seen": seen, "name": m[1], "kb": int(m[2])}], "processes": {str(i): dict(zip(("name", "kb", "last", "gone", "ours"), p)) for i, p in enumerate(processes)}}


def test_a_kill_is_ours_by_name_size_and_time_never_by_number_or_guess():
    sizes = sorted({int(S.KILL.search(x)[2]) for x in REAL})
    assert sizes == [1153344, 1165072, 1644980] and all(S.KILL.search(x)[1] == "python" for x in REAL)          # round 3's three python processes; ours was the smallest one
    kb = 1153344
    mine, other = ("python", kb + 3000, 97.0, True, True), ("python", kb - 4000, 96.0, True, False)
    assert S.ours(notes(mine)) == (1, 0)
    assert S.ours(notes(mine, ("python", 9000, 97.0, True, True), ("python", kb, 100.0, False, False))) == (1, 0)      # others that are still there, or ours of other sizes, do not matter
    assert S.ours(notes(mine, line=REAL[[S.KILL.search(x)[2] for x in REAL].index("1165072")])) == (0, 1)              # round 3's nearest in size, 1.0 percent larger: not ours
    for bad in (("python", kb + 7000, 97.0, True, True), ("python3", kb, 97.0, True, True), ("python", kb, 60.0, True, True), ("python", kb, 100.0, False, True)):         # size, name, time, still alive
        assert S.ours(notes(bad)) == (0, 1), bad
    assert S.ours(notes(mine, other)) == (0, 1)                                                                        # another python of our size went at the same time: not known
    assert S.ours(notes()) == (0, 1) and S.ours({"kills": [], "processes": {}}) == (0, 0)


@pytest.mark.skipif(sys.platform != "linux", reason="/proc")
def test_the_launcher_notes_name_and_size_of_its_processes(tmp_path):
    f, k = tmp_path / "watch.json", tmp_path / "kernel"
    k.write_text("[5.0] Out of memory: Killed process 1 (python) total-vm:1kB\n")
    c = subprocess.run(["bash", "-c", f"{sys.executable} -B {HERE}/starts.py watch {f} $(ps -o pgid= -p $$ | tr -d ' ') 0.1 & W=$!; sleep 1.2 & X=$!; sleep 0.8; grep VmSize /proc/$X/status; "
                        f"echo '[6.0] Out of memory: Killed process 99 (secret-name) total-vm:77kB, x' >> {k}; sleep 0.9; kill $W; wait $W"], capture_output=True, text=True, start_new_session=True, env={**os.environ, "PR4_KERNEL": str(k)})
    w = json.loads(f.read_text())
    assert {"at": 6.0, "name": "another", "kb": 77} == {a: b for a, b in w["kills"][0].items() if a != "seen"} and len(w["kills"]) == 1        # only new lines, and no foreign name
    x = [p for p in w["processes"].values() if p["name"] == "sleep" and p["kb"] == int(c.stdout.split()[1])]
    assert x and all(p["ours"] for p in x) and any(p["gone"] for p in x)
    assert "secret" not in f.read_text()


def test_which_start_is_allowed():
    x = lambda c, t: {"cause": c, "tour": t}  # noqa: E731
    assert S.verdict([], 0) is None
    assert S.verdict([x("planned", "a"), x("inside", "b"), x("outside: memory", "b"), x("inside", "c")], 4) is None
    assert "tour b broke off twice" in S.verdict([x("inside", "b"), x("outside: window", "c"), x("inside", "b")], 3)
    assert "tour b broke off twice" in S.verdict([x("not known", "b"), x("inside", "b")], 3) and S.verdict([x("not known", "b"), x("not known", "c")], 3) is None
    assert "6 starts used" in S.verdict([x("outside: window", "c")] * 6, 6)
    assert S.verdict([x("inside", "b"), x("complete", None)], 3) == "ended"
    from importlib import import_module
    sys.path.insert(0, str(REPO))
    assert S.MOST == import_module("experiments.E9_scored_g4.criteria").MAX_STARTS


# ---- list and readiness --------------------------------------------------------------------------------------------------------------
def test_only_the_whole_block_of_seeds():
    for bad in ([28173], list(range(28163, 28173)), list(range(28174, 28184))):
        with pytest.raises(SystemExit):
            RL.make(bad)
    assert RL.SEEDS == list(range(28173, 28183))


def later(*more, reached=True):
    rows = [{"posture": p, "path": w, "op": 3, "word": "free", "below_5_mm": [], "nearest": {"mm": 9.0}} for p in ("back", "still turned") for w in ("arm A turns back with the cube", "turn")]
    return {"reached": reached, "what": "the turned target", "rows": [*rows, *[{**rows[0], **m} for m in more]]}


def result(paths=(), programs=None, angle=12.0, after=None):
    row = {"used_by_trial": True, "word": "free", "op": 1, "path": "transit", "below_5_mm": [], "nearest": {"mm": 9.1}}
    import gzip                                                                                    # the programs that made round 4's result; D64 has learnt the angles since then
    P = programs or json.loads(gzip.decompress((HERE / "gaps_paths.json.gz").read_bytes()))["body"]["inputs"]["programs"]
    return ({"plans": {"528173": {"plan_sha256": "x", "receives": {"2": {"with the angle": {"reached": angle is not None, **({"least_mm": angle} if angle is not None else {})}, "after": after or later()}}}}},
            {"body": {"inputs": {"programs": P}, "plans": {"p": {"draw": 528173, "plan_sha256": "x", "paths": [row, *[{**row, **r} for r in paths]]}}}})


def test_the_paths_after_an_aimed_receive_stop_the_work_too():
    assert G.together(*result())["plans"]["528173"]["paths_after_an_aimed_receive"] == 4
    for bad in ({"word": "touches"}, {"word": "not measured"}, {"below_5_mm": [{"mm": 4.2}]}):
        (x,) = G.together(*result(after=later(bad)))["to_ask_about"]
        assert "after receive 2" in x
    assert "NOT REACHED" in G.together(*result(after=later(reached=False)))["to_ask_about"][0]
    short = later()
    short["rows"] = [r for r in short["rows"] if r["posture"] == "back"]
    with pytest.raises(SystemExit):
        G.together(*result(after=short))
    a, p = result()
    del a["plans"]["528173"]["receives"]["2"]["after"]
    with pytest.raises(KeyError):
        G.together(a, p)


class FakeScene:
    """The measuring program without shapes: writes down which path was asked with which posture of arm A. The hand pose is x, y, z and the joints are that same point, so the wanted pose can be read off."""

    def __init__(self, far=None):
        ns = types.SimpleNamespace
        self.asked, self.far, self.step = [], far, 0.01
        self.c = ns(mA=None, dA=None, G={"C": np.zeros(3)}, q_pre=np.zeros(7), b_conf=lambda g, d: {"q": np.r_[np.zeros(6), np.pi / 2]})
        self.TT = ns(DEPTHS={"c1": 0.014}, LY=ns(ik=self.ik), fk=lambda m, d, q: (np.array(q[:3]), np.eye(3)))
        self.RC = ns(APPROACH=0.04, quat_of=lambda R: [1, 0, 0, 0])
        self.sc = ns(set_cube=lambda *a: None, set_arm=lambda *a: None, d=ns(mocap_pos={0: 0}, mocap_quat={0: 0}), mocap={"cube_full": 0})

    def ik(self, m, d, body, p, R, seeds):
        self.last = (np.array(p), np.array(R))
        if self.far == "beyond" or self.far == "back" and np.allclose(R, self.R0):
            return np.r_[p, np.zeros(4)], 5e-5, 0.0                                # 0.05 mm away: the planner's tolerance (0.1 mm) would let it pass
        return np.r_[p, np.zeros(4)], 1e-9, 1e-9

    def rolled(self, k, roll):
        return np.zeros(7)

    def begin(self):
        pass

    def pose(self, roles, corotating=None, at=None):
        pass

    def end(self, path, **k):
        return {"path": path}

    def note(self, name, o, q, r):
        self.asked.append((name, np.array(q), dict(r), copy.deepcopy(o)))
        return [{"path": "turn" if name == "turn" else name}], q

    def op_turn(self, o, q, r, d):
        return self.note("turn", o, q, r)

    def op_carry(self, o, q, r, d):
        return self.note("carry", o, q, r)

    def op_b_receive(self, o, q, r, d):
        return self.note("b_receive", o, q, r)

    def op_a_receive(self, o, q, r, d):
        return [{"path": "A leaves its old grasp"}, {"path": "transit"}], q


import copy  # noqa: E402
import types  # noqa: E402

import aim  # noqa: E402


def aimed_receive(k=16, far=None):
    ops = json.loads((HERE / "proof_a/seq_887114.json").read_bytes())["ops"]
    M, hand = FakeScene(far), aim.angles(ops)[0][k]
    ch = [o for o in ops if o["op"] in ("a_receive", "b_receive")][k - 1]["plan"]["chosen"]
    M.R0 = np.array(ch["R_grasp"])
    return M, GA.after(M, lambda x: x, aim.turned, ops, k, hand), ch, hand, ops


def test_which_paths_are_measured_with_which_posture():
    M, r, ch, hand, ops = aimed_receive()                                       # 887114: receive 16, F2, then a carry
    p, (p1, _) = np.array(ch["p_grasp"]), aim.turned(np.array(ch["p_grasp"]), np.array(ch["R_grasp"]), np.zeros(3), hand)
    assert [x[0] for x in M.asked] == ["turn", "carry"] * 2 and r["reached"]
    back, still = M.asked[0][1], M.asked[2][1]
    assert np.allclose(back[:3], [p1[0], p[1], p[2]]) and np.allclose(still[:3], p1)              # planned place except along x; and wholly turned
    for i in (1, 3):
        o = M.asked[i][3]
        assert np.allclose(o["plan"]["chosen"]["waypoints"][0], M.asked[i][1])               # the carry leaves from there
    assert ops[[i for i, o in enumerate(ops) if o["op"] == "carry"][-1]]["plan"]["chosen"]["waypoints"][0] != M.asked[1][3]["plan"]["chosen"]["waypoints"][0]          # the plan itself is unchanged
    assert [x["path"] for x in r["rows"]] == ["arm A turns back with the cube", "turn", "carry", "turn", "carry"]
    M, r, *_ = aimed_receive(8)                                                  # receive 8, U2, then a carry as well
    assert {x["posture"] for x in r["rows"]} == {"back", "still turned"}


def test_the_command_that_measures_one_plan(tmp_path, monkeypatch, capsys):
    row = {"path": "turn", "op": 3, "word": "free", "below_5_mm": [], "nearest": {"mm": 9.0}, "posture": "back"}
    monkeypatch.setitem(sys.modules, "clearance_remeasure", types.SimpleNamespace(Measure=lambda c: None))
    monkeypatch.setitem(sys.modules, "gaps_after", types.SimpleNamespace(tools=lambda: (None, None), after=lambda *a: {"reached": True, "rows": [row]}))
    monkeypatch.setattr(G, "one", lambda *a: {"reached": True, "least_mm": 12.0})
    assert G.measure(tmp_path / "x.json", HERE / "proof_a/seq_887114.json") == 0
    d = json.loads((tmp_path / "x.json").read_bytes())["plans"]["887114"]
    assert set(d["receives"]) == {"4", "8", "16"} and all(v["after"]["rows"] and v["with the angle"]["least_mm"] == 12.0 for v in d["receives"].values())
    assert "smallest (9.0, 'back', 'turn')" in capsys.readouterr().out


def test_until_arm_a_lets_go():
    ops = [{"op": "a_receive"}, {"op": "turn"}, {"op": "turn"}, {"op": "b_receive"}, {"op": "a_receive"}, {"op": "turn"}]
    M = FakeScene()
    assert [x["path"] for x in GA.follow(M, ops, 0, np.ones(7), 0.0)] == ["turn", "turn", "b_receive", "A leaves its old grasp"]
    assert [x["path"] for x in GA.follow(FakeScene(), ops[:2], 0, np.ones(7), 0.0)] == ["turn"]


def test_a_target_out_of_reach_is_found_before_the_tours():
    for far in ("beyond", "back"):
        _, r, *_ = aimed_receive(far=far)
        assert r["reached"] is False
        assert "NOT REACHED" in G.together(*result(after=r))["to_ask_about"][0]
    src = (REPO / "experiments/D26_handoff_pilot/handoff.py").read_text(encoding="utf-8")
    assert "assert e < 1e-5 and er < 1e-3" in src and (GA.POS_M, GA.ROT_DEG) == (1e-5, 1e-3)                       # the robot's own tolerance


def test_the_robot_turns_back_before_the_turn():
    """gaps_after.py rests on it: do_turn re-centres first, towards the planned direction, and leaves out x."""
    src = (REPO / "experiments/D28_g4_planner/seq_tour.py").read_text(encoding="utf-8")
    assert '    def do_turn(tag, op, nomA, fault=None):\n        recentre(tag, "A", nomA, skip_x=FUSE)\n' in src
    assert "h.a_ik_local(np.array(d.ctrl[arm.aA], float), e, Rm_.T @ Rn)" in src and "RECENTRE_MAX = 0.005" in src and 'nomA = nominal_A(op["nomA"])' in src


def test_gaps_stop_the_work_and_replace_nothing():
    assert G.together(*result())["to_ask_about"] == []
    assert G.together(*result([{"word": "below the planner's limit"}, {"word": "touches", "used_by_trial": False}]))["to_ask_about"] == []
    for bad in ({"word": "touches"}, {"word": "not measured"}, {"below_5_mm": [{"mm": 4.0}]}):
        assert len(G.together(*result([bad]))["to_ask_about"]) == 1
    x = G.together(*result([{"word": "below the planner's limit"}, {"known_open_hand_mm": 2.23}]))["plans"]["528173"]["named_but_no_reason_to_stop"]
    assert x == {"below_the_planners_own_limit": ["step 1, transit: 9.1 mm"], "arm_Bs_open_fingertip_beside_the_cube_mm": 2.23}
    assert len(G.together(*result(angle=4.9))["to_ask_about"]) == len(G.together(*result(angle=None))["to_ask_about"]) == 1
    with pytest.raises(SystemExit):
        G.together(*result(programs={"gap_check.py": "other"}))


# ---- proof run A: the comparison ---------------------------------------------------------------------------------------------------------
def pair():
    ops = ["turn:L2", "b_receive", "a_receive", "turn:R2", "b_receive", "a_receive", "turn:U'"]
    look = {"t0": 1.0, "t1": 1.15, "mean_N": 0.7, "slope_N_s": 0.1, "apB_mm": 55.2, "decision": "ok"}
    R = np.eye(3).tolist()
    old = {"ops": ops, "A7d_log": [{"k": 1, "result": "ok", "windows": [look], "t_decision": 1.15}, {"k": 3, "result": "ok", "windows": [look], "t_decision": 1.15}], "online_rules": {"R2": 1}, "handoff_logs": {"1": {"A7d": [1]}, "3": {"A7d": [{"k": 3, "result": "ok"}]}}, "aimed_at": {"t2": [0.1, 0.2, -0.0]},
           "turn_logs": {"t2": {"face": "R2"}, "t4": {"face": "U'"}}, "phase_end_core_pose": {f"TA_{t}": {"A": {"R": R}} for t in ("t2", "t4")}, "phases": {"H0": {"x": 1.0}}, "wall_s": 5}
    new = json.loads(json.dumps(old))
    new["A7d_log"][0].update(mean_N=0.7, present_rule={"result": "drop", "t": 1.15}, fingers_waited=1, windows=[{**look, "decision": "recheck"}, {**look, "t0": 1.15}])
    for x in (new["A7d_log"][1], new["handoff_logs"]["3"]["A7d"][0]):
        x["present_rule"] = {"result": "ok", "t": 1.15}
    new["handoff_logs"]["1"]["A7d"] = []
    new["online_rules"].update(A7d_fingers=True, aim=RL.aims.REGISTERED)
    new.update(aim={"angles_deg": {"2": [0.1, 0.2, 0.0]}, "not_aimed": {"t0": "x"}}, wall_s=9, aimed_at=None)
    new["turn_places"] = {f"TURN_{t}": {n: {"cube_R": R, "axis_B": [0.0, 0.0, -1.0]} for n in ["before the grip", "gripped", *[f"rolled {22.5 * i:g}" for i in range(1, m + 1)], "before opening"]} for t, m in (("t2", 8), ("t4", 4))}
    A = {"trace": {"tr": np.arange(6.0)}, "signals": {"a": np.array([1.0, np.nan])}}
    return old, new, A, {n: {k: v.copy() for k, v in x.items()} for n, x in A.items()}


def test_proof_run_a_sees_every_difference():
    assert PA.compare(*pair()) == []

    def but(f):
        x = pair()
        f(*x)
        return PA.compare(*x)
    assert but(lambda o, n, a, b: n["phases"]["H0"].update(x=1.0 + 1e-15 * 4))
    assert but(lambda o, n, a, b: b["trace"]["tr"].__setitem__(3, 3.0000000001))
    assert but(lambda o, n, a, b: b["signals"].pop("a"))
    assert but(lambda o, n, a, b: n["aim"]["angles_deg"].update({"2": [0.1, 0.21, 0.0]}))
    assert but(lambda o, n, a, b: n["A7d_log"][0].pop("fingers_waited"))
    assert but(lambda o, n, a, b: n["A7d_log"][0].update(result="drop"))
    assert but(lambda o, n, a, b: (n["A7d_log"][0]["windows"][1].update(mean_N=0.0), n["A7d_log"][0].update(mean_N=0.0)))       # "ok" at the second look without a load
    assert but(lambda o, n, a, b: n["A7d_log"][0]["windows"][1].update(mean_N=0.10))
    assert but(lambda o, n, a, b: n["A7d_log"][1].update(result="drop"))
    assert but(lambda o, n, a, b: n["online_rules"].pop("aim"))
    assert but(lambda o, n, a, b: n["turn_places"]["TURN_t4"].pop("rolled 45"))
    assert but(lambda o, n, a, b: n["turn_places"]["TURN_t2"]["before the grip"].update(cube_R=(2 * np.eye(3)).tolist()))
    assert but(lambda o, n, a, b: n.update(new_key=1))
    assert but(lambda o, n, a, b: n["online_rules"].update(aim="0" * 64))
    assert but(lambda o, n, a, b: n["online_rules"].update(A7d_fingers=False))
    assert but(lambda o, n, a, b: n["A7d_log"][1].update(present_rule={"result": "drop", "t": 1.15}))
    assert but(lambda o, n, a, b: n["handoff_logs"]["3"]["A7d"][0].pop("present_rule"))
    assert but(lambda o, n, a, b: n["A7d_log"][1].update(fingers_waited=1))
    assert but(lambda o, n, a, b: n["aim"].update(not_aimed={"t99": "x"}))
    assert but(lambda o, n, a, b: n["turn_places"]["TURN_t4"]["gripped"].update(axis_B=[]))


STEP3 = Path("/mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs/out/aim3/d887114")


@pytest.mark.skipif(not (STEP3 / "SEALED_tour.json").is_file(), reason="step 3's record is on this computer only")
def test_both_judges_read_a_proof_run_a_record():
    """Step 3's real record with the entries that the new program adds. Allowed refusals: those fixed in judges_say, and nothing else."""
    rec = json.loads((STEP3 / "SEALED_tour.json").read_bytes())
    first = rec["A7d_log"][0]["k"]
    for x in rec["A7d_log"] + [y for h in rec["handoff_logs"].values() for y in h.get("A7d", [])]:
        w = x["windows"]
        d = next(v for v in w if v["decision"] != "recheck")
        x["present_rule"] = {"result": d["decision"], "t": d["t1"]}
        if x["k"] == first:
            x.update(fingers_waited=1, present_rule={"result": "drop", "t": w[0]["t1"]}, windows=[{**w[0], "decision": "recheck"}, {**w[0], "t0": w[0]["t1"], "t1": w[0]["t1"] + 0.15}], t_decision=w[0]["t1"] + 0.15)
    rec["online_rules"].update(A7d_fingers=True, aim=RL.aims.REGISTERED)
    rec["aim"], rec["experiment"] = json.loads(json.dumps(aim.angles(RL.read(PA.PLAN)["ops"])[1])), "PROOF_A"
    assert PA.judges_say(rec, first) == []

    def but(f):
        x = copy.deepcopy(rec)
        f(x)
        return PA.judges_say(x, first)
    assert but(lambda r: r["online_rules"].update(aim="0" * 64)) and but(lambda r: r["online_rules"].pop("A7d_fingers"))
    assert but(lambda r: r.pop("model_audit")) and but(lambda r: r.pop("aim"))
    assert but(lambda r: r["A7d_log"][3].pop("present_rule"))
    x = copy.deepcopy(rec)
    for a in [a for a in x["A7d_log"] + [y for h in x["handoff_logs"].values() for y in h.get("A7d", [])] if a["k"] == 11]:
        a["present_rule"] = {"result": "drop", "t": 1.0}
    assert any("criteria.py" in y for y in PA.judges_say(x, first))                          # release 11 is not release 1
    assert but(lambda r: r["turn_logs"]["t4"]["move"].update(core_rot_deg=2.5))
    assert but(lambda r: r["turn_logs"]["t16"]["move"].update(core_rot_deg=1.9))             # not even the known failure may be missing


def test_the_check_is_told_no_load_once():
    f = PA.told_once(lambda t, z: ("ok" if z[0] > 0 else "recheck", z[0], 0.0))
    assert [f([1], [z])[0] for z in (-1, 0.5, 0.5, -1, 0.5)] == ["recheck", "drop", "ok", "recheck", "ok"]


# ---- how a failed turn and a waited release are read --------------------------------------------------------------------------------------
def turned(v):
    a = np.radians(np.array(v, float))
    n = np.linalg.norm(a)
    q = a / n if n else a
    M = np.array([[0, -q[2], q[1]], [q[2], 0, -q[0]], [-q[1], q[0], 0]])
    return np.eye(3) + np.sin(n) * M + (1 - np.cos(n)) * M @ M


def one_turn(place, twist, before=None):
    ops = json.loads((HERE / "proof_a/seq_887114.json").read_bytes())["ops"]
    n = next(i for i, o in enumerate(ops) if o["op"] == "turn")
    pose = lambda R: {"A": {"R": R.tolist(), "p_mm": [0, 0, 173.0]}, "B": {"R": np.eye(3).tolist(), "p_mm": [0, 0, 187.0]}}  # noqa: E731
    rec = {"turn_logs": {"t4": {"face": ops[n]["move"]}}, "phases": dict.fromkeys(["H0", "R6_4", "Z_t4", "TP_t4", "TA_t4", "TURN_t4"]), "aim": {"angles_deg": {"4": [0.1511, 0.3003, 0.0]}},
           "phase_end_core_pose": {"R6_4": pose(turned(place if before is None else before)), "Z_t4": pose(turned(place)), "TP_t4": pose(turned(place)), "TA_t4": pose(turned(place)), "TURN_t4": pose(turned(twist) @ turned(place))}}
    return TR.turns(rec, ops[:n + 1])[0]


def test_a_turn_above_the_limit_gets_its_names():
    r = one_turn([0, 0, 0], [0.1, 0.1, 0])
    assert "read_as" not in r
    told = np.array(r["forecast"])
    W = TR.forecasts(json.loads((HERE / "proof_a/seq_887114.json").read_bytes())["ops"])[0]
    u = lambda c: TR.swing(W["q"], W["side"], W["W"], c)  # noqa: E731
    far = told + [1.2, 0.0, 0]
    assert one_turn(far, 0.7 * u(far) * 2.05 / np.linalg.norm(0.7 * u(far)))["read_as"][0] == "forecast error"
    assert "turned by itself" in one_turn(told, [0, 2.1, 0], told + [0.4, 0, 0])["read_as"]
    assert one_turn(told, [0.3, 0, 2.2])["read_as"] == ["roll"]
    x = one_turn(told, 2.2 * np.cross([0, 0, 1], u(told)) / np.linalg.norm(u(told)))
    assert x["read_as"] == ["not explained"], x
    big = told + 0.45 * u(told) / np.linalg.norm(u(told)) * -1
    r = one_turn(big, 1.0 * u(big))
    assert r["followed"] is None or r["followed"] == pytest.approx(1.0, abs=0.02)


def test_a_waited_release():
    pose = lambda p, a=0: {"B": {"p_mm": [0, 0, p], "R": turned([a, 0, 0]).tolist()}}  # noqa: E731
    rec = lambda p, a=0, p0=None: {"A7d_log": [{"k": 5, "fingers_waited": 1, "result": "ok"}, {"k": 7, "result": "ok"}], "phase_end_core_pose": {"H3_5": pose(p if p0 is None else p0), "H4_5": pose(p, a)}}  # noqa: E731
    assert [x["grip"] for x in TR.waited(rec(187.0))] == ["held as gripped"]
    for bad in (rec(188.2, p0=187.0), rec(187.0, 2.1), rec(195.2)):
        assert TR.waited(bad)[0]["grip"] == "NOT AS IT SHOULD BE"


# ---- the second forecast ---------------------------------------------------------------------------------------------------------------------
def test_the_second_forecast_is_read_by_no_program_of_the_robot():
    D = json.loads((HERE / "beside/numbers_quarter_turns.json").read_bytes())
    now = json.loads((REPO / "experiments/D28_g4_planner/aim_numbers.json").read_bytes())["fixed_numbers"]
    assert {k for k in now if D["fixed_numbers"][k] != now[k]} == {"quarter_turn"}
    for f in [*(REPO / "experiments/D28_g4_planner").glob("*.py"), REPO / "experiments/E9_scored_g4/run.py"]:
        assert "beside" not in {w.strip("\"'/") for w in f.read_text(encoding="utf-8").replace("/", " ").split() if "numbers_quarter" in w or "angles.json" in w} and "numbers_quarter_turns" not in f.read_text(encoding="utf-8")
    p = json.loads((HERE / "proof_a/seq_887114.json").read_bytes())
    assert RL.aims.expected(p)["16"][:2] == [0.085, 0.1766] and RL.aims.expected(p, D["fixed_numbers"])["16"][:2] == [0.1151, 0.8541]


# ---- the whole way, with made-up records ------------------------------------------------------------------------------------------------------
def git(d, *a):
    return subprocess.run(["git", "-c", "safe.directory=*", "-C", str(d), *a], capture_output=True, text=True)


here_works = sys.platform == "linux" and git(REPO, "rev-parse", "HEAD").returncode == 0
way = pytest.mark.skipif(not here_works, reason="git does not work here under Linux; run it in the clone")


@pytest.fixture(scope="module")
def clone(tmp_path_factory):
    d = tmp_path_factory.mktemp("pr4") / "clone"
    assert subprocess.run(["git", "-c", "safe.directory=*", "clone", "-q", "--shared", "--no-checkout", str(REPO), str(d)]).returncode == 0
    for a in (("config", "user.name", "dry"), ("config", "user.email", "dry@example.invalid"), ("config", "core.autocrlf", "false"), ("sparse-checkout", "set", "--no-cone", "/*", "!*.npz", "!*.gif", "!*.mp4", "!*.png", "!*.pdf"),
              ("checkout", "-q", "-B", "g4-round4-kit", git(REPO, "rev-parse", "HEAD").stdout.strip())):
        c = git(d, *a)
        assert c.returncode == 0, (a, c.stderr)
    for f in git(REPO, "ls-files", "-m", "-o", "--exclude-standard", K, "experiments/E9_scored_g4/*.py", "experiments/D28_g4_planner/*.py", "experiments/D36_pilot_report", "tools", "tests").stdout.split():        # not yet committed: tried as it lies there
        if "/run/" not in f:
            (d / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / f, d / f)
    fake = d / "third_party_cad/robot/generated"
    fake.mkdir(parents=True)
    (fake / "xarm7_g2_1305+.xml").write_text("<mujoco/>")                           # empty: the report's carry section, which reads arm A's lengths from it, says StopIteration in the dry run, and only there
    (fake / "xarm7_g2_1305+_gripper_calibration.json").write_text("{}")
    plans = d / "experiments/D28_g4_planner/results/compiled/pilot_r4"
    # since the round has ended its own results are committed: out of this throwaway clone (files and index; the *.npz are only in the index), the dry run makes up its own
    own = [f"{K}/{n}" for n in ("run", "logs", "trials.json", "plan_check.json", "gaps.json", "gaps_aimed.json", "gaps_paths.json.gz", "compiler_commit.txt", "beside/angles.json")]
    c = git(d, "rm", "-r", "-f", "-q", "--sparse", "--ignore-unmatch", "--", *own, "experiments/D28_g4_planner/results/compiled/pilot_r4", "experiments/D36_pilot_report/results/pr4_*")
    assert c.returncode == 0, c.stderr
    plans.mkdir(parents=True)
    R = RL.load("pr4_kit_run", REPO / "experiments/E9_scored_g4/run.py")
    old = sorted((d / "experiments/D28_g4_planner/results/compiled/pilot_r3").glob("seq_*.json"))
    for s, f in zip(RL.SEEDS, old):
        p = json.loads(f.read_bytes())
        moves = R.scramble_string(s + 500000).split()
        for o, m in zip([o for o in p["ops"] if o["op"] == "turn"], moves):
            o["move"] = m
        p["meta"].update(seed=s + 500000, moves=" ".join(moves), note="MADE UP for the dry run")
        (plans / f"seq_{s + 500000}.json").write_text(json.dumps(p))
    e = env(d)
    for w in ("make", "beside"):
        c = subprocess.run([e["PR4_P"], "-B", f"{K}/round_list.py", w], cwd=d, env=e, capture_output=True, text=True)
        assert c.returncode == 0, c.stdout + c.stderr
    q = json.loads((d / K / "trials.json").read_bytes())["trials"]
    (d / K / "plan_check.json").write_text(json.dumps({"per_seed": {str(s): {"gates_failed": []} for s in RL.SEEDS}}))
    (d / K / "gaps.json").write_text(json.dumps({"plans": {str(t["draw_seed"]): {"plan_sha256": RL.sha(d / t["plan"]), "with_the_angle": {k: 12.0 for k in RL.aims.expected(RL.read(d / t["plan"]))}, "paths_after_an_aimed_receive": 9, "to_ask_about": []} for t in q}}))
    c = subprocess.run([e["PR4_P"], "-B", "-c", f"import sys, json; sys.path.insert(0, '{K}'); import round_list as r; json.dump({{'word': 'EQUAL', 'programs': r.programs()}}, open('{K}/proof_a/RESULT.json', 'w'))"], cwd=d, env=e, capture_output=True, text=True)
    assert c.returncode == 0, c.stderr
    shutil.rmtree(d / K / "logs", ignore_errors=True)                               # proof run A's log is committed in the real clone; fresh() empties this folder
    save(d)
    return d


def save(d):
    git(d, "add", "-A", "--sparse", K, "experiments/E9_scored_g4/*.py", "experiments/D28_g4_planner/results/compiled/pilot_r4", "experiments/D28_g4_planner/*.py", "experiments/D36_pilot_report", "tools", "tests")
    c = git(d, "commit", "-q", "-m", "dry run")
    assert c.returncode == 0, c.stdout + c.stderr
    assert git(d, "update-ref", "refs/remotes/origin/g4-round4-kit", "HEAD").returncode == 0


def env(d, **kw):
    t = d.parent
    (t / "ps.sh").write_text("#!/bin/bash\necho '  PID  PPID COMMAND'\ncat \"$(dirname \"$0\")/ps_extra\" 2> /dev/null\n")
    (t / "ps.sh").chmod(0o755)
    (t / "mem").write_text("MemAvailable: 9000000 kB\n")
    (t / "python.sh").write_text((HERE / "stand_in/python.sh").read_text().replace('H=$(cd "$(dirname "$0")" && pwd)', f'H={d / K / "stand_in"}'))
    (t / "python.sh").chmod(0o755)
    for n in ("kernel", "script"):
        if not (t / n).exists():
            (t / n).write_text("[1.0] boot\n" if n == "kernel" else "{}")
    return {**{k: v for k, v in os.environ.items() if not k.startswith(("PR4_", "GIT_"))}, "PR4_TEST": "1", "PR4_P": str(t / "python.sh"), "PR4_PS": str(t / "ps.sh"), "PR4_MEMINFO": str(t / "mem"), "PR4_KERNEL": str(t / "kernel"), "PR4_BOOT": "b1", "DRY_SCRIPT": str(t / "script"), "PR4_WATCH_EVERY_S": "0.2", "PYTHONPATH": str(d / "src"), **kw}


def go(d, script="run_pilot.sh", *a, **kw):
    c = subprocess.run(["bash", f"{K}/{script}", *a], cwd=d, env=env(d, **kw), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    return c.returncode, c.stdout + c.stderr


def fresh(d, script: dict):
    for f in ("logs", "run"):
        shutil.rmtree(d / K / f, ignore_errors=True)
    (d.parent / "script").write_text(json.dumps(script))
    (d.parent / "kernel").write_text("[1.0] boot\n")


def causes(d):
    return [x["cause"] for x in S.lines(d / K / "logs/starts.jsonl") if x["what"] == "closed"]


@way
def test_whole_way_refusals(clone):
    d = clone
    fresh(d, {})
    code, text = go(d, "run_pilot.sh", "--check")
    assert code == 0 and "nothing started" in text, text
    assert not (d / K / "logs").exists() and not (d / K / "run").exists()
    (d.parent / "ps_extra").write_text("  77  1 python experiments/E9_scored_g4/run.py smoke\n")
    assert go(d)[0] == 2 and "one at a time" in go(d)[1]
    (d.parent / "ps_extra").write_text("  78  1 python -m pytest tests/test_g4_plan_provenance.py\n")
    assert go(d, "run_pilot.sh", "--check")[0] == 0
    for where, want in ((Path("/usr"), 0), (d, 2)):                                     # the user's other work, whatever its programs are called, is no obstacle
        x = subprocess.Popen(["sleep", "60"], cwd=where)
        (d.parent / "ps_extra").write_text(f"  {x.pid}  1 python replay_something.py\n")
        code, text = go(d, "run_pilot.sh", "--check")
        x.kill()
        x.wait()
        assert code == want, (str(where), text)
    (d.parent / "ps_extra").unlink()
    f = d / K / "gaps.json"
    text = f.read_text()
    f.write_text(text.replace("12.0", "4.0"))
    assert "differ from the commit" in go(d)[1]
    save(d)
    assert "the user decides" in go(d)[1]
    f.write_text(text)
    save(d)
    git(d, "update-ref", "refs/remotes/origin/g4-round4-kit", "HEAD~1")
    assert "not on GitHub" in go(d)[1]
    git(d, "update-ref", "refs/remotes/origin/g4-round4-kit", "HEAD")
    f = d / "experiments/D28_g4_planner/aim.py"
    f.write_text(f.read_text() + "\n# changed\n")
    git(d, "commit", "-q", "-am", "a changed robot")
    git(d, "update-ref", "refs/remotes/origin/g4-round4-kit", "HEAD")
    assert "flown with other programs" in go(d)[1]
    git(d, "reset", "-q", "--hard", "HEAD~1")
    git(d, "update-ref", "refs/remotes/origin/g4-round4-kit", "HEAD")


@way
def test_whole_way_with_breaks_to_a_pass_and_its_reading(clone):
    d = clone
    fresh(d, {"1:28173": "killed", "3:28175": "killed", "4:28175": "vanished"})
    code, text = go(d)
    assert code == 3 and "start 1: outside: memory, tour s28173" in text, text
    code, text = go(d)
    assert code == 3 and "start 3: outside: memory, tour s28175" in text, text
    code, text = go(d)
    assert code == 3 and "start 4: inside, tour s28175" in text, text
    code, text = go(d)
    assert code == 0 and "All tours have been flown" in text, text
    assert causes(d) == ["outside: memory", "planned", "outside: memory", "inside", "complete"]
    assert go(d)[0] == 2                                                          # never again
    code, text = go(d, "after_round.sh")
    print(text)
    assert code == 0 and "READING: PASS" in text, text
    R = json.loads((d / "experiments/D36_pilot_report/results/pr4_pilot_final.json").read_bytes())
    assert {k: v["error"][:13] for k, v in R.items() if isinstance(v, dict) and "error" in v} == {"e_carry_slip": "StopIteration"}


@way
def test_whole_way_a_failed_tour_fails_the_round(clone):
    d = clone
    fresh(d, {f"{k}:28177": "core_rot" for k in (1, 2)})
    assert go(d)[0] == 0
    code, text = go(d, "after_round.sh", "second")
    assert code == 1 and "READING: FAIL" in text and "PR4/s28177" in text, text


@way
def test_whole_way_the_same_tour_twice_from_inside_ends_the_round(clone):
    d = clone
    fresh(d, {f"{k}:28174": "vanished" for k in range(2, 7)})
    assert go(d)[0] == 3 and go(d)[0] == 3
    code, text = go(d)
    assert code == 4 and "INCOMPLETE: tour s28174 broke off twice, and not clearly from outside" in text, text
    assert go(d)[0] == 2
    code, text = go(d, "after_round.sh", "incomplete")
    assert code == 4 and "READING: INCOMPLETE" in text and "no ground for another round" in (d / "experiments/D36_pilot_report/results/incomplete_reading.json").read_text(), text


@way
def test_whole_way_the_window_is_closed(clone):
    d = clone
    fresh(d, {})
    L = d / K / "logs"
    L.mkdir(parents=True)
    e = env(d)
    assert subprocess.run([e["PR4_P"], "-B", f"{K}/starts.py", "begin", str(L), str(d / K / "run/results"), str(d / K / "trials.json")], cwd=d, env=e, capture_output=True, text=True).stdout.strip() == "1"
    assert go(d, PR4_BOOT="b2")[0] == 0
    assert causes(d)[0] == "outside: restart"
    code, text = go(d, "after_round.sh", "window")                                 # the second reader's case b: the first start never reached the runner
    assert code == 0 and "READING: PASS" in text, text


@way
def test_whole_way_no_memory_at_first(clone):
    d = clone                                                                      # the second reader's case a
    fresh(d, {})
    env(d)
    (d.parent / "low").write_text("MemAvailable: 1000000 kB\n")
    assert go(d, PR4_MEMINFO=str(d.parent / "low"), PR4_MEM_WAIT_MAX_S="0")[0] == 3
    assert go(d)[0] == 0 and causes(d) == ["outside: no memory", "planned", "complete"]
    assert (d / K / "logs/HEAD_at_launch.txt").read_text().count("head ") == 1
    code, text = go(d, "after_round.sh", "memory")
    assert code == 0 and "READING: PASS" in text, text


@way
def test_whole_way_a_failed_tour_and_then_the_round_is_given_up(clone):
    d = clone
    fresh(d, {"2:28174": "core_rot", "2:28175": "vanished"})
    assert go(d)[0] == 3                                                           # another start would be allowed
    assert go(d, "run_pilot.sh", "--end")[0] == 2
    code, text = go(d, "run_pilot.sh", "--end", "no time left")
    assert code == 4 and "given up by hand" in text, text
    assert go(d)[0] == 2
    code, text = go(d, "after_round.sh", "given_up")
    assert code == 1 and "READING: FAIL" in text and "PR4/s28174" in text, text
    assert "no time left" in (d / K / "logs/causes.txt").read_text()


@way
def test_whole_way_given_up_without_a_failed_tour(clone):
    d = clone
    fresh(d, {"2:28175": "vanished"})
    assert go(d)[0] == 3 and go(d, "run_pilot.sh", "--end", "no time left")[0] == 4
    code, text = go(d, "after_round.sh", "given_up_2")
    assert code == 4 and "READING: INCOMPLETE" in text, text


@way
def test_whole_way_nobody_starts_again(clone):
    d = clone
    fresh(d, {"2:28174": "core_rot", "2:28175": "vanished"})
    assert go(d)[0] == 3
    code, text = go(d, "after_round.sh", "silent")
    assert code == 2 and "7 days" in text
    later = str(os.path.getmtime(d / K / "logs/starts.jsonl") + 8 * 86400)
    code, text = go(d, PR4_NOW=later)
    assert code == 4 and "nobody has started" in text, text
    code, text = go(d, "after_round.sh", "silent")
    assert code == 1 and "READING: FAIL" in text, text                              # a tour had failed before


@way
def test_whole_way_another_process_was_killed_for_memory(clone):
    d = clone
    fresh(d, {f"{k}:28174": "foreign" for k in range(2, 7)})
    code, text = go(d)
    assert code == 3 and "start 2: not known, tour s28174" in text, text
    assert go(d)[0] == 3
    assert go(d)[0] == 4


def test_a_failed_tour_is_a_failed_round_whatever_else():
    ts = {"trials": [{"exp": "PR4", "tid": f"s{s}", "hold": "c1"} for s in RL.SEEDS]}
    rows = [{"id": f"PR4/s{s}", "pass_": True} for s in RL.SEEDS]
    rep = lambda state="COMPLETE", **k: {"status": {"run_state": {"state": state}}, "a_verdict_criteria": {"per_trial": [{**r, **({"pass_": k["bad"]} if r["id"] == "PR4/s28175" and "bad" in k else {})} for r in rows], "verdict": {"status": k.get("verdict", "PASS")}, "d8_judged_summary": {"gate": "PASS"}},  # noqa: E731
                                         "h_round2": {"counting": {"all": {"n_tours": 10, "n_pass": 10, "n_fail": 0, "n_not_evaluated": 0}}, "kill_resume_check": {"overall": "PASS"}}, "e_carry_slip": {"summary": {"n_rca_required": 0}}, "c_resources": {"peak_rss_mb_max": 700}}
    J = lambda second=True, status="AGREE": {"status": status, "per_tour": {"s28175": {"verify_g4": second}}}  # noqa: E731
    say = lambda *a: RD.reading(a[0], ts, a[1])["mechanical_outcome"]  # noqa: E731
    assert say(rep(), J()) == "PASS"
    for state in ("COMPLETE", "INCOMPLETE", "RUNNING"):
        assert say(rep(state, bad=False), J(False)) == "FAIL"
    assert say(rep("INCOMPLETE", bad=False, verdict="INVALID"), J(None, "NOT_COMPARED")) == "FAIL"
    assert say(rep("INCOMPLETE", bad=None), J(None, "NOT_COMPARED")) == "INCOMPLETE"
    assert say(rep(bad=False), J(True, "DISAGREE")) == "UNDECIDABLE"                # the judges contradict each other: the user decides
    assert say(rep(), J(False, "DISAGREE")) == "UNDECIDABLE"
    for state in ("COMPLETE", "INCOMPLETE"):                                        # also when the round broke off: the tour and the disagreement are named
        for bad, second in ((False, True), (True, False)):
            x = RD.reading(rep(state, bad=bad), ts, J(second, "DISAGREE"))
            assert x["mechanical_outcome"] == "UNDECIDABLE" and x["judges_disagree_on"] == {"s28175": {"criteria.py": bad, "verify_g4.py": second}} and any("s28175" in y for y in x["undecidable_why"])


@pytest.mark.skipif(sys.platform != "linux", reason="file times")
def test_seven_days_of_silence(tmp_path):
    run = lambda days, *a: subprocess.run([sys.executable, "-B", str(HERE / "starts.py"), "overdue", str(tmp_path), "x", "x"], capture_output=True, text=True, env={**os.environ, "PR4_NOW": str(os.path.getmtime(tmp_path / "start1.log") + days * 86400)})  # noqa: E731
    (tmp_path / "start1.log").write_text("x")
    assert run(30).returncode == 0                                                  # a round that has not begun is not overdue
    (tmp_path / "starts.jsonl").write_text("{}\n")
    os.utime(tmp_path / "starts.jsonl", (1, 1))
    assert run(6.9).returncode == 0 and not (tmp_path / "PILOT_INCOMPLETE").exists()
    c = run(7.1)
    assert c.returncode == 4 and "within 7 days" in (tmp_path / "PILOT_INCOMPLETE").read_text()
    assert run(8).returncode == 0                                                   # said once


@pytest.mark.skipif(sys.platform != "linux", reason="process list of Linux")
def test_a_program_does_not_take_itself_for_a_second_run(tmp_path):
    """2026-12-27: compile_plans.sh refused because the shells of its own check carry its name. With the real process list, not a made-up one."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PR4_")}
    d = tmp_path / "pr4"
    d.mkdir()
    for n in ("compile_plans.sh", "run_pilot.sh"):
        (d / n).write_text(f'. "{HERE}/common.sh"\nalone\necho free\n')
        for _ in range(5):                                                          # a real run elsewhere on this computer may refuse too; its line has a longer path
            c = subprocess.run(["bash", n], cwd=d, env=env, capture_output=True, text=True)
            assert (c.returncode == 0 and "free" in c.stdout) or f" bash {n}\n" not in c.stderr, c.stderr
        (d / "gaps_aimed.py").write_text("import time; time.sleep(60)\n")
        second = subprocess.Popen([sys.executable, "gaps_aimed.py"], cwd=d)
        try:
            c = subprocess.run(["bash", n], cwd=d, env=env, capture_output=True, text=True)
            assert c.returncode == 2 and "another simulation" in c.stderr and str(second.pid) in c.stderr
        finally:
            second.kill(); second.wait()
