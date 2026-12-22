"""D58: the PR3 run-ended declaration (review finding 8; second review finding 2; ruling V5), checked in place of a
missing pilot_r3/logs/PILOT_DONE. The one implementation: tools/post_pr3_lib.py (declare-ended, check-ended),
pilot_cfg.py, run_offline.sh, replay_pr3.py, fill_brief.py and apply_rulings.py all use it.

Written 2026-12-22 after PR3 launched (17:16:02Z, main 49cac47) and before any PR3 record was read; tightened the same
day after the second review (docs/REVIEW2_AFTER_PR3_TOOLS_2026-12-22.md, 960fc48), still before any PR3 record was read.

run_pilot.sh writes PILOT_DONE only when it ends by itself (not after Ctrl-C, a reboot or a manual resume), and nobody
writes PILOT_DONE by hand. For a PR3 run that was interrupted or abandoned, the user records the end in a decision-log
row, and `tools/post_pr3.sh --declare-ended P-<row>` (after its process check) writes the declaration outside
pilot_r3/: the main tree's experiments/D36_pilot_report/results/pr3_run_ended.json. A declaration is valid only if,
at the time it is checked:
  * it is a PR3 declaration (label PR3, pilot_done_present false) and does not lie under pilot_r2/ or pilot_r3/;
  * LOGS/PILOT_DONE is still absent;
  * its row exists in <repo>/docs/DECISION_LOG.md (a line starting "| P-<n> |"; repo = LOGS/../../../..);
  * its launch commit and launch time are those of LOGS/HEAD_at_launch.txt (one commit on every head line; the last
    launch_utc line), and it was declared at or after that launch time;
  * the run has not moved since it was declared: the number of lines of STARTS.txt (LOGS/../run/results/STARTS.txt)
    and the list of LOGS/start*.log files are the ones recorded in it. So a declaration made before a later (manual)
    resume is no longer valid; after that resume has ended, a new declaration under a new row is needed.
Ruling V5 (PR3_RULINGS_BEFORE_READING.md, addendum 2): a declared run never reads PASS (post_pr3_lib.py reading).
Tests only: LOGS defaults to the main tree's pilot_r3/logs (DEFAULT_LOGS); tests pass a synthetic folder.

  python -B run_ended.py FILE [LOGS]    exit 0 and one line if FILE is a valid PR3 declaration, else exit 2
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DEFAULT = Path("/mnt/c/dev/Rubiknetic/experiments/D36_pilot_report/results/pr3_run_ended.json")
DEFAULT_LOGS = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/logs")
ROW_RE = r"P-\d{3,}"
TIME_RE = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ"


class NotDeclared(Exception):
    pass


def decision_log(logs) -> Path:
    return Path(logs).resolve().parents[3] / "docs" / "DECISION_LOG.md"


def row_exists(row: str, logs) -> bool:
    """True iff ROW is a row of the decision log of the repository that holds LOGS (read only)."""
    p = decision_log(logs)
    if not re.fullmatch(ROW_RE, str(row or "")) or not p.is_file():
        return False
    return any(ln.startswith(f"| {row} |") for ln in p.read_text(encoding="utf-8", errors="replace").splitlines())


def snapshot(logs) -> dict:
    """The launch and start state a declaration is tied to (HEAD_at_launch.txt, STARTS.txt, start*.log)."""
    L = Path(logs)
    h = L / "HEAD_at_launch.txt"
    if not h.is_file():
        raise NotDeclared(f"{h} is missing (run_pilot.sh writes it at launch)")
    lines = [ln.split() for ln in h.read_text(encoding="utf-8", errors="replace").splitlines()]
    heads = sorted({x[1] for x in lines if len(x) == 2 and x[0] == "head"})
    times = [x[1] for x in lines if len(x) == 2 and x[0] == "launch_utc"]
    if len(heads) != 1 or not times or not re.fullmatch(TIME_RE, times[-1]):
        raise NotDeclared(f"{h}: expected one launch commit and a launch_utc line, got heads {heads}, times {times}")
    starts = L.parent / "run" / "results" / "STARTS.txt"
    n = (sum(1 for ln in starts.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())
         if starts.is_file() else 0)
    return {"launch_commit": heads[0], "launch_utc": times[-1], "n_starts_lines": n,
            "start_logs": sorted(p.name for p in L.glob("start*.log"))}


def declare(logs, row: str, now_utc: str) -> dict:
    """The declaration to write (post_pr3.sh --declare-ended has checked the process list first)."""
    L = Path(logs)
    if (L / "PILOT_DONE").exists():
        raise NotDeclared(f"{L}/PILOT_DONE exists: the run ended normally; no declaration is needed")
    if not re.fullmatch(ROW_RE, str(row or "")):
        raise NotDeclared(f"the decision-log row must look like P-219, got {row!r}")
    if not row_exists(row, L):
        raise NotDeclared(f"row {row} is not in {decision_log(L)}: the user records the end of the run there first")
    s = snapshot(L)
    if not re.fullmatch(TIME_RE, str(now_utc)) or now_utc < s["launch_utc"]:
        raise NotDeclared(f"declaration time {now_utc!r} is before the launch {s['launch_utc']}")
    return {"label": "PR3", "kind": "PR3 run ended without PILOT_DONE (interrupted or abandoned)", "row": row,
            "declared_utc": now_utc, "pilot_done_present": False, **s,
            "note": "written by tools/post_pr3.sh --declare-ended after its process check; not a PILOT_DONE (only "
                    "run_pilot.sh writes PILOT_DONE); valid only while PILOT_DONE is absent, the row exists and the "
                    "launch and start state recorded here is unchanged; ruling V5: a declared run never reads PASS"}


def check(path, logs=None) -> dict:
    """The declaration as a dict, or NotDeclared with the reason."""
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
    L = Path(logs) if logs is not None else DEFAULT_LOGS
    if (L / "PILOT_DONE").exists():
        raise NotDeclared(f"{L}/PILOT_DONE exists: the run ended normally; the declaration {p} does not apply")
    if not row_exists(str(d["row"]), L):
        raise NotDeclared(f"{p}: row {d['row']} is not in {decision_log(L)}")
    now = snapshot(L)
    for k in ("launch_commit", "launch_utc"):
        if d.get(k) != now[k]:
            raise NotDeclared(f"{p}: {k} {d.get(k)!r} is not this run's {now[k]!r} ({L}/HEAD_at_launch.txt)")
    if not re.fullmatch(TIME_RE, str(d.get("declared_utc"))) or d["declared_utc"] < now["launch_utc"]:
        raise NotDeclared(f"{p}: declared {d.get('declared_utc')!r}, before the launch {now['launch_utc']}")
    for k in ("n_starts_lines", "start_logs"):
        if d.get(k) != now[k]:
            raise NotDeclared(f"{p}: {k} was {d.get(k)!r} when declared and is {now[k]!r} now: the run moved after the "
                              f"declaration (a later resume); a new declaration under a new row is needed")
    return d


def describe(d: dict, path) -> str:
    return f"PR3 ended without PILOT_DONE: declaration {path} under {d['row']} ({d.get('declared_utc')})"


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        print("usage: run_ended.py FILE [LOGS]", file=sys.stderr)
        sys.exit(2)
    try:
        print(describe(check(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None), sys.argv[1]))
    except NotDeclared as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        sys.exit(2)
