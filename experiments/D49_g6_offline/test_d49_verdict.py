"""D49 C5: G6 verdict on D10 executor records adapted as G6 fixtures (read in place, never copied or modified) and
on synthetic mutations of them. Does not read any pilot_r2 file."""
from __future__ import annotations

import copy
import json

import pytest

import d49_readonly as RO
import g4_reason_mode as GRM
import g6_verdict as V
from rubiknetic.cube_logic import SOLVED, invert, parse, to_string
from rubiknetic.g6 import record_order as RORD
from rubiknetic.g6 import stats
from rubiknetic.g6.cube import cubie_record

D10 = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
TIDS = ("s28145", "s28146", "s28147", "s28148", "s28149", "s28150")


def judge(rec, trial=None):
    """These records flew in round D10, before aiming; G4 exempts that round by name, and only these tests name it (``flown_as``)."""
    return V.evaluate_solve(rec, trial, flown_as="D10")


@pytest.fixture(scope="module")
def recs():
    assert "pilot_r2" not in str(D10)
    return {t: json.loads((D10 / f"{t}.json").read_text(encoding="utf-8")) for t in TIDS}


@pytest.fixture(scope="module")
def adapted(recs):
    return {t: V.adapt_g4_record(r) for t, r in recs.items()}


@pytest.fixture(scope="module")
def results(adapted):
    return {t: judge(r) for t, r in adapted.items()}


def test_pass_fail_matches_g4_criteria(recs, results):
    C = RO.criteria()
    for t in TIDS:
        g4 = C.evaluate_record(recs[t], carries={})
        assert results[t]["pass"] == g4["pass"], t
    assert [t for t in TIDS if results[t]["pass"]] == ["s28145", "s28146"]


def test_per_op_ledger_reproduces_d10_counts(results):
    """D10 ledger (G6 brief §1.3 case A, FACT): A->B 4/34, B->A 0/30, carry 2/22, turn 0/24, t0 0/6 = 6/116."""
    agg = V.aggregate(list(results.values()))
    got = {k: (v["failed"], v["exposed"]) for k, v in agg["per_op"].items()}
    assert got == {"t0": (0, 6), "a_to_b": (4, 34), "b_to_a": (0, 30), "carry": (2, 22), "turn": (0, 24),
                   "all_ops": (6, 116)}
    assert agg["per_op"]["all_ops"]["upper_one_sided_95"] == pytest.approx(0.0995, abs=5e-4)
    assert all(not r["unattributed_phases"] for r in results.values())


def test_failure_attribution_and_reasons(results):
    first = {t: results[t]["first_failed_op"] for t in TIDS}
    assert first["s28145"] is None and first["s28146"] is None
    assert first["s28147"] == {"index": 4, "op": "carry", "kind": "carry", "reason": "ROBOT_COLLISION"}
    assert first["s28148"]["index"] == 10 and first["s28148"]["reason"] == "HANDOFF_FAILURE"
    assert first["s28149"]["index"] == 14 and first["s28149"]["kind"] == "carry"
    assert first["s28150"]["index"] == 7 and first["s28150"]["kind"] == "a_to_b"
    # FINDING: the G4 table gives OTHER for every stopped clean tour (first failing id '5.1 ops-recorded'); under the
    # P-202 (2) mapping (applied at the G4 freeze) the causes of G4_REASON_MAPPING_PROPOSAL section 4 (g4_reason_mode)
    assert {t: results[t]["reason_g4_table"] for t in TIDS} == GRM.D10_G4_REASON[GRM.in_use()]
    s47 = {o["index"]: o for o in results["s28147"]["ops"]}
    assert s47[22]["reason"] == "HANDOFF_FAILURE" and any("A7d" in x for x in s47[22]["failures"])


def test_aggregate_solve_level(results):
    agg = V.aggregate(list(results.values()), n_registered=6)
    assert (agg["k_success"], agg["n_started"], agg["status"]) == (2, 6, "REPORTED")
    assert agg["solve_success"]["cp95_two_sided"] == pytest.approx(list(stats.clopper_pearson(2, 6)))
    assert agg["solve_success"]["lower_one_sided_95"] == pytest.approx(stats.lower_bound(2, 6))
    assert agg["failed_tids"] == list(TIDS[2:])
    assert agg["reasons_first_failed_op"] == {"ROBOT_COLLISION": 1, "HANDOFF_FAILURE": 3}
    inc = V.aggregate(list(results.values())[:3], n_registered=6, never_started=list(TIDS[3:]))
    assert inc["status"] == "INCOMPLETE"


def test_adapted_fixture_shape(adapted, recs):
    a = adapted["s28145"]
    assert recs["s28145"].get("g6") is None                      # the source record is untouched
    assert a["g6"]["solution"] == recs["s28145"]["moves"]
    assert a["g6"]["scramble"]["moves"] == to_string(invert(parse(recs["s28145"]["moves"])))
    assert V.g6_tour(a) == [] and V.hidden_reset(a) == []


# ---------------------------------------------------------------------------------- synthetic mutations (fixtures)
def _mut(rec, f):
    r = copy.deepcopy(rec)
    f(r)
    return judge(r)


def _ids(ev):
    return {x.split("]", 1)[0].lstrip("[") for x in ev["failures"]}


def test_mutation_final_state_not_colour_solved(adapted):
    ev = _mut(adapted["s28145"], lambda r: r.update(final_observed_state=cubie_record(SOLVED)))
    assert not ev["pass"] and "5.4 final-state" in _ids(ev)
    assert any("colour-solved" in x for x in ev["failures"])


def test_mutation_missing_g6_block(adapted):
    # no g6 block at all = a G4 record: rejected for its format (review IR-11), with the reason
    ev = _mut(adapted["s28145"], lambda r: r.pop("g6"))
    assert not ev["pass"] and _ids(ev) == {"5.1 record-format"} and ev["reason_g4_table"] == "OTHER"
    assert "G4 record without a G6 block" in ev["failures"][0]
    # an order block but no scramble / solution / recolouring: 5.4 scramble
    ev = _mut(adapted["s28145"], lambda r: r.update(g6={"execution_order": r["g6"]["execution_order"]}))
    assert not ev["pass"] and "5.4 scramble" in _ids(ev) and ev["reason_g4_table"] == "OTHER"


def test_mutation_scramble_not_from_draw(adapted):
    def f(r):
        r["g6"]["draw_seed"] += 1
    ev = _mut(adapted["s28145"], f)
    assert "5.4 scramble" in _ids(ev)

    def g(r):                       # a consistent but different scramble: draw rule recomputation catches it
        other = V.PIPE.make_scramble(V.PIPE.DrawRule("inverse_of_g4_draw", 0, 6), 528146)
        r["g6"]["scramble"] = other
    ev = _mut(adapted["s28145"], g)
    assert {"5.4 scramble", "5.4 sequence"} <= _ids(ev)


def test_mutation_recolouring_mismatch(adapted):
    def f(r):
        r["g6"]["recolouring"] = V.Recolouring(SOLVED, "").to_record()
    ev = _mut(adapted["s28145"], f)
    assert "5.4 scramble" in _ids(ev) and not ev["pass"]


def test_mutation_hidden_reset_signals(adapted):
    def back(r):
        r["stages"][5]["t"] = r["stages"][4]["t"] - 1.0
    assert "5.1 hidden-reset" in _ids(_mut(adapted["s28145"], back))

    def second_start(r):
        ph = r["phases"]
        items = list(ph.items())
        items.insert(10, ("H0#2", dict(items[0][1])))
        r["phases"] = dict(items)
        r["g6"]["execution_order"]["phases"].insert(10, "H0#2")    # the writer lists every phase (IR-11)
    assert "5.1 hidden-reset" in _ids(_mut(adapted["s28145"], second_start))

    def second_start_last_in_order(r):   # same phases, but the order list says H0#2 ran first: two starts, H0 not first
        r["phases"] = {**r["phases"], "H0#2": dict(r["phases"]["H0"])}
        r["g6"]["execution_order"]["phases"].insert(0, "H0#2")
    assert "5.1 hidden-reset" in _ids(_mut(adapted["s28145"], second_start_last_in_order))

    def pose_back(r):
        k = list(r["phase_end_core_pose"])[20]
        r["phase_end_core_pose"][k]["t"] = 0.0
    assert "5.1 hidden-reset" in _ids(_mut(adapted["s28145"], pose_back))

    def no_stages(r):
        r.pop("stages")
    assert any("NOT_CHECKABLE" in x for x in _mut(adapted["s28145"], no_stages)["failures"])


def test_mutation_state_edit_and_t0(adapted):
    ev = _mut(adapted["s28145"], lambda r: r.update(audit_violations=[{"what": "qpos write"}]))
    assert "5.1 edit-audit" in _ids(ev)
    ev = _mut(adapted["s28145"], lambda r: r.update(t0_observed_state=r["g6"]["scramble"]["cubie"]))
    assert "5.1 t0-solved" in _ids(ev)              # a physically pre-scrambled t0 is not the recolouring setup


def test_mutation_solution_and_moves(adapted):
    ev = _mut(adapted["s28145"], lambda r: r["g6"].update(solution="U"))
    assert "5.4 sequence" in _ids(ev)
    ev = _mut(adapted["s28145"], lambda r: r.update(moves="U"))
    assert "5.4 sequence" in _ids(ev)


def test_mutation_void_and_fault(adapted):
    ev = _mut(adapted["s28145"], lambda r: r.update(void=True))
    assert not ev["pass"]
    ev = _mut(adapted["s28145"], lambda r: r.update(fault={"id": "TF1", "op": 0}))
    assert not ev["pass"] and "5.1 harness" in _ids(ev)
    assert judge("not a dict")["pass"] is False


def test_trial_list_cross_check(adapted):
    a = adapted["s28145"]
    trial = {"scramble": {"cubie": a["g6"]["scramble"]["cubie"]}, "draw_seed": a["g6"]["draw_seed"],
             "solution": a["g6"]["solution"]}
    assert judge(a, trial)["pass"]
    trial2 = dict(trial, solution="U")
    assert "5.4 sequence" in _ids(judge(a, trial2))


# ------------------------------------------------------------------------------------ review R6, R28 (item 2)
def test_pass_needs_colour_solved_by_all_three_paths(adapted, monkeypatch):
    """R6: a solve whose recolouring status is not COLOUR_SOLVED (e.g. NOT_CHECKABLE after an exception in one path)
    cannot pass, even if the cubie and geometric checks of g6_tour pass."""
    rec = adapted["s28145"]
    assert judge(rec)["pass"] is True
    monkeypatch.setattr(V, "colour_block", lambda r, trial=None: {"status": "NOT_CHECKABLE", "colour_solved": False,
                                                                  "notes": ["facelet path raised"]})
    r = judge(rec)
    assert r["pass"] is False and any("COLOUR_SOLVED" in f and "R6" in f for f in r["failures"]), r["failures"]


def test_verdict_runs_no_solver_ir6(adapted, monkeypatch):
    """Review IR-6 (replaces the R28 rule "a solver time-out at verdict time fails the solve"): the verdict recomputes
    the scramble STATE from the draw rule without the wall-clock-limited solver, so a busy verdict host cannot turn a
    completed solve into a FAIL. Any solver or make_scramble call at verdict time raises here."""
    import rubiknetic.cube_solve.solver as S

    def boom(*a, **k):
        raise RuntimeError("solver / make_scramble called at verdict time")
    monkeypatch.setattr(V.PIPE, "make_scramble", boom)
    monkeypatch.setattr(S, "solve", boom)
    r = judge(adapted["s28145"])
    assert r["pass"] is True, r["failures"]


def test_scramble_cubie_equals_make_scramble_without_solver(monkeypatch):
    """IR-6: PIPE.scramble_cubie gives make_scramble's cubie for every kind, and for a uniform state calls no solver."""
    P = V.PIPE
    want = {(k, d): P.make_scramble(P.DrawRule(k, 0, L), d)["cubie"]
            for k, L in (("random_moves", 10), ("inverse_of_g4_draw", 6), ("uniform_state", None))
            for d in (880101, 880102)}
    import rubiknetic.cube_solve.solver as S

    def boom(*a, **k):
        raise RuntimeError("solver called")
    monkeypatch.setattr(S, "solve", boom)
    for (k, d), cub in want.items():
        assert P.scramble_cubie(P.DrawRule(k, 0, None if k == "uniform_state" else (10 if k == "random_moves" else 6)),
                                d) == cub, (k, d)


# ------------------------------------------------------------------------------- coordinator finding C-1 (eighth session)
def test_aggregate_refuses_a_denominator_that_does_not_cover_the_registered_list(results):
    """C-1: with n_registered given, every registered trial must be accounted for exactly once (a result, a NO_RECORD
    trial or a never-started trial). A caller passing run_ended=True with an incomplete never_started list would
    otherwise shrink N silently; the aggregate is then INVALID and reports no rate."""
    res = list(results.values())
    bad = V.aggregate(res[:3], n_registered=6, never_started=["s28149"], run_ended=True)
    assert bad["status"] == "INVALID" and "solve_success" not in bad and bad["denominator_problems"], bad
    dup = V.aggregate(res[:3], n_registered=5, no_record=["x"], never_started=["x"], run_ended=True)
    assert dup["status"] == "INVALID" and any("both" in p for p in dup["denominator_problems"]), dup
    ok = V.aggregate(res[:3], n_registered=6, never_started=["s28148", "s28149", "s28150"], run_ended=True)
    assert ok["status"] == "REPORTED" and ok["n_started"] == 6 and ok["denominator_problems"] == []
    assert V.aggregate(res[:3], n_registered=6, never_started=["s28148", "s28149", "s28150"])["status"] == "INCOMPLETE"


# ---------------------------------------------------------------------------------- review IR-3, IR-8 (tenth session)
def test_aggregate_per_stage_and_no_pooling(results):
    """IR-3: with a stage map k/N is per stage; with two stages no pooled k/N, interval or per-op rate is given; a tid
    without a stage is a C-1 denominator problem (INVALID, no rate)."""
    res = list(results.values())
    tids = [r["tid"] for r in res]
    one = V.aggregate(res, n_registered=6, stages={t: "S" for t in tids})
    assert set(one["per_stage"]) == {"S"} and one["solve_success"] == one["per_stage"]["S"]["solve_success"]
    two = V.aggregate(res, n_registered=6, stages={t: ("S" if i < 3 else "R") for i, t in enumerate(tids)})
    assert set(two["per_stage"]) == {"S", "R"} and "pooled" in two
    for x in ("k_success", "solve_success", "per_op", "recolouring"):
        assert x not in two, x
    assert sum(b["n_started"] for b in two["per_stage"].values()) == 6
    assert sum(b["k_success"] for b in two["per_stage"].values()) == one["k_success"]
    bad = V.aggregate(res, n_registered=6, stages={t: "S" for t in tids[:5]})
    assert bad["status"] == "INVALID" and "solve_success" not in bad and bad["denominator_problems"]


def test_incomplete_stage_reports_no_rate(results):
    """IR-8: a stage with a trial without a record, while the run can resume, carries counts but no rate; a complete
    stage of the same run still reports its own k/N."""
    res = list(results.values())
    tids = [r["tid"] for r in res]
    st = {t: ("S" if i < 3 else "R") for i, t in enumerate(tids)}
    st["x"] = "R"
    a = V.aggregate(res, n_registered=7, never_started=["x"], stages=st)
    assert a["status"] == "INCOMPLETE"
    assert a["per_stage"]["R"]["status"] == "INCOMPLETE" and "solve_success" not in a["per_stage"]["R"]
    assert "per_op" not in a["per_stage"]["R"] and a["per_stage"]["S"]["status"] == "REPORTED"
    assert "solve_success" in a["per_stage"]["S"]
