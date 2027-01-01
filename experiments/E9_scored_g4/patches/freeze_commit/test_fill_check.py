"""Tests of fill_check.py on synthetic repositories (no MuJoCo, no real tree read). The wrong states of question 4 of
the review of the freeze fixes (docs/REVIEW_FREEZE_FIXES_2026-12-22.md, g4-post-pr3-plan) each have a test."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("fill_check", Path(__file__).with_name("fill_check.py"))
FC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FC)

SCORED_LIST = "experiments/E9_scored_g4/scored_list.py"
VERDICT = "experiments/E9_scored_g4/verdict.py"
ACK = "experiments/E9_scored_g4/seed_search_ack.json"
GOOD_DRAFT = "G4 pre-registration, revision 3; pilot of record PR4, seeds 28173-28182, after PR3, seeds 28163-28172; the four-arm replay had not run.\n"


def _repo(tmp_path, frozen="True", draft=GOOD_DRAFT, ack='[{"source": "P-202 (2) (E9A)"}]\n', extra_paths=()):
    r = tmp_path / "repo"
    (r / "experiments/E9_scored_g4").mkdir(parents=True)
    (r / "docs").mkdir()
    paths = [FC.RUNNER, VERDICT, SCORED_LIST, FC.DRAFT, "src/pkg", *extra_paths]
    (r / FC.RUNNER).write_text(f"FROZEN = {frozen}\nD10_COMPUTE_H = 8.95  # O-5 A, P-202 (2) (E2A); freeze row P-230\n"
                               "FROZEN_PATHS = [\n" + "".join(f"    {p!r},\n" for p in paths) + "]\n", encoding="utf-8")
    (r / VERDICT).write_text('"""F2 (P-202 (2), R33A; P-230)."""\n', encoding="utf-8")
    (r / SCORED_LIST).write_text('"""min_free_mem_gb 2.0 (P-212 (5))."""\n', encoding="utf-8")
    (r / "src/pkg").mkdir(parents=True)
    (r / "src/pkg/a.py").write_text("x = 1\n", encoding="utf-8")
    (r / "src/pkg/data.npz").write_bytes(b"\xe2\x9f\xa6 binary, not read")
    if draft is not None:
        (r / FC.DRAFT).write_text(draft, encoding="utf-8")
    if ack is not None:
        (r / ACK).write_text(ack, encoding="utf-8")
    (r / FC.DECISION_LOG).write_text("| P-202 | advance approval | ok |\n| P-212 | PR3 | ok |\n| P-230 | freeze | ok |\n",
                                    encoding="utf-8")
    return r


def _run(r, capsys, **over):
    if FC.SCORED_TRIALS not in (r / FC.RUNNER).read_text(encoding="utf-8"):                             # else the test wants it missing
        (r / FC.SCORED_TRIALS).write_text("{}")
    sha = hashlib.sha256((r / FC.SCORED_TRIALS).read_bytes()).hexdigest() if (r / FC.SCORED_TRIALS).is_file() else "0" * 64
    rep = {"ok": True, "only": None, "list": {"sha256": sha}, "gaps": {"problems": []}, "results": [{}] * 30, "n_match": 30, **over}
    (r / "report.json").write_text(json.dumps(rep))
    rc = FC.main(["--repo", str(r), "--provenance", str(r / "report.json")])
    return rc, capsys.readouterr().out.splitlines()


def test_correct_freeze_state_exits_0(tmp_path, capsys):
    assert _run(_repo(tmp_path), capsys) == (0, [])


# question 4 (1): L1-L6 filled with a row that does not exist, FROZEN still False, the candidate not copied
def test_a_row_that_does_not_exist_is_listed(tmp_path, capsys):
    r = _repo(tmp_path)
    (r / VERDICT).write_text('"""F2 (P-000, rehearsal placeholder)."""\n', encoding="utf-8")
    rc, out = _run(r, capsys)
    assert rc == 1 and out == [f"{VERDICT}:1: P-000 is not a row of docs/DECISION_LOG.md: \"\"\"F2 (P-000, rehearsal placeholder).\"\"\""]


@pytest.mark.parametrize("over, why", [
    ({"ok": False}, "not in order"), ({"gaps": {"problems": ["measured again, the gap result differs"]}}, "not in order"), ({"n_match": 29}, "not in order"),
    ({"results": [], "n_match": 0}, "not in order"), ({"only": ["G4-1/s33000"]}, "covers only"), ({"list": {"sha256": "0" * 64}}, "another scored list"), ({"gaps": None}, "not a report")])
def test_the_provenance_report_is_a_condition_of_the_freeze(tmp_path, capsys, over, why):
    rc, out = _run(_repo(tmp_path), capsys, **over)
    assert rc == 1 and len(out) == 1 and why in out[0], out
    with pytest.raises(SystemExit):
        FC.main(["--repo", str(tmp_path / "repo")])                                                   # not optional


def test_frozen_false_is_listed(tmp_path, capsys):
    rc, out = _run(_repo(tmp_path, frozen="False"), capsys)
    assert rc == 1 and out == [f"{FC.RUNNER}: FROZEN is False, not True"]


def test_draft_not_copied_is_listed(tmp_path, capsys):
    r = _repo(tmp_path, draft="pre-freeze text")
    pre = (r / FC.DRAFT).read_bytes()
    FC.DRAFT_PRE_FREEZE_BLOBS = FC.DRAFT_PRE_FREEZE_BLOBS + (FC._blob(pre.decode()),)
    try:
        rc, out = _run(r, capsys)
    finally:
        FC.DRAFT_PRE_FREEZE_BLOBS = FC.DRAFT_PRE_FREEZE_BLOBS[:-1]
    assert rc == 1 and any("still the pre-freeze text" in x for x in out)


def test_the_real_pre_freeze_blob_is_recognised_with_either_line_ending():
    assert FC._blob("x\n") == "587be6b4c3f93f93c489c0111bba5596147a26cb"      # git hash-object of "x\n"
    assert FC._blob("x\r\n") == FC._blob("x\n")


def test_draft_without_round_3_is_listed(tmp_path, capsys):
    rc, out = _run(_repo(tmp_path, draft="revision 3, pilot of record PR2, seeds 28151-28162\n"), capsys)
    assert rc == 1 and any("does not name 'PR3'" in x for x in out) and any("'28163'" in x for x in out)
    rc, out = _run(_repo(tmp_path / "b", draft="revision 3, pilot of record PR3, seeds 28163-28172\n"), capsys)
    assert rc == 1 and any("does not name 'PR4'" in x for x in out) and any("'28173'" in x for x in out)


def test_the_draft_of_this_tree_is_known_as_the_pre_freeze_text():
    """On 2026-12-30 the list held an old text only: the draft had changed twice since (P-277, P-295), and a freeze with the
    uncopied draft would not have been noticed by this check."""
    root = Path(__file__).resolve().parents[4]
    if "\nFROZEN = True" in (root / FC.RUNNER).read_text(encoding="utf-8"):
        pytest.skip("this tree is frozen: the draft is the pre-registration now")
    assert FC._blob((root / FC.DRAFT).read_text(encoding="utf-8")) in FC.DRAFT_PRE_FREEZE_BLOBS


# question 4 (2): the ack file or the draft missing
@pytest.mark.parametrize("missing", ["ack", "draft", "frozen_file"])
def test_a_missing_file_is_listed(tmp_path, capsys, missing):
    r = _repo(tmp_path, draft=None if missing == "draft" else GOOD_DRAFT, ack=None if missing == "ack" else "[]\n",
              extra_paths=("experiments/E9_scored_g4/scored_trials.json",) if missing == "frozen_file" else ())
    rc, out = _run(r, capsys)
    want = {"ack": ACK, "draft": FC.DRAFT, "frozen_file": "experiments/E9_scored_g4/scored_trials.json"}[missing]
    assert rc == 1 and f"{want}: missing" in out


# question 4 (3) and (4): any bracket, whatever follows it, in the draft, in code, in a frozen folder or in the ack file
@pytest.mark.parametrize("marker", ["⟦OPEN: X-1 — a or b⟧", "⟦RESULT: other⟧", "⟦PR3 OUTCOME⟧", "⟦V⟧", "⟦ FILL: x⟧",
                                    "⟦RESULT: N-R3-7 four-arm replay — had not run⟧", "⟦OPEN: N-R3-7 result⟧",
                                    "⟦FILL: DECISION_LOG row⟧", "⟦PILOT:key⟧", "⟦REHEARSAL⟧"])
@pytest.mark.parametrize("where", ["draft", "code", "folder"])
def test_every_bracket_is_listed(tmp_path, capsys, marker, where):
    r = _repo(tmp_path)
    if where == "draft":
        (r / FC.DRAFT).write_text(GOOD_DRAFT + f"text {marker}\n", encoding="utf-8")
        line = f"{FC.DRAFT}:2"
    elif where == "code":                              # e.g. scored_list.py's docstring with P14's ⟦V⟧ left
        (r / SCORED_LIST).write_text(f'"""min_free_mem_gb {marker} (P-212 (5))."""\n', encoding="utf-8")
        line = f"{SCORED_LIST}:1"
    else:
        (r / "src/pkg/b.md").write_text(f"x\n{marker}\n", encoding="utf-8")
        line = "src/pkg/b.md:2"
    rc, out = _run(r, capsys)
    assert rc == 1 and [x.split(": marker")[0] for x in out] == [line], out


def test_bracketless_ack_marker_is_listed(tmp_path, capsys):
    rc, out = _run(_repo(tmp_path, ack='[{"source": "acknowledged before the freeze search by FILL: DECISION_LOG row"}]\n'),
                   capsys)
    assert rc == 1 and out[0].startswith(f"{ACK}:1: marker")


def test_unlisted_file_is_not_read_and_unusable_inputs_are_refused(tmp_path, capsys):
    r = _repo(tmp_path)
    (r / "other.py").write_text("# ⟦FILL⟧ P-999\n", encoding="utf-8")
    assert _run(r, capsys) == (0, [])
    assert FC.main(["--repo", str(tmp_path / "nowhere"), "--provenance", "x"]) == 2
    (r / FC.DECISION_LOG).unlink()
    assert FC.main(["--repo", str(r), "--provenance", "x"]) == 2
