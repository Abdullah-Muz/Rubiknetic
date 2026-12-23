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


def scored(r, sha, **kw):
    """A registered list of one long solve that fits the result ``r``."""
    t = {"draw_rule": {"kind": "uniform_state"}, "hold": "c1", **kw.pop("trial", {})}
    return {"mode": "scored", "config": {**r["system"]["settings"], "go_result_sha256": sha, **kw}, "trials": [t]}


SHORT = {"draw_rule": {"kind": "random_moves", "length": 10}, "solution": "R U F R U F R U F R", "scramble": {"moves": "R U F R U F R U F R"}}


CODE: dict = {}


@pytest.fixture
def prep(case, monkeypatch):
    """Two preparation runs in one registry, made on request: run(i, ...) runs the list of trial i alone."""
    monkeypatch.setattr(PR, "run_failures", lambda out, doc: {})             # the replayed tours have no pose log
    monkeypatch.setattr(GO, "NEED", {"short": 2})
    monkeypatch.setattr(GO, "SHORT_TURNS", (1, 10))                         # the replayed tours have six turns
    monkeypatch.setattr(GO, "PLANNED", {})                                  # as if all planned code were built
    for n in ("exact_code", "code_now"):                                    # the real values, read once (150 files; slow on this disk)
        v = CODE[n] = CODE.get(n) or getattr(GO, n)()
        monkeypatch.setattr(GO, n, lambda v=v: dict(v) if isinstance(v, dict) else v)
    record = case.reg
    monkeypatch.setattr(GO, "registry_of_record", lambda: record)
    case.doc = json.loads(json.dumps(case.doc))
    for t in case.doc["trials"]:
        t["hold"] = "c1"
    monkeypatch.setattr(RULE, "PLANNED_SOLVES", 2)
    monkeypatch.setattr(RULE, "MIN_OPS", 30)
    full, docs = case.doc, {}

    def run(i, name=None, doc=None, **cfg):
        d = json.loads(json.dumps(doc or full))
        d["trials"] = [full["trials"][i]]
        d["config"].update(pose_log=True, **cfg)
        case.doc, case.out = d, case.tmp / (name or f"run{i}")
        docs[name or i] = d
        GO.announce(case.reg, d, "now")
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
    doc = scored(r, sha)
    assert GO.start_problems(doc, prep.reg) == []
    assert "names no result" in GO.start_problems(scored(r, None), prep.reg)[0]
    assert "not the one of the last" in GO.start_problems(scored(r, "0" * 64), prep.reg)[0]
    assert GO.start_problems({**doc, "mode": "smoke"}, prep.reg) == []
    path.write_text(path.read_text().replace('"failures": 0', '"failures": 1', 1))
    assert "altered" in GO.start_problems(doc, prep.reg)[0]
    path.unlink()
    assert "missing" in GO.start_problems(doc, prep.reg)[0]


def test_a_scored_start_compares_code_settings_hold_and_later_runs(prep, monkeypatch):
    a, b, c = good(prep)
    c = c if c is not None else ({0, 1, 2} - {a, b}).pop()
    prep.run_list(a), prep.run_list(b)
    r = prep.go()
    sha = GO.write(r, prep.reg, "now")[1]
    assert r["system"]["hold"] == "c1" and r["system"]["commits"] == ["c+smoke"] and r["system"]["settings"]["pose_log"] is True
    assert "settings differ" in GO.start_problems(scored(r, sha, retry_max_tour=10), prep.reg)[0]
    assert "hold" in GO.start_problems(scored(r, sha, trial={"hold": "straddle"}), prep.reg)[0]
    now = GO.code_now()
    assert {"experiments/D28_g4_planner/seq_tour.py", "src/rubiknetic/cube_physics/readout.py", "experiments/D18_two_arm_m7/two_arm.py",
            "experiments/D49_g6_offline/g6_go.py"} <= set(now) and set(r["system"]["code_compared"]) == set(now)
    assert "magnet files" in GO.start_problems({**scored(r, sha), "artifacts": {"table.npz": "2"}}, prep.reg)[0] if r["system"]["artifacts"] else True
    f = "experiments/D28_g4_planner/seq_tour.py"
    with monkeypatch.context() as m:
        m.setattr(GO, "code_now", lambda: {**now, f: "0" * 64})
        assert f in GO.start_problems(scored(r, sha), prep.reg)[0]
    text = "A = 1\nG6_FROZEN = False   # note\nB = 2\n"                    # the freeze switches are not a change of the code
    assert GO.comparable("x/g6_exec.py", text) == GO.comparable("x/g6_exec.py", text.replace("False", "True"))
    assert GO.comparable("x/g6_exec.py", text) == GO.comparable("x/g6_exec.py", "\"\"\"New words.\"\"\"\n# note\n" + text)
    assert GO.comparable("x/g6_exec.py", text) != GO.comparable("x/g6_exec.py", text.replace("B = 2", "B = 3"))
    assert GO.comparable("x/g6_runner.py", text) != GO.comparable("x/g6_runner.py", text.replace("False", "True"))
    prep.boom = {prep.tids[c]: [prep.error(MemoryError("ours"))]}            # a later run must be named, with its crash
    prep.run_list(c)
    (p,) = GO.start_problems(scored(r, sha), prep.reg)
    assert "after the decision" in p and "'of_our_own': 1" in p
    later = GO.preparation_runs(GI.read_registry(prep.reg))[-1]["attempt_id"]
    assert GO.start_problems(scored(r, sha, runs_after_go=[later]), prep.reg) == []


def test_every_switch_is_one_line_in_its_file():
    import re
    for f, names in GO.SWITCHES.items():
        text = (GO.HERE / f).read_text(encoding="utf-8")
        for n in names:
            assert len(re.findall(rf"^{n}\b[^\n]*=[^\n]*\n", text, flags=re.M)) == 1, (f, n)


def test_a_stop_is_final_and_blocks_long_solves_only(prep, monkeypatch):
    a, b, _ = good(prep)
    prep.run_list(a), prep.run_list(b)
    monkeypatch.setattr(RULE, "MIN_OPS", 10 ** 6)
    r = prep.go()
    assert r["decision"] == "stop" and "are needed" in r["reasons"][0]
    _, sha = GO.write(r, prep.reg, "now")
    assert "no long registered solves" in GO.start_problems(scored(r, sha), prep.reg)[0]
    assert GO.start_problems(scored(r, sha, trial=SHORT), prep.reg) == []
    for long in ({"draw_rule": {"kind": "random_moves", "length": 25}}, {"solution": "R U " * 6}, {"scramble": {"moves": "R U " * 6}},
                 {"draw_rule": {"kind": "random_moves"}}, {"draw_rule": {"kind": "inverse_of_g4_draw", "length": 6}}):
        assert "no long registered solves" in GO.start_problems(scored(r, sha, trial={**SHORT, **long}), prep.reg)[0], long
    monkeypatch.setattr(RULE, "MIN_OPS", 1)
    with pytest.raises(GO.Refused, match="final"):
        prep.go()


def test_the_length_is_read_from_the_turns(monkeypatch):
    long = {"ops": ["b_receive"] + ["turn:R"] * 20}
    label = {"draw_rule": {"kind": "random_moves", "length": 10}, "solution": "R U"}
    assert GO.length_class(label, long) == "long" and GO.length_class(label) == "between"
    assert [GO.length_class({}, {"ops": ["turn:U"] * n}) for n in (7, 8, 10, 11, 15, 16, 30, 31)] == [
        "between", "short", "short", "between", "between", "long", "long", "between"]
    assert GO.length_class({"draw_rule": {"kind": "uniform_state"}}) == "unknown"


# ---- sets: a repair starts a new one -------------------------------------------------------------------------------------------
class FakeGit:
    """Two commits; ``changed``: files whose function ``check`` differs between them; ``log``: the committed decision log."""
    TEXT = "\"\"\"doc\"\"\"\ndef check():\n    return 1\n\n\ndef other():\n    return 5\n"

    def __init__(self, changed=(), text=TEXT, dirty="", log=""):
        self.changed, self.text, self.dirty, self.log = set(changed), text, dirty, log

    def __call__(self, *a):
        if a[0] == "rev-parse":
            return "newhead"
        if a[0] == "status":
            return self.dirty
        if a[0] == "ls-tree":
            return a[-1]
        rev, f = a[1].split(":", 1)
        if f == "docs/DECISION_LOG.md":
            return self.log
        return self.text if rev != "newhead" or f not in self.changed else self.text.replace("1", "2")


def why(record, function="check", defect="the verdict misread a retry"):
    return {"defect": defect, "record": record, "function": function}


REPAIR = FakeGit(["experiments/D49_g6_offline/g6_verdict.py"])


def test_a_repair_starts_a_second_and_last_set_and_the_first_is_reported(prep, monkeypatch, capsys):
    a, b, c = good(prep)
    c = c if c is not None else ({0, 1, 2} - {a, b}).pop()
    prep.boom = {prep.tids[c]: [prep.error(MemoryError("ours"))]}
    prep.run_list(c)
    for git, text, match in ((FakeGit(), "a repair of the verdict code", "has not changed"), (REPAIR, "fix", "needs a sentence"),
                            (FakeGit(REPAIR.changed, dirty=" M x"), "a repair of the verdict code", "uncommitted"),
                            (FakeGit(["experiments/D49_g6_offline/g6_exec.py"], text="G6_FROZEN = 1\n"), "only a switch was flipped", "has not changed")):
        with pytest.raises(GO.Refused, match=match):
            GO.new_set(prep.reg, text, "now", git)
    for bad, match in ((why("s99999"), "not a solve of the set"), (why(prep.tids[c], "other"), "did not change"), (why(prep.tids[c], ""), "did not change")):
        with pytest.raises(GO.Refused, match=match):
            GO.new_set(prep.reg, bad["defect"], "now", REPAIR, repair=bad)
    x = GO.new_set(prep.reg, "the verdict misread a retry", "now", REPAIR, repair=why(prep.tids[c]))
    assert (x["set"], x["ends_set"], x["from_commit"], x["to_commit"]) == (2, "abandoned", "c", "newhead")
    assert x["files_changed"] == ["experiments/D49_g6_offline/g6_verdict.py"]
    del prep.docs[c]
    prep.run_list(a), prep.run_list(b)
    r = prep.go()                                              # the lists of the first set are not asked for any more
    (s,) = r["earlier_sets"]
    assert r["set"] == 2 and r["decision"] == "go" and s["ended_as"] == "abandoned" and s["crashes"]["of_our_own"] == 1
    assert s["repair"] == why(prep.tids[c]) and s["reason"] == "the verdict misread a retry" and s["commits"] == ["c", "newhead"] and s["records"] == 0
    GO.print_result(r)
    out = capsys.readouterr().out
    assert f"Shown by record {prep.tids[c]}. Changed function: check" in out and RULE.TWO_SETS_NOTE in out
    assert out.startswith("Earlier set 1: abandoned. Crashes: 1 of our own") and out.index("Earlier set 1") < out.index("Crashes in all") < out.index("\nDecision: ")
    _, sha = GO.write(r, prep.reg, "now")
    assert GO.start_problems(scored(r, sha), prep.reg) == []
    with pytest.raises(GO.Refused, match="recorded decision of the user"):
        GO.new_set(prep.reg, "another repair of the verdict", "now", REPAIR)
    log = FakeGit(REPAIR.changed, log="| P-300 | **G6: preparation set 3 approved** by the user |\n")
    assert GO.new_set(prep.reg, "another repair of the verdict", "now", log, decision="P-300")["decision_row"] == "P-300"


def test_after_a_stop_the_same_seeds_and_the_old_result_do_not_count(prep, monkeypatch):
    a, b, c = good(prep)
    prep.run_list(a), prep.run_list(b)
    with monkeypatch.context() as m:
        m.setattr(RULE, "MIN_OPS", 10 ** 6)
        old = prep.go()
    sha = GO.write(old, prep.reg, "now")[1]
    assert old["decision"] == "stop"
    row = "| P-300 | **G6: preparation set 2 approved** by the user after the result " + sha + " |\n"
    with pytest.raises(GO.Refused, match="has not changed"):       # a decision of the user does not replace the repair
        GO.new_set(prep.reg, "we would like another try", "now", FakeGit(log=row), decision="P-300")
    for log, pid, match in ((row, None, "recorded decision"), ("", "P-300", "does not say"), (row.replace(sha, ""), "P-300", "does not quote"),
                            (row.replace("set 2", "set 3"), "P-300", "does not say")):
        with pytest.raises(GO.Refused, match=match):
            GO.new_set(prep.reg, "the grasp check was repaired", "now", FakeGit(REPAIR.changed, log=log), decision=pid)
    x = GO.new_set(prep.reg, "the grasp check was repaired", "now", FakeGit(REPAIR.changed, log=row), decision="P-300")
    assert x["ends_set"] == "decided: stop"
    assert "last preparation set (set 2)" in GO.start_problems(scored(old, sha, trial=SHORT), prep.reg)[0]
    prep.docs.clear()
    prep.run_list(a, "a2", compute_cap_h=99.0), prep.run_list(b, "b2", compute_cap_h=99.0)
    with pytest.raises(GO.Refused, match="already used in an earlier set"):
        prep.go()


def test_an_earlier_set_with_records_is_counted_in_the_report(prep):
    a, b, _ = good(prep)
    out = prep.run_list(a)
    x = GO.new_set(prep.reg, "the verdict misread a retry", "now", REPAIR)
    s = GO.earlier_set(GO.sets(GI.read_registry(prep.reg))[0], x)
    assert (s["records"], s["solved"]) == (1, 1) and s["operations"] > 5 and s["records_not_readable"] == []
    f = out / "G6fake" / f"{prep.tids[a]}.json"
    f.chmod(0o644)
    f.write_text(f.read_text() + " ")
    assert len(GO.earlier_set(GO.sets(GI.read_registry(prep.reg))[0], x)["records_not_readable"]) == 1


def test_a_run_is_announced_committed_and_pushed_before_it_starts(prep, monkeypatch):
    a, b, _ = good(prep)
    prep.run_list(a)
    doc = prep.docs[a]
    assert GO.announced_problems(doc, prep.reg) == []
    with pytest.raises(GO.Refused, match="announced already"):
        GO.announce(prep.reg, doc, "now")
    other = json.loads(json.dumps(doc))
    other["trials"] = [prep.doc["trials"][0] if a else json.loads(json.dumps(doc["trials"][0]))]
    other["config"]["compute_cap_h"] = 98.0
    assert "not announced" in GO.announced_problems(other, prep.reg)[0]
    with monkeypatch.context() as m:                           # a repair inside a set is refused at the next announcement (review Y2)
        m.setattr(GO, "exact_code", lambda: "other")
        assert "has changed since" in GO.announced_problems(doc, prep.reg)[0]
        with pytest.raises(GO.Refused, match="start a new set"):
            GO.announce(prep.reg, other, "now")
    GO.announce(prep.reg, other, "now")
    prep.run_list(b)
    with pytest.raises(GO.Refused, match="never run"):
        prep.go()
    with pytest.raises(GO.Refused, match="in a sentence"):
        GO.withdraw(prep.reg, other, "typo", "now")
    GO.withdraw(prep.reg, other, "the list named a wrong cap", "now")
    GO.announce(prep.reg, other, "now")                        # a withdrawn list may be announced again
    assert GO.announced_problems(other, prep.reg) == []
    GO.withdraw(prep.reg, other, "the list named a wrong cap", "now")
    assert "not announced" in GO.announced_problems(other, prep.reg)[0]
    with pytest.raises(GO.Refused, match="cannot be withdrawn"):
        GO.withdraw(prep.reg, doc, "we did not like it", "now")
    r = prep.go()
    assert r["decision"] == "go" and [w["reason"] for w in r["withdrawn"]] == ["the list named a wrong cap"] * 2


def test_code_changed_between_the_announcement_and_the_start_has_a_way_out(prep, monkeypatch):
    doc = json.loads(json.dumps(prep.doc))
    GO.announce(prep.reg, doc, "now")
    monkeypatch.setattr(GO, "exact_code", lambda: "new")
    assert "has changed since" in GO.announced_problems(doc, prep.reg)[0]
    GO.withdraw(prep.reg, doc, "a comment was corrected", "now")
    GO.announce(prep.reg, doc, "now")
    assert GO.announced_problems(doc, prep.reg) == []


def test_damaged_files_end_an_undecided_set_only_by_a_decision_of_the_user(prep, monkeypatch):
    a, _, _ = good(prep)
    out = prep.run_list(a)
    later = json.loads(json.dumps(prep.doc))
    later["config"]["compute_cap_h"] = 98.0
    GO.announce(prep.reg, later, "now")
    (out / "MANIFEST.json").unlink()
    row = FakeGit(log="| P-300 | **G6: preparation set 2 approved** by the user: disk error |\n")
    with pytest.raises(GO.Refused, match="cannot be read from its manifest"):
        GO.new_set(prep.reg, "the disk lost the manifest", "now", FakeGit())
    x = GO.new_set(prep.reg, "the disk lost the manifest", "now", row, decision="P-300", repair=why(prep.tids[a], ""))
    assert (x["set"], x["files_changed"], x["decision_row"]) == (2, [], "P-300")
    assert "earlier set" in GO.announced_problems(later, prep.reg)[0]
    GO.withdraw(prep.reg, later, "the set has ended", "now"), GO.announce(prep.reg, later, "now")
    assert GO.announced_problems(later, prep.reg) == []


def test_a_run_without_an_announcement_is_not_counted(prep, monkeypatch):
    a, b, _ = good(prep)
    prep.run_list(a)
    with monkeypatch.context() as m:
        m.setattr(GO, "announce", lambda *x: None)
        prep.run_list(b)
    with pytest.raises(GO.Refused, match="without an announcement"):
        prep.go()


def test_the_first_set_waits_for_all_planned_code(prep, monkeypatch):
    doc = json.loads(json.dumps(prep.doc))
    monkeypatch.setattr(GO, "PLANNED", {"one": True, "two": False})
    with pytest.raises(GO.Refused, match="two"):
        GO.announce(prep.reg, doc, "now")
    monkeypatch.setattr(GO, "PLANNED", {"one": True, "two": True})
    assert GO.announce(prep.reg, doc, "now")["kind"] == GO.ANNOUNCE


def test_the_camera_code_gets_one_set_of_its_own_after_a_go(prep):
    a, b, _ = good(prep)
    prep.run_list(a), prep.run_list(b)
    with pytest.raises(GO.Refused, match="after a 'go'"):
        GO.new_set(prep.reg, "", "now", REPAIR, camera=True)
    old = prep.go()
    sha = GO.write(old, prep.reg, "now")[1]
    x = GO.new_set(prep.reg, "", "now", REPAIR, camera=True)
    assert x["camera"] and x["set"] == 2 and "last preparation set" in GO.start_problems(scored(old, sha), prep.reg)[0]    # needs its own go
    ss = GO.sets(GI.read_registry(prep.reg))
    assert sum(not s["camera"] for s in ss) == 1               # a repair is still possible without a decision of the user


def test_the_history_of_the_one_registry_cannot_be_hidden(tmp_path):
    import subprocess
    top, server = tmp_path / "repo", tmp_path / "server.git"
    subprocess.run(["git", "init", "-q", "--bare", str(server)], check=True)
    top.mkdir()

    def git(*a):
        return subprocess.run(["git", "-C", str(top), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True,
                              text=True).stdout.rstrip("\n")
    git("init", "-q", "-b", "work"), git("remote", "add", "origin", str(server)), git("commit", "-qm", "0", "--allow-empty")
    reg = top / "results/reg.jsonl"
    assert GO.history_problems(reg, git) == []                 # nothing yet: the first announcement is possible
    reg.parent.mkdir()
    reg.write_text("one\n")
    assert "not committed" in GO.history_problems(reg, git, False)[0]
    git("add", "-A"), git("commit", "-qm", "1")
    assert GO.history_problems(reg, git, False) == [] and "push before" in GO.history_problems(reg, git)[0]
    git("push", "-q", "origin", "work")
    assert GO.history_problems(reg, git) == []
    reg.write_text("one\ntwo\n")
    git("commit", "-qam", "2"), git("push", "-q", "origin", "work")
    for text in ("one\n", "new\n", "", "one\ntwo!\n"):             # shortened, new, empty, edited; then committed as well
        reg.write_text(text)
        assert any("not the beginning" in p for p in GO.history_problems(reg, git, False)), text
        git("commit", "-qam", "hide it", "--allow-empty")
        assert any("not the beginning" in p for p in GO.history_problems(reg, git, False)), text
    reg.unlink()
    assert GO.history_problems(reg, git, False)
    assert "cannot be read" in GO.history_problems(reg, lambda *a: 1 / 0)[0]


def test_only_the_registry_of_the_repository_counts(prep, tmp_path):
    assert GO.not_of_record(prep.reg) == [] and "not the registry of record" in GO.not_of_record(tmp_path / "other.jsonl")[0]
    src = (Path(GO.HERE).parent / "D53_g6_s1_tools/real_start.py").read_text(encoding="utf-8")
    assert src.count("registry_gate(cli_execute_kw(a, execute_kw), prep_kw.get(\"executor\") is None, doc)") == 1
    assert "g6_go.announced_problems(doc, reg)" in src and "g6_go.history_problems(\n            reg, _git_default(C.REPO))" in src
    assert "add_argument(\"--attempt-registry\"" not in (Path(GO.HERE) / "g6_go.py").read_text(encoding="utf-8")


# ---- a crash of the re-run ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("crashes,final", [(1, False), (2, True), ("own", True)])
def test_a_rerun_is_started_again_once_after_an_outside_crash_else_not_reproduced(case, crashes, final):
    assert case.run() == 3
    kw = dict(executor=T.F.FakeExecutor(case.src), base=case.d, env=T.ENV, head="c", k=1, code=T.CODE, log=lambda s: None, in_process=True,
              check_git=False, mem_available=lambda: 10.0, find_workers=lambda o: [], job=case.job, attempt_registry=case.reg,
              sleep=lambda s: case.t.__setitem__(0, case.t[0] + s), clock=lambda: case.t[0])
    first, rr = case.out, case.tmp / "rr"
    case.out = rr
    acts = [case.error(MemoryError("ours"))] if crashes == "own" else [case.outside(i + 1) for i in range(crashes)]
    case.boom = {t: list(acts) for t in case.tids}
    for _ in acts:
        with pytest.raises(X.Interrupted):
            T.RR.run_rerun(first, case.doc, rr, **kw)
    if not final:
        T.RR.run_rerun(first, case.doc, rr, **kw)
    case.out = first
    v = case.verdict(rerun_out=rr)
    assert v["combined_status"] == "REPORTED" and T.passed(v), v["rerun"]
    if final:
        assert v["rerun_status"] == "NOT_REPRODUCED" and v["rerun_statement"].startswith("R10: NOT REPRODUCED, final")
        assert X.UNRESOLVED_R10 not in v["unresolved"] and [u for u in v["unresolved"] if u.startswith("R10: NOT REPRODUCED")]
        case.out = case.tmp / "rr2"                             # a further re-run in another folder voids the run (G-30)
        T.RR.run_rerun(first, case.doc, case.out, **kw)
        case.out = first
        assert case.verdict(rerun_out=case.tmp / "rr2")["combined_status"] == "INVALID"
    else:
        assert v["rerun_status"] == "REPRODUCED"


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
    assert r["crash_statement"].startswith("Crashes in all preparation runs of set 1: 1 of our own")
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
    assert GO.NEED == {"short": 6, "long": 1} and sum(GO.NEED.values()) == RULE.PLANNED_SOLVES == 7
    assert (GO.SHORT_TURNS, GO.LONG_TURNS, GO.HOLD, GO.MAX_SETS) == ((8, 10), (16, 30), "c1", 2) and X.RN.DECLARED_HOLD == GO.HOLD
    ok = {"record": True, "ops": 57, "failed_ops": 0, "solved": True, "not_outside": False}
    assert RULE.decide([ok] * 7)["go"] and not RULE.decide([ok] * 6)["go"]
    crash = {"record": False, "ops": 0, "failed_ops": 0, "solved": False, "not_outside": True}
    limit = RULE.allowed_failures(7 * 57)
    assert RULE.decide([ok] * 7 + [crash] * limit)["go"] and not RULE.decide([ok] * 7 + [crash] * (limit + 1))["go"]


def test_the_stated_chances_are_the_computed_ones():
    one = max(RULE.pass_probability([50] * 6 + [99], 0.04, e) for e in (0.0, 0.5, 1.0))
    assert round(100 * one) == 4 and round(100 * (1 - (1 - one) ** 2)) == 8 and round(100 * (1 - (1 - 0.082) ** 2)) == 16
    assert "up to 4 %" in RULE.TWO_SETS_NOTE and "about 8 %" in RULE.TWO_SETS_NOTE


def test_a_scored_start_and_its_verdict_ask_for_the_result(case):
    doc = json.loads(json.dumps(case.doc))
    doc["mode"] = "scored"
    assert any("names no result" in p for p in GO.start_problems(doc, case.reg))
    assert any("not the registry of record" in p for p in GO.start_problems(doc, case.reg))
    src = {f: (Path(GO.HERE) / f).read_text(encoding="utf-8") for f in ("g6_exec.py", "g6_integrity.py")}
    assert "go_start_problems(doc, attempt_registry, info, arts)" in src["g6_exec.py"] and "g6_go.start_problems(" in src["g6_integrity.py"]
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
