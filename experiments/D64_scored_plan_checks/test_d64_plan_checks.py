"""Tests of the D64 checks. Without MuJoCo: the plan list, the refusals, interruption and going on, the words. With MuJoCo and the robot's shapes (static geometry, no step): known gaps, and paths that were made bad on purpose.

  python -B -m pytest -p no:cacheprovider test_d64_plan_checks.py          D64_CODE=<checkout with third_party_cad> for the second part; without the shapes it is skipped, and says so
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gap_check as C  # noqa: E402
import gap_measure as G  # noqa: E402
import plan_table as T  # noqa: E402

REPO = HERE.parents[1]
CODE = Path(os.environ.get("D64_CODE", REPO))
PLANS = "experiments/D28_g4_planner/results/compiled/pilot_r3"
LIST = "experiments/E9_scored_g4/pilot_r3/trials.json"
DRAWS = (528163, 528164)
R4 = REPO / "experiments/E9_scored_g4/pilot_r4/gaps_aimed.json"                               # practice round 4: the ten flown plans with their turned targets, committed before the first tour
R4_PLANS = REPO / "experiments/D28_g4_planner/results/compiled/pilot_r4"


def git(d, *a):
    subprocess.run(["git", "-C", str(d), "-c", "user.name=test", "-c", "user.email=test@invalid", "-c", "core.autocrlf=false", *a], check=True, capture_output=True)


@pytest.fixture
def code(tmp_path):
    """A small repository of its own: the cube logic, two plans of round 3 and their trials."""
    d = tmp_path / "code"
    shutil.copytree(REPO / "src/rubiknetic/cube_logic", d / "src/rubiknetic/cube_logic", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(REPO / "src/rubiknetic/__init__.py", d / "src/rubiknetic/__init__.py")
    (d / PLANS).mkdir(parents=True)
    (d / LIST).parent.mkdir(parents=True)
    for x in DRAWS:
        shutil.copy(REPO / PLANS / f"seq_{x}.json", d / PLANS)
    t = json.loads((REPO / LIST).read_bytes())
    t["trials"] = [x for x in t["trials"] if x["draw_seed"] in DRAWS]
    (d / LIST).write_text(json.dumps(t))
    git(d, "init", "-q")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "x")
    return d


def change(d, draw, how, commit=True):
    f = d / PLANS / f"seq_{draw}.json"
    p = json.loads(f.read_bytes())
    how(p)
    f.write_text(json.dumps(p))
    if commit:
        git(d, "commit", "-q", "-am", "y")


def build(d, no_trial=()):
    return T.build(d, [PLANS], [LIST], list(no_trial))


def table(d, tmp_path):
    f = tmp_path / "table.json"
    assert T.main(["write", "--code", str(d), "--plans", PLANS, "--trials", LIST, "--out", str(f)]) == 0
    return f


# ---- the plan list ----------------------------------------------------------------------------------------------------------------------------------------------
def test_list_is_right_and_can_be_checked_again(code, tmp_path):
    f = table(code, tmp_path)
    r = json.loads(f.read_bytes())["plans"][0]
    assert (r["turns"], r["seed"], r["draw"], r["grip_depth"], r["trial"]) == ("R' D2 L2 D' U' F2", 28163, 528163, "c1", "PR3/s28163")
    assert [(x["face"], x["direction"]) for x in r["turns_in_order"]][:2] == [("R", "90 degrees counter-clockwise"), ("D", "180 degrees")]
    assert "R' D2 L2 D' U' F2" in f.with_suffix(".md").read_text()
    assert T.main(["verify", "--code", str(code), "--table", str(f)]) == 0
    assert T.main(["write", "--code", str(code), "--plans", PLANS, "--trials", LIST, "--out", str(f)]) == 2          # never written over


@pytest.mark.parametrize("how, word", [
    (lambda p: next(o for o in p["ops"] if o["op"] == "turn").update(move="L'"), "the face on side"),
    (lambda p: next(o for o in p["ops"] if o["op"] == "turn").update(move="R"), "scramble of the draw"),
    (lambda p: next(o for o in p["ops"] if o["op"] == "turn").update(move="R2"), "sweep was checked"),
    (lambda p: next(o for o in p["ops"] if o["op"] == "turn").update(side="+y"), "the face on side"),
    (lambda p: next(o for o in p["ops"] if o["op"] == "carry")["plan"].update(Qc=[[1, 0, 0], [0, 1, 0], [0, 0, 1]]), "attitude"),
    (lambda p: p["ops"].pop(), "do not follow"),
    (lambda p: p.update(fail={"why": "x"}), "not compiled to the end"),
    (lambda p: p["meta"].update(seed=1), "says draw 1"),
    (lambda p: p["meta"].update(moves="U"), "own list of turns"),
    (lambda p: p["ops"][0].update(op="dance"), "unknown kind"),
])
def test_a_wrong_plan_is_named(code, how, word):
    change(code, 528163, how)
    _, bad = build(code)
    assert any(word in x for x in bad), bad
    assert all("528164" not in x for x in bad)


def test_missing_extra_unreadable_changed(code, tmp_path):
    f = table(code, tmp_path)
    look = lambda: T.check_table(code, json.loads(f.read_bytes()))  # noqa: E731
    p = code / PLANS / "seq_528163.json"
    data = p.read_bytes()
    p.write_bytes(data + b" ")                                                              # changed, not committed
    assert any("differs from its last commit" in x for x in look()) and any("sha256 differs" in x for x in look())
    p.write_bytes(data[:500])
    assert any("cannot be read" in x for x in look())
    p.unlink()
    assert any("missing" in x for x in look()) and any("in the list, but not there" in x for x in look())
    p.write_bytes(data)
    assert look() == []
    q = p.with_name("seq_528199.json")
    q.write_bytes(data)
    assert any("no trial uses this plan" in x for x in look())
    q.unlink()
    (p.with_name("note.txt")).write_text("x")
    assert any("not a plan file" in x for x in look())


def test_unused_plans_and_skipped_draws_are_named(code):
    t = json.loads((code / LIST).read_bytes())
    gone = t["trials"].pop()
    (code / LIST).write_text(json.dumps(t))
    assert any("no trial uses" in x for x in build(code)[1])
    assert build(code, [528164])[1] == [] and build(code, [528164])[0]["plans"][1]["use"] == "no trial"
    assert any("trial PR3/s28163 uses it" in x for x in build(code, [528164, 528163])[1])
    assert any("no such plan" in x for x in build(code, [528164, 528165])[1])
    t["skipped_draws"] = [{"seed": gone["seed"], "r": 0, "reason": "compile_failure"}]
    (code / LIST).write_text(json.dumps(t))
    change(code, 528164, lambda p: p.update(fail={"why": "x"}, ops=[]))
    d, bad = build(code)
    assert bad == [] and d["plans"][1]["use"] == "skipped draw"


def test_provenance_report_must_name_every_plan(code, tmp_path):
    t = json.loads(table(code, tmp_path).read_bytes())
    r = {"ok": True, "tool": "experiments/E9_scored_g4/plan_provenance.py", "only": None, "code": {"compiler_commit": "a" * 40, "problems": []},
         "results": [{"kind": "trial", "plan": {"path": p["plan"], "byte_identical": True, "new_sha256": p["sha256"]}} for p in t["plans"]]}
    assert T.check_provenance(t, r) == []
    for how in (lambda x: x.update(ok=False), lambda x: x.update(only=["a"]), lambda x: x["results"].pop(), lambda x: x["results"][0]["plan"].update(byte_identical=False),
                lambda x: x["results"][0]["plan"].update(new_sha256="0"), lambda x: x["code"].update(compiler_commit=None), lambda x: x["results"].append({"kind": "trial", "plan": {"path": "other"}})):
        x = copy.deepcopy(r)
        how(x)
        assert T.check_provenance(t, x), x


def test_provenance_report_as_the_projects_own_program_writes_it(code, tmp_path):
    """``plan_provenance.run`` itself, with a stand-in for the compiler that hands back the files as they are: no plan is compiled."""
    sys.path.insert(0, str(REPO))
    try:
        from experiments.E9_scored_g4 import plan_provenance as PP
        from experiments.E9_scored_g4 import scored_list as SL
    finally:
        sys.path.remove(str(REPO))
    t = json.loads(table(code, tmp_path).read_bytes())
    doc = json.loads((code / LIST).read_bytes())
    entry = {"compiler_commit": "a" * 40, "allowed_set": SL.ALLOWED_SET_LABEL, "args": {**SL.COMPILE_ARGS, "allowed_tag": "x", "note": "y"}}
    doc["compile_provenance"] = {f"{x['exp']}/{x['tid']}": entry for x in doc["trials"]}

    def files(draw, args, more=b""):
        b = (code / PLANS / f"seq_{draw}.json").read_bytes()
        return {"plannable": True, "fail": None, "moves": json.loads(b)["meta"]["moves"], "bytes": b + more, "loaded": ["experiments/D28_g4_planner/compile.py"]}

    def git_says(*a):
        return 0, "a" * 40 if a[0] == "rev-parse" else ""
    assert T.check_provenance(t, json.loads(json.dumps(PP.run(doc, code, compile_fn=files, git=git_says), default=str))) == []
    other = PP.run(doc, code, compile_fn=lambda d, a: files(d, a, b" "), git=git_says)
    assert any("does not give this file" in x for x in T.check_provenance(t, json.loads(json.dumps(other, default=str))))


def test_before_a_list_exists_every_plan_is_listed(code, tmp_path):
    q = code / PLANS / "seq_528199.json"                                                             # not committed, not compiled to the end
    q.write_text(json.dumps({"meta": {"seed": 528199}, "ops": [], "fail": {"why": "x"}}))
    f = tmp_path / "b.json"
    assert T.main(["write", "--code", str(code), "--plans", PLANS, "--before-list", "c1", "--out", str(f)]) == 0
    d = json.loads(f.read_bytes())
    assert [(r["draw"], r["use"], r.get("grip_depth")) for r in d["plans"]] == [(528163, "before the list", "c1"), (528164, "before the list", "c1"), (528199, "not compiled to the end", None)]
    assert d["plans"][2]["commit"] is None and T.check_table(code, d) == []
    git(code, "add", "-A")
    git(code, "commit", "-q", "-m", "z")
    assert T.check_table(code, d) == []                                                              # committing changes no plan
    change(code, 528163, lambda p: p["meta"].update(note="z"))
    assert any("sha256 differs" in x for x in T.check_table(code, d))
    assert T.main(["write", "--code", str(code), "--plans", PLANS, "--before-list", "c1", "--trials", LIST, "--out", str(tmp_path / "c.json")]) == 2


def replaced_list(code, draw=528164):
    """The trial list in which the seed of ``draw`` flies its next draw instead. The next draw's plan is not there: here only the skipped one matters."""
    t = json.loads((code / LIST).read_bytes())
    own = next(x for x in t["trials"] if x["draw_seed"] == draw)
    t["skipped_draws"] = [{"seed": own["seed"], "r": 0, "reason": "path_touches", "draw_seed": draw}]
    own.update(r=1, draw_seed=draw + 1000, plan=own["plan"].replace(str(draw), str(draw + 1000)))
    return t


def test_a_replaced_plan_is_listed_with_turns_and_grip_depth(code):
    (code / LIST).write_text(json.dumps(replaced_list(code)))
    d, bad = build(code)
    r = d["plans"][1]
    assert (r["use"], r["reason"], r["grip_depth"], r["seed"], r["r"]) == ("replaced draw", "path_touches", "c1", 28164, 0) and r["turns"] == "F2 U L2 D' R D'"
    assert bad == [f"{PLANS}/seq_529164.json: trial PR3/s28164 names this plan, but it is missing"]
    (code / PLANS / "seq_528164.json").unlink()
    assert any("replaced because a path touches, but its plan is not there" in x for x in build(code)[1])


def complete(ops, aimed, **over):
    """A row for every path that a complete result must have, all free; the marks as gap_measure.py writes them."""
    far, k, n, rows = {"real_mm": {c: 60.0 for c in G.CLASSES}, "limit_mm": {}, "stored_mm": {}, "where": {}, "planner_looked": True, "new": False, "start_jump_rad": 0.0}, None, 0, []
    for i, o in enumerate(ops):
        n += o["op"] in ("a_receive", "b_receive")
        for _, w, x in sorted((r for r in C.must_have(ops, set(aimed)) if r[0] == i), key=str):
            own = n if o["op"] == "a_receive" and n in aimed and w not in (C.LEAVES, "B centres the cube") else k
            rows.append({"op": i, "kind": o["op"], "path": w, **far, **({"aim": {"receive": own, "hand_deg": aimed[own], "arm_A": x}} if x else {}), **over})
        k = n if o["op"] == "a_receive" and n in aimed else k
    return rows


# ---- the run, with a stand-in for the geometry ------------------------------------------------------------------------------------------------------------------
class Stand:
    step, limits, aim_numbers_sha256 = 0.01, {"transit": 0.015}, C.judges_angles().REGISTERED
    TT = SimpleNamespace(DEPTHS={"c1": 0.014, "straddle": 0.025})
    gap, stop_at, late, by_length, aim_change = 20.0, None, [], {}, None                                      # by_length: a gap for the plan with so many steps (528163 has 28, 528164 has 25)

    def plan(self, ops, depths):
        if Stand.stop_at is not None:
            Stand.stop_at -= 1
            if Stand.stop_at < 0:
                raise KeyboardInterrupt
        real = {**{c: 60.0 for c in G.CLASSES}, "arm_arm": Stand.by_length.get(len(ops), Stand.gap)}
        row = {"op": 0, "kind": "a_receive", "path": "transit", "real_mm": real, "limit_mm": {"arm_arm": 15.0}, "stored_mm": {}, "where": {}, "planner_looked": True, "new": False, "start_jump_rad": 0.0}
        rows = [{**row, "grip_depth": k} for k in depths] + [r for k in depths for r in complete(ops, self.aimed(ops), grip_depth=k)]
        return Stand.aim_change(rows) if Stand.aim_change else rows

    def aimed(self, ops):
        return {int(k): v for k, v in C.judges_angles().expected({"ops": ops}).items()}

    def model_bytes(self):
        return b"m"

    def further_files(self):
        return Stand.late


@pytest.fixture
def go(code, tmp_path, monkeypatch):
    Stand.gap, Stand.stop_at, Stand.by_length, Stand.aim_change = 20.0, None, {}, None
    (code / "a.py").write_text("x = 1")
    inputs = {"planner_files": {"a.py": T.sha(b"x = 1")}, "programs": {"p": "1"}, "aim_numbers_sha256": C.judges_angles().REGISTERED}
    monkeypatch.setattr(C, "inputs_of", lambda *_: (copy.deepcopy(inputs), []))
    f = table(code, tmp_path)

    def run(what="measure", out="r.json", work="w", **k):
        a = SimpleNamespace(code=code, table=f, work=tmp_path / work, out=tmp_path / out, result=tmp_path / out, grip_depths="both", planner_view=False, no_aim=False, minutes=None)
        a.__dict__.update(k)
        return getattr(C, what)(a, make=lambda *_: (Stand(), [], copy.deepcopy(inputs)))
    run.inputs, run.tmp, run.code, run.table = inputs, tmp_path, code, f
    return run


def test_interrupted_and_gone_on_gives_the_same_result(go):
    assert go() == 0
    Stand.stop_at = 1
    with pytest.raises(KeyboardInterrupt):
        go(out="s.json", work="v")
    assert len(list((go.tmp / "v").iterdir())) == 1 and not (go.tmp / "s.json").exists()
    Stand.stop_at = 1                                                                        # only one more plan is measured
    assert go(out="s.json", work="v") == 0
    assert (go.tmp / "s.json").read_bytes() == (go.tmp / "r.json").read_bytes()
    assert go(out="t.json", work="x", minutes=-1) == 3 and not (go.tmp / "t.json").exists()
    assert go("verify") == 0


def test_parts_of_other_inputs_or_damaged_ones_are_refused(go):
    assert go() == 0
    go.inputs["planner_files"]["a.py"] = "2"
    with pytest.raises(C.Refused, match="other plans, programs or settings"):
        go(out="s.json")
    assert go("verify") == 1
    go.inputs["planner_files"]["a.py"] = T.sha(b"x = 1")
    with pytest.raises(C.Refused, match="other plans, programs or settings"):
        go(out="s.json", grip_depths="trial")
    (p, *_) = sorted((go.tmp / "w").iterdir())
    p.write_text(p.read_text().replace("20.0", "21.0", 1))
    with pytest.raises(C.Refused, match="has been changed"):
        go(out="s.json")
    p.write_text("{")
    with pytest.raises(C.Refused, match="damaged"):
        go(out="s.json")
    p.unlink()
    (go.tmp / "w" / "plan_1_x.json").write_text("{}")
    with pytest.raises(C.Refused, match="something else"):
        go(out="s.json")
    assert not (go.tmp / "s.json").exists()


def test_a_plan_or_program_that_changes_during_the_run_gives_no_result(go, monkeypatch):
    old = Stand.plan

    def plan(self, ops, depths):
        f = go.code / PLANS / "seq_528163.json"
        f.write_bytes(f.read_bytes() + b" ")
        return old(self, ops, depths)
    monkeypatch.setattr(Stand, "plan", plan)
    with pytest.raises(C.Refused, match="does not agree"):
        go()
    assert not (go.tmp / "r.json").exists()


def test_files_that_the_checksums_do_not_cover_give_no_result(go, monkeypatch):
    monkeypatch.setattr(Stand, "late", ["b.py"])
    with pytest.raises(C.Refused, match="further files"):
        go()
    assert not (go.tmp / "r.json").exists()


def test_a_linked_folder_counts_as_part_of_the_checkout(tmp_path):
    (tmp_path / "real").mkdir()
    (tmp_path / "real/shape.txt").write_text("x")
    (tmp_path / "code").mkdir()
    os.symlink(tmp_path / "real", tmp_path / "code/shapes")
    os.symlink(tmp_path / "code", tmp_path / "link")
    for d in ("code", "link"):
        assert C.used_files(tmp_path / d, {str(tmp_path / d / "shapes/shape.txt")}) == ["shapes/shape.txt"]


def test_a_module_from_pythons_store_counts_as_its_source(tmp_path):
    """Found on 2026-12-26: a planner file that Python took from __pycache__ and did not keep among its modules was missing in the checksums."""
    (tmp_path / "a/__pycache__").mkdir(parents=True)
    (tmp_path / "a/run.py").write_text("x = 1")
    import importlib.util
    store = importlib.util.cache_from_source(str(tmp_path / "a/run.py"))
    Path(store).write_bytes(b"")
    assert C.used_files(tmp_path, {store}) == ["a/run.py"]


def test_changed_list_or_plan_is_refused_before_anything_is_measured(go):
    change(go.code, 528163, lambda p: p["meta"].update(note="z"))
    Stand.stop_at = 0
    with pytest.raises(C.Refused, match="does not agree"):
        go()


def test_a_changed_result_is_refused_and_none_is_written_over(go):
    assert go() == 0
    with pytest.raises(C.Refused, match="exists already"):
        go()
    f = go.tmp / "r.json"
    f.write_text(f.read_text().replace("20.0", "30.0", 1))
    with pytest.raises(C.Refused, match="not an unchanged result"):
        go("verify")


def test_the_result_covers_the_finished_list(go):
    """Both directions: every plan in use was measured and touches nowhere; every replaced one touches."""
    Stand.by_length = {25: -1.0}                                                                     # 528164 touches
    assert go() == 0
    body, ok = C.read_result(go.tmp / "r.json"), json.loads((go.code / LIST).read_bytes())
    look = lambda doc, **k: C.covers(k.pop("body", body), doc, go.code, **k)  # noqa: E731
    assert look(ok) == ["trial PR3/s28164: uses a plan that touches"]
    new = replaced_list(go.code)
    assert look(new) == ["trial PR3/s28164: its plan is not in the result, so nothing is known about it"]                     # the replacement has to be measured too
    b = copy.deepcopy(body)
    rel = new["trials"][1]["plan"]
    empty = b'{"ops": []}'
    (go.code / rel).write_bytes(empty)
    b["plans"][rel] = {**copy.deepcopy(b["plans"][ok["trials"][0]["plan"]]), "draw": 529164, "plan_sha256": T.sha(empty), "aimed_receives": {}}
    assert look(new, body=b) == []
    alone = copy.deepcopy(new)
    alone["skipped_draws"] = []
    assert any("neither uses it nor names it" in x for x in look(alone, body=b))
    wrong = replaced_list(go.code, 528163)
    assert any("listed as touching, but the result says: free of contact" in x for x in look(wrong))
    gone = copy.deepcopy(b)
    gone["plans"][rel]["paths"] = [{"path": "x", "grip_depth": "c1", "word": C.NOT}]
    assert look(new, body=gone) == ["trial PR3/s28164: a path of its plan was not measured; the freeze waits, the plan is not replaced for this"]
    gone["plans"][rel]["paths"] = [{"path": "x", "grip_depth": "straddle", "word": C.FREE}]                                  # only the other grip depth was measured
    assert any("was not measured" in x for x in look(new, body=gone))
    gone["plans"][rel]["paths"] = [{"path": "x", "grip_depth": "c1", "word": C.FREE, "start_jump_rad": 6.28}]
    assert any("was not measured" in x for x in look(new, body=gone))
    (go.code / rel).write_bytes(b"{ }")
    assert any("not the one that was measured" in x for x in look(new, body=b))
    (go.code / "a.py").write_text("x = 2")
    assert look(new) == ["the planner's files that lie there are not the ones measured with: a.py", "trial PR3/s28164: its plan is not in the result, so nothing is known about it"]
    (go.code / "a.py").write_text("x = 1")
    none = copy.deepcopy(body)
    none["inputs"]["planner_files"] = {}
    assert "the result names none" in look(ok, body=none)[0]
    assert look(ok, pin="0") [0] == "the result was not made by the pinned programs" and "pinned" not in str(look(ok, pin=T.sha(C.canonical(go.inputs["programs"]))))
    assert C.covers(body, {}, go.code) == ["the trial list has no trials"]


def test_a_replaced_plan_is_measured(go, monkeypatch):
    """Until 2026-12-26 every skipped draw was left out, so a touching plan could never be named as touching."""
    (go.code / LIST).write_text(json.dumps(replaced_list(go.code)))
    go.table.write_text(json.dumps(build(go.code)[0]))
    monkeypatch.setattr(T, "check_table", lambda *_: [])                                               # its replacement is missing in this small repository
    Stand.by_length = {25: -1.0}
    assert go() == 0
    d = C.read_result(go.tmp / "r.json")
    rows = [r for r in d["plans"][f"{PLANS}/seq_528164.json"]["paths"] if r["op"] == 0 and r["path"] == "transit"]
    assert [(r["grip_depth"], r["word"], r["used_by_trial"]) for r in rows] == [("c1", C.TOUCH, True), ("straddle", C.TOUCH, False)] and d["not_measured_skipped_draws"] == []


def test_gaps_below_5_mm_are_shown_and_only_the_known_one_is_named_once(go):
    row = lambda path, **g: {"path": path, "op": 3, "grip_depth": None, "real_mm": {**{c: 60.0 for c in G.CLASSES}, **g}, "limit_mm": {}, "stored_mm": {}, "where": {}}  # noqa: E731
    names = lambda r: [g["gap"] for g in C.judge(r)["below_5_mm"]]  # noqa: E731
    assert names(row("transit", arm_arm=3.0)) == ["arm_arm"] and C.judge(row("transit", arm_arm=3.0))["word"] == C.FREE
    assert names(row("transit", arm_arm=5.0)) == [] and names(row("transit", arm_arm=0.0)) == []                              # 0 touches; that is another word
    assert names(row(G.OPEN_HAND, robot_cube=2.23)) == [] and C.judge(row(G.OPEN_HAND, robot_cube=2.23))["known_open_hand_mm"] == 2.23
    assert names(row(G.OPEN_HAND, robot_cube=2.1)) == ["robot_cube"]
    assert names(row(G.OPEN_HAND, robot_cube=2.23, robot_stand=3.0)) == ["robot_stand"]                                       # the exception is one gap, not the whole path
    assert names(row("transit", robot_cube=2.23)) == ["robot_cube"]
    Stand.gap = 3.0
    assert go() == 0
    page = C.page(C.read_result(go.tmp / "r.json"))
    part = page.split("## Below 5 mm, without contact")[1].split("## Not measured")[0]
    assert "| 528163, 0 | transit | c1 | arm to arm | 3.0 |" in part and "straddle" not in part and "At the other grip depth, or in plans that no trial uses: 2 more, the smallest 3.0 mm." in part
    assert not any(x in part for x in ("R'", "D2", "L2"))                                                                     # no turns of the cube on this page


def test_an_older_result_does_not_say_none(go):
    assert go() == 0
    b = C.read_result(go.tmp / "r.json")
    assert "0 of them with a gap below 5 mm" in C.words(b)
    del next(iter(b["plans"].values()))["paths"][0]["below_5_mm"]
    assert "NOT NOTED" in C.words(b) and "NOT NOTED" in C.page(b).split("## Below 5 mm")[1].split("## Not measured")[0]


# ---- turned targets (P-277): the angles, and what is measured with them ---------------------------------------------------------------------------------------
def test_a_result_without_the_plans_own_angles_is_refused(go):
    """The second reader's number 8: no angle, another table of numbers, an angle that is not the plan's own, paths that were left out."""
    assert go() == 0
    body, ok = C.read_result(go.tmp / "r.json"), json.loads((go.code / LIST).read_bytes())
    p = ok["trials"][0]["plan"]
    k, a = next(iter(body["plans"][p]["aimed_receives"].items()))
    assert body["settings"]["aim"] is True and C.covers(body, ok, go.code) == [] and "arm A's hand turned at" in C.words(body)

    def look(how):
        b = copy.deepcopy(body)
        how(b)
        return C.covers(b, ok, go.code)
    own = lambda b: b["plans"][p]  # noqa: E731
    for how in (lambda b: b["settings"].update(aim=False), lambda b: b["settings"].pop("aim"), lambda b: b["inputs"].update(aim_numbers_sha256="0" * 64), lambda b: b["inputs"].pop("aim_numbers_sha256")):
        assert look(how) == ["the result was not measured with the robot's turned targets and the registered numbers (P-277)"]
    for how in (lambda b: own(b)["aimed_receives"].update({k: [a[0] + 0.001, a[1], a[2]]}), lambda b: own(b)["aimed_receives"].pop(k), lambda b: own(b)["aimed_receives"].update({"99": [0.1, 0.1, 0.0]}),
                lambda b: own(b).pop("aimed_receives"), lambda b: own(b)["aimed_receives"].update({k: [-a[0], -a[1], -a[2]]})):
        (x,) = look(how)
        assert "PR3/s28163: was measured with the angles" in x and "the plan's own are" in x
    ops = json.loads((go.code / p).read_bytes())["ops"]
    need = C.must_have(ops, {int(x) for x in body["plans"][p]["aimed_receives"]})
    assert len(need) > 100 and {x for _, _, x in need} == {None, G.TURNED, G.BACK, G.STILL}
    for i, path, posture in need:                                                                    # each single one, at an aimed receive or not
        (x,) = look(lambda b: own(b).update(paths=[r for r in own(b)["paths"] if (r["op"], r["path"], (r.get("aim") or {}).get("arm_A")) != (i, path, posture)]))
        assert "1 paths are missing, the first: " in x and f"step {i}, {path}" in x and (posture or "") in x
    x, *_ = look(lambda b: own(b).update(paths=[{**r, "aim": {**r["aim"], "hand_deg": [0.1, 0.1, 0.0]}} if "aim" in r else r for r in own(b)["paths"]]))
    assert "measured with another angle" in x


def test_a_value_that_is_no_number_is_refused_everywhere(go, monkeypatch):
    """The second reader: NaN is smaller than nothing and larger than nothing, so every comparison lets it through."""
    assert go() == 0
    f = go.tmp / "r.json"
    d = json.loads(f.read_bytes())
    p = d["body"]["plans"][f"{PLANS}/seq_528163.json"]
    nan = float("nan")
    k = next(iter(p["aimed_receives"]))
    for how in (lambda: p["aimed_receives"].update({k: [p["aimed_receives"][k][0], nan, 0.0]}), lambda: p["paths"][3].update(start_jump_rad=nan), lambda: p["paths"][3]["nearest"].update(mm=float("inf"))):
        how()
        d["sha256"] = "x"
        f.write_text(json.dumps(d))
        with pytest.raises(C.Refused, match="not a number"):
            C.read_result(f)
        with pytest.raises(ValueError):
            C.canonical(d["body"])                                                                    # no checksum can be made over it either
    f.write_text(json.dumps({"sha256": "x", "body": {"kind": C.KIND, "x": 1.5}}).replace("1.5", "1e999"))
    with pytest.raises(C.Refused, match="not a number"):
        C.read_result(f)
    assert "was measured with the angles" in C.aim_problems(p, json.loads((go.code / PLANS / "seq_528163.json").read_bytes()), "c1")[0]


def test_measured_without_angles_only_to_compare(go):
    assert go(no_aim=True) == 0
    b = C.read_result(go.tmp / "r.json")
    assert b["settings"]["aim"] is False and "NOT measured at the turned targets" in C.words(b) and "Receives with arm A's hand turned" not in C.page(b)
    assert C.covers(b, json.loads((go.code / LIST).read_bytes()), go.code) == ["the result was not measured with the robot's turned targets and the registered numbers (P-277)"]


def test_a_turned_target_out_of_reach_has_a_word_of_its_own(go):
    """Neither "touches" (then the draw would be replaced: not decided by anybody) nor "not measured"."""
    gone = {"op": 5, "kind": "a_receive", "path": "A goes to its turned grasp", "grip_depth": None, "out_of_reach": "the turned target", "aim": {"receive": 4, "hand_deg": [0.1, 0.2, 0.0], "arm_A": G.TURNED}}
    assert C.judge(gone)["word"] == C.OUT
    ops = json.loads((go.code / PLANS / "seq_528163.json").read_bytes())["ops"]
    n = next(iter(Stand().aimed(ops)))                                                                # an aimed receive of this plan
    gone["aim"]["receive"] = n
    Stand.aim_change = lambda rows: [r for r in rows if r.get("aim", {}).get("receive") != n] + [gone] if any(r.get("aim", {}).get("receive") == n for r in rows) else rows
    assert go() == 0
    b = C.read_result(go.tmp / "r.json")
    p = b["plans"][f"{PLANS}/seq_528163.json"]
    assert C.state_at(p, "c1", 0.2) == C.OUT and "1 out of reach" in C.words(b)
    assert "PR3/s28163: arm A cannot reach a turned target of its plan; the user decides" in " ".join(C.covers(b, json.loads((go.code / LIST).read_bytes()), go.code))
    assert f"- 528163, step 5, receive {n}: the turned target" in C.page(b).split("## Out of reach")[1]
    p["paths"].append({"path": "x", "grip_depth": "c1", "word": C.TOUCH})
    assert C.state_at(p, "c1", 0.2) == C.TOUCH                                                            # a contact is the stronger word


def test_an_old_result_can_be_shown_but_not_used(tmp_path):
    f = tmp_path / "old.json"
    f.write_bytes(__import__("gzip").decompress((REPO / "experiments/E9_scored_g4/pilot_r4/gaps_paths.json.gz").read_bytes()))
    b = C.read_result(f)
    assert b["kind"] == C.OLD_KIND and "NOT measured at the turned targets" in C.words(b) and C.page(b)
    assert C.covers(b, json.loads((REPO / "experiments/E9_scored_g4/pilot_r4/trials.json").read_bytes()), REPO) == ["the result was not measured with the robot's turned targets and the registered numbers (P-277)"]


def test_the_angles_are_those_round_4_flew_with():
    """The robot's program, the judge's own reckoning and the committed gaps of round 4: 27 turned receives in ten plans."""
    AM, AC = _module("aim", REPO / "experiments/D28_g4_planner/aim.py"), C.judges_angles()
    d, n = json.loads(R4.read_bytes()), 0
    assert d["aim_numbers_sha256"] == AM.NUMBERS_SHA256 == AC.REGISTERED and len(d["plans"]) == 10
    for draw, x in d["plans"].items():
        data = (R4_PLANS / f"seq_{draw}.json").read_bytes().replace(b"\r\n", b"\n")
        assert T.sha(data) == x["plan_sha256"]
        plan = json.loads(data)
        aimed = {str(k): v for k, v in AM.angles(plan["ops"])[0].items()}
        assert aimed == {k: r["hand_deg"] for k, r in x["receives"].items()}
        p = {"aimed_receives": aimed, "paths": complete(plan["ops"], {int(k): a for k, a in aimed.items()}, grip_depth="c1", word=C.FREE)}
        assert C.aim_problems(p, plan, "c1") == []
        n += len(aimed)
    assert n == 27


def _module(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Steps(G.Measure):
    """The order of work of ``Measure.plan`` without any geometry: which operation is looked at with which posture of arm A."""

    def __init__(self, reach=True):
        self.AM, self.with_aim, self.start_A, self.reach, self.seen = _module("aim", REPO / "experiments/D28_g4_planner/aim.py"), True, SimpleNamespace(copy=lambda: "planned"), reach, []
        self.x = 0.0

    def turned_target(self, ch, hand):
        self.seen.append(hand)
        return ({"in": [0, "turned"], "back": "back", "cube_x": 0.002}, None) if self.reach else (None, "the turned target")

    def op_a_receive(self, o, qA, roll, depths, off=None, aim=None):
        rows = [r for posture, q in (((G.STILL, off["still"]), (G.BACK, qA)) if off else ((None, qA),)) for r in G.mark([{"path": "A leaves its old grasp", "stands": q}], off, posture)]
        return rows + (G.mark([{"path": "in"}], aim, G.TURNED) + G.mark([{"path": "arm A turns back with the cube"}], aim, G.BACK) if aim else [{"path": "in"}]), aim["back"] if aim else "planned"

    def op_b_receive(self, o, qA, roll, depths):
        return [{"path": "b", "stands": qA, "cube_x": self.x}], qA

    op_turn = op_b_receive

    def op_carry(self, o, qA, roll, depths, aimed=False):
        return [{"path": "carry", "stands": qA, "aimed": aimed, "cube_x": self.x}], "planned"

    @contextmanager
    def standing(self, x):
        self.x = x
        yield
        self.x = 0.0


def test_the_order_of_work_is_that_of_round_4():
    """After every aimed receive the same operations, with the same two postures of arm A, as in the committed gaps of round 4; everywhere else arm A at its planned posture, and nothing marked."""
    for draw, x in json.loads(R4.read_bytes())["plans"].items():
        ops, M = json.loads((R4_PLANS / f"seq_{draw}.json").read_bytes())["ops"], Steps()
        rows = M.plan(ops, ["c1"])
        assert M.seen == [r["hand_deg"] for r in x["receives"].values()]
        mine = {}
        for r in rows:
            if "stands" in r:                                                                             # "planned": no mark
                assert {"back": G.BACK, "turned": G.STILL, "planned": None}[r["stands"]] == (r.get("aim") or {}).get("arm_A"), r
            assert r.get("aimed", False) == (r["kind"] == "carry" and "aim" in r)
            if "stands" in r and r["path"] != "A leaves its old grasp":                                    # the cube beside the plan only where arm A has turned back
                assert r["cube_x"] == (0.002 if r["stands"] == "back" else 0.0), r
                assert "aim" not in r or r["aim"]["cube_x_mm"] == 1e3 * r["cube_x"]
            if "aim" in r and r["aim"]["arm_A"] != G.TURNED:
                # round 4 wrote arm A's turning back to the turn after the receive, and arm A's leaving to the receive of arm B before it
                at = r["op"] + (r["path"] == "arm A turns back with the cube") - (r["path"] == "A leaves its old grasp")
                mine.setdefault(str(r["aim"]["receive"]), set()).add((at, {G.BACK: "back", G.STILL: "still turned"}[r["aim"]["arm_A"]]))
        assert mine == {k: {(r["op"], r["posture"]) for r in v["after"]["rows"]} for k, v in x["receives"].items()}


def test_an_unreachable_target_is_named_and_the_rest_is_still_measured():
    ops = json.loads((R4_PLANS / "seq_528178.json").read_bytes())["ops"]
    rows = Steps(reach=False).plan(ops, ["c1"])
    assert sum("out_of_reach" in r for r in rows) == 5 and all(r.get("stands", "planned") == "planned" for r in rows)
    assert {r["op"] for r in rows} == set(range(len(ops)))


def test_a_carry_after_an_aimed_receive_starts_where_arm_a_stands():
    import numpy as np
    W, q = [np.zeros(7), np.ones(7)], np.full(7, 0.003)
    new, jump = G.carry_from(W, q, True)
    assert (new[0] == q).all() and new[1] is W[1] and jump == 0.0
    assert G.carry_from(W, q, False) == (W, 0.003)                                                       # as before
    far = np.full(7, 0.0)
    far[6] = 2 * np.pi                                                                                  # the known fault of 528149 (P-193) must not be hidden by the angle
    kept, jump = G.carry_from(W, far, True)
    assert kept is W and jump > 6


def test_confirm_says_whether_the_programs_were_compared(go, capsys):
    assert go() == 0
    a = ["confirm", "--code", str(go.code), "--result", str(go.tmp / "r.json"), "--list", str(go.code / LIST)]
    capsys.readouterr()
    assert C.main(a) == 0 and "NOT checked: whether the pinned programs made this result" in capsys.readouterr().out
    assert C.main([*a, "--pin", T.sha(C.canonical(go.inputs["programs"]))]) == 0
    out = capsys.readouterr().out
    assert "are the pinned ones" in out and "NOT checked" not in out
    assert C.main([*a, "--pin", "0"]) == 1 and "are the pinned ones" not in capsys.readouterr().out


def test_the_checksum_of_the_programs_covers_all_three(capsys):
    assert C.main(["pin"]) == 0
    out = capsys.readouterr().out
    assert all(f in out for f in C.TOOL) and T.sha(C.canonical(C.programs())) in out


def test_the_three_words_stay_apart(go):
    row = lambda v, lim=None: {"real_mm": {**{c: 60.0 for c in G.CLASSES}, "arm_arm": v}, "limit_mm": {"arm_arm": lim} if lim else {}, "stored_mm": {"arm_arm": 60.0}, "where": {}}  # noqa: E731
    w = lambda *a: C.judge(row(*a))["word"]  # noqa: E731
    assert [w(-0.001, 15.0), w(0.0), w(0.001, 15.0), w(14.999, 15.0), w(15.0, 15.0), w(0.001)] == [C.TOUCH, C.TOUCH, C.BELOW, C.BELOW, C.FREE, C.FREE]
    r = row(20.0)
    r["real_mm"]["finger_hull_cube"] = -1.0                                                   # the own finger's extra hull on the cube it grips is never judged
    assert C.judge(r)["word"] == C.FREE
    assert C.judge({"path": "x", "no_way": "y"})["word"] == C.NOT
    gone = {**C.judge({"path": "x", "op": 7, "grip_depth": "c1", "no_way": "y"}), "used_by_trial": True}
    page = C.page({"plans": {"a/seq_1.json": {"paths": [gone]}}, "commit": "c", "fingerprint": "f", "table_sha256": "t", "settings": {"jump_named_from_rad": 0.2}, "summary": C.summary({"a/seq_1.json": {"paths": [gone]}})})
    assert "- 1, step 7, x, grip depth c1: y" in page
    Stand.gap = 14.0
    assert go() == 0
    d = C.read_result(go.tmp / "r.json")
    assert d["summary"]["all"]["transit"][C.BELOW] == 4 and d["summary"]["as in the trial"]["transit"][C.BELOW] == 2 and d["summary"]["all"]["transit"][C.TOUCH] == 0
    assert "| 528163, 0 | transit | c1 | yes | arm to arm | 14.0 | 15.0 |" in C.page(d)


def test_the_hand_over_contains_both_hands_closed():
    for opened, closed in ((0.0, 0.42), (0.85, 0.1)):
        way = G.hand_over(opened, closed, 0.01)
        assert way[0] == ("receiver closes", opened, closed) and way[-1] == ("giver opens", closed, opened)
        assert ("receiver closes", closed, closed) in way and ("giver opens", closed, closed) in way
        for (_, a, b), (_, c, d) in zip(way, way[1:]):
            assert abs(a - c) <= 0.01 + 1e-9 and abs(b - d) <= 0.01 + 1e-9 and (a == c or b == d)                    # one hand moves at a time, in small steps


# ---- the geometry -----------------------------------------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def M():
    if not (CODE / "third_party_cad/robot").is_dir():
        pytest.skip(f"the robot's shapes are not in {CODE}")
    for x in [x for x in sys.modules if x.split(".")[0] == "rubiknetic"]:                          # the tests above used the copy in their small repository
        del sys.modules[x]
    return G.Measure(CODE, planner_view=True)


@pytest.fixture(scope="module")
def ops():
    return json.loads((REPO / PLANS / "seq_528163.json").read_bytes())["ops"]


def least(row, c):
    return row["real_mm"][c]


def test_no_step_is_possible(M):
    for f in ("mj_step", "mj_step1", "mj_step2", "mj_forward"):
        with pytest.raises(RuntimeError):
            getattr(M.mj, f)(M.sc.m, M.sc.d)


def test_known_gaps(M):
    """Fingertips on one face: the gap follows from their sizes (56.8 - 30 - depth). Across each other the planner's list sees nothing within 60 mm where 24.6 mm are."""
    for depth, gid, real, view in ((0.025, "COAX-c1:n+x:y+y", 1.95, 1.95), (0.030, "COAX-c1:n+x:y+y", -3.05, -3.05), (0.014, "COAX-c1:n+x:y+z", 24.62, 60.0)):
        M.sc.set_cube("full")
        M.sc.set_arm("A", M.start_A, "closed")
        M.sc.set_arm("B", M.c.b_conf(gid, depth)["q"], "closed")
        M.begin()
        M.pose({"A": "grasp", "B": "grasp"})
        r = M.end("x")
        assert abs(least(r, "arm_arm") - real) < 0.02 and abs(r["planner_view_mm"]["arm_arm"] - view) < 0.02


def test_leaving_out_far_pairs_changes_nothing(M):
    import numpy as np
    rng = np.random.default_rng(64)
    for _ in range(20):
        M.sc.set_cube("full")
        for s in ("A", "B"):
            M.sc.set_arm(s, rng.uniform(-1.5, 1.5, 7), "open")
        M.begin()
        M.pose({"A": "free", "B": "free"})
        for k in ("arm_arm", "self_A", "self_B", "robot_table", "robot_stand"):
            full = min([G.FAR, *(float(M.mj.mj_geomDistance(M.sc.m, M.sc.d, a, b, G.FAR, None)) for a, b in M.real.pairs[k])])
            assert (full <= 0 and M.real.best[k][0] <= 0) or abs(full - M.real.best[k][0]) < 1e-6
            bare = min([G.FAR, *(float(M.mj.mj_geomDistance(M.sc.m, M.sc.d, a, b, G.FAR, None)) for a, b in M.real.pairs[k] if not (M.sc.finger[a] or M.sc.finger[b]))])
            assert (bare <= 0 and M.real.bare[k] <= 0) or abs(bare - M.real.bare[k]) < 1e-6


def bent(ops, step, joint, by):
    """The plan with one posture in the middle of the path of ``step`` moved; everything the plan says about its own gaps stays as it was."""
    o = copy.deepcopy(ops[step])
    W = o["plan"]["chosen"]["waypoints"]
    W[len(W) // 2][joint] += by
    return o


@pytest.mark.parametrize("by, word, gap", [(0.0, C.FREE, None), (-0.22, C.BELOW, "below_limit"), (-0.30, C.TOUCH, "touching")])
def test_a_path_bent_into_something_is_found(M, ops, by, word, gap):
    rows, _ = M.op_a_receive(bent(ops, 1, 3, by), M.start_A.copy(), {"c1": 0.0}, ["c1"])
    r = C.judge(next(x for x in rows if x["path"] == "transit"))
    print(by, r["word"], r["nearest"]["mm"], r["nearest"]["planner_view_mm"], r["nearest"]["parts"])
    assert r["word"] == word
    if gap:
        assert r[gap] and min(r["stored_mm"][c] for c in G.PLANNER) >= 15.0                                        # the plan itself still claims to be free


def test_the_open_hand_beside_the_cube(M, ops):
    """2.23 mm: fingers open to 42.5 mm from the roll axis, an edge of the cube 28.475 mm x sqrt(2) = 40.27 mm away; for the real fingertip as for the hull around the finger."""
    rows, _ = M.op_turn(ops[3], M.start_A.copy(), {"c1": 0.0}, ["c1"])
    r = next(x for x in rows if x["path"] == "B's open hand rolls back after the turn")
    assert abs(least(r, "robot_cube") - (42.5 - 28.475 * 2 ** 0.5)) < 0.01 and abs(r["without_extra_hull_mm"]["robot_cube"] - least(r, "robot_cube")) < 0.01


@pytest.mark.parametrize("hold, both_closed", [("straddle", 1.95), ("c1", 12.95)])
def test_both_hands_closed_on_the_cube(M, ops, hold, both_closed):
    """The numbers are the independent reader's, worked out without MuJoCo (docs/REVIEW_D64_GAP_CHECK.md, dda3ecba): A at n-x, B at n+x:y+y. 56.95 - 30 - 25 = 1.95 mm between the fingertips with two layers, 11 mm more with one."""
    assert ops[0]["A_gid"].endswith("n-x:y+y") and ops[0]["B_gid"].endswith("n+x:y+y")
    rows, _ = M.op_b_receive(ops[0], M.start_A.copy(), {hold: 0.0}, [hold])
    r = next(x for x in rows if x["path"] == G.HAND_OVER)
    assert abs(r["without_extra_hull_mm"]["arm_arm"] - both_closed) < 0.05, r["without_extra_hull_mm"]


def test_a_jump_before_a_path_is_named(M, ops):
    o = copy.deepcopy(ops[1])
    for w in o["plan"]["chosen"]["waypoints"]:
        w[6] += 1.0
    rows, _ = M.op_a_receive(o, M.start_A.copy(), {"c1": 0.0}, ["c1"])
    assert next(x for x in rows if x["path"] == "transit")["start_jump_rad"] > 0.9


# ---- turned targets on the real shapes, beside the committed gaps of round 4 (made by other programs) ---------------------------------------------------------------------
def test_the_cube_stands_where_round_4s_robot_believed_it_to_be(M):
    """``B_target_offset_mm`` in the records of round 4 is how far the robot sent arm B beside the plan at a turn. Along x the calculated place explains it; the rest is following error, which no plan holds. Across x the re-centring brings it back."""
    seen = []
    for f in sorted((REPO / "experiments/E9_scored_g4/pilot_r4/run/results/PR4").glob("s281*.json")):
        ops, turns, n = json.loads((R4_PLANS / f"seq_{int(f.stem[1:]) + 500000}.json").read_bytes())["ops"], json.loads(f.read_bytes())["turn_logs"], 0
        for o in ops:
            n += o["op"] in ("a_receive", "b_receive")
            if o["op"] == "a_receive" and n in M.aimed(ops):
                way, what = M.turned_target(o["plan"]["chosen"], M.aimed(ops)[n])
                q = way["back"]
                p = M.TT.fk(M.c.mA, M.c.dA, q)[0] - o["plan"]["chosen"]["p_grasp"]                       # arm A itself stands off by the same
                assert what is None and abs(p[0] - way["cube_x"]) < 2e-5 and abs(p[1]) < 2e-5 and abs(p[2]) < 2e-5
                seen.append((1e3 * way["cube_x"], *turns[f"t{n}"]["B_target_offset_mm"]))
    rest = [r[1] - r[0] for r in seen]
    assert len(seen) == 27 and max(r[0] for r in seen) > 2.5 and max(abs(x) for x in rest) < 1.0 and sum(x * x for x in rest) < 0.12 * sum(r[1] ** 2 for r in seen)
    assert max(abs(v) for r in seen for v in r[2:]) < 0.25


def test_cube_and_arm_b_stand_beside_the_plan_until_it_is_centred(M):
    """The places themselves: cube, arm B's hand at the turn, and back again after the context."""
    import numpy as np
    ops, C0 = json.loads((R4_PLANS / "seq_528179.json").read_bytes())["ops"], M.c.G["C"].copy()
    turns = [o for o in ops if o["op"] == "turn"]
    seen, old = [], M.pose
    M.pose = lambda roles, corotating=None, at=None: (old(roles, corotating, at), seen.append((M.sc.d.geom_xpos[M.real.cubes["cube_full"]].copy(), M.sc.d.xpos[M.sc.gb["B"]].copy(), corotating)))[0]
    try:
        for side in ("+x", "-y", "+y"):
            o, at = next(t for t in turns if t["side"] == side), {}
            for x in (0.0, 0.0025):
                seen.clear()
                with M.standing(x):
                    M.op_turn(o, M.start_A.copy(), {"c1": 0.0}, ["c1"])
                at[x] = [s for s in seen if s[0][2] < 10], [s[1] for s in seen if s[2] == "B"]
            assert all(np.allclose(s[0], C0 + [0.0025, 0, 0], atol=1e-9) for s in at[0.0025][0]) and all(np.allclose(s[0], C0, atol=1e-9) for s in at[0.0][0])
            assert np.allclose(at[0.0025][1][0] - at[0.0][1][0], [0.0025, 0, 0], atol=1.5e-4), side                  # the planner's own tolerance for a place is 0.1 mm
    finally:
        del M.pose
        M.rest_x = 0.0
    assert (M.c.G["C"] == C0).all() and M.cube_x == 0.0


@pytest.mark.parametrize("draw, k", [("528174", "10"), ("528175", "4")])
def test_an_aimed_receive_gives_the_gaps_of_round_4(M, draw, k):
    """One receive before a carry, one before arm B takes the cube. Way in, hand-over, B's leaving, turning back, and all paths after it in both postures. Round 4 had left cube and arm B at the planned place; with that the values are the same, and
    beside the plan none becomes smaller than by about the distance itself."""
    ops, want = json.loads((R4_PLANS / f"seq_{draw}.json").read_bytes())["ops"], json.loads(R4.read_bytes())["plans"][draw]["receives"][k]
    i = [n for n, o in enumerate(ops) if o["op"] in ("a_receive", "b_receive")][int(k) - 1]
    end = next(j for j in range(i + 1, len(ops)) if ops[j]["op"] in ("carry", "b_receive"))
    assert M.aimed(ops)[int(k)] == want["hand_deg"]
    aim, roll = {"receive": int(k), "hand_deg": want["hand_deg"]}, {"c1": 0.0}
    rows, qA, off = M.receive(ops[i], M.CP.np.array(ops[i]["plan"]["chosen"]["waypoints"][0]), roll, ["c1"], None, aim)
    small = lambda path: min(v for c, v in next(r for r in rows if r["path"] == path and r.get("aim"))["real_mm"].items() if c in G.JUDGED and not c.startswith("cube"))  # noqa: E731
    way_in, closed, away = want["with the angle"]["moving in, closed, B away"]
    assert abs(small("A goes to its turned grasp") - way_in) < 0.02 and abs(small("B leaves after A took the cube") - away) < 0.05 and small(G.HAND_OVER) <= closed + 0.02
    first = C.judge(next(r for r in rows if r["path"] == "arm A turns back with the cube"))

    def after(x):
        out = {("turned back", i + 1, "arm A turns back with the cube"): first}
        for name, q, r_, at in ((G.BACK, qA, dict(roll), x), (G.STILL, off["still"], dict(off["roll"]), 0.0)):
            for j in range(i + 1, end + 1):
                o = ops[j]
                with M.standing(at):
                    for r in getattr(M, "op_" + o["op"])(o, q, r_, ["c1"], **({"aimed": True} if o["op"] == "carry" else {}))[0]:
                        out[name, j, r["path"]] = C.judge(r)
        M.rest_x = 0.0
        return out
    got = after(0.0)
    then = {({"back": G.BACK}.get(r["posture"], r["posture"]), r["op"], r["path"]): r for r in want["after"]["rows"] if r["path"] != "A leaves its old grasp"}
    assert set(then) == set(got)
    for key, r in then.items():
        assert got[key]["word"] == r["word"] and abs(got[key]["nearest"]["mm"] - r["nearest"]["mm"]) < 0.002, (key, got[key]["nearest"], r["nearest"])
    x, beside = abs(off["cube_x"]), after(off["cube_x"])
    assert set(beside) == set(got)
    for key, r in beside.items():
        assert r["nearest"]["mm"] > got[key]["nearest"]["mm"] - 1e3 * x - 0.3 and (key[0] == G.BACK or r == got[key]), (key, r["nearest"], got[key]["nearest"])


def test_an_angle_that_cannot_be_reached_is_said(M):
    ops = json.loads((R4_PLANS / "seq_528174.json").read_bytes())["ops"]
    i = [n for n, o in enumerate(ops) if o["op"] in ("a_receive", "b_receive")][9]
    ch = copy.deepcopy(ops[i]["plan"]["chosen"])
    ch["p_grasp"] = [3.0, 0.0, 0.3]                                                                     # out of the arm's reach
    assert M.turned_target(ch, [0.1, 0.1, 0.0]) == (None, "the turned target")
