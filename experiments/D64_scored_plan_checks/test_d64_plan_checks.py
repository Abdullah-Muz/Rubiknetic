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


# ---- the run, with a stand-in for the geometry ------------------------------------------------------------------------------------------------------------------
class Stand:
    step, limits = 0.01, {"transit": 0.015}
    TT = SimpleNamespace(DEPTHS={"c1": 0.014, "straddle": 0.025})
    gap, stop_at, late, by_length = 20.0, None, [], {}                                      # by_length: a gap for the plan with so many steps (528163 has 28, 528164 has 25)

    def plan(self, ops, depths):
        if Stand.stop_at is not None:
            Stand.stop_at -= 1
            if Stand.stop_at < 0:
                raise KeyboardInterrupt
        real = {**{c: 60.0 for c in G.CLASSES}, "arm_arm": Stand.by_length.get(len(ops), Stand.gap)}
        return [{"op": 0, "kind": "a_receive", "path": "transit", "grip_depth": k, "real_mm": real, "limit_mm": {"arm_arm": 15.0}, "stored_mm": {}, "where": {}, "planner_looked": True, "new": False, "start_jump_rad": 0.0} for k in depths]

    def model_bytes(self):
        return b"m"

    def further_files(self):
        return Stand.late


@pytest.fixture
def go(code, tmp_path, monkeypatch):
    Stand.gap, Stand.stop_at, Stand.by_length = 20.0, None, {}
    inputs = {"planner_files": {"a.py": "1"}, "programs": {"p": "1"}}
    monkeypatch.setattr(C, "inputs_of", lambda *_: (copy.deepcopy(inputs), []))
    f = table(code, tmp_path)

    def run(what="measure", out="r.json", work="w", **k):
        a = SimpleNamespace(code=code, table=f, work=tmp_path / work, out=tmp_path / out, result=tmp_path / out, grip_depths="both", planner_view=False, minutes=None)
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
    go.inputs["planner_files"]["a.py"] = "1"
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
    (go.code / rel).write_bytes(b"{}")
    b["plans"][rel] = {**copy.deepcopy(b["plans"][ok["trials"][0]["plan"]]), "draw": 529164, "plan_sha256": T.sha(b"{}")}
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
    rows = d["plans"][f"{PLANS}/seq_528164.json"]["paths"]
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
