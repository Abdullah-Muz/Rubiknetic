"""The program that applies the go rule to the preparation records, the start that needs its result, and the crash counts at the head of
every report. MuJoCo blocked; the FAKE executor replays D10 records; no process is crashed. The end-to-end tests use two solves of six
turns, so the planned numbers are lowered there; the real numbers are tested on ``g6_go_rule.decide``."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_exec as X  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_go_rule as RULE  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_interruptions as IN  # noqa: E402
import g6_pose_rescore as PR  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_interruptions import case, fixture_list  # noqa: E402,F401  (fixtures)

KW = dict(code=T.CODE, git=lambda *a: "")
STAGE = "inverse_of_g4_draw"


@pytest.fixture
def prep(case, monkeypatch):
    """Two preparation runs in one registry, made on request: run(i, ...) runs the list of trial i alone."""
    monkeypatch.setattr(PR, "run_failures", lambda out, doc: {})             # the replayed tours have no pose log
    monkeypatch.setattr(GO, "NEED", {STAGE: 2})
    monkeypatch.setattr(RULE, "PLANNED_SOLVES", 2)
    monkeypatch.setattr(RULE, "MIN_OPS", 30)
    full, docs = case.doc, {}

    def run(i, name=None, doc=None, **cfg):
        d = json.loads(json.dumps(doc or full))
        d["trials"] = [full["trials"][i]]
        d["config"].update(pose_log=True, **cfg)
        case.doc, case.out = d, case.tmp / (name or f"run{i}")
        docs[name or i] = d
        while True:
            try:
                case.run()
                return case.out
            except X.Interrupted:
                if json.loads(sorted(IN.folder(case.out).glob("*.json"))[-1].read_text())["decision"] == "failed":
                    return case.out
    case.run_list, case.docs = run, docs
    case.go = lambda *names: GO.evaluate([docs[n] for n in (names or docs)], case.reg, case.d, **KW)
    return case


def good(case):
    """The trial numbers of the two replayed tours that pass."""
    case.out, reg, case.reg = case.tmp / "ref", case.reg, case.tmp / "ref.jsonl"
    case.run()
    v = case.verdict()
    case.reg = reg
    p = [i for i, t in enumerate(case.tids) if v["primary"]["trials"][t]["pass"]]
    assert len(p) >= 2
    bad = [i for i in range(3) if i not in p]
    return p[0], p[1], bad[0] if bad else None


def test_go_with_all_records_and_a_result_that_binds(prep, capsys):
    a, b, _ = good(prep)
    prep.run_list(a), prep.run_list(b)
    r = prep.go()
    assert r["decision"] == "go" and r["failures"] == 0 and r["operations"] == sum(s["ops"] for s in r["solves"]) >= 30
    assert r["crashes"] == {"of_our_own": 0, "outside": 0, "unproven": 0} and len(r["solves"]) == 2
    path, sha = GO.write(r, prep.reg, "now")
    line = GI.read_registry(prep.reg)[-1]
    assert (line["kind"], line["result_sha256"], line["decision"]) == (GO.KIND, sha, "go") and GI.registry_problems(prep.reg) == []
    with pytest.raises(GO.Refused, match="final"):
        prep.go()
    doc = {"mode": "scored", "config": {"interruption_rule": "v3.1", "go_result_sha256": sha},
           "trials": [{"draw_rule": {"kind": "uniform_state"}}]}
    assert GO.start_problems(doc, prep.reg) == []
    assert "names no result" in GO.start_problems({**doc, "config": {"interruption_rule": "v3.1"}}, prep.reg)[0]
    assert "not exactly the one" in GO.start_problems({**doc, "config": {**doc["config"], "go_result_sha256": "0" * 64}}, prep.reg)[0]
    assert GO.start_problems({**doc, "mode": "smoke"}, prep.reg) == []
    path.write_text(path.read_text().replace('"failures": 0', '"failures": 1', 1))
    assert "altered" in GO.start_problems(doc, prep.reg)[0]
    path.unlink()
    assert "missing" in GO.start_problems(doc, prep.reg)[0]


def test_a_stop_is_final_and_blocks_long_solves_only(prep, monkeypatch):
    a, b, _ = good(prep)
    prep.run_list(a), prep.run_list(b)
    monkeypatch.setattr(RULE, "MIN_OPS", 10 ** 6)
    r = prep.go()
    assert r["decision"] == "stop" and "are needed" in r["reasons"][0]
    _, sha = GO.write(r, prep.reg, "now")
    doc = {"mode": "scored", "config": {"interruption_rule": "v3.1", "go_result_sha256": sha},
           "trials": [{"draw_rule": {"kind": "uniform_state"}}]}
    assert "no long registered solves" in GO.start_problems(doc, prep.reg)[0]
    assert GO.start_problems({**doc, "trials": [{"draw_rule": {"kind": "random_moves"}}]}, prep.reg) == []
    monkeypatch.setattr(RULE, "MIN_OPS", 1)
    with pytest.raises(GO.Refused, match="final"):
        prep.go()


def test_a_missing_record_is_no_decision(prep):
    a, b, _ = good(prep)
    prep.run_list(a)
    with pytest.raises(GO.Refused, match="not yet"):
        prep.go()


def test_a_run_cannot_be_left_out(prep):
    """Three runs, the first ended by a crash of our own. Only the two clean lists are given."""
    a, b, c = good(prep)
    c = c if c is not None else ({0, 1, 2} - {a, b}).pop()
    prep.boom = {prep.tids[c]: [prep.error(MemoryError("ours"))]}
    prep.run_list(c), prep.run_list(a), prep.run_list(b)
    with pytest.raises(GO.Refused, match="nothing may be left out"):
        prep.go(a, b)
    r = prep.go()
    assert r["crashes"]["of_our_own"] == 1 and r["failures"] == 1 and r["solves_without_record"] == 1
    assert r["crash_statement"].startswith("Crashes in all preparation runs: 1 of our own")
    assert r["allowed_failures"] == RULE.allowed_failures(r["operations"])


def test_a_hidden_crash_makes_the_run_unusable(prep):
    a, b, _ = good(prep)
    prep.boom = {prep.tids[a]: [prep.outside()]}
    out = prep.run_list(a)
    prep.run_list(b)
    r = prep.go()
    assert r["crashes"] == {"of_our_own": 0, "outside": 1, "unproven": 0} and r["decision"] == "go"
    next(IN.folder(out).glob("*.json")).unlink()
    with pytest.raises(GO.Refused, match="records not opened|INVALID"):
        prep.go()


def relabel(rec):
    rec["turn_logs"][next(iter(rec["turn_logs"]))]["move"]["core_rot_deg"] = 0.1


@pytest.mark.parametrize("what", ["record edited", "record edited with its ledger", "record removed", "registry line removed"])
def test_a_relabelled_or_missing_record_is_refused(prep, what):
    import hashlib
    a, b, _ = good(prep)
    out = prep.run_list(a)
    prep.run_list(b)
    f = out / "G6fake" / f"{prep.tids[a]}.json"
    if what == "registry line removed":
        x = prep.reg.read_bytes().splitlines(keepends=True)
        prep.reg.write_bytes(b"".join(x[:3] + x[4:]))
    elif what == "record removed":
        f.unlink()
    else:
        rec, old = json.loads(f.read_text()), f.read_bytes()
        relabel(rec)
        f.chmod(0o644)
        f.write_text(json.dumps(rec, indent=1))
        if "ledger" in what:
            led = out / X.R4.LEDGER
            led.write_text(led.read_text().replace(hashlib.sha256(old).hexdigest(), hashlib.sha256(f.read_bytes()).hexdigest()))
    with pytest.raises(GO.Refused, match="INVALID|attempt registry|records not opened"):
        prep.go()


def test_repeated_extra_and_foreign_solves_are_refused(prep):
    a, b, c = good(prep)
    prep.run_list(a), prep.run_list(b)
    with pytest.raises(GO.Refused, match="given twice"):
        GO.evaluate([prep.docs[a]] * 2, prep.reg, prep.d, **KW)
    foreign = json.loads(json.dumps(prep.docs[a]))
    foreign["config"]["compute_cap_h"] = 99.0
    with pytest.raises(GO.Refused, match="belongs to no registered"):
        GO.evaluate([prep.docs[a], prep.docs[b], foreign], prep.reg, prep.d, **KW)
    prep.run_list(a, "again", compute_cap_h=99.0)               # another list with the same seed
    with pytest.raises(GO.Refused, match="same seed appears twice"):
        prep.go()


def test_no_solve_can_be_added_after_the_planned_number(prep):
    a, b, c = good(prep)
    c = c if c is not None else ({0, 1, 2} - {a, b}).pop()
    for i in (a, b, c):
        prep.run_list(i)
    with pytest.raises(GO.Refused, match="more records than planned"):
        prep.go()


def test_a_list_without_the_rule_is_refused(prep):
    a, b, _ = good(prep)
    prep.run_list(a), prep.run_list(b, interruption_rule=None)
    with pytest.raises(GO.Refused, match="interruption rule"):
        prep.go()


def test_the_real_numbers():
    assert GO.NEED == {"random_moves": 6, "uniform_state": 1} and sum(GO.NEED.values()) == RULE.PLANNED_SOLVES == 7
    ok = {"record": True, "ops": 57, "failed_ops": 0, "solved": True, "own_crash": False}
    assert RULE.decide([ok] * 7)["go"] and not RULE.decide([ok] * 6)["go"]
    crash = {"record": False, "ops": 0, "failed_ops": 0, "solved": False, "own_crash": True}
    limit = RULE.allowed_failures(7 * 57)
    assert RULE.decide([ok] * 7 + [crash] * limit)["go"] and not RULE.decide([ok] * 7 + [crash] * (limit + 1))["go"]


def test_a_scored_start_and_its_verdict_ask_for_the_result(case):
    doc = json.loads(json.dumps(case.doc))
    doc["mode"] = "scored"
    assert "names no result" in GO.start_problems(doc, case.reg)[0]
    src = {f: (Path(GO.HERE) / f).read_text(encoding="utf-8") for f in ("g6_exec.py", "g6_integrity.py")}
    assert "go_start_problems(doc, attempt_registry, info)" in src["g6_exec.py"] and "g6_go.start_problems(" in src["g6_integrity.py"]
    assert {"experiments/D49_g6_offline/g6_go.py", "experiments/D49_g6_offline/g6_go_rule.py"} <= set(GI.PIN_WHEN_PRESENT)
    assert X.missing_rule_items({"mode": "scored", "config": {"pose_log": True, "interruption_rule": "v3.1"}})[0].count("go_result_sha256")


def test_every_report_begins_with_the_crashes(case, capsys):
    a, b = case.tids[:2]
    case.boom = {a: [case.outside(1)], b: [case.error(MemoryError("ours"))]}
    for _ in range(2):
        with pytest.raises(X.Interrupted):
            case.run()
    case.run()
    v = case.verdict()
    assert next(iter(v)) == "crashes" == next(iter(v["primary"]))
    c = v["crashes"]
    assert (c["of_our_own"], c["outside"], c["unproven"]) == (1, 1, 0) and v["combined_status"] == "REPORTED"
    assert c["statement"].startswith("Crashes: 1 of our own, 1 from outside, 0 unproven, in 3 registered solves.")
    r = X.run_verdict(case.out, case.doc, case.d, code=T.CODE, git=lambda *a: "", attempt_registry=case.reg, keep=True)
    texts = [Path(p).read_text() for p in r["kept"] if str(p).endswith(".md")]
    assert texts and all(t.startswith("Crashes: 1 of our own") for t in texts)


def test_a_program_exception_with_a_record_counts_as_our_own_crash():
    recs = {("e", "t"): {"harness_exception": "Traceback"}, ("e", "u"): {}}
    c = X.crash_report(None, recs, 5)
    assert (c["of_our_own"], c["with_a_record"], c["flag_for_review"]) == (1, 1, False) and "not recorded" in c["statement"]
