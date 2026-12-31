"""D49 G-22: the independent G6 re-scorer (g6_rescore.py) and the combined verdict (g6_combined.py). UNSCORED.

1. Independence: g6_rescore.py imports only the standard library and numpy (static parse).
2. Its parts agree with the primary's on their own (cube model vs cube_logic, draw rules vs g6_pipeline / g6.cube,
   intervals vs g6.stats, threshold copies vs criteria.py by static parse). Tests may import primary code; the module
   under test may not.
3. Combined verdict on every fixture run folder built with the FAKE executor (replays committed D10 records; no
   simulation): clean 2-trial folder, all six D10 records, harness error + void, a killed / interrupted run (mid-run
   INCOMPLETE with NO_RECORD, then complete), a stopped run (never-started trials counted).
4. Corrupted folders and corrupted primary verdicts: agreement where both must fail; INVALID kept; RERUN_REQUIRED on
   any disagreement. Does not read any pilot_r2 file."""
from __future__ import annotations

import ast
import copy
import json
import os
import random
import shutil

import pytest

import d49_readonly as RO
import d49_relog_testsupport as RELOG
import g6_combined as GC
import g6_exec as X
import g6_fake_executor as F
import g6_integrity as GI
import g6_pipeline as PIPE
import g6_rescore as RS
from rubiknetic.cube_logic import SOLVED, GeometricCube, parse, random_scramble, to_string
from rubiknetic.g6 import stats
from rubiknetic.g6.cube import cubie_record, geometric_record, uniform_random_state

R4 = X.R4
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
SIX = {t: int(t[1:]) for t in F.D10_TIDS}
ALLOWED_IMPORTS = {"__future__", "hashlib", "json", "math", "re", "pathlib", "numpy"}


# ------------------------------------------------------------------------------------------------- 1 independence
def test_rescorer_imports_only_stdlib_and_numpy():
    tree = ast.parse((RO.HERE / "g6_rescore.py").read_text(encoding="utf-8"))
    mods = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert mods <= ALLOWED_IMPORTS, mods - ALLOWED_IMPORTS
    assert not any(isinstance(n, ast.ImportFrom) and n.level for n in ast.walk(tree))      # no relative imports
    calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert not calls & {"__import__", "exec", "eval"}
    src = (RO.HERE / "g6_rescore.py").read_text(encoding="utf-8")
    assert "importlib" not in src and "sys.path" not in src


# ---------------------------------------------------------------------------------- 2 parts agree with the primary
def _seqs(n=300, seed=7):
    rnd = random.Random(seed)
    for _ in range(n):
        yield " ".join(rnd.choice("URFDLB") + rnd.choice(["", "'", "2"]) for _ in range(rnd.randint(0, 25)))


def test_facelet_model_agrees_with_both_oracle_models():
    """The derived facelet model, the cubie-record conversion and the geometric-record conversion agree with
    cube_logic's two models on 300 random sequences (so the record conventions are read the same way)."""
    for s in _seqs():
        mine = RS.apply(RS.IDENTITY, RS.parse_moves(s))
        assert RS.cubie_state(cubie_record(SOLVED.apply_all(parse(s)))) == mine, s
        assert RS.geometric_state(geometric_record(GeometricCube().apply_all(parse(s)))) == mine, s
        assert RS.inverse_state(mine) == RS.apply(RS.IDENTITY, RS.invert_moves(RS.parse_moves(s)))
    for f in RS.FACES:
        assert RS.apply(RS.IDENTITY, [(f, 4)]) == RS.IDENTITY != RS.apply(RS.IDENTITY, [(f, 1)])


def test_cubie_validity_rules():
    ok = cubie_record(SOLVED)
    assert RS.cubie_problem(ok) is None and RS.cubie_state(ok) == RS.IDENTITY
    twist = copy.deepcopy(ok)
    twist["co"][0] = 1
    flip = copy.deepcopy(ok)
    flip["eo"][0] = 1
    par = copy.deepcopy(ok)
    par["cp"][0], par["cp"][1] = 1, 0
    for bad in (twist, flip, par, {"cp": [0] * 8, "co": [0] * 8, "ep": list(range(12)), "eo": [0] * 12}, None, {}):
        assert RS.cubie_problem(bad) is not None and RS.cubie_state(bad) is None


def test_draw_rules_reimplemented_identically():
    for seed in list(range(500000, 500040)) + [528145, 752000, 757999]:
        for L in (6, 25):
            assert RS.moves_text(RS.g4_random_walk(L, seed)) == to_string(random_scramble(L, seed))
        assert RS.uniform_cubie(seed) == cubie_record(uniform_random_state(seed))
        rule = {"kind": "inverse_of_g4_draw", "offset": 0, "length": 6, "step": 1000}
        sc = PIPE.make_scramble(PIPE.DrawRule(**rule), seed)
        st, mv = RS.draw_state(rule, seed)
        assert mv == sc["moves"] and st == RS.cubie_state(sc["cubie"])


def test_exact_intervals_agree_with_stats():
    for n in (1, 2, 5, 6, 20, 50, 100, 300):
        for k in sorted({0, 1, n // 3, n // 2, n - 1, n}):
            lo, hi = RS.cp_two_sided(k, n)
            assert (lo, hi) == pytest.approx(stats.clopper_pearson(k, n), abs=1e-10)
            assert RS.cp_lower_one_sided(k, n) == pytest.approx(stats.lower_bound(k, n), abs=1e-10)


def _module_constants(path):
    out = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return out


def test_threshold_copies_match_the_frozen_criteria_by_static_parse():
    cr = _module_constants(RO.CRITERIA_PATH)
    for name in ("TURN_ERROR_MAX_DEG", "NONTARGET_DRIFT_MAX_DEG", "PEN_CUBIE_MAX_MM", "ROLLBACK_ROT_MAX_DEG",
                 "CORE_SLIP_MOVE_MAX_MM", "CORE_ROT_MOVE_MAX_DEG", "RESIDUAL_END_MAX_DEG", "MAGNET_TILT_MAX_DEG",
                 "STAND_DROP_SHIFT_MAX_MM", "T0_OFFSET_MAX_MM", "SIM_DT_S", "RETRY_MAX_HANDOFF", "RETRY_MAX_TOUR",
                 "CONTACT_KEYS", "MODEL_AUDIT_KEYS", "MAX_STARTS"):
        assert getattr(RS, name) == cr[name], name
    assert RS.START_CONTACT_KEYS == cr["CONTACT_KEYS"][:-1]
    assert set(RS.FAULTS_WITH_ALLOWED_STOP) == {"TF2", "TF3", "TF4", "TF5"}
    assert RS.RUN_STOP_REASONS == X.RUN_STOP_REASONS and RS.MAX_STARTS == X.MAX_STARTS
    assert set(RS.OUT_OF_SCOPE).isdisjoint(RS.RESCORE_SCOPE)


# ------------------------------------------------------------------------------------------- 3 fixture run folders
def _run(out, d, doc, ex, **kw):
    doc2, info = X.load_g6_trials(doc, base=d)
    for k, v in {"in_process": True, "check_git": False, "mem_available": lambda: 10.0,
                 "find_workers": lambda o: [], "load_retry_sleep_s": 0.0}.items():
        kw.setdefault(k, v)
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=ex, code=CODE, log=lambda s: None,
                     **kw)


def combined(out, d, doc, **kw):
    return GC.combined_verdict(out, doc, d, code=CODE, git=lambda *a: "", **kw)


@pytest.fixture(scope="module")
def six(tmp_path_factory):
    d = tmp_path_factory.mktemp("rs6")
    doc, src = F.d10_fixture_trials(d, SIX, 500000)
    out = d / "run"
    assert _run(out, d, doc, F.FakeExecutor(src)) == 6
    return d, doc, src, out


@pytest.fixture
def six_copy(six, tmp_path):
    """A private copy of the plan root (plans, its attempt registry, REVIEW2 C1) and the run folder inside it."""
    d, doc, src, out = six
    shutil.copytree(d, tmp_path / "d")
    return tmp_path / "d", json.loads(json.dumps(doc)), tmp_path / "d" / out.name


def test_all_six_d10_records_both_scorers_agree(six):
    d, doc, _, out = six
    v = combined(out, d, doc)
    c = v["comparison"]
    assert c["agree"] and c["combined_status"] == "REPORTED", c["disagreements"]
    a, q = v["primary"]["aggregate"], v["rescore"]
    assert (a["k_success"], a["n_started"], q["k_in_scope"], q["n"]) == (2, 6, 2, 6)
    assert q["colour_solved"] == 2 and not c["notes"]
    assert len(c["compared"]) >= 6 * 3 + 10


def test_clean_two_trial_folder_agrees(tmp_path):
    two = {t: SIX[t] for t in ("s28145", "s28147")}
    doc, src = F.d10_fixture_trials(tmp_path / "p", two, 500000)
    assert _run(tmp_path / "o", tmp_path / "p", doc, F.FakeExecutor(src)) == 2
    c = combined(tmp_path / "o", tmp_path / "p", doc)["comparison"]
    assert c["agree"] and c["combined_status"] == "REPORTED", c["disagreements"]


def test_harness_error_and_void_records_agree(six, tmp_path):
    d, doc, src, _ = six
    tids = [t["tid"] for t in doc["trials"]]
    ex = F.FakeExecutor(src, outcomes={tids[0]: "void", tids[2]: "harness_error"})
    reg = tmp_path / "attempts.jsonl"                     # own registry: the module fixture's base is shared (IR-2)
    assert _run(tmp_path / "o", d, doc, ex, attempt_registry=reg) == 6
    v = combined(tmp_path / "o", d, doc, attempt_registry=reg)
    c = v["comparison"]
    assert c["agree"] and c["combined_status"] == "REPORTED", c["disagreements"]
    assert v["primary"]["aggregate"]["k_success"] == 1                  # only s28146 passes
    assert "5.1 pre-t0" in v["rescore"]["trials"][tids[0]]["failure_ids"]
    assert "5.1 harness" in v["rescore"]["trials"][tids[2]]["failure_ids"]


class Killed(BaseException):
    pass


def _kill():
    raise Killed()


def test_killed_and_interrupted_run_agrees_mid_run_and_at_the_end(six, tmp_path):
    d, doc, src, _ = six
    out = tmp_path / "o"
    tids = [t["tid"] for t in doc["trials"]]
    reg = tmp_path / "attempts.jsonl"                     # own registry: the module fixture's base is shared (IR-2)
    ex = F.FakeExecutor(src, outcomes={tids[3]: "harness_error", tids[4]: "interrupt_once"}, state_dir=tmp_path)
    with pytest.raises(Killed):
        _run(out, d, doc, ex, stop_after=2, stop_point="after_link", kill=_kill, attempt_registry=reg)
    with pytest.raises(X.Interrupted):
        _run(out, d, doc, ex, attempt_registry=reg)
    mid = combined(out, d, doc, attempt_registry=reg)
    c = mid["comparison"]
    assert c["agree"] and c["combined_status"] == "INCOMPLETE", c["disagreements"]
    assert mid["rescore"]["no_record"] == [tids[4]] and mid["rescore"]["never_started"] == [tids[5]]
    assert mid["rescore"]["n"] == 5                                     # NO_RECORD counted, never-started not yet
    stopped = combined(out, d, doc, run_stopped="abandoned", attempt_registry=reg)            # the run is declared ended: N = 6
    assert stopped["comparison"]["agree"] and stopped["comparison"]["combined_status"] == "REPORTED"
    assert stopped["rescore"]["n"] == 6 == stopped["primary"]["aggregate"]["n_started"]
    assert _run(out, d, doc, ex, attempt_registry=reg) == 2
    end = combined(out, d, doc, attempt_registry=reg)
    assert end["comparison"]["agree"] and end["comparison"]["combined_status"] == "REPORTED"
    assert end["rescore"]["k_in_scope"] == 2 and end["rescore"]["n"] == 6


# ------------------------------------------------------------------------------------ 4 corrupted folders / verdicts
def rewrite_record(out, tid, fn, exp="G6fake"):
    """Change a record and keep its ledger line (and, REVIEW2 C1, its registry record line) consistent (so only the
    change itself can matter)."""
    p = out / exp / f"{tid}.json"
    rec = json.loads(p.read_text())
    fn(rec)
    data = json.dumps(rec).encode()                                   # key order kept (phases, turn logs)
    os.chmod(p, 0o644)
    p.write_bytes(data)
    lp = out / R4.LEDGER
    lines = R4.read_lines(lp)
    for x in lines:
        if x["tid"] == tid:
            x["sha256"] = R4._sha(data)
    os.chmod(lp, 0o644)
    lp.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))
    RELOG.relog(out)                    # REVIEW2 C1: the registry's record line too (TEST SUPPORT, d49_relog_testsupport)


def _first_turn(rec):
    return rec["turn_logs"][next(iter(rec["turn_logs"]))]["move"]


def _lose_the_cube(rec):
    """The cube falls in the first carry: nobody holds it any more, and it is not seen by the program."""
    p = next(k for k in rec["phases"] if k.startswith("C2_carry"))
    rec["phases"][p]["unsupported_steps"] = rec["unsupported_steps_total"] = 400
    rec["first_unsupported_t"] = rec["phase_end_core_pose"][p]["t"] - 0.2


def _three_grips(rec):
    """Handoff 3 needs three grips: two retries where one is allowed. The record is complete and says so everywhere."""
    names = ["H1_3", "H1_3#2", "H1_3#3"]
    for n in names[1:]:
        rec["phases"][n] = dict(rec["phases"]["H1_3"])
    order = rec["g6"]["execution_order"]["phases"]
    order[order.index("H1_3"):order.index("H1_3") + 1] = names
    h = rec["handoff_logs"]["3"]
    bad = {**h["attempts"][0], "A2_ok": False}
    h["attempts"] = [{**bad, "attempt": 1}, {**bad, "attempt": 2}, {**h["attempts"][0], "attempt": 3}]
    rec["retries"] = 2


@pytest.mark.parametrize("name, fn, ids", [
    ("cube lost in a carry", _lose_the_cube, {"5.3 support"}),
    ("a retry too many", _three_grips, {"5.3 retries"}),
    ("turn error", lambda r: _first_turn(r).update(turn_error_deg=2.5), {"5.2 turn-error"}),
    ("not colour-solved", lambda r: r.update(final_observed_state=cubie_record(SOLVED)), {"5.4 final-state"}),
    ("stand contact", lambda r: r["phases"]["H0"].update(robot_stand=1), {"5.3 contacts"}),
    ("residual", lambda r: r.update(residual_end_max_deg=9.0), {"5.4 residual-end"}),
    ("numerical", lambda r: r.update(numerical_failures=["nan"]), {"5.1 numerical"}),
    ("scramble moves", lambda r: r["g6"]["scramble"].update(moves="U"), {"5.4 scramble"}),
])
def test_record_corruptions_both_fail_and_agree(six_copy, name, fn, ids):
    d, doc, out = six_copy
    tid = doc["trials"][0]["tid"]                                      # s28145: a passing record
    rewrite_record(out, tid, fn)
    v = combined(out, d, doc)
    c = v["comparison"]
    if name == "scramble moves":                                       # bound field: INVALID
        assert c["combined_status"] == "INVALID" and v["rescore"]["status"] == "INVALID", (name, v["rescore"])
        assert c["agree"], name
        return
    assert c["agree"] and c["combined_status"] == "REPORTED", (name, c["disagreements"])
    assert ids <= set(v["rescore"]["trials"][tid]["failure_ids"]), name
    assert ids <= set(v["primary"]["trials"][tid]["failure_ids"]), name
    if name == "cube lost in a carry":                                 # since the tours of round 4 the only solve with this reason that both scorers meet
        assert v["primary"]["reasons_g6"]["HANDOFF_FAILURE / carry_drop"] == 1
    assert v["primary"]["aggregate"]["k_success"] == 1
    # G-28 option (c) (P-202): a cube-state discontinuity ("not colour-solved" sets the final state to home, which the
    # observed moves do not give) fails the solve and flags the run in BOTH scorers; the run is scored
    flagged = [tid] if name == "not colour-solved" else []
    assert v["rescore"]["state_discontinuities"] == flagged, name
    assert [r["tid"] for r in v["primary"]["state_discontinuities"]["trials"]] == flagged, name
    assert v["flagged_for_review"] is bool(flagged), name


def test_discontinuity_rule_copy_and_flag_disagreement_forces_rerun(six_copy):
    """The re-scorer's copy of the G-28 rule equals the primary's; a primary verdict that lists other flagged trials
    than the re-scorer's is a disagreement (RERUN_REQUIRED)."""
    assert RS.H3_DISCONTINUITY_RULE == GI.H3_DISCONTINUITY_RULE == "fail_solve_and_flag"
    d, doc, out = six_copy
    prim = X.run_verdict(out, doc, d, code=CODE, git=lambda *a: "")
    assert prim["state_discontinuities"]["trials"] == []
    bad = copy.deepcopy(prim)
    bad["state_discontinuities"]["trials"] = [{"exp": "G6fake", "tid": doc["trials"][0]["tid"], "where": ["x"]}]
    v = GC.combined_verdict(out, doc, d, primary=bad)
    assert v["combined_status"] == "RERUN_REQUIRED"
    assert any(x.startswith("state_discontinuities") for x in v["comparison"]["disagreements"])


def test_out_of_scope_failure_is_not_a_disagreement(six_copy):
    """A primary failure confined to a family the re-scorer does not re-score ('8 thresholds') is reported as such;
    the trial fails in both k counts, the scorers agree."""
    d, doc, out = six_copy
    tid = doc["trials"][0]["tid"]
    rewrite_record(out, tid, lambda r: r.update(signals_thresholds="dev2"))
    v = combined(out, d, doc)
    c = v["comparison"]
    assert c["agree"] and c["combined_status"] == "REPORTED", c["disagreements"]
    assert v["primary"]["trials"][tid]["failure_ids"] == ["8 thresholds"]
    assert v["rescore"]["trials"][tid]["pass_in_scope"] is True
    assert v["primary"]["aggregate"]["k_success"] == 1 and any("outside" in x for x in c["notes"])


def test_ledger_mismatch_is_invalid_for_both(six_copy):
    d, doc, out = six_copy
    p = out / "G6fake" / f"{doc['trials'][1]['tid']}.json"
    os.chmod(p, 0o644)
    p.write_bytes(p.read_bytes().replace(b'"hold"', b'"hold" ', 1))
    v = combined(out, d, doc)
    assert v["primary"]["aggregate"]["status"] == "INVALID" and v["rescore"]["status"] == "INVALID"
    assert v["comparison"]["combined_status"] == "INVALID" and v["comparison"]["agree"]


def test_rescorer_only_invalid_forces_rerun(six_copy):
    """The primary verdict was computed on the clean folder; the folder then loses a ledger line (as if the primary
    missed it): the re-scorer finds INVALID, the combined verdict is RERUN_REQUIRED."""
    d, doc, out = six_copy
    prim = X.run_verdict(out, doc, d, code=CODE, git=lambda *a: "")
    lp = out / R4.LEDGER
    os.chmod(lp, 0o644)
    lp.write_text("".join(lp.read_text().splitlines(keepends=True)[1:]))
    v = GC.combined_verdict(out, doc, d, primary=prim)
    assert v["comparison"]["combined_status"] == "RERUN_REQUIRED" and not v["comparison"]["agree"]
    assert any("no ledger line" in p for p in v["rescore"]["problems"])


@pytest.mark.parametrize("name, mutate", [
    ("pass flipped", lambda v, t: (v["trials"][t].update(**{"pass": True, "failure_ids": []}),
                                   v["aggregate"].update(k_success=3))),
    ("failure id lost", lambda v, t: v["trials"][t].update(failure_ids=v["trials"][t]["failure_ids"][1:])),
    ("interval off", lambda v, t: v["aggregate"]["solve_success"]["cp95_two_sided"].__setitem__(0, 0.0)),
    ("N shrunk", lambda v, t: v["aggregate"].update(n_started=5)),
    ("colour count", lambda v, t: v["aggregate"]["recolouring"].update(colour_solved=3)),
    ("no failure ids", lambda v, t: v["trials"][t].pop("failure_ids")),
])
def test_corrupted_primary_verdict_forces_rerun(six, name, mutate):
    d, doc, _, out = six
    prim = X.run_verdict(out, doc, d, code=CODE, git=lambda *a: "")
    tid = doc["trials"][2]["tid"]                                      # s28147: a failing record
    bad = copy.deepcopy(prim)
    mutate(bad, tid)
    c = GC.combined_verdict(out, doc, d, primary=bad)["comparison"]
    assert c["combined_status"] == "RERUN_REQUIRED" and c["disagreements"], name
    assert GC.combined_verdict(out, doc, d, primary=prim)["comparison"]["agree"]


def test_denominator_from_registered_list_not_from_primary_lists(six_copy):
    """C-1: the re-scorer counts the registered list itself. A trial removed from the folder (record and ledger line,
    BEGUN line kept) is NO_RECORD for the re-scorer whatever the primary's lists say."""
    d, doc, out = six_copy
    tid = doc["trials"][5]["tid"]
    os.chmod(out / "G6fake" / f"{tid}.json", 0o644)
    (out / "G6fake" / f"{tid}.json").unlink()
    lp = out / R4.LEDGER
    os.chmod(lp, 0o644)
    lp.write_text("".join(x for x in lp.read_text().splitlines(keepends=True) if tid not in x))
    rs = RS.rescore(out, doc)
    assert rs["no_record"] == [tid] and rs["n"] == 6 and rs["status"] == "INCOMPLETE"
    v = combined(out, d, doc)
    assert v["primary"]["aggregate"]["status"] == "INVALID"            # the primary also sees the vanished record
    assert v["comparison"]["combined_status"] == "INVALID"


def test_cli_exit_codes(six, capsys):
    d, doc, _, out = six
    tf = out.parent / "trials_cli.json"
    tf.write_text(json.dumps(doc))
    # the CLI uses the real git / code hashes, so on a fixture folder the primary is INVALID: exit 4, never 0
    assert GC.main(["--out", str(out), "--trials", str(tf), "--base", str(d)]) == 4
    assert json.loads(capsys.readouterr().out)["combined_status"] in ("INVALID", "RERUN_REQUIRED")


# ------------------------------------------------------------------------------------------- review IR-3 (tenth session)
def test_stage_key_is_one_key_in_verdict_rerun_and_rescore():
    """IR-3: the verdict's k/N, the R10 subset and the re-scorer group trials by the same stage key."""
    import g6_rerun as RR
    import g6_verdict as V
    assert RS.STAGE_KEY == V.STAGE_KEY == RR.STAGE_KEY
    t = {"draw_rule": {"kind": "uniform_state", "offset": 1}}
    assert RS.stage_of(t) == V.stage_of(t) == RR.stage_of(t) == "uniform_state"
    assert RS.stage_of({}) == V.stage_of({}) == "None"


def test_two_stage_folder_k_over_n_per_stage_never_pooled(six, monkeypatch):
    """IR-3: with two stages (here forced by seed parity on the six D10 replays: odd 28145/47/49 = "S", even = "R")
    both scorers report k/N and intervals per stage, neither reports a pooled k/N, and they agree stage by stage."""
    import g6_verdict as V
    d, doc, _, out = six
    par = lambda t: "S" if (t.get("seed") or 0) % 2 else "R"           # noqa: E731
    monkeypatch.setattr(V, "stage_of", par)
    monkeypatch.setattr(RS, "stage_of", par)
    v = combined(out, d, doc)
    c, a, q = v["comparison"], v["primary"]["aggregate"], v["rescore"]
    assert c["agree"] and c["combined_status"] == "REPORTED", c["disagreements"]
    assert set(a["per_stage"]) == set(q["per_stage"]) == {"S", "R"}
    for x in ("k_success", "solve_success", "per_op", "recolouring"):
        assert x not in a, x                                           # nothing pooled
    assert "k_in_scope" not in q and "interval_in_scope" not in q and "pooled" in a and "pooled" in q
    ks = {s: (b["k_success"], b["n_started"]) for s, b in a["per_stage"].items()}
    assert ks == {s: (b["k_in_scope"], b["n"]) for s, b in q["per_stage"].items()}
    assert sum(k for k, _ in ks.values()) == 2 and sum(n for _, n in ks.values()) == 6
    assert any(x.startswith("[S].solve_success") for x in c["compared"])
    assert any(x.startswith("[R].solve_success") for x in c["compared"])
    # a primary that pools across stages disagrees with the re-scorer
    bad = copy.deepcopy(v["primary"])
    bad["aggregate"]["solve_success"] = {"point": 2 / 6}
    assert RS.compare(bad, q)["combined_status"] == "RERUN_REQUIRED"
    bad = copy.deepcopy(v["primary"])
    bad["aggregate"]["per_stage"]["S"]["k_success"] += 1
    assert RS.compare(bad, q)["combined_status"] == "RERUN_REQUIRED"


def test_combined_verdict_states_rescore_independence_and_gaps(six):
    """Review IR-7: every combined verdict says the re-scorer is code-independent, not author-independent, and lists
    the families and checks it does not cover."""
    d, doc, _, out = six
    v = combined(out, d, doc)
    assert "not author-independent" in v["rescore_independence"]
    assert set(RS.OUT_OF_SCOPE) <= set(v["uncovered_by_rescore"]) and any("skipped-draw" in x
                                                                           for x in v["uncovered_by_rescore"])
