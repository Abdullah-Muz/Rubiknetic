"""gap_check.py without MuJoCo: the judging on the stored rows of a real plan and on spoiled ones, the exit codes, the tools' hashes, and round 3's numbers against those of 228aa114."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import gap_check as GC  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULT = json.loads((HERE / "results/gap_check_pr3_2026-12-24.json").read_text())
REFERENCE = json.loads((GC.D62 / "results/clearance_remeasure_2026-12-24.json").read_text())
REPORT = GC.tool("clearance_report")
ROWS = RESULT["plans"]["seq_528163"]["rows"]
PLAN = {"fail": None, "ops": [{"op": k, "side": s, "move": m} for _, k, s, m in sorted({(r["op"], r["kind"], r["side"] or "", r["move"] or "") for r in ROWS})]}      # what the judging needs of the plan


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


def test_the_limits_are_the_planners():
    good = changed((26, "transit", "c1"), robot_table=15.0)
    assert judged(good)["state"] == GC.OK
    i = next(r["op"] for r in ROWS if r["path"] == "carry")
    for pick, c, limit in (((26, "transit", "c1"), "robot_table", 15.0), ((26, "transit", "c1"), "self_A", 10.0), ((i, "carry", "c1"), "robot_stand", 10.0), ((i, "carry", "c1"), "arm_arm", 10.0)):
        for v, state in ((limit, GC.OK), (limit - 0.01, GC.BELOW)):
            rows = copy.deepcopy(good)
            next(r for r in rows if (r["op"], r["path"], r.get("hold")) == pick)["real_mm"][c] = v
            assert judged(rows)["state"] == state, (pick, c, v)


@pytest.mark.parametrize("what", ["a row missing", "an operation missing", "a row twice", "no joints", "nan", "no value", "another model", "no stored values", "stored value missing"])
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


def test_plans_that_cannot_be_measured():
    assert GC.plan_problems(PLAN) == []
    for bad in (None, [], {}, {"ops": []}, {**PLAN, "fail": {"kind": "ik"}}, {**PLAN, "ops": [*PLAN["ops"], {"op": "pause"}]}, {**PLAN, "ops": ["turn"]}):
        assert GC.plan_problems(bad), bad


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
        self.rows, self.error, self.i = rows, error, 0

    def test(self):
        return RESULT["check_of_the_check"]

    def op(self, o, q):
        if self.error:
            raise self.error
        got = [{k: v for k, v in r.items() if k not in ("op", "kind", "move", "side")} for r in self.rows if r["op"] == self.i % len(PLAN["ops"])]
        self.i += 1
        return got, q


def command(monkeypatch, tmp_path, measuring, *files):
    real = GC.tool
    monkeypatch.setattr(GC, "tool", lambda n: types.SimpleNamespace(Measure=lambda code: measuring) if n == "clearance_remeasure" else real(n))
    out = tmp_path / f"out_{len(list(tmp_path.iterdir()))}.json"
    rc = GC.main(["--code", str(tmp_path), "--out", str(out), *map(str, files)])
    return rc, json.loads(out.read_text()) if out.exists() else None


@pytest.fixture
def plan(tmp_path):
    f = tmp_path / "seq_1.json"
    f.write_text(json.dumps(PLAN))
    return f


def test_plans_in_table_out_exit_code(monkeypatch, tmp_path, plan, capsys):
    good = changed((26, "transit", "c1"), robot_table=15.0)
    rc, d = command(monkeypatch, tmp_path, Measuring(good), plan)
    assert rc == 0 and d["result"] == GC.OK and "OK: 1 of 1 plans ok" in capsys.readouterr().out
    rc, d = command(monkeypatch, tmp_path, Measuring(ROWS), plan)
    text = capsys.readouterr().out
    assert rc == 1 and "real 10.3, the compiler thought 16.3, limit 15" in text and d["plans"]["seq_1"]["sha256"]
    rc, d = command(monkeypatch, tmp_path, Measuring(changed((26, "transit", "c1"), arm_arm=-0.1)), plan)
    assert rc == 2 and "TOUCHES" in capsys.readouterr().out


def test_one_plan_that_was_not_measured_is_enough(monkeypatch, tmp_path, plan, capsys):
    good = changed((26, "transit", "c1"), robot_table=15.0)
    broken = tmp_path / "broken.json"
    broken.write_text("{")
    for bad in (broken, tmp_path / "nowhere.json"):
        rc, d = command(monkeypatch, tmp_path, Measuring(good), plan, bad)
        assert rc == 3 and d["complete"] and [r["state"] for r in d["plans"].values()] == [GC.OK, GC.NOT_MEASURED] and "1 of 2 plans ok" in capsys.readouterr().out
    rc, d = command(monkeypatch, tmp_path, Measuring(error=RuntimeError("static geometry only")), plan)
    assert rc == 3 and "static geometry only" in d["plans"]["seq_1"]["not_measured"][0]
    m = Measuring(good)
    m.test = lambda: {}
    rc, d = command(monkeypatch, tmp_path, m, plan)
    assert rc == 3 and "check of the check" in d["plans"]["seq_1"]["not_measured"][0]


def test_refusals(monkeypatch, tmp_path, plan, capsys):
    out = tmp_path / "there.json"
    out.write_text("old")
    assert GC.main(["--code", str(tmp_path), "--out", str(out), str(plan)]) == GC.REFUSED and out.read_text() == "old"
    monkeypatch.setattr(GC, "available_mb", lambda: 4999)
    assert GC.main(["--code", str(tmp_path), "--out", str(tmp_path / "new.json"), str(plan)]) == GC.REFUSED and not (tmp_path / "new.json").exists()
    monkeypatch.setitem(GC.TOOLS, "clearance_report", "0" * 64)
    assert GC.main(["--code", str(tmp_path), "--out", str(tmp_path / "new.json"), str(plan)]) == GC.REFUSED and "228aa114" in capsys.readouterr().out


def test_the_order_of_the_words():
    w = lambda *s: GC.worst({i: {"state": x} for i, x in enumerate(s)})  # noqa: E731
    assert w("OK", "BELOW") == "BELOW" and w("BELOW", "NOT_MEASURED") == "NOT_MEASURED" and w("NOT_MEASURED", "TOUCHES") == "TOUCHES" and w() == "NOT_MEASURED"
    assert sorted(GC.CODE.values()) == [0, 1, 2, 3] and GC.CODE["OK"] == 0


# ---- the texts ----------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_texts_say_as_the_compiler_measured_it():
    import g6_compile as G
    draft, rule = ((HERE / f).read_text(encoding="utf-8") for f in ("PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md", "GAP_RULE_PROPOSAL_2026-12-24.md"))
    assert all("as the compiler measures it" in n and "P-239" in n for n in (G.G6_NOTE, G.READING_NOTE))
    assert draft.count("§8, item 6") == 2 and re.search(r"^6\. \*\*\"Carry gate 10 mm\"", draft, re.M)
    for n, r in RESULT["plans"].items():                                                       # the table of the page is the stored result
        assert re.search(rf"^\| {n[4:]} \| `{r['state']}` \| {r['least']['real_mm']:.1f} \|", rule, re.M), n
