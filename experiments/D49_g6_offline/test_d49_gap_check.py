"""gap_check.py without MuJoCo: the judging on the stored rows of a real plan and on spoiled ones, the exit codes, the tools' hashes, and round 3's numbers against those of 228aa114."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import re  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import gap_check as GC  # noqa: E402
import gap_check_damaged as GD  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULT = json.loads((HERE / "results/gap_check_pr3_2026-12-24.json").read_text())
REFERENCE = json.loads((GC.D62 / "results/clearance_remeasure_2026-12-24.json").read_text())
REPORT = GC.tool("clearance_report")
ROWS = RESULT["plans"]["seq_528163"]["rows"]
RAW = (GC.HERE.parents[1] / "experiments/D28_g4_planner/results/compiled/pilot_r3/seq_528163.json").read_bytes()
PLAN = json.loads(RAW)
OTHER = json.loads((GC.HERE.parents[1] / "experiments/D28_g4_planner/results/compiled/pilot_r3/seq_528164.json").read_bytes())
DAMAGED = json.loads((HERE / "results/gap_check_damaged_2026-12-24.json").read_text())


def judged(rows=None, ops=None, hold="c1"):
    return GC.judge(ops or PLAN["ops"], ROWS if rows is None else rows, hold, REPORT)


def changed(pick, **what):
    """The stored rows with one row changed: ``pick`` = (operation, path, depth)."""
    rows = copy.deepcopy(ROWS)
    r = next(r for r in rows if (r["op"], r["path"], r.get("hold")) == pick)
    for k, v in what.items():
        r["real_mm"][k] = v
    return rows


# ---- round 3 against 228aa114 ------------------------------------------------------------------------------------------------------------------------------
def test_round_3_gives_the_numbers_of_228aa114():
    want = [x for x in REFERENCE["below_the_planners_limits"] if x["plan"].startswith("pilot_r3/")]
    key = lambda plan, i, path, hold, c, real, bel: (plan, i, path, hold, c, round(real, 3), round(bel, 3))  # noqa: E731
    a = {key(x["plan"].split("/")[1], x["step"], x["path"], x["hold"], c, v["real"], v["believed"]) for x in want for c, v in x["classes"].items()}
    b = {key(n, x["operation"], x["path"], x["depth"], x["class"], x["real_mm"], x["believed_mm"]) for n, r in RESULT["plans"].items() for x in r["below"] + r["other_depth"]}
    assert len(RESULT["plans"]) == 10 and RESULT["complete"] and a == b and len(a) == 7
    assert RESULT["check_of_the_check"] == {k: v for k, v in REFERENCE["check_of_the_check"].items() if not k.startswith("remade")}
    assert {n for n, r in RESULT["plans"].items() if r["state"] == GC.BELOW} == {"seq_528163", "seq_528167"} and {r["state"] for r in RESULT["plans"].values()} == {GC.BELOW, GC.OK}
    assert all(r["compared_with_the_plan"]["values"] > 100 and r["compared_with_the_plan"]["largest_difference_mm"] <= 0.001 for r in RESULT["plans"].values()) and RESULT["peak_mb"] < GC.MOST_MB


def test_the_stored_rows_give_the_stored_result_again():
    r = judged()
    old = RESULT["plans"]["seq_528163"]
    assert {k: old[k] for k in r} == r and r["state"] == GC.BELOW
    (x,) = r["below"]
    assert (x["operation"], x["path"], x["class"], x["real_mm"], x["believed_mm"], x["limit_mm"]) == (26, "transit", "robot_table", 10.285, 16.323, 15.0)
    assert judged(hold="straddle")["state"] == GC.BELOW and judged(hold="straddle")["below"][0]["depth"] == "straddle"


# ---- judging --------------------------------------------------------------------------------------------------------------------------------------------------
def test_a_touch_is_a_touch_also_where_the_compiler_does_not_look():
    for path in ("transit", "A leaves its old grasp", "A goes to its new grasp"):
        r = judged(changed((26, path, "c1"), arm_arm=0.0))
        assert r["state"] == GC.TOUCHES and r["touches"][0]["path"] == path
    assert judged(changed((26, "transit", "straddle"), arm_arm=-1.0))["state"] == GC.BELOW                   # at the depth that is not flown: listed only
    assert any(x["real_mm"] == -1.0 for x in judged(changed((26, "transit", "straddle"), arm_arm=-1.0))["other_depth"])
    assert judged(changed((26, "transit", "c1"), finger_hull_cube=-3.0))["state"] == GC.BELOW                 # the finger's extra hull on the held cube is no contact


def test_near_is_a_word_of_its_own():
    """Review G4: 1 mm and 14.9 mm are not the same."""
    for v, state in ((4.999, GC.NEAR), (0.001, GC.NEAR), (5.0, GC.BELOW), (0.0, GC.TOUCHES)):
        assert judged(changed((26, "transit", "c1"), robot_table=v))["state"] == state, v
    r = judged(changed((26, "A goes to its new grasp", "c1"), arm_arm=3.0))                                   # also where the compiler has no limit
    assert r["state"] == GC.NEAR and r["near"][0]["path"] == "A goes to its new grasp" and GC.NEAR_MM == 5.0


def test_the_limits_are_the_planners():
    good = changed((26, "transit", "c1"), robot_table=15.0)
    assert judged(good)["state"] == GC.OK
    i = next(r["op"] for r in ROWS if r["path"] == "carry")
    for pick, c, limit in (((26, "transit", "c1"), "robot_table", 15.0), ((26, "transit", "c1"), "self_A", 10.0), ((i, "carry", "c1"), "robot_stand", 10.0), ((i, "carry", "c1"), "arm_arm", 10.0)):
        for v, state in ((limit, GC.OK), (limit - 0.01, GC.BELOW)):
            rows = copy.deepcopy(good)
            next(r for r in rows if (r["op"], r["path"], r.get("hold")) == pick)["real_mm"][c] = v
            assert judged(rows)["state"] == state, (pick, c, v)


@pytest.mark.parametrize("what", ["a row missing", "an operation missing", "a row twice", "no joints", "nan", "no value", "another model", "another stand", "no stored values", "stored value missing"])
def test_what_was_not_measured_is_never_ok(what):
    rows = changed((26, "transit", "c1"), robot_table=15.0)
    assert judged(rows)["state"] == GC.OK
    r = next(r for r in rows if r["op"] == 26 and r["path"] == "transit" and r["hold"] == "c1")
    if what == "a row missing":
        rows.remove(r)
    if what == "an operation missing":
        rows = [x for x in rows if x["op"] != 0]
    if what == "a row twice":
        rows.append(copy.deepcopy(r))
    if what == "no joints":
        x = next(x for x in rows if x["path"] == "A leaves its old grasp")
        x.clear(), x.update(op=0, path="A leaves its old grasp", hold="c1", no_ik=True)
    if what == "nan":
        r["real_mm"]["arm_arm"] = float("nan")
    if what == "no value":
        del r["real_mm"]["arm_arm"]
    if what == "another model":
        for x in rows:
            x["believed_mm"]["arm_arm"] += 0.02 if x["path"] == "transit" else 0
    if what == "another stand":                                                                               # review G3
        for x in rows:
            x["believed_mm"]["robot_stand"] = 60.0
    if what == "no stored values":
        for x in rows:
            x["stored"] = None
    if what == "stored value missing":
        for x in rows:
            if x["op"] == 26 and x["path"] == "transit":
                x["stored"].pop("arm_arm")
    got = judged(rows)
    assert got["state"] == GC.NOT_MEASURED and got["not_measured"], what
    r["real_mm"]["robot_table"] = -1.0
    if what not in ("a row missing", "nan", "no value"):
        assert judged(rows)["state"] == GC.TOUCHES and judged(rows)["not_measured"]                            # the worse word, and the reasons stay


# ---- whole and genuine ------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_genuine_plans_are_whole():
    assert GC.whole(PLAN) == [] == GC.whole(OTHER)
    for bad in (None, [], {}, "x", {"ops": []}, {**PLAN, "steps": None}, {**PLAN, "ops": ["turn"] * len(PLAN["ops"])}, {**PLAN, "steps": [1] * len(PLAN["steps"])}, {**PLAN, "meta": None}, {**PLAN, "meta": {}}):
        assert GC.whole(bad), bad


NO_MODEL = ("review: only the first 6 of 25 operations", "review: the same, and the field fail removed", "the last operation missing", "first 6 operations and steps", "field fail removed", "fail not empty",
            "two operations exchanged", "two steps exchanged", "two operations and their steps exchanged", "an operation twice", "an operation and its step twice", "an operation of another plan", "the operations of another plan",
            "the turns named are those of another cube", "another face turned, everywhere in the text", "the cost changed", "the cube turned otherwise by a carry", "a number that is none", "an empty file", "an empty object",
            "a list", "half a file", "a number too large", "a field given twice")


@pytest.mark.parametrize("name", NO_MODEL)
def test_damaged_plans_are_refused_without_a_model(name):
    raw = json.dumps(OTHER).encode()
    b = GD.make(name, GD.damages(PLAN)[name], raw)
    assert b != raw
    try:
        p = GC.read_plan(b)
    except ValueError:
        return
    assert GC.whole(p), name


def test_every_damaged_plan_was_refused_with_the_real_model_although_the_list_vouched_for_it():
    """The run of gap_check_damaged.py: static geometry, by hand."""
    n = DAMAGED["named"]
    assert set(n) == {"genuine", *GD.damages(PLAN)} and len(n) == 41 and n["genuine"]["state"] == GC.OK
    assert {v["state"] for k, v in n.items() if k != "genuine"} == {GC.NOT_MEASURED} and all(v["why"] for k, v in n.items() if k != "genuine")
    assert sorted(k for k, v in n.items() if v["measured"]) == ["a value of the compiler changed: another model", "genuine", "the stored distance to the stand changed: another model"]      # all others before any gap
    s = DAMAGED["one number changed a little"]
    assert s["tried"] == 300 and s["missed"] == [] and s["flown numbers in the plan"] == len(GD.flown_numbers(OTHER))


def test_a_shorter_plan_that_is_whole_in_itself_is_found_by_the_list_only(tmp_path):
    """KNOWN LIMIT of question 1: cut everywhere in the same way, a plan is a smaller genuine plan. The hash and the turns in the list say that it is not the one that is meant."""
    p = copy.deepcopy(OTHER)
    i = next(i for i, o in enumerate(p["ops"]) if o["op"] == "turn") + 1
    p.update(ops=p["ops"][:i], steps=p["steps"][:i], plan_cost=[2, 1], meta={**p["meta"], "moves": p["ops"][i - 1]["move"]})
    assert GC.whole(p) == []
    raw, f = json.dumps(p).encode(), tmp_path / "seq_528164.json"
    f.write_bytes(raw)
    k = {f.name: {"sha256": hashlib.sha256(raw).hexdigest(), "moves": OTHER["meta"]["moves"], "from": "list"}}
    assert "another cube" in GC.meant(f, raw, p, k)[0]
    assert "SHA-256 differs" in GC.meant(f, raw, p, {f.name: {"sha256": "0" * 64, "moves": None, "from": "list"}})[0] and "nobody names" in GC.meant(f, raw, p, {})[0]


def test_the_lists_that_name_plans(tmp_path):
    a, b = "a" * 64, "b" * 64
    write = lambda n, x: ((tmp_path / n).parent.mkdir(exist_ok=True), (tmp_path / n).write_text(x if isinstance(x, str) else json.dumps(x)), tmp_path / n)[2]  # noqa: E731
    man = write("MANIFEST.json", {"artifacts": {"experiments/x/compiled/p/seq_1.json": a, "model.xml": b}, "trials": [{"plan": "x/seq_1.json", "plan_sha256": a, "sequence": "R U"}]})
    assert GC.known_plans([man])["seq_1.json"] == {"sha256": a, "moves": "R U", "from": str(man)}
    assert GC.known_plans([write("list.json", {"trials": [{"plan": "p/seq_2.json", "plan_sha256": b, "solution": "F"}]})])["seq_2.json"]["moves"] == "F"
    assert GC.known_plans([write("summary.json", {"plan_files_sha256": {"seq_3.json": a}, "records": [{"seed": 3, "moves": "D2"}]})])["seq_3.json"]["moves"] == "D2"
    assert GC.known_plans([write("solve_1/START.json", {"ticket": "t", "plan_sha256": b, "solution": "L"})]) == {"solve_1/plan.json": {"sha256": b, "moves": "L", "from": str(tmp_path / "solve_1/START.json")}}
    assert GC.known_plans([write("sums.txt", f"{a}  dir/seq_4.json\n{b} *seq_5.json\n")])["seq_5.json"]["sha256"] == b
    for bad in (write("x1.json", {}), write("x2.txt", "nothing"), write("x3.json", {"trials": [{"plan": "p", "plan_sha256": "short"}]})):
        with pytest.raises(ValueError):
            GC.known_plans([bad])
    with pytest.raises(ValueError, match="two different SHA-256"):
        GC.known_plans([man, write("other.json", {"trials": [{"plan": "seq_1.json", "plan_sha256": b}]})])


def test_the_check_of_the_check_must_hold():
    t = RESULT["check_of_the_check"]
    assert GC.test_problems(t) == []
    for change in (lambda x: x.pop("arm to table, from the mesh points and asked directly"), lambda x: x["the same, 30 mm deep: in each other"].update(real=60.0),
                   lambda x: x["random postures, class by class: collisions"].update({"only the contact list": 1}), lambda x: x["random postures, class by class: collisions"].update({"both see it": 0}),
                   lambda x: x["with and without leaving pairs out by their spheres"].update(arm_arm=[24.6, 20.0]), lambda x: x["arm to table, from the mesh points and asked directly"].__setitem__(0, 220.0)):
        x = copy.deepcopy(t)
        change(x)
        assert GC.test_problems(x)
    assert GC.test_problems({})


# ---- the command ------------------------------------------------------------------------------------------------------------------------------------------------
class Measuring:
    """In the place of D62's ``Measure``: gives stored rows, or an error."""

    def __init__(self, rows=None, error=None):
        self.c = types.SimpleNamespace(sol={"A": {"q": [0.0] * 7}})
        self.rows, self.error, self.i = rows, error, 0      # question 2 needs the real model: switched off in ``command``, its results are in DAMAGED

    def test(self):
        return RESULT["check_of_the_check"]

    def op(self, o, q):
        if self.error:
            raise self.error
        got = [{k: v for k, v in r.items() if k not in ("op", "kind", "side")} for r in self.rows if r["op"] == self.i % len(PLAN["ops"])]
        self.i += 1
        return got, q


def command(monkeypatch, tmp_path, measuring, *files):
    real = GC.tool
    monkeypatch.setattr(GC, "tool", lambda n: types.SimpleNamespace(Measure=lambda code: measuring) if n == "clearance_remeasure" else real(n))
    monkeypatch.setattr(GC, "fits", lambda p, M: [])
    out, sums = tmp_path / f"out_{len(list(tmp_path.iterdir()))}.json", tmp_path / "sums.txt"
    sums.write_text("".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in files if f.exists()))
    rc = GC.run(["--code", str(tmp_path), "--known", str(sums), "--out", str(out), "--plans", *map(str, files)])
    return rc, json.loads(out.read_text()) if out.exists() else None


@pytest.fixture
def plan(tmp_path):
    f = tmp_path / "seq_1.json"
    f.write_bytes(RAW)
    return f


def test_plans_in_table_out_exit_code(monkeypatch, tmp_path, plan, capsys):
    good = changed((26, "transit", "c1"), robot_table=15.0)
    rc, d = command(monkeypatch, tmp_path, Measuring(good), plan)
    assert rc == 0 and d["result"] == GC.OK and "OK: 1 of 1 plans ok" in capsys.readouterr().out
    rc, d = command(monkeypatch, tmp_path, Measuring(ROWS), plan)
    text = capsys.readouterr().out
    assert rc == 11 and "real 10.3, the compiler thought 16.3, limit 15" in text and d["plans"]["seq_1"]["sha256"]
    rc, d = command(monkeypatch, tmp_path, Measuring(changed((26, "transit", "c1"), arm_arm=-0.1)), plan)
    assert rc == 13 and "TOUCHES" in capsys.readouterr().out
    rc, d = command(monkeypatch, tmp_path, Measuring(changed((26, "transit", "c1"), arm_arm=1.0)), plan)
    assert rc == 12 and "NEAR" in capsys.readouterr().out
    assert not any("move" in r for r in d["plans"]["seq_1"]["rows"]) and PLAN["meta"]["moves"] not in json.dumps(d)          # whoever checks scored plans sees gaps, no moves


def test_one_plan_that_was_not_measured_is_enough(monkeypatch, tmp_path, plan, capsys):
    good = changed((26, "transit", "c1"), robot_table=15.0)
    broken = tmp_path / "broken.json"
    broken.write_text("{")
    for bad in (broken, tmp_path / "nowhere.json"):
        rc, d = command(monkeypatch, tmp_path, Measuring(good), plan, bad)
        assert rc == 14 and d["complete"] and [r["state"] for r in d["plans"].values()] == [GC.OK, GC.NOT_MEASURED] and "1 of 2 plans ok" in capsys.readouterr().out
    rc, d = command(monkeypatch, tmp_path, Measuring(error=RuntimeError("static geometry only")), plan)
    assert rc == 14 and "static geometry only" in d["plans"]["seq_1"]["not_measured"][0]
    m = Measuring(good)
    m.test = lambda: {}
    rc, d = command(monkeypatch, tmp_path, m, plan)
    assert rc == 14 and "check of the check" in d["plans"]["seq_1"]["not_measured"][0]


def test_a_plan_that_nobody_names_is_not_measured(monkeypatch, tmp_path, plan):
    good = changed((26, "transit", "c1"), robot_table=15.0)
    other = tmp_path / "seq_2.json"
    other.write_bytes(RAW)
    monkeypatch.setattr(GC, "known_plans", lambda files: {"seq_1.json": {"sha256": "0" * 64, "moves": None, "from": "list"}})
    rc, d = command(monkeypatch, tmp_path, Measuring(good), plan, other)
    assert rc == 14 and all(r["state"] == GC.NOT_MEASURED and r["rows"] == [] for r in d["plans"].values())
    assert "differs" in d["plans"]["seq_1"]["not_measured"][0] and "nobody names" in d["plans"]["seq_2"]["not_measured"][0]


def test_a_crash_has_a_code_of_its_own(monkeypatch, tmp_path, plan, capsys):
    """Review G2: 1 was "below a limit" and Python's own code for a crash."""
    monkeypatch.setattr(GC, "check", lambda *a: 1 / 0)
    rc, _ = command(monkeypatch, tmp_path, Measuring(ROWS), plan)
    assert rc == GC.CRASHED == 16 and "no result" in capsys.readouterr().out
    codes = [*GC.CODE.values(), GC.REFUSED, GC.CRASHED]
    assert len(set(codes)) == len(codes) and not {1, 2} & set(codes) and [c for c in codes if c < 10] == [0]
    for args in (["gap_check.py"], ["-c", "import gap_check, sys; sys.exit(1/0)"]):                             # Python's own ends: a wrong command line, a crash outside
        assert subprocess.run([sys.executable, "-B", *args], cwd=HERE, capture_output=True, timeout=60).returncode in (1, 2)


def test_refusals(monkeypatch, tmp_path, plan, capsys):
    main = lambda o: GC.run(["--code", str(tmp_path), "--known", str(sums), "--out", str(o), "--plans", str(plan)])  # noqa: E731
    sums = tmp_path / "sums.txt"
    sums.write_text(f"{hashlib.sha256(RAW).hexdigest()}  seq_1.json\n")
    assert main(tmp_path / "no folder" / "x.json") == GC.REFUSED and "is not there" in capsys.readouterr().out
    out = tmp_path / "there.json"
    out.write_text("old")
    assert main(out) == GC.REFUSED and out.read_text() == "old"
    sums.write_text("")
    assert main(tmp_path / "new.json") == GC.REFUSED and "names no plan" in capsys.readouterr().out
    sums.write_text(f"{hashlib.sha256(RAW).hexdigest()}  seq_1.json\n")
    monkeypatch.setattr(GC, "available_mb", lambda: 4999)
    assert main(tmp_path / "new.json") == GC.REFUSED and not (tmp_path / "new.json").exists()
    monkeypatch.setitem(GC.TOOLS, "clearance_report", "0" * 64)
    assert main(tmp_path / "new.json") == GC.REFUSED and "228aa114" in capsys.readouterr().out


def test_the_order_of_the_words():
    w = lambda *s: GC.worst({i: {"state": x} for i, x in enumerate(s)})  # noqa: E731
    assert w("OK", "BELOW") == "BELOW" and w("BELOW", "NEAR") == "NEAR" and w("NEAR", "NOT_MEASURED") == "NOT_MEASURED" and w("NOT_MEASURED", "TOUCHES") == "TOUCHES" and w() == "NOT_MEASURED"
    assert GC.CODE["OK"] == 0


# ---- the texts ----------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_texts_say_as_the_compiler_measured_it():
    import g6_compile as G
    draft, rule = ((HERE / f).read_text(encoding="utf-8") for f in ("PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md", "GAP_RULE_PROPOSAL_2026-12-24.md"))
    assert all("as the compiler measures it" in n and "P-239" in n for n in (G.G6_NOTE, G.READING_NOTE))
    assert draft.count("§8, item 6") == 2 and re.search(r"^6\. \*\*\"Carry gate 10 mm\"", draft, re.M)
    for n, r in RESULT["plans"].items():                                                       # the table of the page is the stored result
        assert re.search(rf"^\| {n[4:]} \| `{r['state']}` \| {r['least']['real_mm']:.1f} \|", rule, re.M), n
