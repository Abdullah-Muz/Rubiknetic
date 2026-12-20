"""D55 parallel-throughput benchmark launcher (UNSCORED; see PROTOCOL.md). Never run for real as of 2026-12-19.

Runs the unchanged G4 tour executor (experiments/D28_g4_planner/seq_tour.py, command line) on one fixed development
workload (seed 29899, hold c1, plan results/compiled/d22_tour.json, --stop-after 2) at concurrency levels 1, 2, 3, 4
(optionally 6), each level's workers as separate processes started together, levels one after another in the
pre-registered order (rep 1 ascending, rep 2 descending). While a level runs it samples /proc every SAMPLE_S seconds
(worker VmRSS / VmHWM / CPU ticks, MemAvailable, /proc/stat, loadavg) and reaps each worker with os.wait4, which gives
the worker's exact peak RSS (ru_maxrss) and CPU time. Each level-run ("entry") writes runs/<entry>/result.json
(atomically, last) and samples.jsonl; summary.json collects all entries. Resumable per entry: an entry folder without
result.json was interrupted and is moved aside and re-run; finished entries are never re-run.

Refuses to start (exit 3) if any G4 runner (E9_scored_g4/run.py, or a process carrying E9_SCORED_G4_RESULTS in its
environment) or any seq_tour process is alive, and (exit 4) if MemAvailable < START_MIN_FREE_GB. Prints the time
estimate before starting. Linux (WSL) only.

Usage (WSL; see README.md): bash experiments/D55_scaling_bench/run_bench.sh [--dry-run] [--run-id ID] ...
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PROTOCOL_VERSION = "D55-v1"
EXECUTOR = "experiments/D28_g4_planner/seq_tour.py"

# ---- pre-registered design (PROTOCOL.md §2-§5) ------------------------------------------------------------------------
DESIGN = {
    "protocol_version": PROTOCOL_VERSION,
    "seed": 29899,                      # development reserve 29875-29899 (P-173: already used; no fresh seeds)
    "hold": "c1",
    "plan": "experiments/D28_g4_planner/results/compiled/d22_tour.json",   # the P-185 / P-194 regression plan
    "stop_after": 2,                    # seq_tour --stop-after K: stops before handoff K+1 (about 96.6 simulated s)
    "levels": [1, 2, 3, 4],
    "reps": 2,
    "sample_s": 10.0,
    "settle_s": 60.0,                   # pause between entries (page cache, other jobs settle)
    "start_min_free_gb": 8.0,           # refuse to start below this MemAvailable
    "abort_free_gb": 3.0,               # during an entry: MemAvailable below this -> stop the entry
    "gate_base_gb": 3.0,                # before an entry: need gate_base_gb + c * gate_per_worker_gb
    "gate_per_worker_gb": 0.8,
    "gate_wait_s": 1800.0,              # wait at most 30 min for that, polling every gate_poll_s
    "gate_poll_s": 120.0,
    "timeout_factor": 3.0,              # worker timeout = factor x pessimistic expected worker wall
    "max_hours": 7.5,                   # cumulative entry wall; past it remaining entries are skipped_time_cap
}
ALLOWED_LEVELS = (1, 2, 3, 4, 6)
DEV_SEED_RANGES = ((29875, 29899), (28100, 28199))   # seq_tour.SEEDS_OK
FORBIDDEN_SEEDS = set(range(28151, 28163)) | set(range(28145, 28151))   # PR2 (P-199) and D10 pilot seeds
# G4 round-3 proposal rev 2 (g4-pr2-rca d028661, docs/G4_ROUND3_PROPOSAL_DRAFT.md §(c)) on P-208: the whole block
# 28151-28199 stays G4's (PR2 28151-28162, round 3 28163-28172, G4 reserve 28173-28199); G6 uses none of it
G4_RESERVED_SEEDS = set(range(28151, 28200))
FORBIDDEN_SEEDS |= G4_RESERVED_SEEDS
FORBIDDEN_PLAN_PARTS = ("pilot_r2", "pilot_d10")
# ASSUMPTION (PROTOCOL.md §6): planning values for the estimate only
PLAN_RTF1 = 0.068                   # D42/D46 regressions of this workload to handoff 5: 190.72 s / 2773-2813 s wall
PLAN_WINDOW_SIM_S = 96.6            # D46 regress record: stage 'turn2' ends at t = 96.63 s (stop before handoff 3)
SCENARIOS = {                       # aggregate speedup vs one worker; D48 §1.3 (c = 3, 6 interpolated, ASSUMPTION)
    "optimistic": {1: 1.0, 2: 1.9, 3: 2.7, 4: 3.5, 6: 3.9},
    "middle": {1: 1.0, 2: 1.5, 3: 2.0, 4: 2.4, 6: 2.6},
    "pessimistic": {1: 1.0, 2: 1.2, 3: 1.3, 4: 1.4, 6: 1.45},
}
FINAL = {"completed", "worker_error", "aborted_low_mem", "skipped_low_mem", "skipped_after_abort", "skipped_time_cap"}
RETRYABLE_SKIPS = {"skipped_low_mem", "skipped_time_cap"}
THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
BENCH_ENV = "D55_SCALING_BENCH"
POLL_S = 0.5
KILL_WAIT_S = 10.0
EXIT_BLOCKED, EXIT_LOWMEM, EXIT_MISMATCH, EXIT_LOCKED = 3, 4, 5, 6


class Stop(Exception):
    """Ends the run early; the exit code says why. The current entry has no result.json and is re-run on resume."""

    def __init__(self, code: int, msg: str):
        super().__init__(msg)
        self.code = code


# ---- /proc readers ----------------------------------------------------------------------------------------------------
def mem_available_gb(proc: Path = Path("/proc")) -> float | None:
    """MemAvailable in GiB (the 'available' column of free -g)."""
    try:
        for line in (proc / "meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 ** 2
    except (OSError, ValueError, IndexError):
        pass
    return None


def find_blockers(proc: Path = Path("/proc"), self_pid: int | None = None) -> list[dict]:
    """Live processes that must not share the machine with the benchmark: a G4 runner (command line naming
    E9_scored_g4 and run.py, or E9_SCORED_G4_RESULTS in the environment: the runner's spawned workers carry it) or a
    seq_tour process (any tour, including an orphan of an earlier benchmark). Zombies are ignored."""
    self_pid = os.getpid() if self_pid is None else self_pid
    found = []
    if not proc.is_dir():
        return found
    for p in proc.iterdir():
        if not p.name.isdigit() or int(p.name) == self_pid:
            continue
        try:
            cmd = (p / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
            stat = (p / "stat").read_text()
        except OSError:
            continue
        if stat.rsplit(")", 1)[-1].split()[:1] == ["Z"]:
            continue
        why = []
        if "seq_tour" in cmd:
            why.append("seq_tour in command line")
        if "E9_scored_g4" in cmd and "run.py" in cmd:
            why.append("E9_scored_g4/run.py in command line")
        try:
            if b"E9_SCORED_G4_RESULTS=" in (p / "environ").read_bytes():
                why.append("E9_SCORED_G4_RESULTS in environment")
        except OSError:
            pass                                    # other users' environ is unreadable; the command line still counts
        if why:
            found.append({"pid": int(p.name), "cmdline": cmd[:300], "why": why})
    return found


def read_cpu_jiffies(proc: Path = Path("/proc")) -> tuple[int, int] | None:
    """(busy, total) jiffies from the first line of /proc/stat; busy excludes idle and iowait."""
    try:
        f = [int(x) for x in (proc / "stat").read_text().splitlines()[0].split()[1:]]
    except (OSError, ValueError, IndexError):
        return None
    total = sum(f[:8])
    return total - f[3] - (f[4] if len(f) > 4 else 0), total


def read_loadavg(proc: Path = Path("/proc")) -> dict | None:
    try:
        parts = (proc / "loadavg").read_text().split()
        run, tot = parts[3].split("/")
        return {"load1": float(parts[0]), "load5": float(parts[1]), "running": int(run), "tasks": int(tot)}
    except (OSError, ValueError, IndexError):
        return None


def read_proc_sample(pid: int, proc: Path = Path("/proc")) -> dict | None:
    """VmRSS / VmHWM (MiB), CPU ticks (utime + stime) and state of one process; None once it is gone."""
    try:
        status = (proc / str(pid) / "status").read_text()
        stat = (proc / str(pid) / "stat").read_text()
    except OSError:
        return None
    out = {"pid": pid}
    for line in status.splitlines():
        if line.startswith(("VmRSS:", "VmHWM:")):
            out[line.split(":")[0].lower() + "_mb"] = int(line.split()[1]) / 1024.0
    rest = stat.rsplit(")", 1)[-1].split()
    try:
        out["state"] = rest[0]
        out["cpu_ticks"] = int(rest[11]) + int(rest[12])
    except (IndexError, ValueError):
        pass
    return out


# ---- design helpers ---------------------------------------------------------------------------------------------------
def check_design(d: dict) -> list[str]:
    probs = []
    s = d["seed"]
    if not any(lo <= s <= hi for lo, hi in DEV_SEED_RANGES):
        probs.append(f"seed {s} is not a development seed {DEV_SEED_RANGES}")
    if s in FORBIDDEN_SEEDS:
        probs.append(f"seed {s} is a D10 pilot seed or in the G4 block 28151-28199 (PR2 / round 3 / G4 reserve; "
                     "forbidden)")
    if any(x in d["plan"] for x in FORBIDDEN_PLAN_PARTS):
        probs.append(f"plan {d['plan']} is a pilot plan (forbidden)")
    if not d["levels"] or any(c not in ALLOWED_LEVELS for c in d["levels"]) or len(set(d["levels"])) != len(d["levels"]):
        probs.append(f"levels {d['levels']} must be distinct values from {ALLOWED_LEVELS}")
    if 1 not in d["levels"]:
        probs.append("level 1 is required (the speedup reference)")
    if d["reps"] < 1:
        probs.append("reps must be >= 1")
    return probs


def entry_order(levels: list[int], reps: int) -> list[tuple[int, int]]:
    """[(rep, c), ...]: odd reps ascending, even reps descending (ABBA against drift in host load)."""
    asc = sorted(levels)
    return [(r, c) for r in range(1, reps + 1) for c in (asc if r % 2 else asc[::-1])]


def entry_name(rep: int, c: int) -> str:
    return f"r{rep}_c{c}"


def speedup(scn: dict, c: int) -> float:
    if c in scn:
        return scn[c]
    ks = sorted(scn)
    lo = max(k for k in ks if k < c)
    hi = min(k for k in ks if k > c)
    return scn[lo] + (scn[hi] - scn[lo]) * (c - lo) / (hi - lo)


def worker_wall_s(c: int, rtf1: float, window_s: float, scn: dict) -> float:
    """Expected wall seconds of one worker at level c: window / (per-worker RTF), per-worker RTF = rtf1 * S(c) / c."""
    return window_s / (rtf1 * speedup(scn, c) / c)


def estimate(order: list[tuple[int, int]], design: dict, rtf1: float = PLAN_RTF1,
             window_s: float = PLAN_WINDOW_SIM_S) -> dict:
    out = {}
    for name, scn in SCENARIOS.items():
        tot = sum(worker_wall_s(c, rtf1, window_s, scn) + design["settle_s"] for _, c in order)
        out[name] = tot / 3600.0
    return out


def worker_timeout_s(c: int, design: dict) -> float:
    return design["timeout_factor"] * worker_wall_s(c, PLAN_RTF1, PLAN_WINDOW_SIM_S, SCENARIOS["pessimistic"])


# ---- provenance -------------------------------------------------------------------------------------------------------
def sha256_file(p: Path) -> str | None:
    try:
        return hashlib.sha256(p.read_bytes()).hexdigest()
    except OSError:
        return None


def _git_dir_args(repo: Path) -> list[str]:
    """A worktree's .git file names a Windows path (C:/Dev/...) that WSL git cannot open: translate it."""
    g = repo / ".git"
    if g.is_file():
        line = g.read_text().strip()
        if line.startswith("gitdir:"):
            gd = line.split(":", 1)[1].strip()
            if len(gd) > 2 and gd[1] == ":":
                gd = f"/mnt/{gd[0].lower()}{gd[2:]}"
            return [f"--git-dir={gd}", f"--work-tree={repo}"]
    return ["-C", str(repo)]


def git_head(repo: Path = REPO) -> str | None:
    try:
        r = subprocess.run(["git", *_git_dir_args(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                           timeout=30)
        if r.returncode != 0:
            return None
        return r.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def provenance(design: dict, repo: Path = REPO) -> dict:
    files = [EXECUTOR, design["plan"], "experiments/D55_scaling_bench/bench.py",
             "experiments/D55_scaling_bench/analyse.py", "experiments/D55_scaling_bench/PROTOCOL.md"]
    try:
        osrel = Path("/proc/sys/kernel/osrelease").read_text().strip()
    except OSError:
        osrel = None
    try:
        memtotal = next(int(x.split()[1]) / 1024 ** 2 for x in Path("/proc/meminfo").read_text().splitlines()
                        if x.startswith("MemTotal:"))
    except (OSError, StopIteration, ValueError):
        memtotal = None
    return {"git_head": git_head(repo), "sha256": {f: sha256_file(repo / f) for f in files},
            "python": sys.version.split()[0], "executable": sys.executable, "cpu_count": os.cpu_count(),
            "mem_total_gb": memtotal, "kernel": osrel, "clk_tck": os.sysconf("SC_CLK_TCK")}


def design_key(design: dict, prov: dict) -> dict:
    """What must match between the first start and a resume: the design, the commit and the executor / plan bytes."""
    return {"design": design, "git_head": prov.get("git_head"),
            "executor_sha256": prov["sha256"].get(EXECUTOR), "plan_sha256": prov["sha256"].get(design["plan"])}


# ---- dependencies (injectable for tests) ------------------------------------------------------------------------------
def default_worker_argv(design: dict, python: str = sys.executable, repo: Path = REPO):
    def argv(wdir: Path, tag: str) -> list[str]:
        return [python, "-B", str(repo / EXECUTOR), "--seed", str(design["seed"]), "--hold", design["hold"],
                "--plan", str(repo / design["plan"]), "--stop-after", str(design["stop_after"]),
                "--out", str(wdir), "--tag", tag]
    return argv


@dataclasses.dataclass
class Deps:
    worker_argv: Callable[[Path, str], list[str]]
    mem_available_gb: Callable[[], float | None] = mem_available_gb
    find_blockers: Callable[[], list[dict]] = find_blockers
    read_cpu: Callable[[], tuple[int, int] | None] = read_cpu_jiffies
    read_load: Callable[[], dict | None] = read_loadavg
    sleep: Callable[[float], None] = time.sleep          # gate waits and settle pauses only
    clock: Callable[[], float] = time.monotonic          # gate waits only
    log: Callable[[str], None] = lambda s: print(s, flush=True)
    worker_cwd: Path = REPO / "experiments" / "D28_g4_planner"
    poll_s: float = POLL_S
    kill_wait_s: float = KILL_WAIT_S
    timeout_s: Callable[[int], float] | None = None      # level -> worker timeout; None: worker_timeout_s(c, design)


def worker_env(out: Path, repo: Path = REPO) -> dict:
    env = dict(os.environ)
    env.pop("E9_SCORED_G4_RESULTS", None)
    for v in THREAD_VARS:
        env[v] = "1"
    env["PYTHONPATH"] = str(repo / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env[BENCH_ENV] = str(out)
    return env


# ---- files ------------------------------------------------------------------------------------------------------------
def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def write_json_atomic(path: Path, obj) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, default=float)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read_result(entry_dir: Path) -> dict | None:
    try:
        return json.loads((entry_dir / "result.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def final_results(out: Path, order: list[tuple[int, int]]) -> dict:
    res = {}
    for rep, c in order:
        r = read_result(out / "runs" / entry_name(rep, c))
        if r is not None and r.get("status") in FINAL:
            res[(rep, c)] = r
    return res


def write_summary(out: Path, order: list[tuple[int, int]], manifest: dict) -> dict:
    res = final_results(out, order)
    entries = []
    for rep, c in order:
        r = res.get((rep, c))
        entries.append({"rep": rep, "c": c, "entry": entry_name(rep, c),
                        "status": r["status"] if r else "pending", "summary": r.get("summary") if r else None})
    doc = {"protocol_version": PROTOCOL_VERSION, "written": _now(), "design": manifest["key"]["design"],
           "git_head": manifest["key"]["git_head"], "entries": entries}
    write_json_atomic(out / "summary.json", doc)
    return doc


# ---- one entry --------------------------------------------------------------------------------------------------------
def _kill_group(pid: int, sig: int) -> None:
    try:
        os.killpg(pid, sig)
    except OSError:
        try:
            os.kill(pid, sig)
        except OSError:
            pass


def _stop_workers(live: dict, deps: Deps, reaped: dict, t0: float) -> None:
    for pid in live:
        _kill_group(pid, signal.SIGTERM)
    t_end = time.monotonic() + deps.kill_wait_s
    while live and time.monotonic() < t_end:
        _reap(live, reaped, t0)
        time.sleep(0.05)
    for pid in list(live):
        _kill_group(pid, signal.SIGKILL)
    while live:
        _reap(live, reaped, t0, block=True)


def _reap(live: dict, reaped: dict, t0: float, block: bool = False) -> None:
    for pid in list(live):
        try:
            wpid, status, ru = os.wait4(pid, 0 if block else os.WNOHANG)
        except ChildProcessError:
            wpid, status, ru = pid, 0, None
        if wpid == 0:
            continue
        p = live.pop(pid)
        code = os.waitstatus_to_exitcode(status) if ru is not None else None
        p["popen"].returncode = code
        p["fh"].close()
        reaped[pid] = {"i": p["i"], "pid": pid, "exit_code": code, "wall_process_s": time.monotonic() - t0,
                       "ru_maxrss_mb": ru.ru_maxrss / 1024.0 if ru else None,
                       "cpu_s": (ru.ru_utime + ru.ru_stime) if ru else None}
        if block:
            return


def sample(live: dict, deps: Deps, t0: float) -> dict:
    return {"t": time.monotonic() - t0, "utc": _now(), "mem_available_gb": deps.mem_available_gb(),
            "cpu_jiffies": deps.read_cpu(), "load": deps.read_load(),
            "workers": [s for s in (read_proc_sample(pid) for pid in live) if s is not None]}


def run_entry(out: Path, rep: int, c: int, design: dict, deps: Deps, keep_arrays: bool = False) -> dict:
    """Starts c workers together, samples until all have exited, writes result.json last. Raises (after stopping the
    workers) on an interrupt, leaving the entry without result.json."""
    edir = out / "runs" / entry_name(rep, c)
    edir.mkdir(parents=True)
    env = worker_env(out)
    timeout = (deps.timeout_s or (lambda k: worker_timeout_s(k, design)))(c)
    live, reaped, workers = {}, {}, []
    status, notes = "completed", []
    t0 = time.monotonic()
    started = _now()
    cpu0 = deps.read_cpu()
    samples_f = open(edir / "samples.jsonl", "w", encoding="utf-8")
    try:
        for i in range(c):
            wdir = edir / f"w{i}"
            wdir.mkdir()
            tag = f"d55_{entry_name(rep, c)}_w{i}"
            fh = open(wdir / "stdout.log", "wb")
            argv = deps.worker_argv(wdir, tag)
            p = subprocess.Popen(argv, stdout=fh, stderr=subprocess.STDOUT, cwd=str(deps.worker_cwd), env=env,
                                 start_new_session=True)
            live[p.pid] = {"i": i, "popen": p, "fh": fh}
            workers.append({"i": i, "pid": p.pid, "tag": tag, "dir": str(wdir.relative_to(out)), "argv": argv})
        next_sample = 0.0
        min_mem = None
        while live:
            _reap(live, reaped, t0)
            now = time.monotonic() - t0
            if now >= next_sample and live:
                s = sample(live, deps, t0)
                samples_f.write(json.dumps(s) + "\n")
                samples_f.flush()
                next_sample = now + design["sample_s"]
                m = s["mem_available_gb"]
                if m is not None:
                    min_mem = m if min_mem is None else min(min_mem, m)
                if m is not None and m < design["abort_free_gb"]:
                    status = "aborted_low_mem"
                    notes.append(f"MemAvailable {m:.2f} GB < {design['abort_free_gb']} GB at t = {now:.0f} s: "
                                 f"{len(live)} live worker(s) stopped")
                    deps.log(f"ABORT {entry_name(rep, c)}: " + notes[-1])
                    _stop_workers(live, deps, reaped, t0)
                    break
            if live and now > timeout:
                status = "worker_error"
                notes.append(f"worker timeout {timeout:.0f} s: {len(live)} live worker(s) stopped")
                deps.log(f"TIMEOUT {entry_name(rep, c)}: " + notes[-1])
                _stop_workers(live, deps, reaped, t0)
                break
            time.sleep(deps.poll_s)
    except BaseException:
        if live:
            _stop_workers(live, deps, reaped, t0)
        samples_f.close()
        raise
    samples_f.close()
    wall = time.monotonic() - t0
    cpu1 = deps.read_cpu()
    for w in workers:
        r = reaped.get(w["pid"], {})
        w.update({k: v for k, v in r.items() if k not in ("i", "pid")})
        w.update(read_worker_record(out / w["dir"], design["seed"], w["tag"], keep_arrays))
        if status == "completed" and (w.get("exit_code") != 0 or w.get("record_error") or w.get("harness_error")):
            status = "worker_error"
            notes.append(f"worker {w['i']}: exit {w.get('exit_code')}, record_error {w.get('record_error')}, "
                         f"harness_error {str(w.get('harness_error'))[:200]}")
    res = {"entry": entry_name(rep, c), "rep": rep, "c": c, "status": status, "notes": notes, "started": started,
           "ended": _now(), "wall_s": wall, "timeout_s": timeout, "workers": workers,
           "cpu_jiffies_start": cpu0, "cpu_jiffies_end": cpu1, "min_mem_available_gb": min_mem}
    res["summary"] = summarise_entry(res)
    write_json_atomic(edir / "result.json", res)
    return res


def read_worker_record(wdir: Path, seed: int, tag: str, keep_arrays: bool) -> dict:
    """Fields of the executor's tour_<seed>_<tag>.json the analysis needs; the .npz arrays are deleted unless kept
    (sizes recorded)."""
    out = {}
    for name in ("trace", "signals"):
        f = wdir / f"{name}_{seed}_{tag}.npz"
        if f.exists():
            out[f"{name}_npz_bytes"] = f.stat().st_size
            if not keep_arrays:
                f.unlink()
    f = wdir / f"tour_{seed}_{tag}.json"
    try:
        rec = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        out["record_error"] = f"{type(e).__name__}: {e}"[:300]
        return out
    for k in ("sim_time_s", "wall_s", "ops_completed", "handoffs_completed", "safe_stop", "harness_error",
              "stop_after", "seed", "void"):
        out["rec_" + k if k in ("wall_s", "seed") else k] = rec.get(k)
    out["record_sha256"] = sha256_file(f)
    return out


def summarise_entry(res: dict) -> dict:
    ws = res["workers"]
    rtf = [w["sim_time_s"] / w["rec_wall_s"] for w in ws
           if w.get("sim_time_s") and w.get("rec_wall_s")]
    rss = [w["ru_maxrss_mb"] for w in ws if w.get("ru_maxrss_mb") is not None]
    cpu = [w["cpu_s"] / w["wall_process_s"] for w in ws if w.get("cpu_s") is not None and w.get("wall_process_s")]
    s = {"n_workers": len(ws), "n_records": len(rtf), "rtf_per_worker": rtf,
         "rtf_mean": sum(rtf) / len(rtf) if rtf else None, "aggregate_rtf": sum(rtf) if rtf else None,
         "peak_rss_mb_max": max(rss) if rss else None, "peak_rss_mb_mean": sum(rss) / len(rss) if rss else None,
         "worker_cpu_cores_mean": sum(cpu) / len(cpu) if cpu else None, "min_mem_available_gb":
         res.get("min_mem_available_gb"), "wall_s": res["wall_s"]}
    sims = [w["sim_time_s"] for w in ws if w.get("sim_time_s") is not None]
    if sims and res["wall_s"] > 0:
        s["aggregate_rtf_makespan"] = sum(sims) / max(w.get("wall_process_s") or res["wall_s"] for w in ws)
    j0, j1 = res.get("cpu_jiffies_start"), res.get("cpu_jiffies_end")
    clk = os.sysconf("SC_CLK_TCK")
    if j0 and j1 and j1[1] > j0[1] and res["wall_s"] > 0:
        busy_cores = (j1[0] - j0[0]) / clk / res["wall_s"]
        ours = sum(w["cpu_s"] for w in ws if w.get("cpu_s") is not None) / res["wall_s"]
        s.update({"host_busy_cores_mean": busy_cores, "foreign_busy_cores_mean": busy_cores - ours})
    return s


# ---- the run ----------------------------------------------------------------------------------------------------------
def _lock(out: Path):
    import fcntl
    fh = open(out / "bench.lock", "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        raise Stop(EXIT_LOCKED, f"another benchmark holds {out / 'bench.lock'}")
    fh.write(str(os.getpid()))
    fh.flush()
    return fh


def check_blockers(deps: Deps, when: str) -> None:
    b = deps.find_blockers()
    if b:
        lines = "; ".join(f"pid {x['pid']} ({', '.join(x['why'])}): {x['cmdline'][:120]}" for x in b[:10])
        raise Stop(EXIT_BLOCKED, f"REFUSED ({when}): {len(b)} G4 runner / seq_tour process(es) alive: {lines}")


def wait_gate(c: int, design: dict, deps: Deps, label: str) -> tuple[bool, list]:
    need = design["gate_base_gb"] + c * design["gate_per_worker_gb"]
    t_end = deps.clock() + design["gate_wait_s"]
    polls = []
    while True:
        m = deps.mem_available_gb()
        polls.append(m)
        if m is not None and m >= need:
            return True, polls
        if deps.clock() >= t_end:
            return False, polls
        deps.log(f"MEMWAIT {label}: MemAvailable {m} GB < {need:.1f} GB; re-check in {design['gate_poll_s']:.0f} s")
        deps.sleep(design["gate_poll_s"])


def skip_result(out: Path, rep: int, c: int, status: str, note: str) -> dict:
    edir = out / "runs" / entry_name(rep, c)
    edir.mkdir(parents=True, exist_ok=True)
    res = {"entry": entry_name(rep, c), "rep": rep, "c": c, "status": status, "notes": [note], "ended": _now(),
           "wall_s": 0.0, "workers": [], "summary": None}
    write_json_atomic(edir / "result.json", res)
    return res


def measured_rtf1(out: Path, order) -> float | None:
    v = [r["summary"]["rtf_mean"] for (rep, c), r in final_results(out, order).items()
         if c == 1 and r["status"] == "completed" and r.get("summary") and r["summary"].get("rtf_mean")]
    return sum(v) / len(v) if v else None


def run_bench(out: Path, design: dict, deps: Deps, prov: dict, *, dry_run: bool = False,
              retry_skipped: bool = False, keep_arrays: bool = False) -> int:
    probs = check_design(design)
    if probs:
        raise SystemExit("design problems: " + "; ".join(probs))
    order = entry_order(design["levels"], design["reps"])
    key = design_key(design, prov)
    done = final_results(out, order) if out.exists() else {}
    if retry_skipped:
        done = {k: v for k, v in done.items() if v["status"] not in RETRYABLE_SKIPS}
    todo = [(r, c) for r, c in order if (r, c) not in done]
    rtf1 = (measured_rtf1(out, order) if out.exists() else None) or PLAN_RTF1
    est_all, est_todo = estimate(order, design), estimate(todo, design, rtf1)
    deps.log(f"D55 {PROTOCOL_VERSION}: out {out}")
    deps.log(f"  workload: seed {design['seed']} hold {design['hold']} plan {design['plan']} "
             f"--stop-after {design['stop_after']} (about {PLAN_WINDOW_SIM_S} simulated s per worker)")
    deps.log(f"  order: {' '.join(entry_name(r, c) for r, c in order)}; to run: "
             f"{' '.join(entry_name(r, c) for r, c in todo) or 'nothing'}")
    deps.log("  ESTIMATE whole design (h): " + ", ".join(f"{k} {v:.1f}" for k, v in est_all.items())
             + f"  [rtf1 {PLAN_RTF1}, window {PLAN_WINDOW_SIM_S} s, settle {design['settle_s']:.0f} s per entry]")
    deps.log("  ESTIMATE remaining (h): " + ", ".join(f"{k} {v:.1f}" for k, v in est_todo.items())
             + f"  [rtf1 {rtf1:.4f}]; cap {design['max_hours']} h of entry wall")
    m = deps.mem_available_gb()
    blockers = deps.find_blockers()
    deps.log(f"  now: MemAvailable {m if m is None else round(m, 2)} GB (start needs {design['start_min_free_gb']}); "
             f"G4 runner / seq_tour processes alive: {len(blockers)}")
    if dry_run:
        for b in blockers[:10]:
            deps.log(f"    pid {b['pid']} {b['why']}: {b['cmdline'][:120]}")
        deps.log("  DRY RUN: nothing started, nothing written")
        return 0
    if not todo:
        deps.log("  all entries are final; nothing to run (analyse with analyse.py)")
        return 0
    check_blockers(deps, "start")
    if m is None or m < design["start_min_free_gb"]:
        raise Stop(EXIT_LOWMEM, f"REFUSED (start): MemAvailable {m} GB < {design['start_min_free_gb']} GB")
    out.mkdir(parents=True, exist_ok=True)
    lock = _lock(out)
    try:
        mpath = out / "manifest.json"
        if mpath.exists():
            manifest = json.loads(mpath.read_text(encoding="utf-8"))
            if manifest["key"] != key:
                diff = [k for k in key if manifest["key"].get(k) != key[k]]
                raise Stop(EXIT_MISMATCH, f"REFUSED (resume): {diff} differ from {mpath}; use a new --run-id")
            manifest["sessions"].append({"started": _now(), "provenance": prov, "pid": os.getpid()})
        else:
            manifest = {"protocol_version": PROTOCOL_VERSION, "created": _now(), "key": key, "order": order,
                        "planning": {"rtf1": PLAN_RTF1, "window_sim_s": PLAN_WINDOW_SIM_S, "scenarios": SCENARIOS,
                                     "estimate_h": est_all},
                        "sessions": [{"started": _now(), "provenance": prov, "pid": os.getpid()}]}
        write_json_atomic(mpath, manifest)
        runs = out / "runs"
        runs.mkdir(exist_ok=True)
        for rep, c in todo:
            name = entry_name(rep, c)
            edir = runs / name
            if edir.exists():                         # interrupted (no final result.json) or a retried skip
                n = 1
                while (runs / f"{name}.interrupted.{n}").exists():
                    n += 1
                edir.rename(runs / f"{name}.interrupted.{n}")
                deps.log(f"RESUME {name}: earlier attempt moved to {name}.interrupted.{n}")
            fin = final_results(out, order)
            aborted = [k for k, v in fin.items() if v["status"] == "aborted_low_mem" and k[1] <= c]
            if aborted:
                skip_result(out, rep, c, "skipped_after_abort", f"level >= aborted level(s) {aborted}")
                deps.log(f"SKIP {name}: after low-memory abort at {aborted}")
                write_summary(out, order, manifest)
                continue
            used = sum(v.get("wall_s", 0.0) + design["settle_s"] for v in fin.values() if v.get("wall_s"))
            if used >= design["max_hours"] * 3600:
                skip_result(out, rep, c, "skipped_time_cap", f"cumulative entry wall {used / 3600:.2f} h >= cap")
                deps.log(f"SKIP {name}: time cap")
                write_summary(out, order, manifest)
                continue
            check_blockers(deps, f"before {name}")
            ok, polls = wait_gate(c, design, deps, name)
            if not ok:
                skip_result(out, rep, c, "skipped_low_mem", f"gate not met after {design['gate_wait_s']:.0f} s: "
                                                            f"MemAvailable polls {polls}")
                deps.log(f"SKIP {name}: memory gate")
                write_summary(out, order, manifest)
                continue
            deps.log(f"START {name}: {c} worker(s) at {_now()}")
            res = run_entry(out, rep, c, design, deps, keep_arrays=keep_arrays)
            sm = res["summary"]
            deps.log(f"END {name}: {res['status']} wall {res['wall_s']:.0f} s, rtf_mean {sm.get('rtf_mean')}, "
                     f"aggregate {sm.get('aggregate_rtf')}, peak RSS max {sm.get('peak_rss_mb_max')} MiB, "
                     f"min MemAvailable {sm.get('min_mem_available_gb')} GB")
            write_summary(out, order, manifest)
            if (rep, c) != todo[-1]:
                deps.sleep(design["settle_s"])
        write_summary(out, order, manifest)
        deps.log("DONE: all entries final; next: analyse.py " + str(out))
        return 0
    finally:
        lock.close()


def _on_term(signum, frame):
    raise KeyboardInterrupt(f"signal {signum}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run-id", default="run1", help="results/<run-id>; re-run the same command to resume")
    ap.add_argument("--out-root", default=str(HERE / "results"))
    ap.add_argument("--levels", default=None, help="deviation from the design, e.g. 1,2,3,4,6 (recorded)")
    ap.add_argument("--reps", type=int, default=None, help="deviation from the design (recorded)")
    ap.add_argument("--max-hours", type=float, default=None, help="deviation from the design (recorded)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, estimate and checks; start nothing")
    ap.add_argument("--retry-skipped", action="store_true", help="re-run skipped_low_mem / skipped_time_cap entries")
    ap.add_argument("--keep-arrays", action="store_true", help="keep the executor's trace/signals .npz files")
    a = ap.parse_args(argv)
    design = json.loads(json.dumps(DESIGN))
    if a.levels:
        design["levels"] = [int(x) for x in a.levels.split(",")]
    if a.reps is not None:
        design["reps"] = a.reps
    if a.max_hours is not None:
        design["max_hours"] = a.max_hours
    out = Path(a.out_root) / a.run_id
    deps = Deps(worker_argv=default_worker_argv(design))
    signal.signal(signal.SIGTERM, _on_term)
    if signal.getsignal(signal.SIGHUP) != signal.SIG_IGN:     # under nohup SIGHUP stays ignored
        signal.signal(signal.SIGHUP, _on_term)
    try:
        return run_bench(out, design, deps, provenance(design), dry_run=a.dry_run, retry_skipped=a.retry_skipped,
                         keep_arrays=a.keep_arrays)
    except Stop as e:
        print(str(e), file=sys.stderr, flush=True)
        return e.code
    except KeyboardInterrupt as e:
        print(f"INTERRUPTED ({e}): workers stopped; the current entry has no result.json and is re-run on resume",
              file=sys.stderr, flush=True)
        return 130


if __name__ == "__main__":
    sys.exit(main())
