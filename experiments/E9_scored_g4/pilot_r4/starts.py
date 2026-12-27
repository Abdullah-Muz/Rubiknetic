"""Practice round 4 (PR4): which starts are allowed, decided by a rule that needs no judgement (DESIGN_ROUND4.md, section 4). No result is read: only the launcher's own lines, the names in the ledger, the start logs and the kernel's lines.

  python -B starts.py begin LOGS RESULTS TRIALS     closes the start before, then allows the next one: prints its number (exit 0), "ended" (3: the run is complete), or the reason why the round is INCOMPLETE (4)
  python -B starts.py end   LOGS RESULTS TRIALS EXIT CTRL_C(0|1)
  python -B starts.py show  LOGS RESULTS TRIALS

How a start ended, first line that fits:
  complete               the runner ended with 0
  planned                exit 3 with the first record written and no INTERRUPTED line: the stop on purpose
  refused                the runner ended with 2: nothing was simulated
  outside: restart       no line about the end, and the computer (or its Linux) has been started again since
  outside: window        no line about the end: the launcher itself was ended (window closed, power cut)
  outside: by hand       Ctrl-C, or exit 129, 130 or 143
  outside: memory        a new kernel line "Out of memory: Killed process ..." or "oom-kill:" since the start
  outside: no memory     the runner waited in vain for free memory before a tour
  outside: killed        exit 137 without a kernel line: no program of ours sends that to itself
  inside                 anything else: an error or crash of the program, a worker that vanished without a kernel line
Rule: at most 6 starts of the runner; two "inside" in the same tour end the round (INCOMPLETE).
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
    return "outside: killed" if code == 137 else "inside"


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
    inside = [x["tour"] for x in closed if x["cause"] == "inside"]
    twice = sorted({t for t in inside if inside.count(t) > 1})
    if twice:
        return f"INCOMPLETE: tour {twice[0]} broke off twice from inside the program"
    if runner_starts >= MOST:
        return f"INCOMPLETE: {runner_starts} starts used, {MOST} are allowed"
    return None


def main(a: list[str]) -> int:
    what, logs, results, trials = a[0], Path(a[1]), Path(a[2]), Path(a[3])
    if what == "end":
        b = [x for x in lines(logs / "starts.jsonl") if x["what"] == "begin"][-1]
        K = kernel()
        new = K[K.index(b["kernel_last"]) + 1:] if b["kernel_last"] in K else K
        note(logs, what="end", k=b["k"], exit=int(a[4]), ctrl_c=a[5] == "1", records=len(lines(results / "LEDGER.txt")) or len(list(results.glob("PR4/s?????.json"))), oom=[x for x in new if OOM.search(x)][:5])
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
