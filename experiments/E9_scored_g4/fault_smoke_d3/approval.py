"""D-3: does a row of the decision log allow the planned-fault tours, or their flight in spite of a named gap? Standard library only; exit 2 and the reason otherwise.

  python -B approval.py start P-NNN [--gaps-row P-MMM] [--log FILE]                                prints the freeze commit
  python -B approval.py gaps  P-MMM --start P-NNN --gaps SHA --plans SHA --named N [--log FILE]    silent if the row fits

Three plain rules instead of a search for words of doubt:
  1. the row is the draft of LOG_ROW_DRAFT.md, letter by letter; free are the places in <...> alone;
  2. the user's answer is one of a short list of whole answers (ANSWER); everything else means: ask him again;
  3. ANY later line of the log that names D-3, one of its tours or faults, the freeze commit or one of the two rows (NAMES) ends its force, whatever it says and even if that row is damaged. Not counted are the one row about the gaps that is being used, and a RECORDED row that begins with INFO.
The launcher asks twice: the log of its own clone, and the log on GitHub's main as it is at that moment (common.sh, approved).
Seen by no program: whether the user was really asked, and a general stop that names none of all this.
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE.parents[2] / "docs/DECISION_LOG.md"
DRAFT = HERE / "LOG_ROW_DRAFT.md"
PLACES = {"<FREEZE>": r"([0-9a-f]{40})", "<GAPS>": r"([0-9a-f]{64})", "<PLANS>": r"([0-9a-f]{64})", "<N>": r"(\d+)", "<DATE>": r"(\d{4}-\d{2}-\d{2})", "<ANSWER>": r'([^"|<>]*)', "<SHOWN>": r'([^"|<>]+)'}
ONE = r"(?:please )?(?:yes|yep|ok|okay|(?:all )?approved|approved, go with your recommendations|i approve|i approved? your recommendations|go ahead|do it|start it)"
MORE = r"[,.!]? (?:please|no objections)"
ANSWER = re.compile(rf"{ONE}(?:{MORE})?(?:(?:[,.!]| and|, and) {ONE})?(?:{MORE})?[.!]*", re.I)
INFO = "**D-3, for information only:**"
HYPHEN = "[-­‐-―−\\s]?"
NAMES = rf"\bD{HYPHEN}3\b|\bplanned{HYPHEN}faults?\b|\bfault{HYPHEN}(?:smoke|tours?)\b|\bpractice{HYPHEN}tours?\b|\b(?:28135|28137|28139|28141|28143)\b|\bTF{HYPHEN}[1-5]\b"


def draft(name: str) -> str:
    """The row of LOG_ROW_DRAFT.md, as it stands there: P-NNN (the start) or P-MMM (the gaps)."""
    (row,) = [x for x in DRAFT.read_text(encoding="utf-8").splitlines() if x.startswith(f"| {name} |")]
    return row


def pattern(name: str, row: str) -> re.Pattern:
    text = re.escape(draft(name).replace(f"| {name} |", f"| {row} |", 1))
    for place, what in PLACES.items():
        text = text.replace(re.escape(place), what)
    return re.compile(text + r"\s*")


def day(text: str, today: datetime.date) -> datetime.date:
    d = datetime.date.fromisoformat(text)                                     # ValueError: no such day
    if d > today:
        raise ValueError(f"{text} lies in the future")
    return d


def plain_yes(log: str, row: str, name: str, today: datetime.date) -> tuple:
    """({place of the draft: what stands there}, number of the line); ValueError with the reason if the row is not the user's plain yes."""
    if not re.fullmatch(r"P-\d+", row or ""):
        raise ValueError(f"{row!r} is not the name of a row (P-NNN)")
    lines = log.splitlines()
    at = [i for i, x in enumerate(lines) if re.match(rf"\|\s*{row}\s*\|", x)]
    if len(at) != 1:
        raise ValueError(f"{len(at)} rows are called {row}")
    m = pattern(name, row).fullmatch(lines[at[0]])
    if not m:
        raise ValueError(f"{row} is not the draft {name} of LOG_ROW_DRAFT.md, letter by letter, with the places in <...> filled in")
    got = list(zip(re.findall("|".join(PLACES), draft(name)), m.groups(), strict=True))
    (asked, decided), v = [x for k, x in got if k == "<DATE>"], dict(got)    # in the row the question's date stands before the decision's
    answer = v["<ANSWER>"]
    if day(asked, today) > day(decided, today):
        raise ValueError(f"{row}: the question is younger than the decision")
    if not ANSWER.fullmatch(" ".join(answer.split())):
        raise ValueError(f"{row}: the answer {answer!r} is not one of the plain yeses this program knows; ask the user again (RUN_CARD.md, \"The rows\")")
    return v, at[0]


def freeze_commit(log: str, row: str, today: datetime.date | None = None, gaps_row: str = "") -> str:
    """The freeze commit of the start row ``row``, if nothing later in the log speaks of the same matter. ``gaps_row``: the row about the gaps that is being used."""
    today = today or datetime.date.today()
    v, at = plain_yes(log, row, "P-NNN", today)
    freeze = v["<FREEZE>"]
    used = plain_yes(log, gaps_row, "P-MMM", today)[1] if gaps_row else None
    if used is not None and used < at:
        raise ValueError(f"{gaps_row} is older than the row of the start, {row}")
    numbers = "|".join(x[2:] for x in (row, gaps_row) if x)
    names = re.compile(rf"\bP{HYPHEN}(?:{numbers})\b|{freeze[:7]}|{NAMES}", re.I)
    for i, x in enumerate(log.splitlines()):
        n = re.match(r"\W*P-(\d+)\b", x)
        if i in (at, used) or not names.search(x) or not (i > at or n and int(n[1]) > int(row[2:])):
            continue
        if re.fullmatch(rf"\|\s*P-\d+\s*\|\s*{re.escape(INFO)}.*\|\s*\**RECORDED\b[^|]*\|\s*", x):
            continue
        raise ValueError(f"{f'P-{n[1]}' if n else f'line {i + 1}'}, later than {row}, speaks of the same matter: a new row of the start is needed after it (RUN_CARD.md, \"The rows\"). If it is the user's yes to the named gaps: --gaps {f'P-{n[1]}' if n else 'P-MMM'}")
    return freeze


def gaps_accepted(log: str, row: str, start: str, gaps_sha: str, plans_sha: str, named: int, today: datetime.date | None = None) -> None:
    today = today or datetime.date.today()
    v, _ = plain_yes(log, row, "P-MMM", today)
    freeze_commit(log, start, today, row)
    if (v["<GAPS>"], v["<PLANS>"], int(v["<N>"])) != (gaps_sha, plans_sha, named):
        raise ValueError(f"{row} speaks of another gap file, other plans or another number of named gaps")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["start", "gaps"])
    ap.add_argument("row")
    ap.add_argument("--log", type=Path, default=LOG)
    for x in ("--gaps-row", "--start", "--gaps", "--plans"):
        ap.add_argument(x, default="")
    ap.add_argument("--named", type=int, default=-1)
    a = ap.parse_args(argv)
    try:
        log = a.log.read_text(encoding="utf-8")
        if a.what == "start":
            print(freeze_commit(log, a.row, gaps_row=a.gaps_row))
        else:
            gaps_accepted(log, a.row, a.start, a.gaps, a.plans, a.named)
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
