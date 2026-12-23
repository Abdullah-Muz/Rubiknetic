"""Evidence recorder for the G4 scored run (rule 5 of docs/G4_SCORED_RUN_CRASH_PREP.md on g7-stranger-test; PROPOSAL).

Written 2026-12-23 after PR3's start 2 was ended by another job's memory use, while PR3's start 3 ran, before any PR3
record was opened. Not a frozen path, never imported by the runner, the verdict or any test of them.

While the scored run goes on it appends one JSON line per event to a file OUTSIDE the results folder:
  sample   every 30 s, every 5 s while MemAvailable is below 3 GB: MemAvailable, SwapFree, SwapTotal, the kernel's
           out-of-memory kill counter (oom_kill in /proc/vmstat), the uptime (to place the kernel's [seconds] stamps),
           the runner's process ids, and for each of the run's workers (a process whose environment carries run.py's
           RUNNER_ENV marker) its name, VmSize, RssAnon, VmSwap, own memory (RssAnon + VmSwap) and oom_score_adj;
  kernel   each new kernel line from `dmesg` (readable without administrator rights on this machine, FACT
           2026-12-23) that belongs to an out-of-memory event or a crash: "invoked oom-killer", "Out of memory",
           "Killed process", "oom-kill:", "oom_reaper", "segfault", "traps:", "general protection". Nothing else of
           the kernel log is copied (the file may be published: process names, no command lines);
  start / restart / end / error.
Every line carries prev_sha256, the SHA-256 of the line before it (of b"" for the first), so a removed, inserted or
edited line breaks the chain. A restart with the same --out first verifies the whole chain (refused if broken) and
then continues it; kernel lines newer than the last one recorded are recorded then, so a recorder that was itself
killed loses no kill line still in the kernel's buffer.

It reads /proc and runs `dmesg`; the only other file access is an existence check of --run-done. It never sends a
signal, never opens the results folder and never writes anything but --out. It ends by itself when --run-done exists
(run_scored.sh writes scored_logs/RUN_DONE when the run is complete) or after --max-hours, and on Ctrl-C.

Who and when (runbook): the user starts it in a second terminal of their own WSL (not a Claude Code background shell)
before the first `run_scored.sh` start, checks before every resume that it still runs (if not, starts it again with
the same --out), and leaves it running across interruptions.

  python -B tools/scored_run_recorder.py --out /mnt/c/dev/g4_scored_evidence/recorder.jsonl
      --results experiments/E9_scored_g4/results --run-done experiments/E9_scored_g4/scored_logs/RUN_DONE

Exit codes: 0 ended (run done, time limit, Ctrl-C); 2 refused (out path not allowed, broken chain).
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
KERNEL_RE = re.compile(r"invoked oom-killer|Out of memory|Killed process|oom-kill:|oom_reaper|segfault|traps:|"
                       r"general protection")
STAMP_RE = re.compile(r"^\[\s*(\d+\.\d+)\]")
FORBIDDEN_UNDER = (REPO / "experiments" / "E9_scored_g4",)   # the runner's, the launcher's and the logs' folder


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _kv(path: Path) -> dict:
    out = {}
    for x in path.read_text(encoding="utf-8", errors="replace").splitlines():
        p = x.replace(":", " ").split()
        if len(p) >= 2 and p[1].lstrip("-").isdigit():
            out[p[0]] = int(p[1])
    return out


def processes(proc: Path) -> tuple[list[int], list[dict]]:
    """(runner pids, workers) read from proc; unreadable or vanished processes are skipped."""
    runners, workers = [], []
    for d in sorted((p for p in proc.iterdir() if p.name.isdigit()), key=lambda p: int(p.name)):
        try:
            cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
            if RUNNER_CMD in cmd and "multiprocessing" not in cmd:
                runners.append(int(d.name))
            try:
                env = (d / "environ").read_bytes().split(b"\0")
            except OSError:
                continue                                # another user's process: not ours
            if not any(e.startswith(RUNNER_ENV.encode() + b"=") for e in env):
                continue
            st = _kv(d / "status")
            name = next((x.split(":", 1)[1].strip() for x in (d / "status").read_text(errors="replace").splitlines()
                         if x.startswith("Name:")), "?")
            adj = (d / "oom_score_adj").read_text().strip() if (d / "oom_score_adj").exists() else None
            ra, sw = st.get("RssAnon"), st.get("VmSwap")
            workers.append({"pid": int(d.name), "name": name, "vm_size_kb": st.get("VmSize"), "rss_anon_kb": ra,
                            "vm_swap_kb": sw, "own_kb": None if ra is None or sw is None else ra + sw,
                            "oom_score_adj": None if adj is None else int(adj)})
        except (OSError, ValueError):
            continue                                    # vanished between listing and reading
    return runners, workers


def sample(proc: Path) -> dict:
    mi, vs = _kv(proc / "meminfo"), _kv(proc / "vmstat")
    runners, workers = processes(proc)
    return {"kind": "sample", "uptime_s": float((proc / "uptime").read_text().split()[0]),
            "mem_available_kb": mi.get("MemAvailable"), "swap_free_kb": mi.get("SwapFree"),
            "swap_total_kb": mi.get("SwapTotal"), "oom_kill": vs.get("oom_kill"), "runner_pids": runners,
            "workers": workers}


def run_dmesg() -> tuple[list[str] | None, str | None]:
    try:
        r = subprocess.run(["dmesg"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"dmesg: {type(e).__name__}: {e}"
    if r.returncode != 0:
        return None, f"dmesg exit {r.returncode}: {r.stderr.strip()[:200]}"
    return r.stdout.splitlines(), None


def new_kernel_lines(lines: list[str], last_stamp: float, seen: set) -> tuple[list[str], float]:
    """Lines of an out-of-memory event or a crash newer than last_stamp (lines without a stamp: not seen before)."""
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


class Chain:
    """Append-only hash-chained JSON lines; verifies an existing file before continuing it."""

    def __init__(self, path: Path):
        self.path, self.prev, self.last_stamp, self.seen = path, _sha(b""), -1.0, set()
        if path.exists():
            for i, raw in enumerate(path.read_bytes().splitlines(keepends=True)):
                try:
                    obj = json.loads(raw)
                except ValueError as e:
                    raise ValueError(f"{path} line {i + 1} does not parse") from e
                if not raw.endswith(b"\n") or obj.get("prev_sha256") != self.prev:
                    raise ValueError(f"{path} line {i + 1}: the hash chain is broken")
                self.prev = _sha(raw)
                if obj.get("kind") == "kernel":
                    m = STAMP_RE.match(obj.get("line", ""))
                    if m:
                        self.last_stamp = max(self.last_stamp, float(m[1]))
                    else:
                        self.seen.add(obj.get("line"))

    def write(self, obj: dict) -> None:
        raw = (json.dumps({**obj, "utc": obj.get("utc") or utc(), "prev_sha256": self.prev}, sort_keys=True)
               + "\n").encode()
        with open(self.path, "ab") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        self.prev = _sha(raw)


def out_problem(out: Path, results: Path) -> str | None:
    o = out.resolve()
    for d in (results.resolve(), *FORBIDDEN_UNDER):
        if o == d or d in o.parents:
            return f"--out {out} lies under {d}: the evidence file stays outside the results and runner folders"
    if "pilot_r2" in o.parts or "pilot_r3" in o.parts:
        return f"--out {out} lies under a pilot folder"
    return None


def record(args, *, proc=Path("/proc"), dmesg=run_dmesg, clock=time.monotonic, sleep=time.sleep,
           max_loops: int | None = None) -> int:
    out, results = Path(args.out), Path(args.results)
    why = out_problem(out, results)
    if why:
        print(f"REFUSED: {why}", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        ch = Chain(out)
    except ValueError as e:
        print(f"REFUSED: {e}; give a new --out", file=sys.stderr)
        return 2
    ch.write({"kind": "restart" if ch.prev != _sha(b"") else "start", "pid": os.getpid(),
              "results": str(results), "run_done": args.run_done, "max_hours": args.max_hours,
              "periods_s": [SLOW_S, FAST_S], "fast_below_kb": FAST_BELOW_KB})
    t0, loops, last_err, reason = clock(), 0, None, None
    try:
        while True:
            if args.run_done and Path(args.run_done).exists():
                reason = "run done"
                break
            if clock() - t0 > args.max_hours * 3600:
                reason = "time limit"
                break
            try:
                s = sample(proc)
            except (OSError, ValueError, IndexError) as e:
                s = {"kind": "error", "what": f"/proc: {type(e).__name__}: {e}"}
            ch.write(s)
            lines, err = dmesg()
            if err:
                if err != last_err:
                    ch.write({"kind": "error", "what": err})
                last_err = err
            else:
                last_err = None
                new, ch.last_stamp = new_kernel_lines(lines, ch.last_stamp, ch.seen)
                for x in new:
                    ch.write({"kind": "kernel", "line": x, "uptime_s": s.get("uptime_s")})
            loops += 1
            if max_loops is not None and loops >= max_loops:
                reason = "test loop limit"
                break
            av = s.get("mem_available_kb")
            sleep(FAST_S if av is not None and av < FAST_BELOW_KB else SLOW_S)
    except KeyboardInterrupt:
        reason = "stopped by the user (Ctrl-C)"
    ch.write({"kind": "end", "reason": reason})
    print(f"recorder ended: {reason}; {out}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True, help="the evidence file, outside the results folder")
    ap.add_argument("--results", required=True, help="the run's results folder (only to refuse --out inside it)")
    ap.add_argument("--run-done", help="ends when this file exists (scored_logs/RUN_DONE)")
    ap.add_argument("--max-hours", type=float, default=168.0)
    return record(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
