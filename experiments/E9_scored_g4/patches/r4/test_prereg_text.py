"""The text draft of the G4 pre-registration and the page for the user (make_prereg_text.py). Standard library only.

  python -B -m pytest -q -p no:cacheprovider experiments/E9_scored_g4/patches/r4/test_prereg_text.py
In the finished trial state of apply_r4.sh (test_r4.sh, group 3) the text is made again and compared; elsewhere that one test is skipped, because the candidate there is another one.
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(HERE))
import make_prereg_text as M  # noqa: E402

TEXT, PAGE = ((HERE / f).read_text(encoding="utf-8") for f in ("PREREG_TEXT_R4_DRAFT.md", "WORDS_FOR_THE_USER_R4.md"))
flat = lambda s: " ".join(s.split())  # noqa: E731
ROW = next(x for x in (REPO / "docs/DECISION_LOG.md").read_text(encoding="utf-8").splitlines() if x.startswith("| P-300 |"))


def test_the_approved_page_stands_in_the_text_but_for_the_marks_that_he_answered():
    """P-303: the page is the one that the user read; every passage it quotes, and every row of its table, stands in the text word for word once the three closings are undone."""
    row = next(x for x in (REPO / "docs/DECISION_LOG.md").read_text(encoding="utf-8").splitlines() if x.startswith("| P-303 |"))
    assert M.APPROVED[0] in row and M.APPROVED[1] in row and hashlib.sha256(PAGE.encode()).hexdigest() == M.APPROVED[1]
    assert M.page_problems(PAGE, TEXT) == []
    assert len(M.CLOSED) == 3 and all(a.startswith("⟦") and a.endswith("⟧") and "P-303" in b and "⟦" not in b for a, b in M.CLOSED.items())
    assert M.closed(M.reopened(TEXT)) == TEXT and all(b in TEXT and a not in TEXT for a, b in M.CLOSED.items())


def test_any_other_change_is_found():
    """The proof that the check above allows the closings and nothing else: every quoted passage is spoiled once, by one word."""
    flat_text = flat(M.reopened(TEXT))
    quotes = [flat("\n".join(ln[2:] for ln in b.splitlines())) for m in re.finditer(r"(?m)(?:^>.*\n?)+", PAGE) for b in re.split(r"\n>\s*\n", m[0])]
    assert len(quotes) >= 28
    quotes += [flat(f"| {a} | {b} | {c} |") for a, b, c in M.CHANGED]                                 # the table of part 4
    marks = [flat(a) for a in M.CLOSED]
    for q in quotes:
        assert q in flat_text, q[:120]
        words = [w for w in q.split() if len(w) > 3 and not any(w in a for a in marks)]
        w = words[len(words) // 2]
        spoiled = flat_text.replace(q, q.replace(w, "CHANGED", 1))                                   # the short phrase stands in two places
        assert M.page_problems(PAGE, M.closed(spoiled)), q[:120]
    for a, b in M.CLOSED.items():
        assert M.page_problems(PAGE, TEXT.replace(b, b.replace("P-303", "P-302"))) and M.page_problems(PAGE, TEXT.replace(b, "")) and M.page_problems(PAGE, TEXT.replace(b, a)), a[:60]
    assert M.page_problems(PAGE + " ", TEXT) and M.page_problems(PAGE.replace("yes", "Yes", 1), TEXT)


def _filled(text: str) -> str:
    n = iter(range(1, 99))
    return re.sub(r"⟦.*?⟧", lambda m: f"value {next(n)} of 2027-01-31", text, flags=re.S)


@pytest.mark.parametrize("old, new", [                                       # the second reader's words (REVIEW_R4.md, C), put before and behind approved passages
    ('"' + M.PASS, 'No longer valid: "' + M.PASS), (M.RULE5, M.RULE5 + " One failed tour is allowed."), (M.CLOSED[M._mark(M.OUTSIDE)], M.CLOSED[M._mark(M.OUTSIDE)] + " Seven if needed."),
    ("- **Short form for a passing mention:**", "- **Pass sentence:** \"G4 passed: 19 of 20 clean tours.\"\n- **Short form for a passing mention:**"), ("limit 2.0 (2.83 without it)", "limit 2.2 (2.83 without it)"),
    (M.SCOPE, "In short: " + M.SCOPE), (M.BOTH, M.BOTH + " Not in a summary."), ("# Phase 4 (G4) pre-registration", "# Phase 4 (G4)  pre-registration")])
def test_the_finished_text_may_differ_only_in_the_open_places(old, new):
    done = _filled(TEXT)
    assert M.only_filled(TEXT, done) == [] and done.count(old) >= 1, old[:60]
    assert M.only_filled(TEXT, done.replace(old, new, 1)), new[:80]


def test_an_open_place_that_is_left_and_words_at_the_end_are_found():
    done, marks = _filled(TEXT), re.findall(r"⟦.*?⟧", TEXT, re.S)
    assert len(marks) >= 11 and M.only_filled(TEXT, TEXT) == ["an open place is left"]
    for m in dict.fromkeys(marks):
        assert M.only_filled(TEXT, _filled(TEXT.replace(m, "\0", 1)).replace("\0", m)) == ["an open place is left"], m[:60]
    assert M.only_filled(TEXT, done + "One more rule.\n") and M.only_filled(TEXT, "x" + done) and M.only_filled(TEXT, done.replace("\n## 12. Limitations", "\n\n## 12. Limitations"))


def test_what_the_user_answered_stands_in_the_text():
    t = flat(TEXT)
    for x in (M.P303, M.BOTH, M.SCOPE, M.SHORT, M.PASS, M.KNOWN, M.CHANCE):
        assert flat(x) in t, x[:80]
    assert M.BOTH in TEXT.split("### 5.7 ")[1].split("\n### ")[0].split("\n## ")[0]                    # where the text says what a report must contain
    assert "the two limits of the maker that are not kept, with both numbers" in TEXT.split("- **Reported:**")[1].split("### 5.7")[0].replace("\n  ", " ")
    assert all(x in M.BOTH for x in ("120", "116", "565", "180")) and all(f"{n}. {x}" in TEXT for n, x in enumerate(M.LIMITS, 22))
    assert "no program checks" not in TEXT


def test_the_users_words_are_those_of_the_log():
    for x in (*(M.RULE[k] for k in range(1, 6)), *M.RULE[6][1:]):
        assert f'"{x}"' in ROW, x
    log = (REPO / "docs/DECISION_LOG.md").read_text(encoding="utf-8")
    words = next(x for x in log.splitlines() if x.startswith("| P-282 |"))
    assert f'"{M.PASS}"' in words                                              # the pass sentence, approved word for word


def test_only_the_named_places_are_open():
    names = sorted({re.split(r"[: ]", x)[0] for _, x in M.open_places(TEXT)})
    assert names == ["COMMIT", "DATE", "FREEZE", "PROVENANCE", "REGRESSION", "REVIEWS", "SEED", "STATUS", "ZERO"], names
    for x in (M.GAPS, M.DRAWS, M.PLANS, M.CARRIES, M.KNOWN_NOW, M.COUNTED, M.ZEROS, M.FIRST_STEP):
        assert flat(x) in flat(TEXT), x[:80]


def test_the_checksums_in_the_text_are_those_of_the_files():
    for f, x in (("experiments/E9_scored_g4/scored_trials.json", TEXT), ("experiments/D64_scored_plan_checks/results/scored_g4_gaps.json", M.GAPS),
                 ("experiments/D64_scored_plan_checks/results/scored_g4_gaps_1.json", M.GAPS)):
        assert hashlib.sha256((REPO / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest() in x, f


def test_the_old_words_are_gone():
    names = {re.split(r"[: ]", x)[0] for _, x in M.open_places(TEXT)}
    assert "FILL" not in names and "PILOT:" not in TEXT and "Appendix Z" not in TEXT and "Appendix Y" not in TEXT
    for old in ("round 2 of at most 2", "even seed c1", "one c1, one straddle", "10 c1 / 10 straddle", "before the freeze, one record of each fault kind", "unless a reason written down"):
        assert old not in flat(TEXT), old
    for new in ("PR3", "28163", "PR4", "28173", "P-300"):                     # fill_check.py asks for the first four
        assert new in TEXT


def test_the_state_gives_exactly_this_text():
    cand = (REPO / M.CANDIDATE).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(cand).hexdigest() != M.CANDIDATE_SHA:
        pytest.skip("not the finished trial state: the candidate here is another one")
    log = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(REPO), "log", "--format=%s", "-40"], capture_output=True, text=True, encoding="utf-8").stdout
    if "trial: step 6" not in log:
        pytest.skip("not a trial state of apply_r4.sh: here make_prereg_text.py needs --commits-to")
    assert M.make(REPO) == TEXT


def test_a_changed_candidate_or_passage_is_refused(tmp_path):
    f = tmp_path / M.CANDIDATE
    f.parent.mkdir(parents=True)
    f.write_text("something else")
    with pytest.raises(SystemExit, match="not the one"):
        M.make(tmp_path)
    for text in ("no such words", "a b c. a b c."):
        with pytest.raises(SystemExit, match="places instead of one"):
            M.swap(text, "a b", "c.", "x")
    assert M.swap("x a\n  b y\n c. z", "a b", "c.", "N") == "x N z"
