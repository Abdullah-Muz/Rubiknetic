"""Last check of the D45 readings, revisions 3 and 4 (6ce78122..7d7becc3): the reviewer's cases on made-up rows and trials. No MuJoCo, no D45 result, no answer of the
user: every date and row number here is invented. FACT: what the scorer does today."""
from __future__ import annotations

import importlib.util
import itertools
import json
import re
import subprocess
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location("d45_author_tests_2", Path(__file__).with_name("test_d45_score_options.py"))
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)
so = T.so

# row 8 of docs/G4_AFTER_THE_ANSWERS.md (g7-stranger-test, 3cc0f415), letter for letter; the places to fill in are marked there with these brackets
PREPARED = ('| P-⟦n⟧ | **D45: a second way to count a real drop** (adds to the labels approved in P-201 (2)): for at least 0.1 s no gripper supports the cube, and it is more than 5 mm '
            'lower than at the start of the release. User: "⟦the user\'s words⟧". The rule is used only where the approved labels leave a release "unclear". Fixed before D45 started; both '
            'readings are always printed; an approved label is never changed. The rule was made after seeing the six recorded drops and has no independent test | '
            'APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |')


def filled(words="made up for this test"):
    return PREPARED.replace("P-⟦n⟧", "P-230").replace("⟦the user's words⟧", words).replace("⟦yyyy-mm-dd⟧", "2027-01-02")


def test_the_prepared_row_is_accepted_once_it_is_filled_in_and_not_before():
    log = "# log\r\n| P-218 | x | y |\r\n{}\r\n"
    assert so.agreed_row(log.format(filled()), "P-230") == filled()
    for bad in (PREPARED.replace("P-⟦n⟧", "P-230"), "> " + filled(), filled().replace("APPROVED (USER DECISION 2027-01-02)", "APPROVED (USER STANDING APPROVAL, P-214)")):
        with pytest.raises(so.Refused):
            so.agreed_row(log.format(bad), "P-230")


def repo(tmp_path, monkeypatch):
    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], capture_output=True, text=True, check=True).stdout.strip()
    (tmp_path / "docs").mkdir()
    g("init", "-q", "-b", "main")

    def commit(text):
        (tmp_path / so.LOG).write_text(text, encoding="utf-8")
        g("add", so.LOG), g("commit", "-q", "--allow-empty", "-m", "x")
        return g("rev-parse", "HEAD")

    def ran(name, head):
        d = tmp_path / "runs" / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "summary.json").write_text(json.dumps({"git_head": head}), encoding="utf-8")
        return d
    monkeypatch.setattr(so, "REPO", tmp_path)
    return g, commit, ran


def test_ways_around_the_switch_are_refused(tmp_path, monkeypatch):
    g, commit, ran = repo(tmp_path, monkeypatch)
    row = filled()
    before, after = commit("# log\n"), commit(f"# log\n{row}\n")
    other = commit(f"# log\n{row}\n| P-231 | something else | x |\n")
    assert so.height_rule_counts("P-230", [ran("A05_prefix", after), ran("A03", after), ran("A04", other)]) == "P-230"      # other commits do not matter
    for folders in ([ran("A05_prefix", before), ran("A03", after)], [ran("A05_prefix", after), ran("A03", before)]):          # one trial before the row is enough
        with pytest.raises(so.Refused, match="did not stand"):
            so.height_rule_counts("P-230", folders)
    good = [ran("A05_prefix", after), ran("A03", after)]
    (tmp_path / so.LOG).write_text(f"# log\n{row.replace('made up', 'altered')}\n", encoding="utf-8")                        # edited, even only in the working copy
    with pytest.raises(so.Refused, match="was changed"):
        so.height_rule_counts("P-230", good)
    g("checkout", "-q", "--", so.LOG), g("checkout", "-q", "-b", "elsewhere", before)                                       # scored where the row does not stand
    with pytest.raises(so.Refused, match="0 times"):
        so.height_rule_counts("P-230", good)


def test_without_git_nothing_is_read(tmp_path, monkeypatch):
    _, commit, ran = repo(tmp_path, monkeypatch)
    folders = [ran("A03", commit(f"# log\n{filled()}\n"))]

    def gone(*a, **k):
        raise FileNotFoundError("git")
    monkeypatch.setattr(so.subprocess, "run", gone)
    with pytest.raises((so.Refused, FileNotFoundError)):
        so.height_rule_counts("P-230", folders)


def test_FACT_a_row_that_stands_only_on_a_side_branch_counts_if_run_and_scoring_both_use_that_branch(tmp_path, monkeypatch):
    g, commit, ran = repo(tmp_path, monkeypatch)
    commit("# log\n")
    g("checkout", "-q", "-b", "side")
    assert so.height_rule_counts("P-230", [ran("A03", commit(f"# log\n{filled()}\n"))]) == "P-230"


def test_FACT_the_commit_is_noted_when_a_trial_ends_not_when_it_begins():
    src = (T.D45 / "inject.py").read_text(encoding="utf-8")
    body = src[src.index("def run_trial("):]
    assert body.index('"wall_s": wall') < body.index('summary["git_head"] = git_read("rev-parse", "HEAD")')


def test_no_two_readings_of_any_possible_a_d_series_contradict_each_other():
    """Every set of up to five one-layer A/D trials, by what a trial can be: (approved, with the height rule, decision of the check)."""
    kinds = [("IN TIME", "IN TIME", "drop"), ("IN TIME", "IN TIME", "ok"), ("LATE", "LATE", "ok"), ("NOT STOPPED", "NOT STOPPED", "ok"), ("TIME UNKNOWN", "TIME UNKNOWN", "drop"),
             *(("NO RELEASE OR UNCLEAR", h, d) for h, d in (("NO RELEASE OR UNCLEAR", "ok"), ("IN TIME", "drop"), ("IN TIME", "ok"), ("LATE", "ok"), ("NOT STOPPED", "ok")))]
    n = 0
    for size in range(1, 6):
        for pickd in itertools.combinations_with_replacement(kinds, size):
            rows = [{**T.stub(i, h, check=d), "counts_as_D45": a, "label_D45": "unclassified" if a.startswith("NO RELEASE") else "dropped"} for i, (a, h, d) in enumerate(pickd)]
            for end in (True, False):
                q, bad = so.reading(rows, ended=end), any(h in ("NOT STOPPED", "LATE") for _, h, _ in pickd)
                assert bool(q["missed_or_late_drops"]) is bad and (so.first_lines(rows)[0].startswith("No drop")) is not bad
                for side in ("approved_labels", "with_height_rule"):
                    t2, t3 = q[side]["present_rule_AD"]["reading"], q[side]["needs_the_watch"]["reading"]
                    assert not (t2.startswith("ADEQUATE") and (bad or not end))
                    assert not (t3 == "NO SIGN" and (not end or any(h == "NOT STOPPED" for _, h, _ in pickd)))
                    assert not (t2 == "UNSAFE" and not any(h == "NOT STOPPED" for _, h, _ in pickd))
                n += 1
    assert n > 4000


def test_every_trial_of_the_series_is_asked_and_none_is_forgotten(tmp_path, monkeypatch):
    _, commit, ran = repo(tmp_path, monkeypatch)
    after = commit(f"# log\n{filled()}\n")
    folders = [ran(x, after) for x in ("A05_prefix", *so.STAGE0)]
    (folders[-1] / "summary.json").write_text(json.dumps({"git_error": "x"}), encoding="utf-8")
    with pytest.raises(so.Refused, match=re.escape(so.STAGE0[-1])):
        so.height_rule_counts("P-230", folders)
