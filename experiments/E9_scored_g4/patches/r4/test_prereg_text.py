"""The text draft of the G4 pre-registration and the page for the user (make_prereg_text.py). Standard library only.

  python -B -m pytest -q -p no:cacheprovider experiments/E9_scored_g4/patches/r4/test_prereg_text.py
In the finished trial state of apply_r4.sh (test_r4.sh, group 3) both files are made again and compared; elsewhere that one test is skipped, because the candidate there is another one.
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


def test_everything_the_page_quotes_stands_in_the_text_word_for_word():
    quotes = ["\n".join(ln[2:] for ln in m[0].splitlines()) for m in re.finditer(r"(?m)(?:^>.*\n?)+", PAGE)]
    assert len(quotes) >= 18
    for q in quotes:
        for part in re.split(r"\n\s*\n", q):                                   # one block of the page may hold several passages
            assert flat(part) in flat(TEXT), part[:200]
    for a, b, c in M.CHANGED:
        assert f"| {a} | {b} | {c} |" in PAGE and f"| {a} | {b} | {c} |" in TEXT


def test_the_page_has_every_passage_that_was_promised():
    """P-282 and the list of FREEZE_READINESS_R4.md, question 1."""
    for p in (M.SCOPE, M.SHORT, M.PASS, M.AIMING, M.LIKELIER, M.HARDER, M.NOT_TOUCHED, M.TF5, M.WATCH, M.D3, M.RULE5, M.NOBODY, M.Y2, M.Y3A, M.Y3B, M.Y3C, M.Y3D, M.OUTSIDE, M.INSIDE, M.EITHER, M.WRITTEN, M.CUT, M.ONE_MEASURE):
        bare = flat(re.sub(r"(?m)^\s*>\s?", "", PAGE))
        assert flat(p) in bare, p[:100]


def test_the_users_words_are_those_of_the_log():
    for x in (*(M.RULE[k] for k in range(1, 6)), *M.RULE[6][1:]):
        assert f'"{x}"' in ROW, x
    log = (REPO / "docs/DECISION_LOG.md").read_text(encoding="utf-8")
    words = next(x for x in log.splitlines() if x.startswith("| P-282 |"))
    assert f'"{M.PASS}"' in words                                              # the pass sentence, approved word for word


def test_the_first_part_of_the_page_says_what_speaks_against_a_pass():
    top = PAGE.split("## 1. ")[0]
    assert len(top.split()) < 880
    for x in ("fails one tour that we know", "887114", "2.12 degrees", "P-285", "1 of 54", "about 2 in 3", "about 38", "16 half turns", "The failed tour is counted both times", "the chance to pass is lower", "One bad tour means", "116", "565", "same stored measurements", "8 of 10", "about 1 in 2", "No tour with a planned fault has been flown", "misses some drops", "you were not asked", "no practice round was flown with them"):
        assert x in top, x
    part3 = PAGE.split("## 3. ")[1].split("## 4. ")[0]
    for x in ("REVIEW_RCA_G4_2026-12-27.md", "about 1 in 4 then", "1 in 54", "`RCA_G4.md`, section 9", "about 3 in 4"):
        assert x in part3, x
    assert "while the recorder is not running" in PAGE and "no program checks" not in TEXT + PAGE
    assert re.findall(r"(?m)^\| (\d) \|", top) == ["1", "2", "3", "4", "5"]
    assert M.KNOWN in TEXT and M.CHANCE in TEXT and all(f"{n}. {x}" in TEXT for n, x in enumerate(M.LIMITS, 22))


def test_only_the_named_places_are_open():
    names = sorted({re.split(r"[: ]", x)[0] for _, x in M.open_places(TEXT)})
    assert names == ["AFTER", "CLAIM", "COMMIT", "DATE", "FREEZE", "GAPS", "JOINT", "NOT", "PROVENANCE", "REGRESSION", "REVIEWS", "SCORED", "SEED", "SKIPPED", "STATUS", "STORED", "TO", "WRIST", "ZERO"], names
    assert {"AFTER ROUND 4", "JOINT RANGES AND WRIST SPEED", "WRIST SPEED", "JOINT RANGES"} <= {x.split(":")[0] for _, x in M.open_places(TEXT)}           # questions 2 and 5
    assert "FILL" not in names and "PILOT:" not in TEXT and "Appendix Z" not in TEXT and "Appendix Y" not in TEXT
    for old in ("round 2 of at most 2", "even seed c1", "one c1, one straddle", "10 c1 / 10 straddle", "before the freeze, one record of each fault kind", "unless a reason written down"):
        assert old not in flat(TEXT), old
    for new in ("PR3", "28163", "PR4", "28173", "P-300"):                     # fill_check.py asks for the first four
        assert new in TEXT


def test_the_state_gives_exactly_these_files():
    cand = (REPO / M.CANDIDATE).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(cand).hexdigest() != M.CANDIDATE_SHA:
        pytest.skip("not the finished trial state: the candidate here is another one")
    log = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(REPO), "log", "--format=%s", "-40"], capture_output=True, text=True, encoding="utf-8").stdout
    if "trial: step 6" not in log:
        pytest.skip("not a trial state of apply_r4.sh: here make_prereg_text.py needs --commits-to")
    text, page = M.make(REPO)
    assert text == TEXT and page == PAGE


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
