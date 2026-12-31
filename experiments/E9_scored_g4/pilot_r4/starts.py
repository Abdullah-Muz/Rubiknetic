"""Practice round 4 (PR4): which starts are allowed, decided by a rule that needs no judgement (DESIGN_ROUND4.md, section 4). No result is read: only the launcher's own lines, the names in the ledger, the start logs and the kernel's lines.

  python -B starts.py begin LOGS RESULTS TRIALS     closes the start before, then allows the next one: prints its number (exit 0), "ended" (3: the run is complete), or the reason why the round is INCOMPLETE (4)
  python -B starts.py end   LOGS RESULTS TRIALS EXIT CTRL_C(0|1)
  python -B starts.py show  LOGS RESULTS TRIALS
  python -B starts.py overdue LOGS RESULTS TRIALS   writes INCOMPLETE if nobody has started again within 7 days of the last sign of life (exit 4); exit 0: not overdue
  python -B starts.py watch FILE PGID EVERY_S       notes the processes of this run while it runs (started and ended by run_pilot.sh)

How a start ended, first line that fits:
  complete               the runner ended with 0
  planned                exit 3 with the first record written and no INTERRUPTED line: the stop on purpose
  refused                the runner ended with 2: nothing was simulated
  outside: restart       no line about the end, and the computer (or its Linux) has been started again since
  outside: window        no line about the end: the launcher itself was ended (window closed, power cut)
  outside: by hand       Ctrl-C, or exit 129, 130 or 143
  outside: memory        the kernel killed a process OF THIS RUN for want of memory (how that is recognised: below)
  outside: no memory     the runner waited in vain for free memory before a tour
  outside: killed        exit 137 without a kernel line: no program of ours sends that to itself
  not known              a worker vanished, and the kernel did kill something for want of memory, but nothing that is clearly ours
  inside                 anything else: an error or crash of the program, a worker that vanished without a kernel line
Rule: at most 6 starts of the runner, the planned stop included, so four breaks are survived. The first "inside" or "not known" in a tour allows another start and is reported; a second one IN THE SAME TOUR, of either kind, ends the round (INCOMPLETE).

How a kill for memory is recognised as ours. The kernel's line ("Killed process N (name) total-vm:XkB") has process numbers of its own, not those seen inside Ubuntu, so the number says nothing. Every 5 seconds the launcher notes name and
VmSize (the same count as total-vm) of its own processes and of every other visible process called python..., and the kernel's new lines. A line is OURS if one of our processes has the same name, a size within 0.5 percent (about 6 MB for a
tour), and vanished within 30 seconds of the line. If another visible python process of that size vanished in that time, too, or none of ours fits: NOT OURS, so "not known"; never ours by guess. Width: in round 3 three python processes were
killed within three minutes; the one closest to ours in size was 1.0 percent larger and came 3 minutes later. What stays: a process in another Linux on this computer cannot be seen; if one of the same name and size were killed in the
same half minute in which ours crashed by itself, the crash would be called a kill.
Noted are names only if they are ours or python..., and no command lines; of other kills only their number.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

MOST = 6
KILL = re.compile(r"Killed process \d+ \((.*)\) total-vm:(\d+)kB")
STAMP = re.compile(r"^\[\s*(\d+\.\d+)\]")
WIDTH, APART_S, DAYS = 0.005, 30.0, 7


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


def stamp(line: str) -> float:
    m = STAMP.match(line)
    return float(m[1]) if m else 0.0


def newest() -> float:
    return max((stamp(x) for x in kernel()), default=0.0)


def ours(w: dict) -> tuple[int, int]:
    """(kills that are ours, other kills) in the notes of one start."""
    n = 0
    for k in w["kills"]:
        fits = [p for p in w["processes"].values() if p["name"] == k["name"] and abs(p["kb"] - k["kb"]) <= WIDTH * k["kb"] and p["gone"] and abs(k["seen"] - p["last"]) <= APART_S]
        n += any(p["ours"] for p in fits) and all(p["ours"] for p in fits)
    return n, len(w["kills"]) - n


def look(w: dict, group: int, since: float, now: float) -> None:
    """One look at all processes and at the kernel's new lines."""
    P, there = w["processes"], set()
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            a, b = (d / "stat").read_text().rsplit(")", 1)
            name, mine = a.split("(", 1)[1], int(b.split()[2]) == group
            if not mine and not name.startswith("python"):
                continue
            kb = next(int(x.split()[1]) for x in (d / "status").read_text().splitlines() if x.startswith("VmSize:"))
            born = b.split()[19]
        except (OSError, IndexError, ValueError, StopIteration):
            continue
        key = f"{d.name}.{born}"
        there.add(key)
        P[key] = {"name": name, "ours": mine, "first": P.get(key, {}).get("first", now), "last": now, "kb": kb, "gone": False}
    for key in P.keys() - there:
        P[key]["gone"] = True
    names = {p["name"] for p in P.values()}
    for x in kernel():
        m, t = KILL.search(x), stamp(x)
        if m and t > since and t not in [k["at"] for k in w["kills"]]:
            w["kills"].append({"at": t, "seen": now, "name": m[1] if m[1] in names else "another", "kb": int(m[2])})


def watch(file: Path, group: int, every_s: float) -> None:
    """Notes until it is told to end or its parent is gone; one last look then."""
    w, since, parent, stop = {"processes": {}, "kills": []}, newest(), os.getppid(), []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))
    while True:
        last = bool(stop) or os.getppid() != parent
        look(w, group, since, time.time())
        part = file.with_suffix(".part")
        part.write_text(json.dumps(w) + "\n", encoding="utf-8")
        os.replace(part, file)
        if last:
            return
        t = time.monotonic() + every_s
        while time.monotonic() < t and not stop:
            time.sleep(min(0.2, every_s))


def silent_days(logs: Path) -> float:
    """Days since the last sign of life of a round: its last noted line, or the last change of a start's log."""
    f = [logs / "starts.jsonl", *logs.glob("start*.log")]
    return (float(os.environ.get("PR4_NOW", time.time())) - max(x.stat().st_mtime for x in f if x.is_file())) / 86400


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
    if end.get("kills_ours"):
        return "outside: memory"
    if interrupted and "low memory before tour" in interrupted.group():
        return "outside: no memory"
    if code == 137:
        return "outside: killed"
    return "not known" if end.get("kills_others") and interrupted and "BrokenProcessPool" in interrupted.group() else "inside"


def close(logs: Path, results: Path, trials: Path) -> list[dict]:
    """Writes the cause of the last start, if it is still missing; returns all closed starts."""
    L = lines(logs / "starts.jsonl")
    begins, ends, closed = ({x["k"]: x for x in L if x["what"] == w} for w in ("begin", "end", "closed"))
    for k, b in begins.items():
        if k not in closed:
            f = logs / f"start{k}.log"
            c = cause(b, ends.get(k), f.read_text(encoding="utf-8", errors="replace") if f.is_file() else "", boot())
            closed[k] = note(logs, what="closed", k=k, cause=c, tour=in_flight(results, trials))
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
    if a[0] == "watch":
        watch(Path(a[1]), int(a[2]), float(a[3]))
        return 0
    what, logs, results, trials = a[0], Path(a[1]), Path(a[2]), Path(a[3])
    if what == "overdue":
        n = silent_days(logs) if (logs / "starts.jsonl").is_file() and not any((logs / x).exists() for x in ("PILOT_DONE", "PILOT_INCOMPLETE")) else 0
        if n <= DAYS:
            return 0
        text = f"INCOMPLETE: nobody has started the round again within {DAYS} days (silent for {n:.1f})"
        (logs / "PILOT_INCOMPLETE").write_text(text + "\n", encoding="utf-8")
        print(text)
        return 4
    if what == "end":
        b = [x for x in lines(logs / "starts.jsonl") if x["what"] == "begin"][-1]
        f = logs / f"watch{b['k']}.json"
        n = ours(json.loads(f.read_bytes())) if f.is_file() else (0, sum(bool(KILL.search(x)) and stamp(x) > b["kernel_at"] for x in kernel()))
        note(logs, what="end", k=b["k"], exit=int(a[4]), ctrl_c=a[5] == "1", records=len(lines(results / "LEDGER.txt")) or len(list(results.glob("PR4/s?????.json"))), kills_ours=n[0], kills_others=n[1])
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
        k = 1 + max([x["k"] for x in closed], default=0)
        note(logs, what="begin", k=k, runner_starts=len(lines(results / "STARTS.txt")), boot=boot(), kernel_at=newest())
        print(k)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
