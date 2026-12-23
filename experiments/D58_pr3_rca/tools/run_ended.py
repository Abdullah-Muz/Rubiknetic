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
  * LOGS/PILOT_DONE is still absent, or (a dead start) it exists, the declaration says so and names the highest start
    k, and start<k>.log still has no "start<k> exit N" line;
  * its row exists in <repo>/docs/DECISION_LOG.md (a line starting "| P-<n> |"; repo = LOGS/../../../..);
  * its launch commit and launch time are those of LOGS/HEAD_at_launch.txt (one commit on every head line; the last
    launch_utc line), and it was declared at or after that launch time;
  * the run has not moved since it was declared: the number of lines of STARTS.txt (LOGS/../run/results/STARTS.txt)
    and the list of LOGS/start*.log files are the ones recorded in it. So a declaration made before a later (manual)
    resume is no longer valid; after that resume has ended, a new declaration under a new row is needed.
Ruling V5 (PR3_RULINGS_BEFORE_READING.md, addendum 2): a declared run never reads PASS (post_pr3_lib.py reading).
A dead start (ruling V8 review, docs/REVIEW_V8_TOOLS_2026-12-23.md H2; added 2026-12-23 while start 3 ran, before any
PR3 record was opened): start 2 wrote PILOT_DONE, so if start 3 (or any highest start k) dies without its
"start<k> exit N" line (a killed terminal, a reboot, a WSL shutdown) PILOT_DONE exists but the run never ended by itself.
Such a run may be declared too, with pilot_done_present true and dead_start k, only while the highest start log still
has no exit line of its own and no runner process is alive. V8 does not cover it (it is a second event): it never
reads PASS, its records are still reported, and the decision goes back to the user.
Tests only: LOGS defaults to the main tree's pilot_r3/logs (DEFAULT_LOGS); tests pass a synthetic folder.

  python -B run_ended.py FILE [LOGS]    exit 0 and one line if FILE is a valid PR3 declaration, else exit 2
  python -B run_ended.py --pilot-ended LOGS [--proc DIR]
                                        exit 0 if PR3 has ended with PILOT_DONE present (pilot_ended), else 3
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


def top_start_log(logs) -> tuple[int, Path] | None:
    """(k, start<k>.log) of the highest start log, by number; None if there is none."""
    logs_k = sorted((int(m.group(1)), p) for p in Path(logs).glob("start*.log")
                    if (m := re.fullmatch(r"start(\d+)\.log", p.name)))
    return logs_k[-1] if logs_k else None


def exit_lines(path: Path, k: int) -> list[str]:
    """The values N of the lines "start<k> exit N" of start<k>.log (run_pilot.sh / the manual resume write one)."""
    out = []
    for x in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.fullmatch(EXIT_RE, x.strip())
        if m and int(m.group(1)) == k:
            out.append(m.group(2))
    return out


def dead_start(logs) -> int | None:
    """k if PILOT_DONE exists, the highest start log start<k>.log is a manual resume (k >= 3) with no exit line of its
    own, and start<k-1>.log has its exit line (run_pilot.sh writes PILOT_DONE once, after start 2's exit line): a start
    that died. Else None."""
    L = Path(logs)
    top = top_start_log(L)
    if not (L / "PILOT_DONE").exists() or top is None or top[0] < 3:
        return None
    k, p = top
    prev = L / f"start{k - 1}.log"
    if not prev.is_file() or not exit_lines(prev, k - 1):
        return None
    return k if not exit_lines(p, k) else None


def declare(logs, row: str, now_utc: str, proc=None) -> dict:
    """The declaration to write (post_pr3.sh --declare-ended has checked the process list first; with PROC the
    runner-process check of pilot_ended is repeated here)."""
    L = Path(logs)
    dead = dead_start(L)
    if (L / "PILOT_DONE").exists() and dead is None:
        raise NotDeclared(f"{L}/PILOT_DONE exists and this is not a dead start (a start k >= 3 without its exit line after "
                          f"start k-1's exit line): the run ended normally, or the start logs contradict PILOT_DONE; "
                          f"no declaration (report to the user)")
    if proc is not None:
        alive = runner_pids(proc, L.resolve().parents[3])
        if alive:
            raise NotDeclared(runner_text(alive, proc))
    if not re.fullmatch(ROW_RE, str(row or "")):
        raise NotDeclared(f"the decision-log row must look like P-219, got {row!r}")
    if not row_exists(row, L):
        raise NotDeclared(f"row {row} is not in {decision_log(L)}: the user records the end of the run there first")
    s = snapshot(L)
    if not re.fullmatch(TIME_RE, str(now_utc)) or now_utc < s["launch_utc"]:
        raise NotDeclared(f"declaration time {now_utc!r} is before the launch {s['launch_utc']}")
    kind = ("PR3 run ended without PILOT_DONE (interrupted or abandoned)" if dead is None else
            f"PR3 start {dead} died without its exit line (PILOT_DONE is start {dead - 1}'s); V8 does not cover this")
    return {"label": "PR3", "kind": kind, "row": row,
            "declared_utc": now_utc, "pilot_done_present": dead is not None, "dead_start": dead, **s,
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
    if not (isinstance(d, dict) and d.get("label") == "PR3" and isinstance(d.get("pilot_done_present"), bool)
            and re.fullmatch(ROW_RE, str(d.get("row"))) and d.get("launch_commit")):
        raise NotDeclared(f"{p} is not a PR3 run-ended declaration")
    L = Path(logs) if logs is not None else DEFAULT_LOGS
    present = (L / "PILOT_DONE").exists()
    if present and not d["pilot_done_present"]:
        raise NotDeclared(f"{L}/PILOT_DONE exists (the run ended normally, or a start died after it): the declaration {p} "
                          f"was made without it and does not apply")
    if not present and d["pilot_done_present"]:
        raise NotDeclared(f"{L}/PILOT_DONE does not exist, but the declaration {p} was made with it")
    if present and (d.get("dead_start") is None or dead_start(L) != d.get("dead_start")):
        raise NotDeclared(f"{p}: a dead-start declaration for start {d.get('dead_start')!r}, but the highest start log "
                          f"now {'has its exit line' if dead_start(L) is None else 'is start ' + str(dead_start(L))}")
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
    if d.get("dead_start") is not None:
        return (f"PR3 start {d['dead_start']} died without its exit line (PILOT_DONE is an earlier start's): declaration "
                f"{path} under {d['row']} ({d.get('declared_utc')}); V8 does not cover this; never PASS")
    return f"PR3 ended without PILOT_DONE: declaration {path} under {d['row']} ({d.get('declared_utc')})"


# ---- "ended" test for a PILOT_DONE that exists (ruling V8; written 2026-12-23 after PR3's start 2 was killed and before
# any PR3 record was opened). run_pilot.sh writes PILOT_DONE after EVERY start, whatever its exit code, so after an
# unplanned stop and a manual resume (start 3) PILOT_DONE exists while the run is still alive. PR3 has ended only if
# ALL hold: PILOT_DONE exists; the highest start log start<k>.log has its "start<k> exit N" line (run_pilot.sh writes
# it last); and no runner process is alive (`runner_pids`). Every tool that took PILOT_DONE as proof of the end calls
# this (post_pr3.sh through post_pr3_lib.py, readings_pr3.sh, replay_pr3.py, fill_brief.py,
# tools/compute_cap_projection.py).
RUNNER_MARKS = ("pilot_r3/run_pilot.sh",)
RUNPY_MARKS = ("E9_scored_g4/run.py", "pilot_r3/trials.json")          # both: a PR3 run.py (a viewer of trials.json is not)
SPAWN_MARKS = ("multiprocessing.spawn", "multiprocessing.resource_tracker")
EXIT_RE = r"start(\d+) exit (-?\d+)\s*"


def _cmd(proc: Path, pid: str) -> str | None:
    try:
        return (proc / pid / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
    except OSError:
        return None


def _ppid(proc: Path, pid: str) -> str | None:
    try:
        return (proc / pid / "stat").read_text(encoding="utf-8", errors="replace").rsplit(")", 1)[1].split()[1]
    except (OSError, IndexError):
        return None


def _cwd(proc: Path, pid: str) -> str | None:
    try:
        return str((proc / pid / "cwd").resolve(strict=True))
    except (OSError, RuntimeError):
        return None


def runner_pids(proc, repo) -> list[str]:
    """PR3 runner processes alive in PROC (a /proc folder; tests pass a fabricated one): run_pilot.sh of pilot_r3, a
    run.py naming pilot_r3's trial list, and their multiprocessing spawn / resource_tracker children; a spawn /
    resource_tracker python also counts whatever its parent (an orphan under pid 1, under `systemd --user`, or any
    other) when its working directory is REPO (review L1). A viewer of pilot_r3/trials.json (less, an editor) is not a
    runner (review L4). A process whose command line cannot be read is not this user's and is skipped. Raises
    NotDeclared if PROC cannot be listed (nothing is assumed)."""
    P = Path(proc)
    try:
        pids = [p.name for p in P.iterdir() if p.name.isdigit()]
    except OSError as e:
        raise NotDeclared(f"the process folder {P} cannot be listed ({e}): nothing is assumed") from e
    cmds = {pid: _cmd(P, pid) for pid in pids}
    runners = {pid for pid, c in cmds.items() if c and (any(m in c for m in RUNNER_MARKS)
                                                        or all(m in c for m in RUNPY_MARKS))}
    repo_s = str(Path(repo).resolve())
    out = set(runners)
    for pid, c in cmds.items():
        if not c or not any(m in c for m in SPAWN_MARKS):
            continue
        if _ppid(P, pid) in runners or _cwd(P, pid) == repo_s:
            out.add(pid)
    return sorted(out, key=int)


def runner_text(alive: list[str], proc) -> str:
    """The refusal for live runner processes, with each command line and what to do (review L4)."""
    P = Path(proc)
    lines = []
    for pid in alive:
        c = (_cmd(P, pid) or "?")[:160]
        what = ("a PR3 runner: PR3 (or a resume) is still running; wait for it to end" if
                (any(m in c for m in RUNNER_MARKS) or all(m in c for m in RUNPY_MARKS)) else
                f"a multiprocessing worker of PR3 (parent {_ppid(P, pid)}): if its run.py is gone, it is a leftover of a "
                f"hard stop; report it to the user, who decides whether to stop it (kill {pid}); never ignore it")
        lines.append(f"  {pid}: {c}\n      -> {what}")
    return f"PR3 runner processes are alive in {proc}: {alive}\n" + "\n".join(lines)


def pilot_ended(logs, proc="/proc") -> tuple[bool, str]:
    """(True, why) iff PR3 has ended with PILOT_DONE present (see above); else (False, the first unmet condition)."""
    L = Path(logs)
    if not (L / "PILOT_DONE").exists():
        return False, f"{L}/PILOT_DONE does not exist"
    top_ = top_start_log(L)
    if top_ is None:
        return False, f"{L} has no start<k>.log"
    k, top = top_
    starts = L.parent / "run" / "results" / "STARTS.txt"                   # review L2: line count only
    n = (sum(1 for ln in starts.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())
         if starts.is_file() else 0)
    if n > k:
        return False, (f"STARTS.txt has {n} start lines but the highest start log is {top.name}: a start log is "
                       f"missing; nothing is assumed (report to the user)")
    ex = exit_lines(top, k)
    if not ex:
        return False, (f"{top.name} has no 'start{k} exit N' line: start {k} is still running, or it died without "
                       f"its exit line (terminal killed, reboot, WSL shutdown). PILOT_DONE stays from an earlier start "
                       f"after a manual resume. If no runner is alive and start {k} is gone: runbook list F step 1b "
                       f"(the user records it in a row, then --declare-ended; V8 does not cover this, never PASS). "
                       f"Never write an exit line or PILOT_DONE by hand")
    if len(ex) > 1:                                                          # review L3
        return False, f"{top.name} has {len(ex)} 'start{k} exit N' lines ({ex}): not a log run_pilot.sh writes; report"
    try:
        alive = runner_pids(proc, L.resolve().parents[3])
    except NotDeclared as e:
        return False, str(e)
    if alive:
        return False, runner_text(alive, proc)
    return True, f"PILOT_DONE present, {top.name} ends with 'start{k} exit {ex[-1]}', no runner process alive"


if __name__ == "__main__":
    if len(sys.argv) in (3, 5) and sys.argv[1] == "--pilot-ended" and (len(sys.argv) == 3 or sys.argv[3] == "--proc"):
        ok, why = pilot_ended(sys.argv[2], sys.argv[4] if len(sys.argv) == 5 else "/proc")
        print(("PR3 ended: " if ok else "NOT ENDED: ") + why, file=sys.stdout if ok else sys.stderr)
        sys.exit(0 if ok else 3)
    if len(sys.argv) not in (2, 3):
        print("usage: run_ended.py FILE [LOGS]", file=sys.stderr)
        sys.exit(2)
    try:
        print(describe(check(sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else None), sys.argv[1]))
    except NotDeclared as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        sys.exit(2)
