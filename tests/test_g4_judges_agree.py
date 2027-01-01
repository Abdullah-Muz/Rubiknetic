"""The second judge (tools/verify_g4.py) follows the registered text where it used to differ from the verdict:
a program error (§7.3) and a void start (§7.2) are failing records, not a broken run; a turn that ended outside §5.2's
limits has failed (§5.5); a missed detection fails S1; still incomplete after the last start is NOT PASSED (§7.3).
Synthetic runs through run.py's own writer; no simulation."""
import copy
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tests"), str(REPO / "tools")]
import test_g4_verdict as T  # noqa: E402
import verify_g4 as V4  # noqa: E402

C, R = T.C, T.R
FAULTS = REPO / "experiments" / "D28_g4_planner" / "seq_dev" / "faultpilot"


def _executor(what, seed):
    base = T.make_exec()

    class E(base):
        @classmethod
        def run_tour(cls, trial, scored_seeds):
            cls.started = True
            if trial["seed"] == seed and what == "exception":
                raise ValueError("made up")
            rec, arr = base.run_tour(trial, scored_seeds)
            if trial["seed"] == seed and what == "void":
                rec["void"] = True
                rec["t0"] = {**rec["t0"], "void_reasons": ["made up"]}
                for k in ("phases", "turn_logs", "handoff_logs", "online_decisions", "A7d_log", "ops_completed", "safe_stop"):
                    rec.pop(k, None)
                return rec, {}
            return rec, arr
    return E


def _run(tmp_path, what, seed, mode="scored"):
    ops = [o.split(":")[0] for o in T.H.clean_record(1, "c1")["ops"]]
    fop = next(i for i in range(ops.index("turn") + 1, len(ops)) if ops[i] == "b_receive")
    faults = [(None, None), (None, None), ("TF1", fop), ("TF2", fop)]
    exps = ["G4-1", "G4-1", "G4-2", "G4-3"] if mode == "scored" else ["D3F"] * 4
    root, raw, out = T._run(tmp_path, n=4, mode=mode, executor=_executor(what, seed), exps=exps, faults=faults)
    tf = tmp_path / "trials.json"
    tf.write_text(json.dumps(raw))
    return root, out, tf


def _change(out, tid, fn_rec=None, fn_line=None):
    """Change a record and its ledger line together (integrity of the pair still holds)."""
    p = next(out.glob(f"*/{tid}.json"))
    rec = json.loads(p.read_text())
    if fn_rec:
        fn_rec(rec)
        p.write_text(json.dumps(rec))
    lines = [json.loads(x) for x in (out / "LEDGER.txt").read_text().splitlines()]
    for x in lines:
        if x["tid"] == tid:
            x["sha256"] = V4.sha256_file(p)
            if fn_line:
                fn_line(x)
    (out / "LEDGER.txt").write_text("".join(json.dumps(x) + "\n" for x in lines))


@pytest.mark.parametrize("mode", ["scored", "smoke"])
@pytest.mark.parametrize("what", ["exception", "void"])
@pytest.mark.parametrize("seed", [1, 3])                                # a clean and a fault tour
def test_program_error_and_void_start_fail_the_tour_not_the_run(tmp_path, mode, what, seed):
    root, out, tf = _run(tmp_path, what, seed, mode)
    run = V4.check_run(root, out, tf, False)
    assert run["invalid"] == []
    t = run["manifest"]["trials"][seed - 1]
    j = V4.judge_record(run["records"][t["tid"]], t, mode, V4.load_trace_fn(out, t["exp"], t["tid"]))
    assert not j["pass"] and ("5.1 harness" if what == "exception" else "5.1 pre-t0") in j["ids"]


@pytest.mark.parametrize("seed", [1, 3])                                # a clean and a fault tour
def test_a_program_error_leaves_the_run_not_passed_in_both_judges(tmp_path, seed):
    """Until this patch the verdict called the scored run INVALID if the error hit a fault tour (no fault field to compare with
    the registered block), and NOT PASSED if it hit a clean one."""
    root, out, tf = _run(tmp_path, "exception", seed)
    man = json.loads((out / "MANIFEST.json").read_text())
    blocks = {t["tid"]: C.FAULT_BLOCK.get(t.get("fault"), "G4-1") for t in man["trials"]}
    entries = [{"id": t["tid"], "record": json.loads((out / t["exp"] / f"{t['tid']}.json").read_text()), "block": blocks[t["tid"]]} for t in man["trials"]]
    res = C.aggregate(entries)
    bad = man["trials"][seed - 1]["tid"]
    assert res["status"] == "NOT PASSED" and bad in res["failed"] and any("5.1 harness" in f for f in res["failed"][bad])
    assert res["records"][bad]["block"] == blocks[bad]                                                   # counted where it is registered
    for change in ({"fault": None}, {"harness_exception": ""}, {"harness_exception": None}):              # nothing else profits from it
        e2 = copy.deepcopy(entries)
        rec = next(x for x in e2 if x["id"] == bad)["record"]
        rec.update(change)
        assert (C.aggregate(e2)["status"] == "INVALID") is (blocks[bad] != "G4-1"), change


def test_what_a_crashed_or_void_record_does_carry_is_still_checked(tmp_path):
    root, out, tf = _run(tmp_path, "exception", 3)
    tid = V4.check_run(root, out, tf, False)["manifest"]["trials"][2]["tid"]
    good = {p: p.read_bytes() for p in (next(out.glob(f"*/{tid}.json")), out / "LEDGER.txt")}

    def cause(fn_rec=None, fn_line=None):
        _change(out, tid, fn_rec, fn_line)
        inv = V4.check_run(root, out, tf, False)["invalid"]
        for p, b in good.items():
            p.write_bytes(b)
        return " | ".join(inv)
    assert "record fault" in cause(lambda r: r.update(fault=None))                          # registered as TF1
    assert "record moves" in cause(lambda r: r.update(moves=["U"]))
    assert "does not name the manifest plan" in cause(lambda r: r.update(plan="other.json"))
    assert "record seed" in cause(lambda r: r.update(seed=99))
    assert "plan_sha256" in cause(lambda r: r.update(plan_sha256="0" * 64))
    assert "start_head" in cause(lambda r: r.update(start_head="0" * 40))
    assert "trace array missing" in cause(None, lambda x: x.update(arrays={"trace": "0" * 64}))
    assert "array missing" in cause(lambda r: r.pop("array_files")) and "array missing" in cause(lambda r: r.update(array_files=None))
    for empty in ("", None, False, 1):                                                      # no error text, no exception
        assert "record fault" in cause(lambda r, e=empty: r.update(harness_exception=e)), empty
    assert cause() == ""


def test_a_normal_or_only_half_void_record_still_needs_its_arrays(tmp_path):
    root, out, tf = _run(tmp_path, None, 0)
    t = V4.check_run(root, out, tf, False)["manifest"]["trials"][0]
    for name in ("trace", "signals"):
        (out / t["exp"] / f"{t['tid']}.{name}.npz").unlink(missing_ok=True)
    for fn in (lambda r: r.update(array_files={}), lambda r: r.update(void=True), lambda r: r.update(void=False, void_start=True)):
        _change(out, t["tid"], fn, lambda x: x.update(arrays={}))
        assert "array missing" in " | ".join(V4.check_run(root, out, tf, False)["invalid"])


def _tour(name):
    rec = json.loads((FAULTS / name).read_text())
    rec.setdefault("missed_detections", [])
    return rec


def _s1(rec):
    """(S1 fails in the verdict's criteria, S1 fails in the second judge)"""
    a = any(s["signal"] == 1 and s["status"] != "PASS" for s in C.fault_signals(rec)[0])
    return a, "5.5 S1" in V4.judge_record(rec, None, "smoke")["ids"]


@pytest.mark.parametrize("name", ["tour_28139_c1_TF3.json", "tour_28141_c1_TF4.json"])
@pytest.mark.parametrize("move, err, drift, failed_turn", [
    (None, 0.0, 0.0, True), ("asked", 0.5, 0.1, False), ("asked", 2.0, 1.0, False), ("asked", -2.01, 0.1, True), ("asked", 0.5, 1.01, True)])
def test_what_counts_as_a_failed_turn_is_the_same_in_both_judges(name, move, err, drift, failed_turn):
    rec = _tour(name)
    op = rec["fault"]["op"]
    tag = next(t for i, t, _ in V4.turn_ops(V4.op_list(rec)) if i == op)
    m = rec["turn_logs"][tag]["move"]
    m.update(observed_move=next(c for i, _, c in V4.turn_ops(V4.op_list(rec)) if i == op) if move else None, turn_error_deg=err, nontarget_drift_deg=drift)
    assert _s1(rec) == (not failed_turn, not failed_turn)


@pytest.mark.parametrize("name", ["tour_28139_c1_TF3.json", "tour_28141_c1_TF4.json"])
@pytest.mark.parametrize("key", ["turn_error_deg", "nontarget_drift_deg"])
@pytest.mark.parametrize("value", ["gone", None, float("nan"), "3.0", True])
def test_a_missing_value_does_not_show_a_failed_turn(name, key, value):
    """Missing is never a pass (§5.1): S1 fails in both judges."""
    rec = _tour(name)
    op = rec["fault"]["op"]
    tag, asked = next((t, c) for i, t, c in V4.turn_ops(V4.op_list(rec)) if i == op)
    m = rec["turn_logs"][tag]["move"]
    m.update(observed_move=asked, turn_error_deg=0.5, nontarget_drift_deg=0.1)
    if value == "gone":
        del m[key]
    else:
        m[key] = value
    assert _s1(rec) == (True, True)


@pytest.mark.parametrize("name", sorted(p.name for p in FAULTS.glob("tour_*_TF*.json")))
def test_a_missed_detection_fails_s1_in_both_judges(name):
    rec = _tour(name)
    a, b = _s1(rec)
    assert a == b
    rec = copy.deepcopy(rec)
    rec["missed_detections"] = [{"k": 1, "op": 0, "turn": "t0", "ok_oracle": True, "failed": ["ok_core_rot"]}]
    assert _s1(rec) == (True, True)


def test_a_release_whose_parting_was_never_seen_fails_in_both_judges():
    """The check of a release begins when arm A's fingers have parted. If that was never seen it decided nothing: until this patch
    the verdict let it pass, the second judge did not. Seen in all 83 releases of round 4 and in every release of D45."""
    import test_g4_round4 as R4
    rec = json.loads((REPO / "experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28173.json").read_text())
    man = json.loads((REPO / "experiments/E9_scored_g4/pilot_r4/run/results/MANIFEST.json").read_text())
    t = next(x for x in man["trials"] if x["tid"] == "s28173")
    aim = R4.CHECK.expected_of_file(REPO / t["plan"])

    def both(r):
        a = C.evaluate_record(r, draw_seed=t["draw_seed"], expected_moves=t["sequence"], aim_angles=aim, exp="PR4")
        return a["pass"], V4.judge_record(r, t, "smoke", None, V4.aim_of_trial(REPO, t))["pass"]
    assert both(rec) == (True, True)
    new = {"k": rec["A7d_log"][2]["k"], "result": None}
    old, rec["A7d_log"][2] = rec["A7d_log"][2], new
    for h in rec["handoff_logs"].values():
        if h.get("A7d"):
            h["A7d"] = [new if x == old else x for x in h["A7d"]]
    assert both(rec) == (False, False)


@pytest.mark.parametrize("starts, status", [(5, "INCOMPLETE"), (6, "NOT PASSED")])
def test_incomplete_after_the_last_start_is_not_passed(tmp_path, capsys, starts, status):
    root, out, tf = _run(tmp_path, None, 0)
    t = json.loads((out / "MANIFEST.json").read_text())["trials"][-1]
    for p in (out / t["exp"]).glob(f"{t['tid']}.*"):
        p.unlink()
    lines = [x for x in (out / "LEDGER.txt").read_text().splitlines() if json.loads(x)["tid"] != t["tid"]]
    (out / "LEDGER.txt").write_text("".join(x + "\n" for x in lines))
    real = V4.check_run

    def with_starts(*a, **k):
        r = real(*a, **k)
        r["invalid"], r["kill_resume"]["starts"] = [], starts
        r["records"] = {k_: v for k_, v in r["records"].items()}
        return r
    judged = V4.judge_record
    V4.check_run, V4.judge_record = with_starts, lambda *a, **k: {**judged(*a, **k), "pass": True}
    try:
        V4.main(["--repo", str(root), "--results", str(out), "--trials", str(tf), "--skip-git-check"])
    finally:
        V4.check_run, V4.judge_record = real, judged
        sys.modules["verify_g1"].clear_write_guard()
    assert f"re-judged status: {status}" in capsys.readouterr().out
