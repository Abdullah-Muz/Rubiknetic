"""D-3: does a row of the decision log allow the planned-fault tours, or their flight in spite of a named gap? Standard library only; exit 2 and the reason otherwise.

  python -B approval.py start P-NNN [--log FILE]                                                   prints the freeze commit
  python -B approval.py gaps  P-MMM --start P-NNN --gaps SHA --plans SHA --named N [--log FILE]    silent if the row fits

Words somewhere in a row prove nothing (the log quotes questions, orders and what is NOT covered). So the row begins with ONE FIXED SENTENCE (START, GAPS), quotes question and answer once, ends with a status of the user and a real date that is not in the future,
and holds no wording of LIMIT and no second freeze commit. ANY later line of the log that names D-3 or this row ends its force, whatever it says and even if the row is damaged; then a new row is needed. Two kinds of rows do not: the row about the gaps, and a RECORDED row that begins with INFO.
The launcher asks twice: the log of its own clone, and the log on GitHub's main as it is at that moment (common.sh, approved).
Seen by nobody: whether the user was really asked. That can be read in the row.
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

LOG = Path(__file__).resolve().parents[3] / "docs/DECISION_LOG.md"
TOURS = "28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5"
START = re.compile(r"\*\*D-3 may be started:\*\* all five planned-fault tours \(" + TOURS + r"\), with their plans and gaps, at freeze commit `([0-9a-f]{40})`\. ")
GAPS = re.compile(r"\*\*D-3 may go on with its gaps as measured:\*\* gap file `([0-9a-f]{64})`, plans `([0-9a-f]{64})`, (\d+) named\. ")
STATUS = re.compile(r"(\*\*)?APPROVED (?:by the user (\d{4}-\d{2}-\d{2})|\(USER DECISION (\d{4}-\d{2}-\d{2})\))(\*\*)?")
ASKED = re.compile(r'Question, (\d{4}-\d{2}-\d{2}): "([^"|]*\w[^"|]*)" Answer: "([^"|]*)"')
LIMIT = re.compile(r"\bnot yet\b|\bnobody\b|\bno one\b|\bunless\b|\bprovided that\b|\bon condition\b|\bwithdrawn\b|\brevoked\b|\bpostponed\b|\bon hold\b|\bstanding approval\b|\bP-214\b|\bnot (?:be|to be) (?:started|flown)\b|"
                   r"\bonly (?:(?:the|on|for|from|with|tours?) )*(?:28\d{3}|TF\d|one|two|three|four|first|after|when|once|if)\b", re.I)
YES = re.compile(r"(?:yes|ok|okay|approved|agreed|go ahead|sure)\b", re.I)
NO = re.compile(r"\b(?:not|but|only|except|unless|until|if|wait|later|after|when|first|one)\b|\bno\b(?! (?:objections?|problems?|concerns?|further questions?)\b)", re.I)
INFO = "**D-3, for information only:**"
NAMES = r"\bD-?3\b|\bplanned[- ]faults?\b|\bfault[- ](?:smoke|tours?)\b"


def rows(log: str) -> list:
    """[(name, text, status)] of every row P-..., in the order of the log."""
    out = []
    for x in log.splitlines():
        if m := re.match(r"\|\s*(P-\d+)\s*\|(.*)\|\s*$", x):
            text, _, status = m[2].rpartition("|")
            out.append((m[1], text.strip(), status.strip()))
    return out


def day(text: str, today: datetime.date) -> datetime.date:
    d = datetime.date.fromisoformat(text)                                     # ValueError: no such day
    if d > today:
        raise ValueError(f"{text} lies in the future")
    return d


def plain_yes(R: list, row: str, sentence: re.Pattern, what: str, today: datetime.date) -> tuple:
    """(the match of the fixed sentence, position of the row); ValueError with the reason if the row is not the user's plain yes."""
    if not re.fullmatch(r"P-\d+", row or ""):
        raise ValueError(f"{row!r} is not the name of a row (P-NNN)")
    at = [i for i, x in enumerate(R) if x[0] == row]
    if len(at) != 1:
        raise ValueError(f"{len(at)} rows are called {row}")
    _, text, status = R[at[0]]
    m = sentence.match(text)
    if not m:
        raise ValueError(f"{row} does not begin with the fixed sentence for {what} (RUN_CARD.md, \"The rows\")")
    s = STATUS.fullmatch(status)
    if not s or bool(s[1]) != bool(s[4]):
        raise ValueError(f"{row}: the status is {status!r}, not \"APPROVED by the user <date>\"")
    decided, rest = day(s[2] or s[3], today), text[m.end():]
    asked = ASKED.findall(rest)
    if len(asked) != 1 or rest.count("Answer:") != 1:
        raise ValueError(f"{row} must quote once: Question, <date>: \"...\" Answer: \"...\"")
    if day(asked[0][0], today) > decided:
        raise ValueError(f"{row}: the question is younger than the decision")
    if not YES.match(asked[0][2]) or NO.search(asked[0][2]):
        raise ValueError(f"{row}: the answer {asked[0][2]!r} is not a plain yes")
    if found := LIMIT.search(rest):
        raise ValueError(f"{row} says {found[0]!r}: a limit, a condition or a standing approval; ask the user again")
    if re.search(r"freeze commit\W*[0-9a-f]{7}", rest, re.I):
        raise ValueError(f"{row} names a second freeze commit")
    return m, at[0]


def still_in_force(log: str, row: str) -> None:
    """ValueError if any later line names D-3 or this row. Later: further down, or a row with a higher number further up."""
    lines, mine = log.splitlines(), int(row[2:])
    at = next(i for i, x in enumerate(lines) if re.match(rf"\|\s*{row}\s*\|", x))
    names = re.compile(rf"\b{row}\b|{NAMES}", re.I)
    for i, x in enumerate(lines):
        n = re.match(r"\W*P-(\d+)\b", x)
        if i == at or not names.search(x) or not (i > at or n and int(n[1]) > mine):
            continue
        whole = rows(x)                                                       # empty: a row that is damaged, or no row at all
        if whole and (GAPS.match(whole[0][1]) or whole[0][1].startswith(INFO) and re.match(r"\**RECORDED\b", whole[0][2])):
            continue
        raise ValueError(f"{f'P-{n[1]}' if n else f'line {i + 1}'}, later than {row}, names D-3 or that row: a new row of the start is needed after it (RUN_CARD.md, \"The rows\")")


def freeze_commit(log: str, row: str, today: datetime.date | None = None) -> str:
    m, _ = plain_yes(rows(log), row, START, "the start", today or datetime.date.today())
    still_in_force(log, row)
    return m[1]


def gaps_accepted(log: str, row: str, start: str, gaps_sha: str, plans_sha: str, named: int, today: datetime.date | None = None) -> None:
    today, R = today or datetime.date.today(), rows(log)
    freeze_commit(log, start, today)
    m, i = plain_yes(R, row, GAPS, "the gaps", today)
    if i < next(n for n, x in enumerate(R) if x[0] == start):
        raise ValueError(f"{row} is older than the row of the start, {start}")
    if (m[1], m[2], int(m[3])) != (gaps_sha, plans_sha, named):
        raise ValueError(f"{row} speaks of another gap file, other plans or another number of named gaps")
    still_in_force(log, row)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["start", "gaps"])
    ap.add_argument("row")
    ap.add_argument("--log", type=Path, default=LOG)
    for x in ("--start", "--gaps", "--plans"):
        ap.add_argument(x, default="")
    ap.add_argument("--named", type=int, default=-1)
    a = ap.parse_args(argv)
    try:
        log = a.log.read_text(encoding="utf-8")
        if a.what == "start":
            print(freeze_commit(log, a.row))
        else:
            gaps_accepted(log, a.row, a.start, a.gaps, a.plans, a.named)
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
