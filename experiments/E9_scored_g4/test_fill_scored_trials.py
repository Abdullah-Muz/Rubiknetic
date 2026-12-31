"""Tests of fill_scored_trials.py (G3) with synthetic plans and the fake block 990000-990999 (draws 1490000+), outside
every registered range. No MuJoCo, no compile, no simulation; no real seed list, plan or trial list is read or written.

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 PYTHONPATH=src ~/.venvs/rubiknetic/bin/python -B -m pytest -q -rA \
      -p no:cacheprovider experiments/E9_scored_g4/test_fill_scored_trials.py
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import fill_scored_trials as F  # noqa: E402
import run as R  # noqa: E402
import scored_list as SL  # noqa: E402

RULES = F.fake_block_rules()
COMMIT = "0123456789abcdef0123456789abcdef01234567"
TAG, NOTE = "k8-x568-sg10", "test scored compile"
# a typical gated plan's op kinds: first turn at 5, then b_receive 6 and turn 9 (eligible for every fault)
KINDS = ["b_receive", "a_receive", "carry", "b_receive", "a_receive", "turn", "b_receive", "a_receive", "carry",
         "turn", "carry", "b_receive", "a_receive", "turn"]
ONE_TURN = KINDS[:9] + ["carry"]                       # no turn after the first turn: TF3/TF4 ineligible


I3 = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
# per operation what the reckoning of the aiming angles reads (aim_check.py, P-277); nothing here is aimed
READ = {"turn": {"move": "U", "side": "+x"}, "b_receive": {}, "a_receive": {"plan": {"chosen": {"R_grasp": I3}}}, "carry": {"plan": {"Qc": I3}}}


def _plan(draw: int, kinds=KINDS, fail=None) -> dict:
    ops = [{"op": k, "pad_axis": "x", "A_gid": "COAX-p97:n-x:y+y", "B_gid": "g", "nomA": None, "plan": {}, **READ[k]}
           for k in kinds]
    return {"meta": {"moves": R.scramble_string(draw), "allowed": TAG, "seed": draw, "note": NOTE},
            "plan_cost": [0, 0], "steps": [], "unrun_edges": [], "ops": ops, "fail": fail, "search": {},
            "carry_stand_gate_mm": 10.0}


def _skeleton() -> dict:
    return SL.skeleton(RULES)


def _setup(tmp_path: Path, special: dict | None = None, extra_draws=(), omit=()):
    """repo with plans for every r = 0 draw (+ extra_draws); special {draw: 'graph' | 'fail' | 'harness' | kinds}."""
    repo = tmp_path / "repo"
    plans = repo / "plans"
    plans.mkdir(parents=True)
    special = special or {}
    draws = [t["draw_seed"] for t in _skeleton()["trials"]] + list(extra_draws)
    draws = [d for d in draws if d not in omit]
    recs = []
    for j, d in enumerate(draws):
        sp = special.get(d)
        moves = R.scramble_string(d)
        if sp == "graph":
            recs.append({"j": j, "moves": moves, "fail": {"kind": "graph"}, "s": 0.1})
            continue
        if sp == "harness":
            recs.append({"j": j, "moves": moves, "fail": {"kind": "harness", "why": "boom"}, "s": 0.1})
            continue
        fail = {"kind": "continuity", "op": 3} if sp == "fail" else None
        p = _plan(d, kinds=sp if isinstance(sp, list) else KINDS, fail=fail)
        (plans / f"seq_{d}.json").write_text(json.dumps(p, default=float), encoding="utf-8")
        recs.append({"j": j, "moves": moves, "fail": fail, "cost": [1, 2], "n_ops": len(p["ops"]), "s": 1.0})
    summ = {"meta": {"n": len(draws), "length": 6, "k": 8, "seeds": draws, "exclude_ranks": [5, 6, 8],
                     "allowed_tag": TAG, "workers": 3, "note": NOTE}, "compiled_ok": 0, "records": recs}
    return repo, plans, summ


def _log(repo, *rows):
    """The log of the test repository: the real row's content for the measuring programs, and the given rows."""
    f = repo / "docs" / "DECISION_LOG.md"
    f.parent.mkdir(exist_ok=True)
    f.write_text("".join(x + "\n" for x in (f"| {SL.GAP_PROGRAMS['row']} | programs {SL.GAP_PROGRAMS['sha256']} | RECORDED |", *rows)),
                 encoding="utf-8")


def _decided(sha, n, least, words="DECISION: GO ON WITH ALL 30", number="P-900"):
    return (f'| {number} | Question, 2026-12-31: "Shall all 30 go ahead, or shall the freeze stop?" Answer: "As written" Gap result {sha}. '
            f"Gaps below 5 mm: {n}, smallest {least:g} mm. {words} | **APPROVED (USER DECISION 2026-12-31)** |")


def _row(word=None, hold="c1", near=(), op=1, **over):
    return {"path": "transit", "op": op, "grip_depth": hold, "word": word or F.GC.FREE, "start_jump_rad": 0.0,
            "below_5_mm": [{"gap": "arm_arm", "mm": mm} for mm in near], **over}


def _complete(ops, hold="c1", row=None):
    """A free row for every path that a complete result must have for these operations; the marks as gap_measure.py writes them."""
    want = {int(k): v for k, v in F.GC.judges_angles().expected({"ops": ops}).items()}
    out, n, last = [], 0, None
    for i, o in enumerate(ops):
        n += o["op"] in ("a_receive", "b_receive")
        own = n if o["op"] == "a_receive" and n in want else last
        for _, path, where in sorted((x for x in SL.must_have(ops, set(want)) if x[0] == i), key=str):
            k = last if path in (F.GC.LEAVES, "B centres the cube") else own
            out.append({**(row or _row(hold=hold)), "path": path, "op": i, "grip_depth": hold, **({"aim": {"receive": k, "hand_deg": want[k], "arm_A": where}} if where else {})})
        last = own
    return out


def _gap_file(repo, plans, rows=None, leave_out=(), programs=None, aim=True):
    """The gap result over every plan file (rows {draw: [row, ...]} beside the complete free set; an empty list: no row at all),
    at its registered place; returns its SHA-256. The two-layer hold touches in every plan: it decides nothing."""
    body = {"kind": F.GC.KIND, "settings": {"jump_named_from_rad": 0.2, "shown_below_mm": 5.0, "aim": aim},
            "inputs": {"programs": programs or F.GC.programs(), "aim_numbers_sha256": F.GC.judges_angles().REGISTERED,
                       "planner_files": {"planner.py": F._sha(b"x = 1")}}, "plans": {}}
    (repo / "planner.py").write_text("x = 1")
    for f in sorted(plans.glob("seq_*.json")):
        d = int(f.stem[4:])
        if d not in leave_out:
            body["plans"][f"plans/{f.name}"] = {"draw": d, "plan_sha256": F._sha(f.read_bytes()), "aimed_receives": F.GC.judges_angles().expected(json.loads(f.read_bytes())), "paths": [
                *([] if (rows or {}).get(d) == [] or json.loads(f.read_bytes()).get("fail") else _complete(json.loads(f.read_bytes())["ops"])), *(rows or {}).get(d, []), _row(F.GC.TOUCH, "straddle", (0.5,))]}
    out = repo / SL.GAP_RESULT_FILE
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"sha256": F.GC.T.sha(F.GC.canonical(body)), "body": body}), encoding="utf-8")
    return F._sha(out.read_bytes())


def _build(repo, plans, summs, **kw):
    if kw.pop("measure", True):
        _gap_file(repo, plans, kw.pop("rows", None), kw.pop("leave_out", ()))
        _log(repo)
    return F.build(kw.pop("seed_list", _skeleton()), plans, summs, kw.pop("commit", COMMIT), kw.pop("mem", 2.0), repo,
                   kw.pop("rules", RULES), kw.pop("decision_row", None))


# ---- path_touches (P-278) ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", [990004, 990503, 990506])                       # clean, TF2, TF4
@pytest.mark.parametrize("rows", [[_row("touches")], [_row("touches"), _row("not measured")], [_row("touches", None), _row()]])
def test_a_touching_plan_is_replaced_by_the_next_draw(tmp_path, seed, rows):
    """Clean and fault tours alike; an unmeasured path beside a proven contact changes nothing."""
    d = {t["seed"]: t for t in _skeleton()["trials"]}[seed]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, extra_draws=[d + 1000])
    sha = _gap_file(repo, plans, {d: rows})
    _log(repo)
    doc, rep = _build(repo, plans, [summ], measure=False)
    [s] = doc["skipped_draws"]
    assert (s["seed"], s["r"], s["reason"], s["draw_seed"]) == (seed, 0, "path_touches", d)
    assert s["evidence"] == {"result": "path_touches", "plan_sha256": F._sha((plans / f"seq_{d}.json").read_bytes()),
                             "gap_result_sha256": sha}
    t = next(t for t in doc["trials"] if t["seed"] == seed)
    assert (t["r"], t["draw_seed"]) == (1, d + 1000) and SL.list_problems(doc, repo, RULES) == []
    assert rep["d6"]["separate"] == {"path_touches": 1, "target_out_of_reach": 0} and rep["d6"]["excluded"] == 0 and rep["path_touches"] == [d]
    assert doc["gap_check"] == {"result_sha256": sha, "programs_sha256": SL.GAP_PROGRAMS["sha256"], "below_5_mm": [], "go_on_row": None}


def test_the_replacement_of_a_touching_plan_has_to_be_compiled(tmp_path):
    d = _skeleton()["trials"][4]["draw_seed"]
    repo, plans, summ = _setup(tmp_path)
    with pytest.raises(F.NeedCompile) as e:
        _build(repo, plans, [summ], rows={d: [_row("touches")]})
    assert e.value.draws == [d + 1000]


@pytest.mark.parametrize("compiled", [True, False])
def test_a_second_touching_plan_stops_the_work_before_further_plans_are_compiled(tmp_path, compiled):
    a, b = (_skeleton()["trials"][i]["draw_seed"] for i in (4, 5))
    repo, plans, summ = _setup(tmp_path, extra_draws=[a + 1000, b + 1000] if compiled else [])
    with pytest.raises(R.Refusal, match="R8: already 2 of at least 32"):
        _build(repo, plans, [summ], rows={a: [_row("touches")], b: [_row("touches")]})


def test_a_plan_that_was_not_measured_is_refused_never_replaced(tmp_path):
    d = _skeleton()["trials"][4]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, extra_draws=[d + 1000])
    with pytest.raises(F.Stop, match="not in the gap result"):
        _build(repo, plans, [summ], leave_out=(d,))
    for rows in ([_row("not measured")], [_row(), _row(start_jump_rad=1.0)], []):
        with pytest.raises(F.Stop, match="the freeze waits, a draw is not replaced"):
            _build(repo, plans, [summ], rows={d: rows})
    _gap_file(repo, plans)
    p = plans / f"seq_{d}.json"
    p.write_bytes(p.read_bytes() + b" ")
    with pytest.raises(F.Stop, match="not the file that was measured"):
        _build(repo, plans, [summ], measure=False)


def test_both_programs_ask_for_the_same_paths():
    """scored_list.must_have and gap_check.must_have were written apart; over round 4's ten plans they are the same set."""
    fs = sorted((REPO / "experiments/D28_g4_planner/results/compiled/pilot_r4").glob("seq_*.json"))
    assert len(fs) == 10
    for f in fs:
        ops = json.loads(f.read_bytes())["ops"]
        aimed = {int(k) for k in F.GC.judges_angles().expected({"ops": ops})}
        assert aimed and SL.must_have(ops, aimed) == F.GC.must_have(ops, aimed) and SL.must_have(ops, set()) == F.GC.must_have(ops, set())


def test_a_plan_with_a_turned_target_out_of_reach_is_replaced_by_the_next_draw(tmp_path):
    """User decision (Y2): like a touching plan, under its own name, and towards the same 5 %."""
    a, b = (_skeleton()["trials"][i]["draw_seed"] for i in (4, 5))
    repo, plans, summ = _setup(tmp_path, extra_draws=[a + 1000, b + 1000])
    for rows in ([_row(F.GC.OUT, None)], [_row(), _row(F.GC.OUT, None), _row("not measured")]):
        doc, rep = _build(repo, plans, [summ], rows={a: rows})
        [s] = doc["skipped_draws"]
        assert (s["reason"], s["draw_seed"], s["evidence"]["result"]) == ("target_out_of_reach", a, "target_out_of_reach")
        assert rep["d6"]["separate"] == {"path_touches": 0, "target_out_of_reach": 1} and rep["target_out_of_reach"] == [a] and rep["path_touches"] == []
    doc, _ = _build(repo, plans, [summ], rows={a: [_row(F.GC.OUT, None), _row("touches")]})                    # a contact is the stronger word
    assert doc["skipped_draws"][0]["reason"] == "path_touches"
    with pytest.raises(R.Refusal, match="R8: already 2 of at least 32"):
        _build(repo, plans, [summ], rows={a: [_row(F.GC.OUT, None)], b: [_row("touches")]})


def test_a_result_without_the_turned_targets_is_refused(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    _gap_file(repo, plans, aim=False)
    _log(repo)
    with pytest.raises(F.Stop, match="was not measured at arm A's turned targets"):
        _build(repo, plans, [summ], measure=False)


def test_the_measuring_programs_are_the_registered_ones(tmp_path, monkeypatch):
    """No option names a checksum. A result of other programs is refused although it is sound in itself; so are other
    programs in this checkout, and a registered checksum that its log row does not hold."""
    repo, plans, summ = _setup(tmp_path)
    _log(repo)
    _gap_file(repo, plans, programs={**F.GC.programs(), "gap_measure.py": "0" * 64})
    with pytest.raises(F.Stop, match="was made by programs"):
        _build(repo, plans, [summ], measure=False)
    _gap_file(repo, plans)
    (repo / "docs" / "DECISION_LOG.md").write_text(f"| {SL.GAP_PROGRAMS['row']} | another sum | RECORDED |\n")
    with pytest.raises(F.Stop, match="does not hold"):
        _build(repo, plans, [summ], measure=False)
    _log(repo)
    monkeypatch.setattr(F.GC, "programs", lambda: {"gap_check.py": "1"})
    with pytest.raises(F.Stop, match="programs in this checkout"):
        _build(repo, plans, [summ], measure=False)
    assert "--gap" not in Path(F.__file__).read_text(encoding="utf-8").split("ap = argparse", 1)[1]


def test_an_edited_or_missing_gap_result_is_refused(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    _gap_file(repo, plans)
    _log(repo)
    f = repo / SL.GAP_RESULT_FILE
    f.write_text(f.read_text(encoding="utf-8").replace('"touches"', '"free"', 1), encoding="utf-8")
    with pytest.raises(F.Stop, match="was changed after it was written"):
        _build(repo, plans, [summ], measure=False)
    f.unlink()
    with pytest.raises(F.Stop, match="unreadable"):
        _build(repo, plans, [summ], measure=False)


def test_a_touching_plan_that_no_trial_needed_is_named(tmp_path):
    d = _skeleton()["trials"][4]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, extra_draws=[d + 1000])
    with pytest.raises(F.Stop, match="neither uses it nor names it"):
        _build(repo, plans, [summ], rows={d + 1000: [_row("touches")]})


def test_gaps_below_5_mm_are_the_users_decision_about_all_plans(tmp_path):
    """All 30 plans at 0.1 mm: refused and named without the user's row; with it, all 30 go on. No plan is exchanged,
    although a further draw of one seed lies ready."""
    draws = [t["draw_seed"] for t in _skeleton()["trials"]]
    repo, plans, summ = _setup(tmp_path, extra_draws=[draws[4] + 1000])
    sha = _gap_file(repo, plans, {d: [_row(near=(0.1,), op=7)] for d in draws})
    _log(repo)
    with pytest.raises(F.NeedDecision, match="30 gap") as e:
        _build(repo, plans, [summ], measure=False)
    assert e.value.sha == sha and e.value.near[0] == {"plan": f"plans/seq_{draws[0]}.json", "step": 7, "path": "transit",
                                                      "gap": "arm_arm", "mm": 0.1}
    ok = _decided(sha, 30, 0.1)
    for row, why in ((ok.replace(sha, "0" * 64), "does not hold"), (_decided(sha, 29, 0.1), "what the user was shown"),
                     (ok.replace("**APPROVED (USER DECISION 2026-12-31)**", "APPROVED (USER STANDING APPROVAL, P-214)"), "USER DECISION"),
                     ("| P-901 | x | y |", "0 rows P-900")):
        _log(repo, row)
        with pytest.raises(F.Stop, match=why):
            _build(repo, plans, [summ], measure=False, decision_row="P-900")
    _log(repo, _decided(sha, 30, 0.1, "DECISION: STOP THE FREEZE"))
    for named in ("P-900", None):                                                   # a stop also counts when nobody names it
        with pytest.raises(F.Stopped, match="P-900"):
            _build(repo, plans, [summ], measure=False, decision_row=named)
    _log(repo, ok, _decided(sha, 30, 0.1, "DECISION: STOP THE FREEZE", "P-901"))
    for named in ("P-900", "P-901"):
        with pytest.raises(F.Stop, match="decide differently"):
            _build(repo, plans, [summ], measure=False, decision_row=named)
    _log(repo, ok)
    doc, rep = _build(repo, plans, [summ], measure=False, decision_row="P-900")
    assert [t["r"] for t in doc["trials"]] == [0] * 30 and doc["skipped_draws"] == []
    assert rep["gap_check"]["go_on_row"] == "P-900" and len(rep["gap_check"]["below_5_mm"]) == 30
    _gap_file(repo, plans)
    with pytest.raises(F.Stop, match="nothing was to be decided"):
        _build(repo, plans, [summ], measure=False, decision_row="P-900")


def test_the_two_layer_grip_and_unused_plans_ask_for_no_decision(tmp_path):
    d = _skeleton()["trials"][4]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, extra_draws=[d + 1000])
    doc, _ = _build(repo, plans, [summ], rows={d + 1000: [_row(near=(1.0,))]})     # not in use
    assert doc["gap_check"]["below_5_mm"] == []                                    # and straddle has 0.5 mm everywhere


# ---- the whole chain: plan list, measurement, fill, confirm (real programs; only the geometry is a stand-in) ----------
def _real_shape_plan(draw: int) -> dict:
    """A plan that plan_table.py accepts: every face is carried to the +x side and turned there, handovers in between."""
    import numpy as np
    T = F.GC.T
    N = T.cube_logic(REPO)[0]
    signed = [np.array(m) for m in ([[a if c == p[0] else 0 for c in range(3)], [b if c == p[1] else 0 for c in range(3)],
                                     [e if c == p[2] else 0 for c in range(3)]]
                                    for p in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0))
                                    for a in (1, -1) for b in (1, -1) for e in (1, -1))]
    rot = [m for m in signed if round(np.linalg.det(m)) == 1]
    now, ops, steps = np.array(T.START), [], []

    def add(kind, step, plan, **k):
        ops.append({"op": kind, "plan": plan, **k})
        steps.append(step)
    for m in N.parse(R.scramble_string(draw)):
        q = next(q for q in rot if (q @ now @ np.array(N.FACE_NORMAL[m.face]) == [1, 0, 0]).all())
        now = q @ now
        add("carry", {"kind": "reorient", "R_after": now.tolist()}, {"Qc": q.tolist()})
        add("b_receive", {"kind": "handoff"}, {}, A_gid="g:n-x:y+y")
        add("a_receive", {"kind": "handoff"}, {"chosen": {"R_grasp": I3}}, A_gid="g:n+y:y+z")      # a half turn follows: aimed (P-277)
        add("turn", {"kind": "turn", "move": str(m), "edge": ["turn", "", "", m.quarter_turns]},
            {"turn_check": {"needed_deg": [0, 180 if m.quarter_turns == 2 else 90]}}, move=str(m), side="+x")
    p = _plan(draw)
    return {**p, "ops": ops, "steps": steps}


class _Stand:
    """In place of the robot's shapes: free everywhere, except in plans whose first turn is in `words`."""
    step, limits, words, aim_numbers_sha256 = 0.01, {}, {}, F.GC.judges_angles().REGISTERED
    TT = type("TT", (), {"DEPTHS": {"c1": 0.014, "straddle": 0.025}})

    def plan(self, ops, depths):
        gap = _Stand.words.get(json.dumps([o.get("move") for o in ops]), 20.0)
        far = {**{c: 60.0 for c in F.GC.G.CLASSES}, "arm_arm": gap}
        row = {"op": 0, "kind": "a_receive", "path": "transit", "real_mm": far, "limit_mm": {}, "stored_mm": {},
               "where": {}, "planner_looked": True, "new": False, "start_jump_rad": 0.0}
        free = {**row, "real_mm": {c: 60.0 for c in F.GC.G.CLASSES}}
        return [{**row, "grip_depth": k} for k in depths] + [r for k in depths for r in _complete(ops, k, free)]

    def aimed(self, ops):
        return {int(k): v for k, v in F.GC.judges_angles().expected({"ops": ops}).items()}

    def model_bytes(self):
        return b"m"

    def further_files(self):
        return []


def test_the_whole_chain_with_the_real_programs(tmp_path, monkeypatch, capsys):
    """plan_table --before-list, measure, fill (a touching plan: compile its replacement), all again, fill (a gap of 3 mm:
    the user's row), confirm as a program of its own. Without MuJoCo: only the geometry is a stand-in."""
    d = _skeleton()["trials"][4]["draw_seed"]
    repo, plans, summ = _setup(tmp_path)
    for f in plans.glob("seq_*.json"):
        f.write_text(json.dumps(_real_shape_plan(int(f.stem[4:]))), encoding="utf-8")
    (repo / "src").symlink_to(REPO / "src")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    _log(repo)
    result = repo / SL.GAP_RESULT_FILE
    result.parent.mkdir(parents=True)
    (repo / "planner.py").write_text("x = 1")
    monkeypatch.setattr(F.GC, "inputs_of", lambda *_: ({"planner_files": {"planner.py": F._sha(b"x = 1")}, "programs": F.GC.programs(), "aim_numbers_sha256": _Stand.aim_numbers_sha256}, []))
    turns = lambda x: json.dumps([o.get("move") for o in _real_shape_plan(x)["ops"]])  # noqa: E731

    def measure(n):
        table = tmp_path / f"plans{n}.json"
        assert F.GC.T.main(["write", "--code", str(repo), "--plans", "plans", "--before-list", "c1", "--out", str(table)]) == 0
        a = type("A", (), dict(code=repo, table=table, work=tmp_path / f"w{n}", out=result, grip_depths="trial", planner_view=False, no_aim=False,
                                 minutes=None))
        assert F.GC.measure(a, make=lambda *_: (_Stand(), [], F.GC.inputs_of()[0])) == 0
    _Stand.words = {turns(d): -1.0}
    measure(1)
    assert sum(len(p["aimed_receives"]) for p in json.loads(result.read_text())["body"]["plans"].values()) > 10       # P-277
    with pytest.raises(F.NeedCompile) as e:
        _build(repo, plans, [summ], measure=False)
    assert e.value.draws == [d + 1000]
    (plans / f"seq_{d + 1000}.json").write_text(json.dumps(_real_shape_plan(d + 1000)), encoding="utf-8")
    more = {"meta": {**summ["meta"], "seeds": [d + 1000]}, "records": [{"j": 0, "moves": R.scramble_string(d + 1000), "fail": None}]}
    with pytest.raises(F.Stop, match="measure every compiled plan again"):
        _build(repo, plans, [summ, more], measure=False)
    result.unlink()
    _Stand.words[turns(d + 1000)] = 3.0
    measure(2)
    with pytest.raises(F.NeedDecision, match="1 gap") as n:
        _build(repo, plans, [summ, more], measure=False)
    _log(repo, _decided(n.value.sha, 1, 3.0))
    doc, _ = _build(repo, plans, [summ, more], measure=False, decision_row="P-900")
    assert [s["draw_seed"] for s in doc["skipped_draws"]] == [d] and SL.list_problems(doc, repo, RULES) == []
    lst = tmp_path / "list.json"
    lst.write_text(json.dumps(doc), encoding="utf-8")
    p = subprocess.run([sys.executable, "-B", F.GC.__file__, "confirm", "--code", str(repo), "--result", str(result), "--list", str(lst),
                        "--pin", SL.GAP_PROGRAMS["sha256"]], capture_output=True, text=True)
    assert p.returncode == 0 and "All 30 plans in use were measured" in p.stdout and "1 draw(s) replaced" in p.stdout, p.stdout + p.stderr


def test_fake_block_rules_mirror_the_registered_rules():
    reg = SL.current_rules()
    assert RULES["seed_range"] == (990000, 990999) and RULES["blocks"] == reg["blocks"]
    assert RULES["hold_by_seed_parity"] == reg["hold_by_seed_parity"] == {"even": "c1", "odd": "c1"}   # P-211 (a)
    assert RULES["n_clean"] == reg["n_clean"] and RULES["n_fault_per_tf"] == reg["n_fault_per_tf"]
    assert RULES["compile_provenance"] == reg["compile_provenance"]
    assert all(F.TEST_SEED_BLOCK[0] <= s <= F.TEST_SEED_BLOCK[1] for s in RULES["rerun_seeds"])
    assert not (set(range(*reg["seed_range"])) & set(range(*RULES["seed_range"])))


def test_clean_fill_passes_load_trials_and_the_rules(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    doc, rep = _build(repo, plans, [summ])
    R.load_trials(copy.deepcopy(doc), plan_root=repo)
    assert SL.list_problems(doc, repo, RULES) == []
    assert list(doc) == ["mode", "config", "skipped_draws", "trials", "selfcheck_rerun", "compile_provenance", "gap_check"]
    assert len(doc["trials"]) == 30 and doc["skipped_draws"] == [] and rep["d6_fraction"] == 0.0
    for t in doc["trials"]:
        assert list(t) == list(R.TRIAL_FIELDS)
        assert t["hold"] == "c1"                                   # R4: c1 for every seed (P-211 (a))
        assert t["draw_seed"] == t["seed"] + 500000 and t["r"] == 0
        assert t["sequence"] == R.scramble_string(t["draw_seed"]) and t["plan"] == f"plans/seq_{t['draw_seed']}.json"
        assert t["fault_op"] == {None: None, "TF1": 6, "TF2": 6, "TF5": 6, "TF3": 9, "TF4": 9}[t["fault"]]
    assert doc["config"]["seed_ranges"] == [[990000, 990999]] and doc["config"]["min_free_mem_gb"] == 2.0
    assert doc["selfcheck_rerun"] == ["G4-1/s990000", "G4-1/s990001"]
    e = doc["compile_provenance"]["G4-6/s990509"]
    assert e["compiler_commit"] == COMMIT and e["args"] == dict(SL.COMPILE_ARGS, allowed_tag=TAG, note=NOTE)


def test_holds_and_blocks_are_copied_from_the_skeleton_not_assigned(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    doc, _ = _build(repo, plans, [summ])
    sk = _skeleton()
    assert [(t["exp"], t["tid"], t["seed"], t["hold"], t["fault"]) for t in doc["trials"]] == \
        [(t["exp"], t["tid"], t["seed"], t["hold"], t["fault"]) for t in sk["trials"]]


@pytest.mark.parametrize("seed,kind", [(990003, "graph"), (990504, "one_turn")])
def test_skips_are_listed_with_provenance_and_evidence(tmp_path, seed, kind):
    """One skip (1 of 31 draws, under D6's 5 %): G4-1 not plannable at r = 0, or G4-4 (TF3) without a turn after its
    first turn (no_eligible_fault_op)."""
    d = {t["seed"]: t for t in _skeleton()["trials"]}[seed]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, {d: "graph" if kind == "graph" else ONE_TURN}, extra_draws=[d + 1000])
    doc, rep = _build(repo, plans, [summ])
    assert SL.list_problems(doc, repo, RULES) == []
    [s] = doc["skipped_draws"]
    assert (s["seed"], s["r"], s["draw_seed"]) == (seed, 0, d)
    assert s["compile"] == doc["compile_provenance"][f"{'G4-1' if seed < 990500 else 'G4-4'}/s{seed}"]
    if kind == "graph":
        assert s["reason"] == "not_plannable" and s["evidence"] == {"result": "not_plannable"}
    else:
        ev = s["evidence"]
        assert s["reason"] == "no_eligible_fault_op" and ev["fault"] == "TF3" and ev["op_kinds"] == ONE_TURN
        assert len(ev["plan_sha256"]) == 64
    t = next(t for t in doc["trials"] if t["seed"] == seed)
    assert (t["r"], t["draw_seed"], t["plan"]) == (1, d + 1000, f"plans/seq_{d + 1000}.json")
    assert rep["n_draws"] == 31 and rep["d6"]["d6_total"] == 1


def test_d6_stop_rule_two_skips_of_32_refuse_one_of_31_passes(tmp_path):
    sk = {t["seed"]: t for t in _skeleton()["trials"]}
    d1, d2 = sk[990005]["draw_seed"], sk[990007]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, {d1: "fail", d2: "graph"}, extra_draws=[d1 + 1000, d2 + 1000])
    with pytest.raises(R.Refusal, match="R8"):
        _build(repo, plans, [summ])
    repo2, plans2, summ2 = _setup(tmp_path / "b", {d1: "fail"}, extra_draws=[d1 + 1000])
    doc, rep = _build(repo2, plans2, [summ2])
    s = doc["skipped_draws"][0]
    assert s["reason"] == "compile_failure" and s["evidence"]["fail"] == {"kind": "continuity", "op": 3}
    assert len(s["evidence"]["plan_sha256"]) == 64 and rep["d6_fraction"] == round(1 / 31, 4)


def test_missing_replacement_draw_names_what_to_compile(tmp_path):
    sk = {t["seed"]: t for t in _skeleton()["trials"]}
    d = sk[990010]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, {d: "graph"})
    with pytest.raises(F.NeedCompile) as ei:
        _build(repo, plans, [summ])
    assert ei.value.draws == [d + 1000]
    # a second summary with the replacement completes the fill
    repo2 = repo
    p = _plan(d + 1000)
    (plans / f"seq_{d + 1000}.json").write_text(json.dumps(p), encoding="utf-8")
    s2 = {"meta": dict(summ["meta"], seeds=[d + 1000], n=1),
          "records": [{"j": 0, "moves": R.scramble_string(d + 1000), "fail": None, "cost": [1], "s": 1.0}]}
    doc, rep = _build(repo2, plans, [summ, s2])
    assert next(t for t in doc["trials"] if t["seed"] == 990010)["r"] == 1 and rep["n_skipped"] == 1


@pytest.mark.parametrize("mutate,match", [
    (lambda s, p: s["meta"].update(exclude_ranks=[5, 6]), "registered"),
    (lambda s, p: s["meta"].update(note=None), "non-empty"),
    (lambda s, p: s["meta"].pop("seeds"), "meta.seeds"),
])
def test_refuses_bad_summaries(tmp_path, mutate, match):
    repo, plans, summ = _setup(tmp_path)
    mutate(summ, plans)
    with pytest.raises(F.Stop, match=match):
        _build(repo, plans, [summ])


def test_refuses_two_summaries_with_different_tags(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    s2 = copy.deepcopy(summ)
    s2["meta"]["allowed_tag"] = "k8-x568"
    with pytest.raises(F.Stop, match="share one"):
        _build(repo, plans, [summ, s2])


def test_refuses_harness_failures_and_inconsistent_plans(tmp_path):
    d = _skeleton()["trials"][0]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, {d: "harness"})
    with pytest.raises(F.Stop, match="harness"):
        _build(repo, plans, [summ])
    repo, plans, summ = _setup(tmp_path / "b")
    bad = _plan(d)
    bad["meta"]["moves"] = "U U U U U U"
    (plans / f"seq_{d}.json").write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(F.Stop, match="random_scramble"):
        _build(repo, plans, [summ])
    bad = _plan(d)
    bad["carry_stand_gate_mm"] = 5.0
    (plans / f"seq_{d}.json").write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(F.Stop, match="carry_stand_gate_mm"):
        _build(repo, plans, [summ])
    (plans / f"seq_{d}.json").unlink()
    with pytest.raises(F.Stop, match="missing"):
        _build(repo, plans, [summ])


def test_refuses_a_changed_or_prefilled_seed_list(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    for mut, match in ((lambda s: s["trials"][0].update(hold="straddle"), "fixed fields"),
                       (lambda s: s["trials"][3].update(seed=990004), "fixed fields"),
                       (lambda s: s["trials"].pop(), "trials"),
                       (lambda s: s["trials"][0].update(plan="x.json"), "already filled"),
                       (lambda s: s.update(selfcheck_rerun=["G4-1/s990002"]), "selfcheck_rerun"),
                       (lambda s: s["config"].update(workers=2), "config")):
        sl = _skeleton()
        mut(sl)
        with pytest.raises(F.Stop, match=match):
            _build(repo, plans, [summ], seed_list=sl)


def test_fake_seeds_are_refused_outside_test_mode_and_real_seeds_inside(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    with pytest.raises(F.Stop):
        F.build(_skeleton(), plans, [summ], COMMIT, 2.0, repo, None)          # production rules: 33000-33999
    with pytest.raises(F.Stop, match="test-block seeds"):
        F.check_seed_list(_skeleton(), SL.current_rules(), test=False)
    with pytest.raises(F.Stop, match="fake block"):
        F.check_seed_list(SL.skeleton(), SL.current_rules(), test=True)       # the real skeleton in test mode


def test_memory_value_and_commit_checks(tmp_path):
    repo, plans, summ = _setup(tmp_path)
    for mem in (1.5, 2.2, "2"):
        with pytest.raises(F.Stop, match="min_free_mem_gb"):
            _build(repo, plans, [summ], mem=mem)
    reg = SL.SKELETON_CONFIG.get("min_free_mem_gb")
    if reg is not None:                                 # g4-freeze-prep: 2.0 registered; another value is refused
        with pytest.raises(F.Stop, match="SKELETON_CONFIG"):
            _build(repo, plans, [summ], mem=reg + 0.5)
    else:                                               # main: undecided in the skeleton; the given value is used
        doc, _ = _build(repo, plans, [summ], mem=2.5)
        assert doc["config"]["min_free_mem_gb"] == 2.5
    with pytest.raises(F.Stop, match="40-hex"):
        _build(repo, plans, [summ], commit="abc")


def test_cli_test_mode_writes_new_file_only_outside_the_repo(tmp_path, capsys):
    repo, plans, summ = _setup(tmp_path)
    sl = tmp_path / "skeleton.json"
    sl.write_text(json.dumps(_skeleton()), encoding="utf-8")
    sp = tmp_path / "summary.json"
    sp.write_text(json.dumps(summ), encoding="utf-8")
    out = tmp_path / "out" / "scored_trials_test.json"
    out.parent.mkdir()
    _gap_file(repo, plans)
    _log(repo)
    base = ["--seed-list", str(sl), "--plans", str(plans), "--summary-json", str(sp), "--compiler-commit", COMMIT,
            "--min-free-mem-gb", "2.0"]
    assert F.main(base + ["--out", str(out), "--test-block", "--repo", str(repo)]) == 0
    assert "TEST MODE" in capsys.readouterr().out
    doc = json.loads(out.read_text())
    R.load_trials(doc, plan_root=repo)
    assert F.main(base + ["--out", str(out), "--test-block", "--repo", str(repo)]) == 1      # never overwritten
    assert F.main(base + ["--out", str(tmp_path / "o2.json"), "--repo", str(repo)]) == 1     # --repo needs test mode
    assert F.main(base + ["--out", str(tmp_path / "o3.json")]) == 1                          # fake seeds, real rules
    before = R.SCORED_TRIALS_FILE.read_bytes() if R.SCORED_TRIALS_FILE.is_file() else None
    assert F.main(base + ["--out", str(R.SCORED_TRIALS_FILE)]) == 1                         # registered frozen path
    assert F.main(base + ["--out", str(HERE / "fill_test_never.json"), "--test-block", "--repo", str(repo)]) == 1
    assert not (HERE / "fill_test_never.json").exists()
    assert (R.SCORED_TRIALS_FILE.read_bytes() if R.SCORED_TRIALS_FILE.is_file() else None) == before          # after the freeze the list is there
    err = capsys.readouterr().err
    assert "registered frozen path" in err and "test mode never writes inside the repository" in err


def test_cli_gap_below_5_mm_exit_4(tmp_path, capsys):
    d = _skeleton()["trials"][4]["draw_seed"]
    repo, plans, summ = _setup(tmp_path)
    sha = _gap_file(repo, plans, {d: [_row(near=(3.0,), op=7)]})
    _log(repo)
    sl, sp = tmp_path / "skeleton.json", tmp_path / "summary.json"
    sl.write_text(json.dumps(_skeleton()), encoding="utf-8")
    sp.write_text(json.dumps(summ), encoding="utf-8")
    base = ["--seed-list", str(sl), "--plans", str(plans), "--summary-json", str(sp), "--compiler-commit", COMMIT,
            "--min-free-mem-gb", "2.0", "--out", str(tmp_path / "o.json"), "--test-block", "--repo", str(repo)]
    assert F.main(base) == 4 and not (tmp_path / "o.json").exists()
    err = capsys.readouterr().err
    assert err.startswith("ASK THE USER FIRST") and "Write no row before the user has answered" in err.split("\n")[0]
    assert f"3 mm  arm_arm  plans/seq_{d}.json  step 7  transit" in err and sha in err and "Gaps below 5 mm: 1, smallest 3 mm." in err
    assert "DECISION: GO ON WITH ALL 30" in err and "DECISION: STOP THE FREEZE" in err
    assert R.scramble_string(d) not in err                                         # no turns of the cube
    _log(repo, _decided(sha, 1, 3.0, "DECISION: STOP THE FREEZE"))
    assert F.main([*base, "--decision-row", "P-900"]) == 5 == F.main(base) and not (tmp_path / "o.json").exists()
    assert "STOPPED: the user has decided to stop the freeze" in capsys.readouterr().err
    _log(repo, _decided(sha, 1, 3.0))
    assert F.main([*base, "--decision-row", "P-900"]) == 0


def test_cli_need_compile_exit_3(tmp_path, capsys):
    d = _skeleton()["trials"][4]["draw_seed"]
    repo, plans, summ = _setup(tmp_path, omit=[d])
    sl = tmp_path / "skeleton.json"
    sl.write_text(json.dumps(_skeleton()), encoding="utf-8")
    sp = tmp_path / "summary.json"
    sp.write_text(json.dumps(summ), encoding="utf-8")
    _gap_file(repo, plans)
    _log(repo)
    rc = F.main(["--seed-list", str(sl), "--plans", str(plans), "--summary-json", str(sp), "--compiler-commit", COMMIT,
                 "--min-free-mem-gb", "2.0", "--out", str(tmp_path / "o.json"), "--test-block", "--repo", str(repo)])
    assert rc == 3 and f"--seeds {d}" in capsys.readouterr().err and not (tmp_path / "o.json").exists()


def test_dry_run_branch_returns_before_any_simulation():
    """FACT check for the docstring: in run.py _main the --dry-run branch returns before execute() and before any git,
    memory or disk check; the scored path refuses earlier while FROZEN is False."""
    src = (HERE / "run.py").read_text(encoding="utf-8")
    body = src[src.index("def _main(a)"):]
    i_dry, i_exec = body.index("if a.dry_run:"), body.index("n = execute(")
    i_frozen = body.index("if not smoke and not FROZEN:")
    assert i_frozen < i_dry < i_exec
    dry = body[i_dry:body.index("out = a.smoke_dir")]
    assert "return" in dry and "execute" not in dry and "_git" not in dry


def test_no_mujoco_loaded():
    """In a process of its own, so that other tests of the same run cannot decide it."""
    p = subprocess.run([sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {str(HERE)!r}); import fill_scored_trials; "
                        "sys.exit('mujoco' in sys.modules)"], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr


@pytest.mark.parametrize("d", ["pilot_d10", "pilot_r2", "pilot_r3", "pilot_r4", "fault_smoke_d3"])
def test_out_inside_a_pilot_folder_is_refused_before_any_write(d):
    """scored_c1 readiness (2026-12-22): PROTECTED_DIRS lacked pilot_r3 (round 3, P-212); the check only resolves the
    path, it writes nothing."""
    out = F.HERE / d / "sc1_never_written.json"
    with pytest.raises(F.Stop, match="refusing to write into"):
        F._guard_out(out, test=False)
    assert not out.exists()
