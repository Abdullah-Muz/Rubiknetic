"""D-3: does a row of the decision log allow the planned-fault tours? Prints the freeze commit named in it; exit 2 and the reason otherwise. Standard library only.

  python -B approval.py P-NNN [--log FILE]

The row must (1) begin its text with "**D-3 may be started", (2) end with the status "APPROVED by the user YYYY-MM-DD" and nothing more, (3) name the freeze exactly once as: freeze commit `<7 to 40 hex digits>`, (4) not rest on a standing approval.
Rows that only mention D-3, prepare it, put it in an order or say that it is NOT covered do not begin like that. On 2026-12-30 no row of the log does.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

LOG = Path(__file__).resolve().parents[3] / "docs/DECISION_LOG.md"


def freeze_commit(log: str, row: str) -> str:
    """The commit; ValueError with the reason if the row does not allow the tours."""
    if not re.fullmatch(r"P-\d+", row or ""):
        raise ValueError(f"{row!r} is not the name of a row (P-NNN)")
    lines = [x for x in log.splitlines() if re.match(rf"\|\s*{row}\s*\|", x)]
    if len(lines) != 1:
        raise ValueError(f"{len(lines)} rows are called {row}")
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", lines[0].strip())[1:-1]]
    text, status = " | ".join(cells[1:-1]), cells[-1]
    if not text.startswith("**D-3 may be started"):
        raise ValueError(f"{row} does not begin with \"**D-3 may be started\"")
    if not re.fullmatch(r"APPROVED by the user \d{4}-\d{2}-\d{2}", status):
        raise ValueError(f"{row}: the status is {status!r}, not \"APPROVED by the user <date>\"")
    if re.search(r"standing approval|P-214", text, re.I):
        raise ValueError(f"{row} rests on a standing approval; D-3 needs an answer of its own")
    found = set(re.findall(r"freeze commit `([0-9a-f]{7,40})`", text))
    if len(found) != 1:
        raise ValueError(f"{row} names {len(found)} freeze commits; exactly one is needed: freeze commit `<hash>`")
    return found.pop()


def main(a: list[str]) -> int:
    log = Path(a[a.index("--log") + 1]) if "--log" in a else LOG
    try:
        print(freeze_commit(log.read_text(encoding="utf-8"), a[0] if a else ""))
    except (ValueError, OSError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
