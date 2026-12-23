"""Last closure check of g6_go.py (09ed5730): the reviewer's own cases, not part of the suite. MuJoCo blocked, FAKE executor, no process is
crashed; git is a small made-up repository with a made-up server. A strict expected failure states the behaviour asked for; FACT tests record what
the program does. See REVIEW_V31_CODE.md, last section."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import shutil  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g6_go as GO  # noqa: E402
import g6_go_rule as RULE  # noqa: E402
import g6_integrity as GI  # noqa: E402
import test_d49_go as TG  # noqa: E402
from test_d49_go import prep  # noqa: E402,F401
from test_d49_interruptions import case, fixture_list  # noqa: E402,F401


class Repo:
    """A repository with a server; only the registry and its heads file are committed."""

    def __init__(self, top, files):
        self.top, self.files, self.server = Path(top), files, Path(top) / "server.git"
        subprocess.run(["git", "init", "-q", "--bare", str(self.server)], check=True)
        self("init", "-q", "-b", "work"), self("remote", "add", "origin", str(self.server))
        self("commit", "-qm", "0", "--allow-empty"), self("push", "-q", "origin", "work")

    def __call__(self, *a):
        return subprocess.run(["git", "-C", str(self.top), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True,
                              text=True).stdout.rstrip("\n")

    def push(self):
        for f in self.files:
            if f.exists():
                self("add", str(f))
        self("commit", "-qm", "registry", "--allow-empty"), self("push", "-q", "origin", "work")


@pytest.fixture
def pushed(prep, monkeypatch):
    """As the rules ask: before each announcement and each start everything is committed and pushed; the gate of the real start is asked."""
    p = prep
    a, b, c = TG.good(p)
    c = c if c is not None else ({0, 1, 2} - {a, b}).pop()
    g = p.git = Repo(p.tmp, [p.reg, GI.heads_path(p.reg)])
    real = GO.announce

    def announce(reg, doc, time):
        g.push()
        assert GO.history_problems(reg, g) == []
        x = real(reg, doc, time)
        assert GO.history_problems(reg, g)                       # announced, not yet pushed: no start
        g.push()
        assert GO.announced_problems(doc, reg) + GO.history_problems(reg, g) == []
        return x
    monkeypatch.setattr(GO, "announce", announce)
    p.abc = a, b, c
    return p


# ---- the honest planned order ----------------------------------------------------------------------------------------------
def test_FACT_the_planned_order_passes_without_the_second_set(pushed):
    a, b, _c = pushed.abc
    pushed.run_list(a), pushed.run_list(b)
    r = pushed.go()
    sha = GO.write(r, pushed.reg, "now")[1]
    pushed.git.push()
    assert r["decision"] == "go" and r["set"] == 1 and GO.start_problems(TG.scored(r, sha), pushed.reg) == []
    assert GO.history_problems(pushed.reg, pushed.git) == []
    text = (GO.HERE / "g6_exec.py").read_text(encoding="utf-8")
    flip = text.replace("G6_FROZEN = False", "G6_FROZEN = True", 1).replace("RESUME_ENABLED = False", "RESUME_ENABLED = True", 1)
    assert flip != text and GO.comparable("g6_exec.py", flip) == GO.comparable("g6_exec.py", text)


def test_P1_a_switch_can_be_turned_on_after_the_first_machine_checks(prep, monkeypatch):
    """Draft §10: step 2 = first machine runs, THEN RESUME_ENABLED, step 3 = review, step 4 = the preparation set."""
    a, b, c = TG.good(prep)
    c = c if c is not None else ({0, 1, 2} - {a, b}).pop()
    prep.run_list(c)
    monkeypatch.setattr(GO, "exact_code", lambda: "RESUME_ENABLED turned on")
    try:
        prep.run_list(a)
    except GO.Refused:
        GO.new_set(prep.reg, "the resume switch was turned on", "now", TG.FakeGit())      # and this is refused too


def test_P1_the_first_machine_checks_are_not_counted_as_preparation_solves(prep):
    """Rewritten 2026-12-23 by the reviewer: the first version never said which run was the machine check, so refusing it was right."""
    a, b, c = TG.good(prep)
    c = c if c is not None else ({0, 1, 2} - {a, b}).pop()
    prep.run_list(c, check=True)
    del prep.docs[c]
    prep.run_list(a), prep.run_list(b)
    r = prep.go()
    assert r["decision"] == "go" and r["solves_begun"] == 2 and r["announced"][0]["machine_check"]


def test_P2_FACT_edits_still_planned_after_the_go_change_the_compared_code():
    """v2 §2.1 (more files on the pinned list at the freeze) and the status of the registered seeds."""
    files = GO.solve_files()
    for f, old, new in (("experiments/D49_g6_offline/g6_integrity.py", '"g6_rerun.py"))', '"g6_rerun.py", "g6_compile.py"))'),
                        ("experiments/D49_g6_offline/seed_audit.py", '"seed", "reserved"', '"seed", "approved-unused"')):
        text = (GI.REPO / f).read_text(encoding="utf-8")
        assert f in files and old in text and GO.comparable(f, text) != GO.comparable(f, text.replace(old, new, 1))


# ---- can a bad set be hidden, or a second try be had for free? ------------------------------------------------------------------
def test_H1_a_bad_run_is_taken_back_and_its_list_called_a_typo(pushed):
    a, b, c = pushed.abc
    pushed.boom = {pushed.tids[c]: [pushed.error(MemoryError("ours"))]}
    out = pushed.run_list(c)
    assert GO.history_problems(pushed.reg, pushed.git)           # the run's lines are not committed ...
    pushed.git("checkout", "--", *map(str, pushed.git.files))    # ... and are thrown away
    shutil.rmtree(out)
    GO.withdraw(pushed.reg, pushed.docs.pop(c), "the list named a wrong seed", "now")
    pushed.run_list(a), pushed.run_list(b)
    r = pushed.go()
    assert r["decision"] == "stop" or r["failures"] >= 1 or r["crashes"]["of_our_own"] == 1


def test_H2_a_complete_bad_set_left_undecided_needs_the_user_too(prep, monkeypatch):
    a, b, _ = TG.good(prep)
    prep.run_list(a), prep.run_list(b)
    monkeypatch.setattr(RULE, "MIN_OPS", 10 ** 6)
    assert prep.go()["decision"] == "stop"                      # looked at, not written
    with pytest.raises(GO.Refused, match="decision of the user"):
        GO.new_set(prep.reg, "the verdict misread a retry", "now", TG.REPAIR, repair=TG.why(prep.tids[a]))


def test_FACT_a_comment_buys_nothing_an_empty_statement_does_and_is_named(prep):
    class Edit(TG.FakeGit):
        def __init__(self, new):
            super().__init__()
            self.new = new

        def __call__(self, *a):
            out = super().__call__(*a)
            return self.new(out) if a[0] == "show" and a[1].startswith("newhead:") else out
    a, _b, _ = TG.good(prep)
    prep.run_list(a)
    for same in (lambda t: "# x\n" + t, lambda t: t.replace('"""doc"""', '"""other"""'), lambda t: t.replace("return 1", "return 1  # y")):
        with pytest.raises(GO.Refused, match="has not changed"):
            GO.new_set(prep.reg, "a repair of the verdict", "now", Edit(same), repair=TG.why(prep.tids[a]))
    x = GO.new_set(prep.reg, "a repair of the verdict", "now", Edit(lambda t: t.replace("    return 1", "    pass\n    return 1")),
                   repair=TG.why(prep.tids[a]))
    assert x["repair"]["function"] == "check" and x["files_changed"]


def test_a_row_that_ends_in_refused_is_no_approval():
    """Rewritten 2026-12-23 by the reviewer: it recorded the defect, now repaired."""
    row = "| P-300 | **G6: preparation set 2 approved** asked; the user said no | **REFUSED** |\n"
    for log in (row, TG.yes(2, status="REFUSED")):
        with pytest.raises(GO.Refused, match="recorded decision of the user"):
            GO.decision_row(TG.FakeGit(log=log), "P-300", 2, None)


# ---- honest slips ---------------------------------------------------------------------------------------------------------------
def test_S1_a_damaged_registry_committed_by_mistake_has_a_way_back(tmp_path):
    reg = tmp_path / "reg.jsonl"
    g = Repo(tmp_path, [reg])
    reg.write_text("one\ntwo\n"), g.push()
    assert GO.history_problems(reg, g) == []
    reg.write_text("one\n<<<<<<< merge\ntwo\n"), g.push()          # the slip
    reg.write_text("one\ntwo\n"), g.push()                       # put right, committed, pushed
    assert GO.history_problems(reg, g) == []


def test_S2_FACT_a_failed_push_and_a_server_that_is_ahead_stop_the_start_and_can_be_repaired(tmp_path):
    reg = tmp_path / "reg.jsonl"
    g = Repo(tmp_path, [reg])
    reg.write_text("one\n"), g.push()
    g("remote", "set-url", "origin", str(tmp_path / "nowhere.git"))   # no network
    assert "cannot be read" in GO.history_problems(reg, g)[0]
    g("remote", "set-url", "origin", str(g.server))
    assert GO.history_problems(reg, g) == []
    s = ["git", "--git-dir", str(g.server), "-c", "user.name=u", "-c", "user.email=u@u"]
    run = lambda *a: subprocess.run([*s, *a], check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731
    run("update-ref", "refs/heads/work", run("commit-tree", "work^{tree}", "-p", "work", "-m", "somebody else's commit"))
    assert "cannot be read" in GO.history_problems(reg, g)[0]        # the message does not say: fetch
    g("pull", "-q", "--ff-only", "origin", "work")
    assert GO.history_problems(reg, g) == []
