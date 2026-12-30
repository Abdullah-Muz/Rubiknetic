"""Evidence recorder for the G4 scored run (rule 5 of docs/G4_SCORED_RUN_CRASH_PREP.md on g7-stranger-test; PROPOSAL).

Written 2026-12-23 after PR3's start 2 was ended by another job's memory use, while PR3's start 3 ran, before any PR3
record was opened; revised the same day after the independent review (docs/REVIEW_CRASH_RULES_2026-12-23.md on
g4-post-pr3-plan, findings 1, 2, 7-9, 11-13, 17) and after its closure check (N1, N4, N5, finding 11's partial
write). Tests: tools/test_scored_run_recorder.py (FREEZE_COMMIT_EDITS.md section 2.10). Not a frozen path, never
imported by the runner, the verdict or any test of them.

While the scored run and its §7.6 re-runs go on it appends one JSON line per event to a file OUTSIDE the repository:
  sample   every 30 s, every 5 s while MemAvailable is below 3 GB, written after that cycle's `dmesg` was read:
           MemTotal, MemAvailable, SwapFree, SwapTotal, the kernel's out-of-memory kill counter (oom_kill in
           /proc/vmstat), the number of counted kills since the recorder (re)started for which no "Killed process"
           line was seen ("oom_kills_without_line") and whether that number rose in this cycle, the boot id, the free
           space on the results' disk, the runner's process ids, each of THIS run's workers (a process whose
           environment carries run.py's RUNNER_ENV marker with this run's results folder, or a folder under its
           selfcheck_runs, as value: name, VmSize, RssAnon, VmSwap, own memory = RssAnon + VmSwap, oom_score_adj), and
           the ten largest other processes by resident plus swap memory (names and sizes only, never command lines;
           workers of other runs with the marker count as other processes);
  kernel   each new line from `dmesg` (readable without administrator rights on this machine, FACT 2026-12-23) of an
           out-of-memory event or a crash: "invoked oom-killer", "Out of memory", "Killed process", "oom-kill:",
           "oom_reaper", "segfault", "traps:", "general protection", and WSL's "CaptureCrash" lines ("Capturing crash
           for pid: N, executable: …, signal: 11"). WSL writes those as user messages: they are in `dmesg` and in
           /var/log/syslog, never in /var/log/kern.log. A CaptureCrash line names the process id as seen inside WSL;
           the line carries "capture_pid" and "capture_pid_of_run": whether that id was listed as this run's runner or
           worker in a sample of this file. Nothing else of the kernel log is copied;
  boot     the boot id changed (a restart of WSL or of the machine): the kernel's [seconds] stamps start again at 0,
           so the "newest stamp seen" and the kill count start again too;
  start / restart / continue_from / end / error.

What the lines can and cannot show:
  * an out-of-memory kill line uses the kernel's own process ids, not those seen inside WSL (PR3's worker: 2679074 in
    WSL, 4980 in the kernel log), and the kernel's stamps do not match /proc/uptime here (372,996 s against 355,893 s).
    Such a line is placed by the time it was SEEN (within one period), and linked to the run's processes by name, size
    and that time only. Lines already in the kernel's buffer at a (re)start carry "in_buffer_at_start": true and the
    start time, not their own. A kill counted between a (re)start's first sample and its first `dmesg` reading is
    not matched and shows as one kill without a line;
  * every line carries prev_sha256, the SHA-256 of the line before it (of b"" for the first, or the hash named by a
    continue_from line), so an edited, removed or inserted line breaks the chain. Cutting the END of the file leaves
    a valid shorter chain: a restart therefore records the time since the last line it found ("gap_s") and the
    number of lines found; a cut shows only as such a gap;
  * a failed write (a full disk) may leave part of a line; the next write starts on a new line, and a reader skips
    the broken piece (the chain runs over it; a restart counts it in "broken_lines_skipped"). A half-written LAST line
    (power loss) starts a new part, <out>.part<N>, whose first line names the earlier part, its number of good lines
    and its last good hash.

It reads /proc, runs `dmesg`, reads the disk's free space (statvfs) and checks whether --stop-when exists; it writes
only --out and its parts. It never sends a signal and never opens the results folder. It catches every error of a
cycle (including MemoryError and write errors), records it when it can, and goes on. It ends by itself when
--stop-when exists (the user creates it after the last §7.6 re-run, runbook P15) or after --max-hours, and on Ctrl-C.

Who and when (runbook P14a): the user starts it in a second terminal of their own WSL (not a Claude Code background
shell) before the first `run_scored.sh` start, checks before every resume and every re-run that it still runs (if
not, starts it again with the same --out), and stops it by creating the stop file after the last re-run.

  python -B tools/scored_run_recorder.py --out /mnt/c/dev/g4_scored_evidence/recorder.jsonl
      --results /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/results --stop-when /mnt/c/dev/g4_scored_evidence/STOP

Exit codes: 0 ended (stop file, time limit, Ctrl-C); 2 refused (out path not allowed, broken chain inside a file).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUNNER_ENV = "E9_SCORED_G4_RESULTS"                  # run.py's worker marker (run.py RUNNER_ENV, main 49cac47)
RUNNER_CMD = "E9_scored_g4/run.py"
SLOW_S, FAST_S, FAST_BELOW_KB = 30.0, 5.0, 3 * 1024 * 1024
TOP_OTHERS = 10
KERNEL_RE = re.compile(r"invoked oom-killer|Out of memory|Killed process|oom-kill:|oom_reaper|segfault|traps:|"
                       r"general protection|CaptureCrash")
CAPTURE_RE = re.compile(r"CaptureCrash\).*?pid:\s*(\d+)")
STAMP_RE = re.compile(r"^\[\s*(\d+\.\d+)\]")


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _kv(text: str) -> dict:
    out = {}
    for x in text.splitlines():
        p = x.replace(":", " ").split()
        if len(p) >= 2 and p[1].lstrip("-").isdigit():
            out[p[0]] = int(p[1])
    return out


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _name(status_text: str) -> str:
    return next((x.split(":", 1)[1].strip() for x in status_text.splitlines() if x.startswith("Name:")), "?")


def ours(marker_value: str, results: Path) -> bool:
    """Is a RUNNER_ENV value this run's? run.py sets the results folder; selfcheck.py --as-runner-worker a scratch
    folder (under RESULTS/../selfcheck_runs by default)."""
    try:
        v = Path(marker_value).resolve()
    except (OSError, ValueError):
        return False
    r = results.resolve()
    sc = r.parent / "selfcheck_runs"
    return v == r or r in v.parents or v == sc or sc in v.parents


def processes(proc: Path, results: Path) -> tuple[list[int], list[dict], list[dict]]:
    """(runner pids, this run's workers, the TOP_OTHERS largest other processes) read from proc; unreadable or
    vanished processes are skipped. Other processes: name, pid, VmRSS + VmSwap only (never a command line)."""
    runners, workers, others = [], [], []
    key = RUNNER_ENV.encode() + b"="
    for d in sorted((p for p in proc.iterdir() if p.name.isdigit()), key=lambda p: int(p.name)):
        try:
            st_text = _read(d / "status")
            st = _kv(st_text)
            cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
            is_runner = RUNNER_CMD in cmd and "multiprocessing" not in cmd
            if is_runner:
                runners.append(int(d.name))
            try:
                env = (d / "environ").read_bytes().split(b"\0")
            except OSError:
                env = []                                 # another user's process: not ours
            mark = next((e[len(key):].decode("utf-8", "replace") for e in env if e.startswith(key)), None)
            if mark is not None and ours(mark, results):
                adj = _read(d / "oom_score_adj").strip() if (d / "oom_score_adj").exists() else None
                ra, sw = st.get("RssAnon"), st.get("VmSwap")
                workers.append({"pid": int(d.name), "name": _name(st_text), "vm_size_kb": st.get("VmSize"),
                                "rss_anon_kb": ra, "vm_swap_kb": sw,
                                "own_kb": None if ra is None or sw is None else ra + sw,
                                "oom_score_adj": None if adj is None else int(adj)})
            elif not is_runner:
                size = st.get("VmRSS", 0) + st.get("VmSwap", 0)
                if size:
                    others.append({"pid": int(d.name), "name": _name(st_text), "rss_plus_swap_kb": size})
        except (OSError, ValueError):
            continue                                    # vanished between listing and reading
    others.sort(key=lambda x: -x["rss_plus_swap_kb"])
    return runners, workers, others[:TOP_OTHERS]


def boot_id(proc: Path) -> str | None:
    try:
        return _read(proc / "sys" / "kernel" / "random" / "boot_id").strip() or None
    except OSError:
        return None


def disk_free_kb(results: Path) -> int | None:
    p = results
    while not p.exists() and p != p.parent:
        p = p.parent
    try:
        s = os.statvfs(p)
    except (OSError, AttributeError):
        return None
    return s.f_bavail * s.f_frsize // 1024


def sample(proc: Path, results: Path) -> dict:
    mi, vs = _kv(_read(proc / "meminfo")), _kv(_read(proc / "vmstat"))
    runners, workers, others = processes(proc, results)
    return {"kind": "sample", "uptime_s": float(_read(proc / "uptime").split()[0]), "boot_id": boot_id(proc),
            "mem_total_kb": mi.get("MemTotal"), "mem_available_kb": mi.get("MemAvailable"),
            "swap_free_kb": mi.get("SwapFree"), "swap_total_kb": mi.get("SwapTotal"), "oom_kill": vs.get("oom_kill"),
            "disk_free_kb": disk_free_kb(results), "runner_pids": runners, "workers": workers,
            "largest_others": others}


def run_dmesg() -> tuple[list[str] | None, str | None]:
    try:
        r = subprocess.run(["dmesg"], capture_output=True, text=True, errors="replace", timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"dmesg: {type(e).__name__}: {e}"
    if r.returncode != 0:
        return None, f"dmesg exit {r.returncode}: {r.stderr.strip()[:200]}"
    return r.stdout.splitlines(), None


def new_kernel_lines(lines: list[str], last_stamp: float, seen: set) -> tuple[list[str], float]:
    """Lines of an out-of-memory event or a crash newer than last_stamp (lines without a stamp: not seen before).
    The caller resets last_stamp and seen when the boot id changes."""
    out = []
    for x in lines:
        if not KERNEL_RE.search(x):
            continue
        m = STAMP_RE.match(x)
        if m:
            s = float(m[1])
            if s <= last_stamp:
                continue
            last_stamp = s
        elif x in seen:
            continue
        seen.add(x)
        out.append(x)
    return out, last_stamp


class HalfLine(Exception):
    def __init__(self, chain: "Chain"):
        super().__init__(f"{chain.path}: the last line is incomplete after {chain.n} good line(s)")
        self.chain = chain


def parts_of(out: Path) -> list[Path]:
    ps, n = [out] if out.exists() else [], 2
    while out.with_name(f"{out.name}.part{n}").exists():
        ps.append(out.with_name(f"{out.name}.part{n}"))
        n += 1
    return ps


class Chain:
    """Append-only hash-chained JSON lines. Reading an existing file verifies it: a broken chain raises ValueError;
    an unparsable piece in the middle (a failed write) is skipped and counted; an incomplete or unparsable LAST line
    raises HalfLine (carrying the state up to the last good line)."""

    def __init__(self, path: Path, first_prev: str | None = None):
        self.path, self.prev, self.n, self.broken, self.dirty = path, first_prev or _sha(b""), 0, 0, False
        self.last_stamp, self.seen, self.boot, self.last_utc, self.run_pids = -1.0, set(), None, None, set()
        if not path.exists():
            return
        raw_all = path.read_bytes().splitlines(keepends=True)
        for i, raw in enumerate(raw_all):
            last = i == len(raw_all) - 1
            try:
                obj = json.loads(raw)
                if not isinstance(obj, dict):
                    raise ValueError("not an object")
            except ValueError as e:
                if last:
                    raise HalfLine(self) from e
                self.broken += 1                        # a failed write's piece: the chain runs over it
                continue
            if not raw.endswith(b"\n"):
                raise HalfLine(self)
            if self.n == 0 and first_prev is None and obj.get("kind") == "continue_from":
                self.prev = obj.get("earlier_last_good_sha256")    # checked against the earlier part by open_chain
            if obj.get("prev_sha256") != self.prev:
                raise ValueError(f"{path} line {i + 1}: the hash chain is broken")
            self.prev, self.n, self.last_utc = _sha(raw), self.n + 1, obj.get("utc") or self.last_utc
            b = obj.get("boot_id") or obj.get("new_boot_id")
            if b:
                if b != self.boot:
                    self.last_stamp, self.seen = -1.0, set()
                self.boot = b
            if obj.get("kind") == "sample":
                self.run_pids |= set(obj.get("runner_pids") or []) | {w.get("pid") for w in obj.get("workers") or []}
            if obj.get("kind") == "kernel":
                m = STAMP_RE.match(obj.get("line", ""))
                if m:
                    self.last_stamp = max(self.last_stamp, float(m[1]))
                else:
                    self.seen.add(obj.get("line"))

    def write(self, obj: dict) -> None:
        raw = (json.dumps({**obj, "utc": obj.get("utc") or utc(), "prev_sha256": self.prev}, sort_keys=True)
               + "\n").encode()
        try:
            with open(self.path, "ab") as f:
                f.write((b"\n" if self.dirty else b"") + raw)   # after a failed write: start on a new line
                f.flush()
                os.fsync(f.fileno())
        except BaseException:
            self.dirty = True
            raise
        self.prev, self.n, self.dirty = _sha(raw), self.n + 1, False


def open_chain(out: Path) -> tuple[Chain, dict | None, Chain | None]:
    """(the chain to continue, the continue_from line to write first or None, the chain state read before it or None).
    Every part but the last must end in a half line and be named, with its last good hash, by the next part's first
    line; anything else raises ValueError."""
    ps = parts_of(out)
    for p, nxt in zip(ps[:-1], ps[1:]):
        try:
            Chain(p)
        except HalfLine as h:
            first = json.loads(nxt.read_bytes().splitlines()[0])
            if (first.get("kind") != "continue_from" or first.get("earlier_part") != str(p)
                    or first.get("earlier_last_good_sha256") != h.chain.prev or first.get("prev_sha256") != h.chain.prev):
                raise ValueError(f"{nxt} does not continue {p} (continue_from line)") from None
            continue
        raise ValueError(f"{nxt} exists although {p} is complete")
    if not ps:
        return Chain(out), None, None
    try:
        ch = Chain(ps[-1])
        return ch, None, ch
    except HalfLine as h:
        new = out.with_name(f"{out.name}.part{len(ps) + 1}")
        return (Chain(new, first_prev=h.chain.prev),
                {"kind": "continue_from", "earlier_part": str(h.chain.path), "earlier_good_lines": h.chain.n,
                 "earlier_last_good_sha256": h.chain.prev}, h.chain)


def out_problem(out: Path, results: Path) -> str | None:
    o = out.resolve()
    for d in (results.resolve(), REPO):
        if o == d or d in o.parents:
            return (f"--out {out} lies under {d}: the evidence file stays outside the results folder and the "
                    "repository (a file there could block the next start)")
    return None


def _age_s(stamp: str | None) -> float | None:
    if not stamp:
        return None
    try:
        t = dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None
    return round((dt.datetime.now(dt.timezone.utc) - t).total_seconds(), 1)


def record(args, *, proc=Path("/proc"), dmesg=run_dmesg, clock=time.monotonic, sleep=time.sleep,
           max_loops: int | None = None) -> int:
    out, results = Path(args.out), Path(args.results)
    why = out_problem(out, results)
    if why:
        print(f"REFUSED: {why}", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        ch, cont, before = open_chain(out)
    except ValueError as e:
        print(f"REFUSED: {e}; give a new --out", file=sys.stderr)
        return 2
    if cont:
        ch.write(cont)
    if before is not None and before.n:
        ch.boot, ch.last_stamp, ch.seen, ch.run_pids = before.boot, before.last_stamp, before.seen, before.run_pids
        ch.write({"kind": "restart", "pid": os.getpid(), "lines_found": before.n, "gap_s": _age_s(before.last_utc),
                  "broken_lines_skipped": before.broken, "results": str(results), "stop_when": args.stop_when,
                  "max_hours": args.max_hours})
    else:
        ch.write({"kind": "start", "pid": os.getpid(), "results": str(results), "stop_when": args.stop_when,
                  "max_hours": args.max_hours, "periods_s": [SLOW_S, FAST_S], "fast_below_kb": FAST_BELOW_KB})
    t0, loops, last_err, reason, first = clock(), 0, None, None, True
    base_oom, kill_lines, unexplained = None, 0, 0          # kills counted since this (re)start or boot vs lines seen
    try:
        while True:
            if args.stop_when and Path(args.stop_when).exists():
                reason = "stop file"
                break
            if clock() - t0 > args.max_hours * 3600:
                reason = "time limit"
                break
            s: dict = {}
            try:
                try:
                    s = sample(proc, results)
                except (OSError, ValueError, IndexError) as e:
                    s = {"kind": "error", "what": f"/proc: {type(e).__name__}: {e}"}
                if s.get("boot_id") and s["boot_id"] != ch.boot:
                    if ch.boot is not None:
                        ch.write({"kind": "boot", "old_boot_id": ch.boot, "new_boot_id": s["boot_id"]})
                    ch.boot, ch.last_stamp, ch.seen = s["boot_id"], -1.0, set()
                    base_oom, kill_lines, unexplained = None, 0, 0
                ch.run_pids |= set(s.get("runner_pids") or []) | {w["pid"] for w in s.get("workers") or []}
                lines, err = dmesg()                     # read BEFORE the sample is written (closure check N4)
                new = []
                if err:
                    if err != last_err:
                        ch.write({"kind": "error", "what": err})
                    last_err = err
                else:
                    last_err = None
                    new, ch.last_stamp = new_kernel_lines(lines, ch.last_stamp, ch.seen)
                if s.get("kind") == "sample":
                    oom = s.get("oom_kill")
                    if base_oom is None:
                        base_oom = oom                   # the buffer's old lines are not counted against it
                    elif oom is not None:
                        kill_lines += sum("Killed process" in x for x in new)
                        now = max(0, (oom - base_oom) - kill_lines)
                        s["oom_kill_rose_without_line"] = now > unexplained
                        unexplained = now
                    s["oom_kills_without_line"] = unexplained
                    s.setdefault("oom_kill_rose_without_line", False)
                ch.write(s)
                for x in new:
                    m = CAPTURE_RE.search(x)
                    extra = ({"capture_pid": int(m[1]), "capture_pid_of_run": int(m[1]) in ch.run_pids} if m else {})
                    ch.write({"kind": "kernel", "line": x, "boot_id": ch.boot, **extra,
                              **({"in_buffer_at_start": True} if first else {})})
                first = False
            except Exception as e:  # noqa: BLE001  (MemoryError, a write error, anything: record it and go on)
                try:
                    ch.write({"kind": "error", "what": f"cycle: {type(e).__name__}: {e}"[:300]})
                except Exception as e2:  # noqa: BLE001
                    print(f"recorder: cannot write ({type(e2).__name__}: {e2}); going on", file=sys.stderr)
            loops += 1
            if max_loops is not None and loops >= max_loops:
                reason = "test loop limit"
                break
            av = s.get("mem_available_kb")
            sleep(FAST_S if av is not None and av < FAST_BELOW_KB else SLOW_S)
    except KeyboardInterrupt:
        reason = "stopped by the user (Ctrl-C)"
    ch.write({"kind": "end", "reason": reason})
    print(f"recorder ended: {reason}; {ch.path}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True, help="the evidence file, outside the repository")
    ap.add_argument("--results", required=True, help="the run's results folder (to refuse --out inside it, to tell "
                                                    "this run's workers, and to read its disk's free space; never "
                                                    "opened)")
    ap.add_argument("--stop-when", help="ends when this file exists (created by the user after the last re-run)")
    ap.add_argument("--max-hours", type=float, default=240.0)
    return record(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
