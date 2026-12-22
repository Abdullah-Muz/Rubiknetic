"""D58: the PR3 run-ended declaration (review finding 8), checked in place of a missing pilot_r3/logs/PILOT_DONE.

Written 2026-12-22 after PR3 launched (17:16:02Z, main 49cac47) and before any PR3 record was read.

run_pilot.sh writes PILOT_DONE only when it ends by itself (not after Ctrl-C, a reboot or a manual resume), and nobody
writes PILOT_DONE by hand. For a PR3 run that was interrupted or abandoned, the user records the end in a decision-log
row and `tools/post_pr3.sh --declare-ended P-<row>` writes a declaration file outside pilot_r3/ (by default the main
tree's experiments/D36_pilot_report/results/pr3_run_ended.json) after checking that no run.py / seq_tour /
run_pilot.sh process is alive and PILOT_DONE is absent. The D58 tools accept that file, validated here, where they
would otherwise need PILOT_DONE, and say so in their output.

  python -B run_ended.py FILE     exit 0 and one line if FILE is a valid PR3 declaration, else exit 2
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DEFAULT = Path("/mnt/c/dev/Rubiknetic/experiments/D36_pilot_report/results/pr3_run_ended.json")
ROW_RE = r"P-\d{3,}"


class NotDeclared(Exception):
    pass


def check(path) -> dict:
    """The declaration as a dict, or NotDeclared with the reason (same rules as tools/post_pr3_lib.py check_ended)."""
    p = Path(path)
    parts = Path(str(p).replace("\\", "/")).parts
    if "pilot_r2" in parts or "pilot_r3" in parts:
        raise NotDeclared(f"{p}: a declaration never lies under pilot_r2/ or pilot_r3/")
    if not p.is_file():
        raise NotDeclared(f"{p} does not exist (written only by tools/post_pr3.sh --declare-ended P-<row>)")
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise NotDeclared(f"{p} is not readable JSON: {e}") from e
    if not (isinstance(d, dict) and d.get("label") == "PR3" and d.get("pilot_done_present") is False
            and re.fullmatch(ROW_RE, str(d.get("row"))) and d.get("launch_commit")):
        raise NotDeclared(f"{p} is not a PR3 run-ended declaration")
    return d


def describe(d: dict, path) -> str:
    return f"PR3 ended without PILOT_DONE: declaration {path} under {d['row']} ({d.get('declared_utc')})"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: run_ended.py FILE", file=sys.stderr)
        sys.exit(2)
    try:
        print(describe(check(sys.argv[1]), sys.argv[1]))
    except NotDeclared as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        sys.exit(2)
