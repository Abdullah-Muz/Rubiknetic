"""D52 item 2: the scored runner with the FAKE executor (no render, no simulation): refusals, manifest, ledger and
hash chains, BEGUN lines, kill-resume at every stop point, _interrupted/, memory gate, compute cap, void records."""
from __future__ import annotations

import json

import pytest

import d52_testkit as K
from fake_executor import FakeExecutor
from rubiknetic.g5_scoring import attempts as A
from rubiknetic.g5_scoring import placeholders as P
from rubiknetic.g5_scoring import runio as IO
from rubiknetic.g5_scoring import runner as R
from rubiknetic.g5_scoring import trials as T


def _paths(tmp_path):
    return tmp_path / "run", tmp_path / "reg" / "G5_RUN_ATTEMPTS.jsonl"


def test_full_run_writes_manifest_records_ledger_and_chains(tmp_path):
    doc, out, reg, n = K.fresh_run(tmp_path, FakeExecutor())
    assert n == 12
    man = json.loads((out / IO.MANIFEST).read_bytes())
    assert man["registered_list_sha256"] == doc["registered_list_sha256"] and man["gate"] == "G5"
    assert man["code"] == K.FIXED_CODE and man["executor"]["name"] == "fake_executor_v1"
    assert man["status"].startswith("DRAFT; NOT IN FORCE")
    for name in (IO.STARTS, IO.BEGUN, IO.LEDGER):
        assert IO.chain_problems(out / name, (out / IO.MANIFEST).read_bytes()) == []
    starts = IO.read_lines(out / IO.STARTS)
    assert len(starts) == 1 and starts[0]["attempt_id"] and starts[0]["registry_anchor"]["seq"] == 1
    assert len(IO.read_lines(out / IO.BEGUN)) == 12 and len(IO.read_lines(out / IO.LEDGER)) == 12
    assert IO.ledger_problems(out, doc["trials"]) == []
    rec = json.loads(IO.record_path(out, doc["trials"][0]).read_bytes())
    assert rec["schema"] == R.RECORD_SCHEMA and rec["start"] == 1 and rec["void"] is False
    assert rec["array_files"]["images"]["sha256"] == IO.sha(IO.array_path(out, doc["trials"][0], "images").read_bytes())
    assert all(rec[f] == doc["trials"][0][f] for f in T.TRIAL_FIELDS)
    assert A.attempt_problems(reg, doc["registered_list_sha256"], out, starts)[0] == []


def test_refuses_undeclared_attempt(tmp_path):
    out, reg = _paths(tmp_path)
    with pytest.raises(R.Refusal, match="undeclared attempt"):
        K.run(out, K.small_doc(), FakeExecutor(), reg)
    assert not out.exists()


def test_refuses_declaration_of_another_folder_or_list(tmp_path):
    out, reg = _paths(tmp_path)
    doc = K.small_doc()
    K.declare(reg, doc, tmp_path / "other")
    with pytest.raises(R.Refusal, match="undeclared attempt"):
        K.run(out, doc, FakeExecutor(), reg)


@pytest.mark.parametrize("over,msg", [
    ({"tree_status_fn": lambda: [" M src/rubiknetic/perception/estimator.py"]}, "dirty tree"),
    ({"mem_available": lambda: 1.0}, "min_free_mem_gb"),
    ({"mem_available": lambda: None}, "cannot be read"),
    ({"pin_sha256": "f" * 64}, "given pin"),
])
def test_refusals_before_any_start(tmp_path, over, msg):
    out, reg = _paths(tmp_path)
    doc = K.small_doc()
    K.declare(reg, doc, out)
    with pytest.raises(R.Refusal, match=msg):
        K.run(out, doc, FakeExecutor(), reg, **over)
    assert not out.exists()


def test_refuses_edited_list_and_scored_list(tmp_path, monkeypatch):
    out, reg = _paths(tmp_path)
    doc = K.small_doc()
    K.declare(reg, doc, out)
    bad = json.loads(json.dumps(doc))
    bad["trials"][0]["condition"] = "bright"
    with pytest.raises(R.Refusal, match="fails verification"):
        K.run(out, bad, FakeExecutor(), reg)
    monkeypatch.setattr(T, "verify_list", lambda d: [])
    sc = dict(doc, mode="scored")
    with pytest.raises(R.Refusal, match="G5_FROZEN"):
        K.run(out, sc, FakeExecutor(), reg)


def test_refuses_nonempty_folder_without_manifest(tmp_path):
    out, reg = _paths(tmp_path)
    doc = K.small_doc()
    K.declare(reg, doc, out)
    out.mkdir(parents=True)
    (out / "x.txt").write_text("x")
    with pytest.raises(R.Refusal, match="not empty"):
        K.run(out, doc, FakeExecutor(), reg)


def test_scored_declaration_only_once_smoke_repeat_flagged(tmp_path):
    reg = tmp_path / "reg.jsonl"
    A.declare_attempt(reg, "a" * 64, "scored", "S2", tmp_path / "r1", "t")
    with pytest.raises(ValueError, match="no best-of"):
        A.declare_attempt(reg, "a" * 64, "scored", "S2", tmp_path / "r2", "t")
    with pytest.raises(ValueError, match="already declared"):
        A.declare_attempt(reg, "b" * 64, "smoke", "S2", tmp_path / "r1", "t")
    doc = K.small_doc()
    K.declare(reg, doc, tmp_path / "s1")
    K.run(tmp_path / "s1", doc, FakeExecutor(), reg)
    K.declare(reg, doc, tmp_path / "s2")
    K.run(tmp_path / "s2", doc, FakeExecutor(), reg)
    starts = IO.read_lines(tmp_path / "s2" / IO.STARTS)
    probs, info = A.attempt_problems(reg, doc["registered_list_sha256"], tmp_path / "s2", starts)
    assert any("repeat attempt 2 of 2" in p for p in probs) and info["count"] == 2


@pytest.mark.parametrize("stop_point", IO.STOP_POINTS)
def test_kill_at_every_stop_point_then_resume_completes_cleanly(tmp_path, stop_point):
    out, reg = _paths(tmp_path)
    doc = K.small_doc()
    K.declare(reg, doc, out)
    with pytest.raises(K.Kill):
        K.run(out, doc, FakeExecutor(), reg, stop_after=4, stop_point=stop_point, kill=K.kill)
    ex = FakeExecutor()
    n = K.run(out, doc, ex, reg)
    starts = IO.read_lines(out / IO.STARTS)
    assert len(starts) == 2
    linked = stop_point in ("after_link", "after_ledger")
    assert n == (8 if linked else 9)
    if stop_point == "after_link":
        assert starts[1]["reconciled"][0]["tid"] == doc["trials"][3]["tid"]
    moved = [o["moved_to"] for o in starts[1]["orphans"]]
    if stop_point in ("after_array_tmp", "after_array_link", "after_tmp", "after_link"):
        assert moved and all(m.startswith("_interrupted/k2__") for m in moved)
        assert all((out / m).exists() for m in moved)
    assert IO.foreign_files(out, doc["trials"], starts) == []
    assert IO.ledger_problems(out, doc["trials"]) == []
    for name in (IO.STARTS, IO.BEGUN, IO.LEDGER):
        assert IO.chain_problems(out / name, (out / IO.MANIFEST).read_bytes()) == []
    v = K.verdict(out, doc, reg)
    assert v["integrity_problems"] == [] and v["status"] == "REPORTED"
    if not linked:
        assert v["trials"][doc["trials"][3]["tid"]]["begun_count"] == 2


def test_oserror_interrupts_without_record_and_resume_reruns(tmp_path):
    out, reg = _paths(tmp_path)
    doc = K.small_doc()
    K.declare(reg, doc, out)
    tid = doc["trials"][2]["tid"]
    with pytest.raises(R.Interrupted, match="no record"):
        K.run(out, doc, FakeExecutor({tid: "oserror"}), reg)
    assert not IO.record_path(out, doc["trials"][2]).exists()
    with pytest.raises(R.Interrupted):
        K.run(out, doc, FakeExecutor({tid: "memoryerror"}), reg)
    ex = FakeExecutor()
    assert K.run(out, doc, ex, reg) == 10 and ex.calls[0] == tid
    assert len(IO.read_lines(out / IO.STARTS)) == 3


def test_harness_exception_and_missing_observation_give_void_records(tmp_path):
    doc = K.small_doc()
    a, b = doc["trials"][0]["tid"], doc["trials"][1]["tid"]
    doc, out, reg, n = K.fresh_run(tmp_path, FakeExecutor({a: "raise", b: "no_observation"}), doc)
    assert n == 12
    ra = json.loads(IO.record_path(out, doc["trials"][0]).read_bytes())
    rb = json.loads(IO.record_path(out, doc["trials"][1]).read_bytes())
    assert ra["void"] and ra["void_reason"].startswith("harness_exception: ValueError")
    assert rb["void"] and rb["void_reason"] == "executor returned no observation"
    assert ra["array_files"] == {} and "observation" not in ra


def test_memory_gate_waits_then_continues_or_interrupts(tmp_path):
    out, reg = _paths(tmp_path)
    doc = K.small_doc()
    K.declare(reg, doc, out)
    seq = iter([10.0, 10.0, 2.0, 3.0, 10.0] + [10.0] * 100)
    t = [0.0]
    K.run(out, doc, FakeExecutor(), reg, mem_available=lambda: next(seq),
          sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0], mem_poll_s=60.0)
    recs = [json.loads(IO.record_path(out, x).read_bytes()) for x in doc["trials"]]
    waited = [r for r in recs if r["mem_wait"]]
    assert len(waited) == 1 and len(waited[0]["mem_wait"]["polls"]) == 3
    out2 = tmp_path / "run2"
    K.declare(reg, doc, out2)
    seq2 = iter([10.0, 10.0] + [1.0] * 1000)
    t2 = [0.0]
    with pytest.raises(R.Interrupted, match="low memory"):
        K.run(out2, doc, FakeExecutor(), reg, mem_available=lambda: next(seq2),
              sleep=lambda s: t2.__setitem__(0, t2[0] + s), clock=lambda: t2[0], mem_wait_max_s=300.0)
    assert not any(IO.record_path(out2, x).exists() for x in doc["trials"])
    assert len(IO.read_lines(out2 / IO.BEGUN)) == 0


def test_compute_cap_stops_before_the_next_trial(tmp_path, monkeypatch):
    out, reg = _paths(tmp_path)
    cfg = dict(T.default_config("smoke"), compute_cap_h=1e-9)
    doc, probs, _ = T.build_list("S2", dict(K.SMOKE_BLOCK, source="smoke_unregistered"), K.SMALL_CELLS, "smoke", cfg,
                                 T.VISUAL_STREAM_S2)
    assert doc, probs
    K.declare(reg, doc, out)
    with pytest.raises(R.CapReached):
        K.run(out, doc, FakeExecutor(), reg)
    assert len(IO.read_lines(out / IO.LEDGER)) == 1
    with pytest.raises(R.Refusal, match="compute cap"):
        K.run(out, doc, FakeExecutor(), reg)


def test_resume_refusals(tmp_path):
    doc = K.small_doc()
    tid0 = doc["trials"][0]["tid"]
    out, reg = _paths(tmp_path)
    K.declare(reg, doc, out)
    with pytest.raises(R.Interrupted):
        K.run(out, doc, FakeExecutor(), reg, stop_after=3)
    rp = IO.record_path(out, doc["trials"][0])
    orig = rp.read_bytes()
    rp.write_bytes(orig.replace(b'"void": false', b'"void": true'))
    with pytest.raises(R.Refusal, match="differs from the ledger"):
        K.run(out, doc, FakeExecutor(), reg)
    rp.write_bytes(orig)
    (out / "notes.txt").write_text("x")
    with pytest.raises(R.Refusal, match="INVALID: notes.txt"):
        K.run(out, doc, FakeExecutor(), reg)
    (out / "notes.txt").unlink()
    with pytest.raises(R.Refusal, match="code SHA-256s differ"):
        K.run(out, doc, FakeExecutor(), reg, code={"x.py": "1" * 64})
    with pytest.raises(R.Refusal, match="environment field numpy"):
        K.run(out, doc, FakeExecutor(), reg, env=dict(K.FIXED_ENV, numpy="other"))
    b = (out / IO.BEGUN).read_bytes().splitlines(keepends=True)
    (out / IO.BEGUN).write_bytes(b"".join(b[1:]))
    with pytest.raises(R.Refusal, match="BEGUN.txt line 1: hash chain"):
        K.run(out, doc, FakeExecutor(), reg)
    (out / IO.BEGUN).write_bytes(b"".join(b))
    assert K.run(out, doc, FakeExecutor(), reg) == 9
    assert tid0 in IO.read_lines(out / IO.STARTS)[1]["present"]


def test_registry_rewrite_after_first_start_refuses_resume(tmp_path):
    doc = K.small_doc()
    out, reg = _paths(tmp_path)
    other = K.small_doc(cells={"bright": {"n": 2, "conditions": {"bright": 1}, "bump": False}})
    K.declare(reg, other, tmp_path / "other")
    K.declare(reg, doc, out)
    with pytest.raises(R.Interrupted):
        K.run(out, doc, FakeExecutor(), reg, stop_after=2)
    lines = reg.read_bytes().splitlines(keepends=True)
    reg.write_bytes(lines[1].replace(b'"seq": 2', b'"seq": 1'))      # drop line 1, keep the declaration
    with pytest.raises(R.Refusal):
        K.run(out, doc, FakeExecutor(), reg)


def test_max_starts_refused(tmp_path):
    doc = K.small_doc()
    out, reg = _paths(tmp_path)
    K.declare(reg, doc, out)
    for _ in range(P.MAX_STARTS):
        with pytest.raises(R.Interrupted):
            K.run(out, doc, FakeExecutor(), reg, stop_after=1)
    with pytest.raises(R.Refusal, match="starts used"):
        K.run(out, doc, FakeExecutor(), reg)
    assert len(IO.read_lines(out / IO.STARTS)) == P.MAX_STARTS


def test_real_executor_is_disabled_and_loads_no_mujoco():
    import sys
    from rubiknetic.g5_scoring import real_executor as RX
    assert RX.REAL_EXECUTION_ENABLED is False
    ex = RX.RealRenderEstimateExecutor()
    d = ex.describe()
    assert d["never_run"] is True and d["name"] == RX.NAME
    with pytest.raises(RuntimeError, match="never run"):
        ex.run_trial(K.small_doc()["trials"][0], T.default_config("smoke"))
    assert "mujoco" not in sys.modules


def test_cli_declare_run_and_real_refusal(tmp_path, capsys):
    import run_g5_scored as CLI
    import build_trials as BT
    f = tmp_path / "trials.json"
    assert BT.main(["--stage", "S2", "--mode", "smoke", "--block", "990000", "990049", "--out", str(f), "--cells",
                    json.dumps(K.SMALL_CELLS)]) == 0
    assert BT.main(["--stage", "S2", "--mode", "smoke", "--block", "990000", "990049", "--out", str(f)]) == 2
    assert BT.main(["--stage", "S2", "--mode", "scored", "--out", str(tmp_path / "x.json")]) == 2
    out, reg = tmp_path / "run", tmp_path / "reg.jsonl"
    base = ["--trials", str(f), "--out", str(out), "--registry", str(reg)]
    kw = K.run_kw()
    assert CLI.main(["run", *base], **kw) == 2                   # undeclared
    assert CLI.main(["declare", *base]) == 0
    assert CLI.main(["declare", *base]) == 2                     # declared twice
    assert CLI.main(["run", *base, "--executor", "real"], **kw) == 2   # real executor disabled
    assert CLI.main(["dry-run", "--trials", str(f)]) == 0
    assert CLI.main(["run", *base, "--fake-script", json.dumps({"S2-0003": "oserror"})], **kw) == 3
    assert CLI.main(["run", *base], **kw) == 0
    capsys.readouterr()
