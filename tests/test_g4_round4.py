"""Practice round 4's robot program and judges (P-277: aiming and the more patient drop check). No simulation, no MuJoCo.

What must hold: with both switches off the tour program is round 3's; the angles come from the plan and the registered file alone, and three separate reckonings agree on them; D10, PR2 and PR3 keep every verdict under both judges; and both
judges refuse every altered copy of a record that has the new settings."""
from __future__ import annotations

import ast
import copy
import importlib.util
import json
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
E9, D28 = REPO / "experiments/E9_scored_g4", REPO / "experiments/D28_g4_planner"
BASE = "219a4479"                                    # main at P-277: robot program and judges of round 3
OLD_ROUNDS = [(n, p) for n, d in (("D10", "pilot_d10"), ("PR2", "pilot_r2"), ("PR3", "pilot_r3")) for p in sorted((E9 / d / "run/results" / n).glob("s?????.json"))]
PLANS = sorted((D28 / "results/compiled").glob("*/seq_*.json"))
PROOF = E9 / "pilot_r4/proof_a/seq_887114.json"
ANGLES = {"4": [0.1511, 0.3003, 0.0], "8": [0.183, 0.0878, 0.0], "16": [0.085, 0.1766, 0.0]}      # tour 887114 in step 3
need_records = pytest.mark.skipif(len(OLD_ROUNDS) != 26, reason="the committed rounds are not here")


def load(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    for d in (REPO / "tools", REPO / "src"):
        if str(d) not in sys.path:
            sys.path.insert(0, str(d))
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


AIM = load("r4_aim", D28 / "aim.py")
LOG = load("r4_turn_log", D28 / "turn_log.py")
CHECK = load("r4_aim_check", E9 / "aim_check.py")
C = load("r4_criteria", E9 / "criteria.py")
V = load("r4_verify_g4", REPO / "tools/verify_g4.py")
NUMBERS = json.loads((D28 / "aim_numbers.json").read_bytes())


def old_text(path: str) -> str:
    c = subprocess.run(["git", "--no-optional-locks", "-c", "safe.directory=*", "-C", str(REPO), "show", f"{BASE}:{path}"], capture_output=True)
    if c.returncode != 0:
        pytest.skip("git or main 219a4479 is not here")
    return c.stdout.decode().replace("\r\n", "\n")


def old_module(name: str, path: str):
    m = types.ModuleType(name)
    m.__file__ = str(REPO / path)
    sys.modules[name] = m
    exec(compile(old_text(path), m.__file__, "exec"), m.__dict__)
    return m


# ---- the robot program ---------------------------------------------------------------------------------------------------
class Off(ast.NodeTransformer):
    """The tour program with both switches off: everything that stands behind them is taken out."""

    def visit_If(self, n):
        if ast.unparse(n.test) in ("A7D_FINGERS", "AIM", "k in aim"):
            assert not n.orelse
            return None
        return self.generic_visit(n)


def test_with_both_switches_off_the_program_is_round_3s():
    new, old = (D28 / "seq_tour.py").read_text(encoding="utf-8"), old_text("experiments/D28_g4_planner/seq_tour.py")
    lines, rest = new.splitlines(), iter(new.splitlines())
    assert all(any(x == y for y in rest) for x in old.splitlines())                 # no old line changed, moved or taken out
    assert len(lines) - len(old.splitlines()) == 27                                 # 17 for the two changes, 4 for the log of the turns, 6 for the longer last look (P-319)
    tree, extra = Off().visit(ast.parse(new)), {"A7D_FINGERS = True", "A7D_FINGER_HORIZON_S = 1.2", "AIM = True", "import aim as AM", "sys.path.append(str(Path(__file__).resolve().parent))", "aim = {}",
                                                   "import turn_log as TL", "turn_places = {}", "h.step = TL.with_log(h, arm, step_hooked, turn_places)"}
    for n in ast.walk(tree):
        if isinstance(getattr(n, "body", None), list):
            for x in list(n.body):
                if isinstance(x, (ast.Assign, ast.Import, ast.Expr)) and ast.unparse(x) in extra:
                    extra.remove(ast.unparse(x))
                    n.body.remove(x)
        if isinstance(n, ast.Dict):                                                 # one entry more in the record
            for i in [i for i, k in enumerate(n.keys) if isinstance(k, ast.Constant) and k.value == "turn_places"][::-1]:
                assert ast.unparse(n.values[i]) == "turn_places"
                del n.keys[i], n.values[i]
    assert not extra
    assert ast.dump(tree) == ast.dump(ast.parse(old))


def test_the_angles_come_from_the_plan_and_the_fixed_numbers_alone():
    src = (D28 / "aim.py").read_text(encoding="utf-8")
    assert {n.names[0].name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import)} == {"hashlib", "json", "numpy"}
    assert "AM.angles(ops)" in (D28 / "seq_tour.py").read_text(encoding="utf-8")
    assert AIM.NUMBERS_SHA256 == C.AIM_NUMBERS_SHA256 == V.AIM_SHA256 == CHECK.REGISTERED
    assert AIM.NUMBERS_SHA256 == "d2afdcefbd1aa87b43bf090e04410a6f6919b90ef1567384e8c60773df3ae051"      # the numbers of P-271; another table changes this line, aim_numbers.json and aim_numbers.sha256, no program


def swinging_axis(share=0.69, half=144.0, quarter=73.0, axis=None) -> dict:
    """The present file with the turns of RCA_G4.md, section 3, instead (numbers as printed there): one share, the reached swing, one axis per side. Only to show that such a table can be read; it is not proposed here."""
    axis = axis or {"+x": [0.0, 0.3, -0.32], "+y": [0.13, 0.0, -0.54], "-y": [-0.21, 0.0, 0.27]}
    out_of_cube, N = {"+x": [1, 0, 0], "+y": [0, 1, 0], "-y": [0, -1, 0]}, copy.deepcopy(NUMBERS["fixed_numbers"])

    def rule(side, deg):                                                             # the hand's approach points against the turned side, so clockwise seen from outside is plus about the approach's opposite
        a, n = -np.radians(deg), np.array(out_of_cube[side], float)
        K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
        S = share * (np.sin(a) * K + (1 - np.cos(a)) * K @ K)
        return S.tolist(), (-S @ np.array(axis[side])).tolist()
    for kind, turns in (("half_turn", {"": half}), ("quarter_turn", {"": quarter, "'": -quarter})):
        N[kind] = {"slope": {s + m: rule(s, d)[0] for s in axis for m, d in turns.items()}, "push": {s + m: rule(s, d)[1] for s in axis for m, d in turns.items()}}
    return N


def test_another_table_needs_no_change_of_a_program(monkeypatch):
    plans = [p for p in (json.loads(f.read_bytes()) for f in PLANS[::9]) if p.get("ops") and not p.get("fail")]
    same = copy.deepcopy(NUMBERS["fixed_numbers"])
    for k in ("half_turn", "quarter_turn"):
        same[k]["slope"] = {s: (same[k]["slope"] * np.eye(3)).tolist() for s in same[k]["push"]}
    differ = 0
    for p in plans:
        before = AIM.angles(p["ops"])[1]["angles_deg"]
        for table in (same, swinging_axis()):
            with monkeypatch.context() as m:
                m.setattr(AIM, "numbers", lambda t=table: t)
                a = AIM.angles(p["ops"])[1]["angles_deg"]
            near = lambda x, y: x.keys() == y.keys() and all(np.allclose(x[k], y[k], atol=1.01e-4) for k in x)  # noqa: E731
            assert near(a, CHECK.expected(p, table)) and near(a, V.aim_from_plan(p, table))
            if table is same:
                assert near(a, before)
            else:
                differ += not near(a, before)
    assert differ > len(plans) / 2


def test_a_changed_number_file_is_refused(tmp_path, monkeypatch):
    f = tmp_path / "aim_numbers.json"
    f.write_bytes((D28 / "aim_numbers.json").read_bytes().replace(b"0", b"1", 1))
    monkeypatch.setattr(AIM, "NUMBERS_FILE", f)
    with pytest.raises(ValueError):
        AIM.angles([])
    with pytest.raises(ValueError):
        CHECK.fixed_numbers(f)


def test_three_reckonings_agree_on_every_stored_plan():
    n = 0
    for f in [*PLANS, PROOF]:
        p = json.loads(f.read_bytes())
        if p.get("fail") or not p.get("ops"):
            continue
        aimed, rec = AIM.angles(p["ops"])
        assert rec["angles_deg"] == {str(k): v for k, v in aimed.items()} == CHECK.expected(p) == V.aim_from_plan(p, NUMBERS["fixed_numbers"]), f
        ops = [f"turn:{o['move']}" if o["op"] == "turn" else o["op"] for o in p["ops"]]
        assert (set(rec["angles_deg"]), set(rec["not_aimed"])) == C.aim_places(ops), f
        assert all(np.hypot(*v[:2]) <= 1.0001 and v[2] == 0 for v in aimed.values())
        n += len(aimed)
    assert n > 300


def test_the_proof_tours_angles_are_step_3s():
    """aim3_fixed.json (sha256 e97413dd..., 63dba0d7), tour 887114."""
    assert AIM.angles(json.loads(PROOF.read_bytes())["ops"])[1]["angles_deg"] == ANGLES


def test_the_program_aims_exactly_as_step_3s_ten_tours_were_flown():
    """The ten plans of step 3 (cut down to what the aiming reads), the angles that were flown, and the turned targets as step 3's own program works them out (aim_hand.py at 63dba0d7), all three to the last digit. Proof run A flies only one of the
    ten, and that one has no turn at arm B's own side +x; here all three sides are compared."""
    D, sides = json.loads((E9 / "pilot_r4/proof_a/step3_angles.json").read_bytes()), {}
    assert len(D["tours"]) == 10
    for name, t in D["tours"].items():
        got, _ = AIM.angles(t["ops"])
        assert {str(k): v for k, v in got.items()} == t["flown_deg"], name
        k = 0
        for i, o in enumerate(t["ops"]):
            k += o["op"] in ("a_receive", "b_receive")
            if o["op"] == "a_receive" and str(k) in t["flown_deg"]:
                sides[t["ops"][i + 1]["side"]] = sides.get(t["ops"][i + 1]["side"], 0) + 1
                p, R = AIM.turned(np.array(o["plan"]["chosen"]["p_grasp"]), np.array(o["plan"]["chosen"]["R_grasp"]), np.array(D["centre"]), got[k])
                assert [p.tolist(), R.tolist()] == t["turned_target"][str(k)], (name, k)
    assert sides == {"+x": 9, "+y": 12, "-y": 6}


def test_the_hand_turns_about_the_cube():
    rng = np.random.default_rng(5)
    for _ in range(20):
        R, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        R = R * np.sign(np.linalg.det(R))
        c, a = rng.normal(size=3), np.array([*rng.uniform(-0.6, 0.6, 2), 0.0])
        p = c - 0.05 * R[:, 2]
        p1, R1 = AIM.turned(p, R, c, a)
        assert np.allclose(R1.T @ (c - p1), R.T @ (c - p), atol=1e-12)               # the cube stands where it stood in the hand
        T = R.T @ R1
        assert np.allclose(np.degrees([T[2, 1] - T[1, 2], T[0, 2] - T[2, 0], T[1, 0] - T[0, 1]]) / 2, a, atol=1e-3)
    p1, R1 = AIM.turned(p, R, c, [0.0, 0.0, 0.0])
    assert p1 is p and R1 is R
    for bad in ([1.1, 0, 0], [0, 0, 0.1], [float("nan"), 0, 0], [0.1, 0.1]):
        with pytest.raises(ValueError):
            AIM.turned(p, R, c, bad)


# ---- the log of the turns (simulation truth, read by nothing) -------------------------------------------------------------
class FakeArm:
    baseA, bodyB, gB = 0, 1, 0

    def __init__(self):
        self.acc, self.cmd = {}, 0.3

    def roll_cmd(self):
        return self.cmd


class FakeTour:
    """h, d and the steps of one turn, as two_arm.move makes them."""

    def __init__(self):
        self.arm, self.phase, self.n = FakeArm(), "TA_t2", 0
        self.d = types.SimpleNamespace(time=0.0, xmat=np.stack([np.eye(3).ravel(), np.diag([1.0, -1.0, -1.0]).ravel()]), ctrl=np.zeros(1))

    def rel(self, base):
        return np.array([0.0, 0.0, self.n * 1e-3]), np.eye(3)

    def raw(self, n=1):
        self.n += n
        self.d.time = self.n / 100

    def turn(self, step, deg):
        self.phase = "TURN_t2"
        step(5)
        self.d.ctrl[0] = 200.0
        step(5)
        self.arm.acc["rolling"], start = True, self.arm.cmd
        for k in range(1, 91):
            self.arm.cmd = start + np.radians(deg) * k / 90
            step(1)
        self.arm.acc["rolling"] = False
        step(5)
        self.d.ctrl[0] = 0.0
        step(5)
        for k in range(1, 91):
            self.arm.cmd = start + np.radians(deg) * (1 - k / 90)
            step(1)
        self.phase = "TR_t2"
        step(3)


@pytest.mark.parametrize("deg", [90, -90, 180])
def test_the_log_writes_the_asked_moments_and_changes_no_step(deg):
    a, b, places = FakeTour(), FakeTour(), {}
    a.turn(LOG.with_log(a, a.arm, a.raw, places), deg)
    b.turn(b.raw, deg)
    assert (a.n, a.d.time, a.arm.cmd, a.d.ctrl.tolist()) == (b.n, b.d.time, b.arm.cmd, b.d.ctrl.tolist())
    got = places.pop("TURN_t2")
    assert not places
    marks = [22.5 * i for i in range(1, abs(deg) * 2 // 45 + 1)]
    assert list(got) == ["before the grip", "gripped", *[f"rolled {m:g}" for m in marks], "before opening"]
    assert got["before the grip"]["t"] == 0.0 and got["gripped"]["t"] == 0.1 and got["before opening"]["t"] == pytest.approx(1.05)
    assert all(m <= got[f"rolled {m:g}"]["rolled_deg"] < m + 2.1 for m in marks)
    assert got["gripped"]["axis_B"] == [0.0, 0.0, -1.0] and got["gripped"]["cube_p_mm"] == [0.0, 0.0, 10.0]


def test_nothing_in_the_robot_reads_the_log():
    src = (D28 / "seq_tour.py").read_text(encoding="utf-8")
    with_it = [x.strip() for x in src.splitlines() if "turn_places" in x or "TL." in x or "import turn_log" in x]
    assert [x.split("#")[0].strip() for x in with_it] == ["import turn_log as TL", "turn_places = {}", "h.step = TL.with_log(h, arm, step_hooked, turn_places)", '"turn_places": turn_places,']
    log = ast.parse((D28 / "turn_log.py").read_text(encoding="utf-8"))
    written = {ast.unparse(t) for n in ast.walk(log) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, (ast.Subscript, ast.Attribute))}
    assert all(w.startswith(("now[", "places[")) for w in written)                          # it writes into its own two notes only
    calls = {ast.unparse(n.func) for n in ast.walk(log) if isinstance(n, ast.Call)}
    assert calls <= {"h.rel", "h.d.xmat[b].reshape", "arm.roll_cmd", "arm.acc.get", "step", "moment", "rolled", "now.update", "name.startswith", "np.degrees", "abs", "float", "str", "bool"}, calls
    for f in (E9 / "criteria.py", REPO / "tools/verify_g4.py"):
        assert "turn_places" not in f.read_text(encoding="utf-8")                           # nor do the judges


# ---- the judges -------------------------------------------------------------------------------------------------------------
@need_records
def test_the_finished_rounds_keep_every_verdict_under_both_judges():
    oldC, oldV = old_module("r4_old_criteria", "experiments/E9_scored_g4/criteria.py"), old_module("r4_old_verify", "tools/verify_g4.py")
    for name, p in OLD_ROUNDS:
        rec, man = json.loads(p.read_bytes()), json.loads((p.parents[1] / "MANIFEST.json").read_bytes())
        kw = {"draw_seed": rec["draw_seed"], "expected_moves": rec["moves"]}
        a, b = C.evaluate_record(rec, **kw), oldC.evaluate_record(rec, **kw)
        assert (a["pass"], a["failures"]) == (b["pass"], b["failures"]), (name, p.stem)
        t = next(x for x in man["trials"] if x["tid"] == p.stem)
        a, b = V.judge_record(rec, t, "smoke", None, V.aim_of_trial(REPO, t)), oldV.judge_record(rec, t, "smoke", None)
        # P-202 (2): a clean tour that stopped names its cause; the first failing criterion and its reason stay as they were
        assert a["reason_first"] == b["reason"] and {k: a[k] for k in b if k != "reason"} == {k: b[k] for k in b if k != "reason"}, (name, p.stem)
        assert a["reason"] == b["reason"] or rec.get("safe_stop"), (name, p.stem)


def as_round_4(tid: str = "s28163", name: str = "PR5"):
    """A round 3 record as the program would have written it, had the angles changed nothing. ``name`` PR4: before P-319, without the longer last look."""
    f = E9 / f"pilot_r3/run/results/PR3/{tid}.json"
    if not f.is_file():
        pytest.skip("round 3's records are not here")
    rec, man = json.loads(f.read_bytes()), json.loads((E9 / "pilot_r3/run/results/MANIFEST.json").read_bytes())
    t = next(x for x in man["trials"] if x["tid"] == tid)
    rec["experiment"], t = name, {**t, "exp": name}
    rec["online_rules"].update(A7d_fingers=True, aim=AIM.NUMBERS_SHA256, **({} if name == "PR4" else {"A7d_finger_horizon_s": 1.2}))
    rec["aim"] = json.loads(json.dumps(AIM.angles(json.loads((REPO / t["plan"]).read_bytes())["ops"])[1]))
    for e in rec["A7d_log"] + [x for h in rec["handoff_logs"].values() for x in h.get("A7d", [])]:
        w = next((w for w in e.get("windows") or [] if w["decision"] != "recheck"), None)
        if w:
            e["present_rule"] = {"result": w["decision"], "t": w["t1"]}
    return rec, t


def both(rec, t):
    a = C.evaluate_record(rec, draw_seed=t["draw_seed"], expected_moves=t["sequence"], aim_angles=CHECK.expected_of_file(REPO / t["plan"]), exp=t["exp"])
    return a["pass"], V.judge_record(rec, t, "smoke", None, V.aim_of_trial(REPO, t))["pass"]


ALTERED = {
    "way 4 not named": lambda r: r["online_rules"].pop("A7d_fingers"), "way 4 off": lambda r: r["online_rules"].update(A7d_fingers=False), "way 4 as a 1": lambda r: r["online_rules"].update(A7d_fingers=1),
    "longer look not named": lambda r: r["online_rules"].pop("A7d_finger_horizon_s"), "another length": lambda r: r["online_rules"].update(A7d_finger_horizon_s=1.5), "length as true": lambda r: r["online_rules"].update(A7d_finger_horizon_s=True),
    "aiming not named": lambda r: r["online_rules"].pop("aim"), "other numbers": lambda r: r["online_rules"].update(aim="0" * 64), "aiming as true": lambda r: r["online_rules"].update(aim=True),
    "unknown setting": lambda r: r["online_rules"].update(aim_2=1), "no angles written down": lambda r: r.pop("aim"),
    "an angle taken out": lambda r: r["aim"]["angles_deg"].pop(next(iter(r["aim"]["angles_deg"]))), "a small change": lambda r: next(iter(r["aim"]["angles_deg"].values())).__setitem__(0, 0.0123),
    "an angle more": lambda r: r["aim"]["angles_deg"].update({"77": [0.1, 0.0, 0.0]}), "a half turn hidden": lambda r: r["aim"]["not_aimed"].update({"t99": "x"}),
    "the old rule's answer missing": lambda r: r["A7d_log"][0].pop("present_rule"), "a wait made up": lambda r: r["A7d_log"][0].update(fingers_waited=1),
    "a release not listed": lambda r: r["handoff_logs"][str(r["A7d_log"].pop()["k"])].pop("A7d"),
}


def test_a_record_with_the_new_settings_passes_both_judges():
    rec, t = as_round_4()
    assert rec["aim"]["angles_deg"], "the tour has no half turn that is aimed at"
    assert both(rec, t) == (True, True)
    rec, t = as_round_4(name="PR4")                                                  # round 4 itself flew without the longer last look
    assert both(rec, t) == (True, True)
    rec["online_rules"]["A7d_finger_horizon_s"] = 1.2
    assert both(rec, t) == (False, False)


@pytest.mark.parametrize("name", list(ALTERED))
def test_every_altered_copy_is_refused_by_both_judges(name):
    rec, t = as_round_4()
    rec = copy.deepcopy(rec)
    ALTERED[name](rec)
    assert both(rec, t) == (False, False)


@pytest.mark.parametrize("name", ["PR3", "D10", "PR4", None])
def test_a_flight_of_round_3_in_the_list_of_round_4_is_refused(name):
    _, t = as_round_4()
    rec = json.loads((E9 / "pilot_r3/run/results/PR3/s28163.json").read_bytes())
    rec["experiment"] = name
    assert both(rec, t) == (False, False)


@pytest.mark.parametrize("name, allowed, width", [("PR4", 4, 55.2), ("PR5", 8, 55.2), ("PR5", 4, 60.0)])
def test_an_ok_after_the_horizon_is_refused(name, allowed, width):
    """0.60 s in round 4; since P-319 1.20 s, but only while B's fingers stand at a cube's width."""
    rec, t = as_round_4(name=name)
    held = width < 56.18
    for a in [rec["A7d_log"][0], *[x for h in rec["handoff_logs"].values() for x in h.get("A7d", []) if x["k"] == rec["A7d_log"][0]["k"]]]:
        w, ts = a["windows"][0], a["t_sep"]

        def looks(n):
            a["windows"] = [{**w, "t0": ts + .15 * i, "t1": ts + .15 * (i + 1), "mean_N": (0.0 if held else -0.5) if i < n - 1 else 1.0, "slope_N_s": 0.0, "decision": "recheck" if i < n - 1 else "ok", "apB_mm": width, "apB_in_band": held} for i in range(n)]
            a.update(mean_N=1.0, slope_N_s=0.0, t_decision=a["windows"][-1]["t1"], fingers_waited=n - 1 if held else 0, present_rule={"result": "drop", "t": a["windows"][0]["t1"]} if held else {"result": "ok", "t": a["windows"][-1]["t1"]})
        looks(allowed)
    assert both(rec, t) == (True, True)
    for a in [rec["A7d_log"][0], *[x for h in rec["handoff_logs"].values() for x in h.get("A7d", []) if x["k"] == rec["A7d_log"][0]["k"]]]:
        w, ts = a["windows"][0], a["t_sep"]
        looks(allowed + 1)
    assert both(rec, t) == (False, False)


def test_without_the_plan_nothing_passes():
    rec, t = as_round_4()
    assert both(rec, {**t, "plan": "experiments/none.json"}) == (False, False)
