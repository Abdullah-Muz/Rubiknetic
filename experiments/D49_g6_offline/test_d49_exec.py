"""D49 C4: G6 runner execution path driven by a FAKE executor (replays committed D10 records; no simulation).
Covers success, safe stop, harness error, void, interruption, load error, kill-and-resume, the seed guard paths,
the compute cap, the memory gate, the spawned-worker pool path, the CLI, and C5 judging the resulting records.
Does not read any pilot_r2 file."""
from __future__ import annotations

import ast
import json
import os

import pytest

import d49_readonly as RO
import g6_exec as X
import g6_fake_executor as F
import g6_pipeline as P
from rubiknetic.g6 import ledger as L

R4 = X.R4
DEV = {t: int(t[1:]) for t in F.D10_TIDS}                  # D10 seeds (inside seq_tour.SEEDS_OK), offset 500000
OUT_OF_GUARD = {t: int(t[1:]) + 400000 for t in F.D10_TIDS}   # 428145-428150 (outside SEEDS_OK), offset 100000
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}


class Killed(BaseException):
    """Simulated os._exit at a write stop point."""


def _kill():
    raise Killed()


@pytest.fixture(scope="module")
def dev_fixture(tmp_path_factory):
    d = tmp_path_factory.mktemp("g6dev")
    doc, src = F.d10_fixture_trials(d, DEV, 500000)
    return d, doc, src


def _verdict(out, d, doc, **kw):
    """run_verdict with the registered list, the fixture's plan root, the fake code hashes and a clean git."""
    return X.run_verdict(out, trials=doc, plan_root=d, code=CODE, git=lambda *a: "", **kw)


def _load(d, doc, **kw):
    return X.load_g6_trials(doc, base=d, **kw)


def _run(out, d, doc, ex, **kw):
    doc2, info = _load(d, doc)
    kw.setdefault("in_process", True)
    kw.setdefault("check_git", False)
    kw.setdefault("mem_available", lambda: 10.0)
    kw.setdefault("find_workers", lambda o: [])
    kw.setdefault("load_retry_sleep_s", 0.0)
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=ex, code=CODE, log=lambda s: None,
                     **kw)


# ------------------------------------------------------------------------------------------------ static copies
def _module_constants(path):
    out = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return out


def test_copies_match_frozen_source():
    st = _module_constants(RO.REPO / "experiments" / "D28_g4_planner" / "seq_tour.py")
    cr = _module_constants(RO.CRITERIA_PATH)
    assert st["SEEDS_OK"] == X.SEEDS_OK_COPY == F.SEEDS_OK_COPY
    assert st["RUNNER_ENV"] == X.SEED_GUARD_ENV == F.RUNNER_ENV_COPY == R4.RUNNER_ENV
    assert st["RETRY_MAX_TOUR"] == X.RETRY_MAX_TOUR_IN_FORCE == F.RETRY_MAX_TOUR_COPY == cr["RETRY_MAX_TOUR"]


def test_fixture_trials_validate_with_replan(dev_fixture):
    d, doc, _ = dev_fixture
    planner = P.Planner()                                        # the round-2 set, as the plans of round 4
    doc2, info = X.load_g6_trials(doc, base=d, planner=planner, replan=True)
    assert set(info["blocks"]) == {t["tid"] for t in doc["trials"]}
    assert all(e["ops"] > 0 for e in info["estimates"].values())
    w = info["warnings"]                                       # smoke warns: the draws of round 4 are in a known-used range;
    assert len(w) == 6 and not any("declared hold, R7" in x for x in w)        # all six tours were held as declared (c1)


# --------------------------------------------------------------------------------- end to end with kill + resume
def test_kill_resume_and_verdict(dev_fixture, tmp_path):
    d, doc, src = dev_fixture
    out = tmp_path / "results"
    tids = [t["tid"] for t in doc["trials"]]
    ex = F.FakeExecutor(src, outcomes={tids[3]: "harness_error", tids[4]: "interrupt_once"}, state_dir=tmp_path)
    # start 1: killed after the 2nd record is linked, before its temporary file is removed and its ledger line written
    with pytest.raises(Killed):
        _run(out, d, doc, ex, stop_after=2, stop_point="after_link", kill=_kill)
    exp = out / "G6fake"
    assert (exp / f"{tids[1]}.json").exists() and (exp / f".{tids[1]}.json.tmp").exists()
    assert len(R4.read_lines(out / R4.LEDGER)) == 1
    # start 2: reconciles the 2nd record, moves the temporary file; runs to the one-off interruption (trial 5)
    with pytest.raises(X.Interrupted, match="MemoryError"):
        _run(out, d, doc, ex)
    st = R4.read_lines(out / R4.STARTS)
    assert [s["k"] for s in st] == [1, 2]
    assert [r["key"][1] for r in st[1]["reconciled"]] == [tids[1]] and len(st[1]["orphans"]) == 1
    assert not (exp / f"{tids[4]}.json").exists()
    mid = _verdict(out, d, doc)
    assert mid["integrity_problems"] == [] and mid["aggregate"]["status"] == "INCOMPLETE"
    # review R2: the interrupted trial was begun (BEGUN.txt) and left no record: a failed solve in k/N (G-27 strict
    # default), reported separately; the never-begun trial is not counted while the run can still resume
    assert mid["trials"][tids[4]] == {"status": "NO_RECORD", "attempts": 1, "stage": "inverse_of_g4_draw"}
    assert mid["trials"][tids[5]] == {"status": "NOT_STARTED", "stage": "inverse_of_g4_draw"}
    a = mid["aggregate"]
    assert (a["k_success"], a["n_started"], a["n_with_record"]) == (2, 5, 4) and not a["run_ended"]
    assert a["no_record"] == [tids[4]] and a["never_started"] == [tids[5]] and tids[4] in a["failed_tids"]
    assert a["sub_labels"] == {"no_record": [tids[4]], "not_started": []}
    assert "solve_success" not in a and "per_op" not in a          # review IR-8: no rate while INCOMPLETE
    # start 3: completes the remaining two trials
    assert _run(out, d, doc, ex) == 2
    assert [s["k"] for s in R4.read_lines(out / R4.STARTS)] == [1, 2, 3]
    led = R4.read_lines(out / R4.LEDGER)
    assert sorted(x["tid"] for x in led) == sorted(tids) and sum(x["reconciled"] for x in led) == 1
    assert ex.calls.count(tids[4]) == 2 and ex.calls.count(tids[0]) == 1   # each other trial ran exactly once
    v = _verdict(out, d, doc)
    assert v["integrity_problems"] == [], v["integrity_problems"]
    pf = {t: v["trials"][t]["pass"] for t in tids}
    assert [t for t in tids if pf[t]] == tids[:2]                 # s28145, s28146 replayed: colour-solved
    assert v["trials"][tids[2]]["first_failed_op"] == {"index": 2, "op": "carry", "kind": "carry",
                                                       "reason": "ROBOT_COLLISION"}
    assert v["trials"][tids[3]]["reason_g4_table"] == "OTHER"     # harness exception (P-187 #8 a)
    assert v["trials"][tids[4]]["first_failed_op"]["index"] == 13  # s28149 replayed after the interruption
    assert v["trials"][tids[4]]["attempts"] == 2 and v["trials"][tids[0]]["attempts"] == 1
    agg = v["aggregate"]
    assert (agg["k_success"], agg["n_started"], agg["status"]) == (2, 6, "REPORTED")
    # records: G4-style metadata + g6 block as C5 expects
    r0 = json.loads((exp / f"{tids[0]}.json").read_text())
    assert r0["runner"] == X.RUNNER_NAME and r0["trial_id"] == tids[0] and r0["start_k"] == 1
    g = r0["g6"]
    assert g["schema"] == X.RECORD_BLOCK_SCHEMA and g["seed_guard"] == "dev" and g["solution"] == r0["moves"]
    assert g["retry_budget"] == {"config": 3, "record": 3} and g["over_per_solve_wall_cap"] is False
    # review IR-11: the execution order as lists, taken from the executor record's object order
    eo = g["execution_order"]
    assert eo["schema"] == "d49-g6-execution-order-v1" and eo["turn_logs"] == list(r0["turn_logs"])
    assert eo["phases"] == list(r0["phases"]) and eo["handoff_logs"] == list(r0["handoff_logs"])
    r3 = json.loads((exp / f"{tids[3]}.json").read_text())
    assert r3["harness_exception"] and r3["failure_reason"] == "OTHER" and r3["array_files"] == {}
    # C11: an array ledger of the run folder agrees with every record's array_files
    led2 = L.build_ledger(exp)
    cr = L.check_records(exp, led2)
    assert cr["ok"] and cr["arrays_checked"] == 10 and cr["records_without_arrays"] == [f"{tids[3]}.json"]
    # a further start finds nothing to do
    assert _run(out, d, doc, ex) == 0


def test_nothing_is_written_behind_a_torn_line(dev_fixture, tmp_path):
    """Found when G6 was joined with G4's freeze (2027-01-01): G4's reader now passes over a torn last line, and G6 wrote its next line behind it."""
    d, doc, src = dev_fixture
    out, ex = tmp_path / "results", F.FakeExecutor(src, state_dir=tmp_path)
    with pytest.raises(Killed):                                     # the 2nd record is there, its ledger line is not
        _run(out, d, doc, ex, stop_after=2, stop_point="after_link", kill=_kill)
    line = (out / R4.LEDGER).read_bytes()
    for name, tail in ((R4.LEDGER, line[:40]), (R4.LEDGER, line.rstrip()), (R4.STARTS, b'{"k": 2, "ti'), (X.GI.BEGUN, b'{"exp"')):       # line.rstrip(): whole, only its end is missing
        good = (out / name).read_bytes()
        (out / name).write_bytes(good + tail)
        before = {f: f.read_bytes() for f in out.rglob("*") if f.is_file()}
        with pytest.raises(X.Refusal, match=f"{name} does not end with a whole line|does not parse|not a JSON"):
            _run(out, d, doc, ex)
        assert {f: f.read_bytes() for f in out.rglob("*") if f.is_file()} == before, name
        (out / name).write_bytes(good)
    assert _run(out, d, doc, ex) == 4                               # without the torn line it goes on
    assert [p for p in _verdict(out, d, doc)["integrity_problems"] if "repeat attempt" not in p] == []      # the list was flown by another test of this file, too


def test_a_garbled_start_line_gives_an_invalid_verdict_and_no_refusal(dev_fixture, tmp_path):
    d, doc, src = dev_fixture
    out = tmp_path / "results"
    _run(out, d, doc, F.FakeExecutor(src, state_dir=tmp_path))
    with open(out / R4.STARTS, "ab") as f:
        f.write(b"not json\n")
    v = _verdict(out, d, doc)
    assert v["aggregate"]["status"] == "INVALID" and any("STARTS" in str(p) for p in v["integrity_problems"])


def test_void_start_fails_the_trial(dev_fixture, tmp_path):
    d, doc, src = dev_fixture
    one = {**doc, "trials": doc["trials"][:1]}
    ex = F.FakeExecutor(src, outcomes={doc["trials"][0]["tid"]: "void"})
    assert _run(tmp_path / "o", d, one, ex) == 1
    v = _verdict(tmp_path / "o", d, one)
    rec = json.loads((tmp_path / "o" / "G6fake" / f"{doc['trials'][0]['tid']}.json").read_text())
    assert rec["void_start"] is True and rec["failure_reason"] == "OTHER"
    assert v["aggregate"]["k_success"] == 0


def test_load_error_and_changed_plan_interrupt_without_record(dev_fixture, tmp_path):
    d, doc, src = dev_fixture
    one = {**doc, "trials": doc["trials"][:1]}
    tid = one["trials"][0]["tid"]
    ex = F.FakeExecutor(src, outcomes={tid: "load_error"})
    with pytest.raises(X.Interrupted, match="model load failed 3 times"):
        _run(tmp_path / "a", d, one, ex)
    assert ex.calls == [tid] * 3 and not (tmp_path / "a" / "G6fake" / f"{tid}.json").exists()
    # plan file changed after the trial list was checked: preflight refuses before the tour (load error)
    doc2, info = _load(d, one)
    plan = d / one["trials"][0]["plan"]
    keep = plan.read_bytes()
    try:
        plan.write_bytes(keep + b" ")
        ex2 = F.FakeExecutor(src)
        with pytest.raises(X.Interrupted, match="SHA-256 differs"):
            X.execute(tmp_path / "b", doc2, info, "c", ENV, "c", executor=ex2, code=CODE, log=lambda s: None,
                      in_process=True, check_git=False, mem_available=lambda: 10.0, load_retry_sleep_s=0.0)
        assert ex2.calls == []
    finally:
        plan.write_bytes(keep)
    # executor retry budget != config (C7): load error, no record
    ex3 = F.FakeExecutor(src, retry_max_tour=10)
    with pytest.raises(X.Interrupted, match="C7"):
        _run(tmp_path / "c", d, one, ex3)


# -------------------------------------------------------------------------------------------------- refusals
def test_resume_refusals(dev_fixture, tmp_path):
    d, doc, src = dev_fixture
    two = {**doc, "trials": doc["trials"][:2]}
    out = tmp_path / "r"
    ex = F.FakeExecutor(src)
    with pytest.raises(X.Interrupted):
        _run(out, d, two, ex, stop_after=1)
    changed = json.loads(json.dumps(two))
    changed["config"]["compute_cap_h"] = 99.0
    with pytest.raises(X.Refusal, match="config differ"):
        _run(out, d, changed, ex)
    doc2, info = _load(d, two)
    with pytest.raises(X.Refusal, match="D49 runner code differs"):
        X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=ex, code={"x": "1"}, log=lambda s: None,
                  in_process=True, check_git=False, mem_available=lambda: 10.0, find_workers=lambda o: [])
    with pytest.raises(X.Refusal, match="frozen paths"):
        _run(out, d, two, ex, tree_status=lambda: [" M experiments/D28_g4_planner/seq_tour.py"])
    with pytest.raises(X.Refusal, match="memory available"):
        _run(out, d, two, ex, mem_available=lambda: 1.0)
    rec = out / "G6fake" / f"{two['trials'][0]['tid']}.json"
    data = rec.read_bytes()
    os.chmod(rec, 0o644)
    rec.write_bytes(data.replace(b'"hold"', b'"hold" ', 1))
    with pytest.raises(X.Refusal, match="SHA-256 differs from the ledger"):
        _run(out, d, two, ex)
    rec.write_bytes(data)
    stray = out / "G6fake" / "stray.txt"
    stray.write_text("x")
    with pytest.raises(X.Refusal, match="INVALID"):
        _run(out, d, two, ex)
    stray.unlink()
    assert len(R4.read_lines(out / R4.STARTS)) == 1                # no refused start was counted
    for _ in range(X.MAX_STARTS - 1):                              # use up the starts with forced stops
        try:
            _run(out, d, two, F.FakeExecutor(src, outcomes={two["trials"][1]["tid"]: "interrupt"}))
        except X.Interrupted:
            pass
    with pytest.raises(X.Refusal, match="starts used"):
        _run(out, d, two, ex)


def test_trial_list_refusals(dev_fixture, tmp_path):
    d, doc, src = dev_fixture

    def bad(f):
        doc2 = json.loads(json.dumps(doc))
        f(doc2)
        with pytest.raises(X.Refusal) as e:
            X.load_g6_trials(doc2, base=d)
        return str(e.value)

    assert "C7" in bad(lambda x: x["config"].update(retry_max_tour=10))
    assert "seed_guard" in bad(lambda x: x["config"].update(seed_guard="anything"))
    assert "per_solve_wall_cap_h" in bad(lambda x: x["config"].pop("per_solve_wall_cap_h"))
    assert "not compiled" in bad(lambda x: x["trials"][0].update(plan=None, plan_sha256=None))
    assert "G6_FROZEN" in bad(lambda x: (x.update(mode="scored"), [t.update(scored=True) for t in x["trials"]]))
    assert "exp / tid" in bad(lambda x: x["trials"][0].update(tid="../x"))
    # seed guard 'dev' with seeds outside seq_tour.SEEDS_OK
    d2 = tmp_path / "og"
    doc_og, _ = F.d10_fixture_trials(d2, OUT_OF_GUARD, 100000, seed_guard="dev")
    with pytest.raises(X.Refusal, match="outside seq_tour.SEEDS_OK"):
        X.load_g6_trials(doc_og, base=d2)


# --------------------------------------------------------------------------------------------------- C6 guard
def test_runner_seeds_guard_path(tmp_path):
    d = tmp_path / "og"
    sel = {k: OUT_OF_GUARD[k] for k in ("s28145", "s28147")}
    doc, src = F.d10_fixture_trials(d, sel, 100000, seed_guard="runner_seeds")
    ex = F.FakeExecutor(src)
    assert X.SEED_GUARD_ENV not in os.environ
    assert _run(tmp_path / "o", d, doc, ex) == 2
    assert X.SEED_GUARD_ENV not in os.environ and X.G6_RUNNER_ENV not in os.environ     # restored
    v = _verdict(tmp_path / "o", d, doc)
    assert v["integrity_problems"] == []
    assert [v["trials"][t["tid"]]["pass"] for t in doc["trials"]] == [True, False]
    man = json.loads((tmp_path / "o" / R4.MANIFEST).read_text())
    assert man["gate"] == "G6" and man["seed_guard"]["mode"] == "runner_seeds"
    # the fake (as seq_tour.scored_tour) refuses scored seeds outside a runner worker, and the guard rejects a seed
    # that is neither in SEEDS_OK nor passed
    view = {"tid": doc["trials"][0]["tid"], "seed": doc["trials"][0]["seed"], "hold": "c1",
            "plan_path": str(d / doc["trials"][0]["plan"])}
    with pytest.raises(RuntimeError, match="runner worker"):
        F.FakeExecutor(src).run_tour(view, [view["seed"]])
    with pytest.raises(AssertionError):
        F.FakeExecutor(src).run_tour(view, None)


G4_BLOCK_PROBES = (28151, 28162, 28163, 28172, 28173, 28199)   # PR2, round 3 (28163-28172), G4 reserve (28173-28199)


def test_g4_reserved_seeds_refused_under_every_guard_mode():
    """G4 round-3 proposal rev 2 on P-208: G6 uses none of 28151-28199. seq_tour.SEEDS_OK admits them, so "dev" alone
    would accept 28163-28172; the reserved check runs under every mode, at load and at execute."""
    assert X.G4_RESERVED_SEEDS == (28151, 28199)
    assert any(lo <= 28151 and 28199 <= hi for lo, hi in X.SEEDS_OK_COPY)       # why "dev" alone does not refuse
    for mode in X.SEED_GUARDS + (None, "anything"):
        for s in G4_BLOCK_PROBES:
            cfg = F.base_config([s], seed_guard=mode)
            probs = X.g6_config_problems(cfg, [{"seed": s}])
            assert any("G4_RESERVED_SEEDS" in p and str(s) in p for p in probs), (mode, s, probs)
        for s in (28150, 28200):                                 # just outside: no reserved-seed problem
            probs = X.g6_config_problems(F.base_config([s], seed_guard=mode), [{"seed": s}])
            assert not any("G4_RESERVED_SEEDS" in p for p in probs), (mode, s, probs)
    assert X.g4_reserved_seed_problems([{"seed": True}, {"seed": "28163"}, "x", {"seed": 28100}]) == []


def test_g4_reserved_seeds_refused_end_to_end(tmp_path):
    """A one-trial fixture on each of 28163, 28172, 28173, 28199 (draw = the D10 draw 528145) is refused by
    load_g6_trials and by execute under both guard modes; the same fixture on 28145 (dev seed) loads."""
    for mode in X.SEED_GUARDS:
        for s in (28163, 28172, 28173, 28199):
            d = tmp_path / f"{mode}_{s}"
            doc, src = F.d10_fixture_trials(d, {"s28145": s}, 528145 - s, seed_guard=mode)
            with pytest.raises(X.Refusal, match="G4_RESERVED_SEEDS"):
                X.load_g6_trials(doc, base=d)
            assert X.g4_reserved_seed_problems(doc["trials"])
        ok_d = tmp_path / f"{mode}_ok"
        doc_ok, _ = F.d10_fixture_trials(ok_d, {"s28145": 28145}, 500000, seed_guard=mode)
        X.load_g6_trials(doc_ok, base=ok_d)
    # execute re-checks: a loaded document whose seed is changed afterwards is refused before any trial or file
    for mode in X.SEED_GUARDS:
        d = tmp_path / f"exec_{mode}"
        doc, src = F.d10_fixture_trials(d, {"s28145": 28145}, 500000, seed_guard=mode)
        doc2, info = X.load_g6_trials(doc, base=d)
        doc2["trials"][0]["seed"] = 28172
        out = tmp_path / f"o_exec_{mode}"
        with pytest.raises(X.Refusal, match="G4_RESERVED_SEEDS"):
            X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(src), code=CODE,
                      log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
                      find_workers=lambda o: [], load_retry_sleep_s=0.0)
        assert not (out / R4.MANIFEST).exists() and not (out / R4.LEDGER).exists()


# ------------------------------------------------------------------------------------------- compute and memory
def test_compute_cap_stops_before_the_next_trial(dev_fixture, tmp_path):
    d, doc, src = dev_fixture

    def heavy(j, executor):
        key, rec, arrays = X.run_job(j, executor)
        rec["wall_s"] = 50 * 3600.0
        return key, rec, arrays

    out = tmp_path / "cap"
    with pytest.raises(X.CapReached):
        _run(out, d, doc, F.FakeExecutor(src), job=heavy)
    assert len(R4.read_lines(out / R4.LEDGER)) == 2               # 50 h + 50 h; the third would exceed 100 h
    n = len(R4.read_lines(out / R4.STARTS))
    with pytest.raises(X.Refusal, match="above the cap"):
        _run(out, d, doc, F.FakeExecutor(src))
    assert len(R4.read_lines(out / R4.STARTS)) == n               # refused before a start is used


def test_memory_threshold_and_wait(dev_fixture, tmp_path):
    d, doc, src = dev_fixture
    doc2, info = _load(d, doc)
    e = info["estimates"][doc["trials"][0]["tid"]]
    cfg = {**doc["config"], "min_free_mem_gb": 1.0}
    alone = X.memory_threshold_gb(cfg, e, [])
    assert alone == pytest.approx(e["peak_rss_mib"]["d48_high"] / 1024 + 2.0, abs=1e-3)
    two = X.memory_threshold_gb(cfg, e, [e])
    assert two == pytest.approx(alone + (e["peak_rss_mib"]["d48_high"] - 513.0) / 1024, abs=1e-3)
    assert X.memory_threshold_gb(doc["config"], e, []) == 4.0      # the config value when it is higher
    # low memory before a trial: waits (MEMWAIT, polls) and records the wait; then too long: interruption
    one = {**doc, "trials": doc["trials"][:1]}
    seq = iter([10.0, 10.0, 3.0, 3.5, 10.0, 10.0, 10.0])          # start check, STARTS line, then three readings
    t = [0.0]
    _run(tmp_path / "m", d, one, F.FakeExecutor(src), mem_available=lambda: next(seq), sleep=lambda s: t.__setitem__(
        0, t[0] + s), clock=lambda: t[0], mem_poll_s=60.0)
    rec = json.loads((tmp_path / "m" / "G6fake" / f"{one['trials'][0]['tid']}.json").read_text())
    assert rec["mem_wait"]["threshold_gb"] == 4.0 and len(rec["mem_wait"]["polls"]) == 3
    t2 = [0.0]
    vals = iter([10.0] + [3.0] * 50)
    with pytest.raises(X.Interrupted, match="low memory"):
        _run(tmp_path / "m2", d, one, F.FakeExecutor(src), mem_available=lambda: next(vals),
             sleep=lambda s: t2.__setitem__(0, t2[0] + s), clock=lambda: t2[0], mem_poll_s=60.0, mem_wait_max_s=180.0)


# ------------------------------------------------------------------------------------------------- spawned pool
def test_spawned_pool_path(dev_fixture, tmp_path):
    """The real (spawn, one tour per process) pool path with two workers and the fake executor."""
    d, doc, src = dev_fixture
    sub = json.loads(json.dumps({**doc, "trials": doc["trials"][:3]}))
    sub["config"]["workers"] = 2
    assert _run(tmp_path / "p", d, sub, F.FakeExecutor(src), in_process=False) == 3
    v = _verdict(tmp_path / "p", d, sub)
    assert v["integrity_problems"] == [] and v["aggregate"]["k_success"] == 2
    recs = [json.loads((tmp_path / "p" / "G6fake" / f"{t['tid']}.json").read_text()) for t in sub["trials"]]
    assert all(isinstance(r["peak_rss_mb"], float) for r in recs)


# --------------------------------------------------------------------------------------------------------- CLI
def test_cli(dev_fixture, tmp_path, capsys):
    d, doc, src = dev_fixture
    tf = tmp_path / "trials.json"
    tf.write_text(json.dumps(doc), encoding="utf-8")
    base = ["--trials", str(tf), "--out", str(tmp_path / "o"), "--base", str(d)]
    assert X.main(["smoke", *base, "--dry-run"]) == X.EXIT_OK
    rep = json.loads(capsys.readouterr().out)
    assert rep["n_trials"] == 6 and rep["real_execution_enabled"] is False and rep["seed_guard"]["mode"] == "dev"
    assert X.main(["smoke", *base]) == X.EXIT_REFUSED
    assert "REAL_EXECUTION_ENABLED" in capsys.readouterr().err
    assert X.main(["scored", *base, "--dry-run"]) == X.EXIT_REFUSED
    # verdict CLI and the dry run's resume preview on a finished run folder
    _run(tmp_path / "o", d, doc, F.FakeExecutor(src))
    capsys.readouterr()
    # the CLI checks the real D49 code and git: the fixture manifest's fake code hashes and commit make it INVALID
    assert X.main(["verdict", "--out", str(tmp_path / "o"), "--trials", str(tf), "--base", str(d)]) == 4
    cli = json.loads(capsys.readouterr().out)
    assert cli["aggregate"]["status"] == "INVALID" and "solve_success" not in cli["aggregate"]
    assert any("D49 code differs from the manifest" in p for p in cli["integrity_problems"])
    assert X.main(["verdict", "--out", str(tmp_path / "o")]) == 4          # no registered list: INVALID
    assert any("no registered trial list" in p for p in json.loads(capsys.readouterr().out)["integrity_problems"])
    assert _verdict(tmp_path / "o", d, doc)["aggregate"]["k_success"] == 2
    assert X.main(["smoke", *base, "--dry-run"]) == X.EXIT_OK
    assert json.loads(capsys.readouterr().out)["resume_preview"]["to_run"] == []


# ------------------------------------------------------------------------- R2: trials that never leave a record
def test_no_record_trial_stays_in_n_after_the_start_cap(dev_fixture, tmp_path):
    """A trial that dies in every start (e.g. out of memory) is a failed solve in k/N once MAX_STARTS are used, not a
    trial that silently leaves the denominator (decision G-27, strict default NO_RECORD_RULE)."""
    d, doc, src = dev_fixture
    two = {**doc, "trials": doc["trials"][:2]}
    out = tmp_path / "cap6"
    bad = two["trials"][1]["tid"]
    reg = tmp_path / "attempts.jsonl"                     # own registry: the module fixture's base is shared (IR-2)
    for _ in range(X.MAX_STARTS):
        try:
            _run(out, d, two, F.FakeExecutor(src, outcomes={bad: "interrupt"}), attempt_registry=reg)
        except X.Interrupted:
            pass
    v = _verdict(out, d, two, attempt_registry=reg)
    a = v["aggregate"]
    assert v["integrity_problems"] == [] and a["run_ended"] and a["run_end_reason"] == "start_cap"
    assert (a["k_success"], a["n_started"], a["status"]) == (1, 2, "REPORTED")
    assert a["solve_success"]["point"] == 0.5 and a["reasons_g4_table"] == {"OTHER": 1}
    assert a["sub_labels"]["no_record"] == [bad] and v["trials"][bad] == {"status": "NO_RECORD", "attempts": 6, "stage": "inverse_of_g4_draw"}


def test_never_started_trials_count_once_the_run_is_stopped(dev_fixture, tmp_path):
    """After a compute-cap stop the never-begun trials are listed; once the operator states the stop they count as
    failures (NEVER_STARTED_AT_END_RULE strict default); before that the run is INCOMPLETE."""
    d, doc, src = dev_fixture

    def heavy(j, executor):
        key, rec, arrays = X.run_job(j, executor)
        rec["wall_s"] = 50 * 3600.0
        return key, rec, arrays
    out = tmp_path / "cap"
    reg = tmp_path / "attempts.jsonl"                     # own registry: the module fixture's base is shared (IR-2)
    with pytest.raises(X.CapReached):
        _run(out, d, doc, F.FakeExecutor(src), job=heavy, attempt_registry=reg)
    v = _verdict(out, d, doc, attempt_registry=reg)["aggregate"]
    assert (v["status"], v["n_started"], v["k_success"], len(v["never_started"])) == ("INCOMPLETE", 2, 2, 4)
    s = X.run_verdict(out, trials=doc, plan_root=d, code=CODE, git=lambda *a: "", run_stopped="compute_cap",
                      attempt_registry=reg)
    a = s["aggregate"]
    assert (a["status"], a["n_started"], a["k_success"], a["run_end_reason"]) == ("REPORTED", 6, 2, "compute_cap")
    assert a["sub_labels"]["not_started"] == v["never_started"] and len(a["failed_tids"]) == 4
    with pytest.raises(ValueError):
        X.run_verdict(out, trials=doc, plan_root=d, code=CODE, git=lambda *a: "", run_stopped="bored")


# ----------------------------------------------------------------------------------- R4: skipped-draw refusals
def test_runner_refuses_an_unlisted_or_unevidenced_skip(dev_fixture):
    d, doc, src = dev_fixture

    def bad(f):
        doc2 = json.loads(json.dumps(doc))
        f(doc2)
        with pytest.raises(X.Refusal) as e:
            X.load_g6_trials(doc2, base=d)
        return str(e.value)

    t0 = doc["trials"][0]
    assert "not a permitted skip reason" in bad(lambda x: x["skipped_draws"].append(
        {"seed": t0["seed"], "r": 0, "draw_seed": t0["draw_seed"], "reason": "looked_hard", "evidence": {}}))
    assert "compiled cleanly and passed the G6 gate" in bad(lambda x: x["skipped_draws"].append(
        {"seed": t0["seed"], "r": 0, "draw_seed": t0["draw_seed"], "reason": "compile_failure",
         "evidence": {"compile_summary": doc["compile_summaries"][0]["path"]}}))
    assert "compile_summaries must be a list" in bad(lambda x: x.pop("compile_summaries"))
    assert "did not compile cleanly in exactly one" in bad(lambda x: x.update(compile_summaries=[]))
