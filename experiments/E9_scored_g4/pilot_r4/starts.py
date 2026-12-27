"""Practice round 4 (PR4): which starts are allowed, decided by a rule that needs no judgement (DESIGN_ROUND4.md, section 4). No result is read: only the launcher's own lines, the names in the ledger, the start logs and the kernel's lines.

  python -B starts.py begin LOGS RESULTS TRIALS     closes the start before, then allows the next one: prints its number (exit 0), "ended" (3: the run is complete), or the reason why the round is INCOMPLETE (4)
  python -B starts.py end   LOGS RESULTS TRIALS EXIT CTRL_C(0|1)
  python -B starts.py show  LOGS RESULTS TRIALS
  python -B starts.py pids  FILE PGID EVERY_S       notes the processes of this run while it runs (started and ended by run_pilot.sh)

How a start ended, first line that fits:
  complete               the runner ended with 0
  planned                exit 3 with the first record written and no INTERRUPTED line: the stop on purpose
  refused                the runner ended with 2: nothing was simulated
  outside: restart       no line about the end, and the computer (or its Linux) has been started again since
  outside: window        no line about the end: the launcher itself was ended (window closed, power cut)
  outside: by hand       Ctrl-C, or exit 129, 130 or 143
  outside: memory        a new kernel line about a process killed for want of memory names a process OF THIS RUN (the launcher notes them while it runs)
  outside: no memory     the runner waited in vain for free memory before a tour
  outside: killed        exit 137 without a kernel line: no program of ours sends that to itself
  not known              a worker vanished, and the kernel did kill something for want of memory, but nothing that was noted as ours
  inside                 anything else: an error or crash of the program, a worker that vanished without a kernel line
Rule: at most 6 starts of the runner, the planned stop included, so four breaks are survived. The first "inside" or "not known" in a tour allows another start and is reported; a second one IN THE SAME TOUR, of either kind, ends the round (INCOMPLETE).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

MOST = 6
OOM = re.compile(r"Out of memory: Killed process|oom-kill:|Memory cgroup out of memory")
PID = re.compile(r"Killed process (\d+)|\bpid=(\d+)")


def boot() -> str:
    return os.environ.get("PR4_BOOT") or Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def kernel() -> list[str]:
    if os.environ.get("PR4_KERNEL"):
        return Path(os.environ["PR4_KERNEL"]).read_text().splitlines()
    c = subprocess.run(["dmesg"], capture_output=True, text=True, errors="replace")
    return c.stdout.splitlines() if c.returncode == 0 else ["dmesg cannot be read"]


def lines(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []


def note(logs: Path, **entry) -> dict:
    entry = {**entry, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(logs / "starts.jsonl", "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entry) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return entry


def in_flight(results: Path, trials: Path) -> str | None:
    """The first tour of the list without a line in the ledger; only names are read there."""
    done = {x["tid"] for x in lines(results / "LEDGER.txt")}
    return next((t["tid"] for t in json.loads(trials.read_bytes())["trials"] if t["tid"] not in done), None)


def killed(lines_: list, ours: set) -> tuple[list, list]:
    """(lines about a process of this run, lines about another one)."""
    mine = [x for x in lines_ if (m := PID.search(x)) and int(m[1] or m[2]) in ours]
    return mine, [x for x in lines_ if x not in mine]


def note_pids(file: Path, group: int, every_s: float) -> None:
    """Appends every process of the launcher's group once; ends with its parent."""
    seen, parent = set(), os.getppid()
    while os.getppid() == parent:
        for p in Path("/proc").iterdir():
            if p.name.isdigit() and p.name not in seen:
                try:
                    same = int((p / "stat").read_text().rsplit(")", 1)[1].split()[2]) == group
                except (OSError, IndexError, ValueError):
                    continue
                if same:
                    seen.add(p.name)
                    with open(file, "a", encoding="utf-8") as f:
                        f.write(p.name + "\n")
        time.sleep(every_s)


def cause(begin: dict, end: dict | None, log: str, now_boot: str) -> str:
    if end is None:
        return "outside: restart" if now_boot != begin["boot"] else "outside: window"
    code, interrupted = end["exit"], re.search(r"^INTERRUPTED after .*$", log, re.M)
    if code == 0:
        return "complete"
    if code == 3 and not interrupted and not end["ctrl_c"] and end["records"] == 1:
        return "planned"
    if code == 2:
        return "refused"
    if end["ctrl_c"] or code in (129, 130, 143):
        return "outside: by hand"
    if end["oom"]:
        return "outside: memory"
    if interrupted and "low memory before tour" in interrupted.group():
        return "outside: no memory"
    if code == 137:
        return "outside: killed"
    return "not known" if end.get("oom_others") and interrupted and "BrokenProcessPool" in interrupted.group() else "inside"


def close(logs: Path, results: Path, trials: Path) -> list[dict]:
    """Writes the cause of the last start, if it is still missing; returns all closed starts."""
    L = lines(logs / "starts.jsonl")
    begins, ends, closed = ({x["k"]: x for x in L if x["what"] == w} for w in ("begin", "end", "closed"))
    for k, b in begins.items():
        if k not in closed:
            f = logs / f"start{k}.log"
            c = cause(b, ends.get(k), f.read_text(encoding="utf-8", errors="replace") if f.is_file() else "", boot())
            closed[k] = note(logs, what="closed", k=k, cause=c, tour=in_flight(results, trials), kernel=(ends.get(k) or {}).get("oom", []))
    return [closed[k] for k in sorted(closed)]


def verdict(closed: list[dict], runner_starts: int) -> str | None:
    """None: another start is allowed."""
    if any(x["cause"] == "complete" for x in closed):
        return "ended"
    inside = [x["tour"] for x in closed if x["cause"] in ("inside", "not known")]
    twice = sorted({t for t in inside if inside.count(t) > 1})
    if twice:
        return f"INCOMPLETE: tour {twice[0]} broke off twice, and not clearly from outside"
    if runner_starts >= MOST:
        return f"INCOMPLETE: {runner_starts} starts used, {MOST} are allowed"
    return None


def main(a: list[str]) -> int:
    if a[0] == "pids":
        note_pids(Path(a[1]), int(a[2]), float(a[3]))
        return 0
    what, logs, results, trials = a[0], Path(a[1]), Path(a[2]), Path(a[3])
    if what == "end":
        b = [x for x in lines(logs / "starts.jsonl") if x["what"] == "begin"][-1]
        K = kernel()
        new = K[K.index(b["kernel_last"]) + 1:] if b["kernel_last"] in K else K
        f = logs / f"pids{b['k']}.txt"
        mine, others = killed([x for x in new if OOM.search(x)], {int(x) for x in f.read_text().split()} if f.is_file() else set())
        note(logs, what="end", k=b["k"], exit=int(a[4]), ctrl_c=a[5] == "1", records=len(lines(results / "LEDGER.txt")) or len(list(results.glob("PR4/s?????.json"))), oom=mine[:5], oom_others=others[:5])
        return 0
    closed = close(logs, results, trials)
    v = verdict(closed, len(lines(results / "STARTS.txt")))
    if what == "show" or v:
        for x in closed:
            print(f"start {x['k']}: {x['cause']}" + (f", tour {x['tour']}" if x["tour"] else ""))
    if v:
        print(v)
        return 3 if v == "ended" else 4
    if what == "begin":
        K = kernel()
        k = 1 + max([x["k"] for x in closed], default=0)
        note(logs, what="begin", k=k, runner_starts=len(lines(results / "STARTS.txt")), boot=boot(), kernel_last=K[-1] if K else "")
        print(k)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
