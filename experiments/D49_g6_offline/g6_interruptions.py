"""Memory and restart rule of the G6 runner (draft v3.1 §5.4, §6.3; UNSCORED; PROPOSAL; NOT IN FORCE). Standard library only.

In force for a list whose config says ``interruption_rule: "v3.1"``. A real start needs that entry (``real_start``), and without
it the runner refuses every resume (``g6_exec.resume_rule_problems``).

MEMORY. Before a solve: ``START_FREE_GB`` available without a break for ``START_STABLE_S``. During it, every ``SAMPLE_S`` seconds: one
line in the memory log; below ``PAUSE_BELOW_GB`` the worker is halted (SIGSTOP) and goes on (SIGCONT) once ``START_FREE_GB`` is
free again; below ``STOP_BELOW_GB``, or halted for ``PAUSE_MAX_S``, the runner ends its own solve (SIGKILL).

RESTART. A solve interrupted from outside may be started again ONCE, from its beginning, and only with an evidence file. The file
names every source, is written before a verdict opens the run's records, and its SHA-256 is logged in the hash-chained attempt
registry. ``cause`` decides from machine facts only, never from the tour. "internal" or "unproven": the solve is failed and the run is
not resumed. A second interruption of one solve: failed, not started again. Every attempt stays in BEGUN.txt, in the registry
and in every report. ``problems`` is checked by the runner before a resume and by the verdict; the re-scorer has its own
copy of the rule.

PAUSE AND PHYSICS (code reading; the bitwise proof is due AFTER PR3). The pause is not a step of the controller: the operating
system halts the whole worker process, wherever it is, also inside mj_step, and later continues with the next machine
instruction; memory and registers are kept. A pause could change a result only if the stepping code read the wall clock. It does
not: on the 41 controller paths every ``time.perf_counter`` / ``time.sleep`` sits in the outer ``main`` / ``run`` functions and only fills
``wall_s`` fields or slows a viewer (seq_tour.py:1295, 1302; two_arm.py:853, 908, 983; handoff.py:771, 778); controllers and
monitors use ``d.time`` and step counts, noise comes from seeded generators, and the runner's timers live in the parent.
``wall_s`` contains the pause, so the compute cap counts it.

LIMITS. The files cannot show whether a person looked at a record by hand; the evidence file can only state that no verdict had been run.
Someone who restarts WSL on purpose produces "external" evidence. Memory taken within one sample interval is not seen.
"""
from __future__ import annotations

import hashlib
import json
import os
import signal
import time
from datetime import datetime, timezone
from pathlib import Path

RULE = "v3.1"
START_FREE_GB, START_STABLE_S = 6.0, 600               # before a solve: this much free for this long (as PR3 start 3)
PAUSE_BELOW_GB, STOP_BELOW_GB, SAMPLE_S = 2.0, 1.0, 30  # during a solve
PAUSE_MAX_S = 6 * 3600.0
LOW_LOG_N = 10                                          # readings kept as evidence: ten times 30 s = five minutes
OWN_LEAK_FACTOR = 1.5                                   # our own memory above this multiple of the plan: our fault
MAX_ATTEMPTS = 2                                        # the first and one restart
RUN_BEGUN, RUN_INTERRUPTION = "run_begun", "run_interruption"      # attempt-registry lines (never counted as run attempts)
SCHEMA = "g6-interruption-v1"
MEMORY_LOG, OPENED_LOG = "memory.jsonl", "opened.jsonl"
FACTS = ("begun", "now", "runner_stop", "killed", "python_error", "free_log_gb", "own_peak_gb", "planned_peak_gb",
         "verdict_was_run")
PROC = Path("/proc")


def required(doc) -> bool:
    cfg = doc.get("config") if isinstance(doc, dict) else None
    return isinstance(cfg, dict) and cfg.get("interruption_rule") == RULE


def folder(out: Path) -> Path:
    """Beside the run folder, not in it: the frozen G4 file checks accept no other file inside."""
    out = Path(out)
    return out.with_name(out.name + "_interruptions")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _append(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def _lines(path: Path) -> list[dict]:
    """Every line that parses; a line cut by a crash is dropped (it can only remove evidence, never add any)."""
    out = []
    for raw in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        try:
            x = json.loads(raw)
        except ValueError:
            continue
        if isinstance(x, dict):
            out.append(x)
    return out


# ---- machine facts --------------------------------------------------------------------------------------------------------
def snapshot(proc: Path | None = None) -> dict:
    """Machine facts stored when a solve begins and again after an interruption (no privileges needed)."""
    proc = Path(proc or PROC)
    vm = dict(x.split()[:2] for x in (proc / "vmstat").read_text().splitlines() if x.strip())
    mem = dict(x.split(":", 1) for x in (proc / "meminfo").read_text().splitlines() if ":" in x)
    return {"boot_id": (proc / "sys/kernel/random/boot_id").read_text().strip(), "oom_kill": int(vm["oom_kill"]),
            "free_gb": round(int(mem["MemAvailable"].split()[0]) / 1024 ** 2, 3)}


def own_memory_gb(pids, proc: Path | None = None) -> float | None:
    """Resident memory of our worker processes."""
    total, seen = 0, False
    for p in pids:
        try:
            for x in (Path(proc or PROC) / str(p) / "status").read_text().splitlines():
                if x.startswith("VmRSS:"):
                    total, seen = total + int(x.split()[1]), True
        except (OSError, ValueError, IndexError):
            pass
    return round(total / 1024 ** 2, 3) if seen else None


def during_solve(free_gb: float) -> str:
    return "stop" if free_gb < STOP_BELOW_GB else "pause" if free_gb < PAUSE_BELOW_GB else "run"


def wait_stable(need_gb: float, *, mem_available, sleep=None, clock=None, log=print, poll_s: float = SAMPLE_S,
                max_s: float = PAUSE_MAX_S) -> tuple[dict | None, str | None]:
    """(what is stored as ``mem_wait``, None) once ``need_gb`` was free at every reading for ``START_STABLE_S``; (None, reason) after
    ``max_s``. An unreadable value counts as too little."""
    sleep, clock = sleep or time.sleep, clock or time.monotonic
    t0, since, polls = clock(), None, []
    while True:
        free, t = mem_available(), clock()
        ok = free is not None and free >= need_gb
        since = (t if since is None else since) if ok else None
        polls.append({"free_gb": free, "waited_s": round(t - t0, 3)})
        if ok and t - since >= START_STABLE_S:
            return {"threshold_gb": need_gb, "waited_s": round(t - t0, 3), "poll_s": poll_s, "max_s": max_s,
                    "stable_s": START_STABLE_S, "polls": polls}, None
        if t - t0 >= max_s:
            return None, f"less than {need_gb} GB free without a break of {START_STABLE_S} s for {t - t0:.0f} s (last reading {free})"
        if len(polls) == 1 or not ok:
            log(f"MEMORY waiting for {need_gb} GB free over {START_STABLE_S} s; now {free} GB, waited {t - t0:.0f} s")
        sleep(poll_s)


class MemoryWatch:
    """The check during a solve; ``tick`` is called by the runner every ``SAMPLE_S`` seconds while a solve runs."""

    def __init__(self, out: Path, *, mem_available, pids, clock=None, kill=None, log=print):
        self.path, self.mem, self.pids = folder(out) / MEMORY_LOG, mem_available, pids
        self.clock, self.kill, self.log = clock or time.monotonic, kill or os.kill, log
        self.who, self.paused_at, self.stopped = {}, None, False

    def begin(self, exp, tid, attempt) -> None:
        self.who, self.paused_at, self.stopped = {"exp": exp, "tid": tid, "attempt": attempt}, None, False

    def _send(self, sig) -> None:
        for p in self.pids():
            try:
                self.kill(p, sig)
            except OSError:
                pass

    def tick(self) -> str:
        free, act = self.mem(), "run"
        if free is not None:
            act = during_solve(free)
        if self.paused_at is not None and act != "stop":
            if self.clock() - self.paused_at >= PAUSE_MAX_S:
                act = "stop"
            else:
                act = "resume" if free is not None and free >= START_FREE_GB else "paused"
        _append(self.path, {"time": _now(), **self.who, "free_gb": free, "own_gb": own_memory_gb(self.pids()), "act": act})
        if act == "pause":
            self._send(signal.SIGSTOP)
            self.paused_at = self.clock()
        elif act == "resume":
            self.release()
        elif act == "stop":
            self.stopped = True                       # logged first, then the solve is ended
            self._send(signal.SIGKILL)
        if act != "run":
            self.log(f"MEMORY {act}: {free} GB free, solve {self.who.get('tid')} attempt {self.who.get('attempt')}")
        return act

    def release(self) -> None:
        """Continue a halted worker (also before the pool is closed, which would wait for it forever)."""
        if self.paused_at is not None:
            self._send(signal.SIGCONT)
            self.paused_at = None


# ---- the rule ---------------------------------------------------------------------------------------------------------------
def cause(begun: dict, now: dict, *, runner_stop: bool = False, killed: bool = False, python_error=None,
          free_log_gb: list | None = None, own_peak_gb: float | None = None, planned_peak_gb: float | None = None,
          verdict_was_run: bool = False) -> tuple:
    """("external" | "internal" | "unproven", reason). ``killed``: the worker ended by a signal, or runner and worker are gone without
    an end line; ``python_error``: the exception it left; ``free_log_gb``: the last ``LOW_LOG_N`` readings of this attempt."""
    if own_peak_gb is not None and planned_peak_gb is not None and own_peak_gb > OWN_LEAK_FACTOR * planned_peak_gb:
        return "internal", "our own solve used more than 1.5 times its planned memory"
    if python_error:
        return "internal", "the solve ended with an error of its own"
    if verdict_was_run:
        return "unproven", "a verdict had opened this run's records before the evidence was written"
    if begun["boot_id"] != now["boot_id"]:
        return "external", "the machine or WSL was restarted"
    log = [x for x in free_log_gb or [] if x is not None]
    if runner_stop:
        if any(x < STOP_BELOW_GB for x in log):
            return "external", "the runner stopped its own solve at low memory, reading logged"
        if len(log) == LOW_LOG_N and all(x < START_FREE_GB for x in log):
            return "external", "the runner ended a solve that had been halted for the longest time allowed, readings logged"
        return "unproven", "the runner stopped the solve, but no low reading was logged"
    if killed and now["oom_kill"] > begun["oom_kill"] and any(x < PAUSE_BELOW_GB for x in log):
        return "external", "killed, the system's out-of-memory counter rose, and free memory was low before"
    return "unproven", "no proof of an outside cause"


def next_step(attempts: list[tuple]) -> tuple[str, str]:
    """``attempts``: the ``cause`` of every interrupted attempt so far, in order. ("restart" | "failed", statement)."""
    if not attempts:
        raise ValueError("no interrupted attempt")
    what, why = attempts[-1]
    if what != "external":
        return "failed", f"attempt {len(attempts)} was interrupted ({why}): failed solve, not started again"
    if len(attempts) >= MAX_ATTEMPTS:
        return "failed", f"interrupted {len(attempts)} times from outside: failed solve, not started again"
    return "restart", f"attempt 1 was interrupted from outside ({why}); restarted once from the beginning; both reported"


# ---- the files of a run --------------------------------------------------------------------------------------------------------
def _key(x: dict) -> tuple:
    return x.get("exp"), x.get("tid")


def _of(lines: list[dict], attempt_id, kind: str) -> list[dict]:
    return [x for x in lines if x.get("kind") == kind and attempt_id is not None and x.get("of_attempt") == attempt_id]


def _attempts(begun: list[dict]) -> dict:
    out: dict = {}
    for x in begun:
        out.setdefault(_key(x), []).append(x)
    return out


def unsettled(begun: list[dict], records: set, lines: list[dict], attempt_id) -> list[tuple]:
    """[(key, attempt number, BEGUN line)] of attempts that ended without a record and have no evidence line."""
    known = {(_key(x), x.get("attempt")) for x in _of(lines, attempt_id, RUN_INTERRUPTION)}
    res = []
    for k, xs in _attempts(begun).items():
        for n, x in enumerate(xs, 1):
            if not (n == len(xs) and k in records) and (k, n) not in known:
                res.append((k, n, x))
    return res


def settle(out: Path, begun: list[dict], records: set, lines: list[dict], attempt_id, append, *, runner_stop=False,
           killed=False, python_error=None, planned_gb: dict | None = None, now: dict | None = None) -> list[dict]:
    """Writes one evidence file (never overwritten) and one registry line (``append(kind, **fields)``) for every unsettled
    attempt. Returns the evidence."""
    d, done = folder(out), []
    for k, n, line in unsettled(begun, records, lines, attempt_id):
        mem = [x for x in _lines(d / MEMORY_LOG) if _key(x) == k and x.get("attempt") == n]
        own = [x["own_gb"] for x in mem if x.get("own_gb") is not None]
        facts = {"begun": line.get("machine"), "now": now or snapshot(), "runner_stop": bool(runner_stop), "killed": bool(killed),
                 "python_error": python_error, "free_log_gb": [x.get("free_gb") for x in mem][-LOW_LOG_N:],
                 "own_peak_gb": max(own) if own else None, "planned_peak_gb": (planned_gb or {}).get(k[1]),
                 "verdict_was_run": bool(_lines(d / OPENED_LOG))}
        what, why = cause(**facts)
        earlier = [(x.get("cause"), x.get("reason")) for x in _of(lines, attempt_id, RUN_INTERRUPTION) if _key(x) == k]
        step, text = next_step(earlier + [(what, why)])
        ev = {"schema": SCHEMA, "of_attempt": attempt_id, "exp": k[0], "tid": k[1], "attempt": n, "start": line.get("start"),
              "begun_at": line.get("time"), "written": _now(), **facts, "cause": what, "reason": why, "decision": step,
              "statement": text, "sources": [
                  {"source": "/proc/sys/kernel/random/boot_id, /proc/vmstat (oom_kill), /proc/meminfo", "read": "at the solve's "
                   "begin (BEGUN.txt) and when this file was written"},
                  {"source": f"{d.name}/{MEMORY_LOG}", "read": f"readings of this attempt: {len(mem)}, last {LOW_LOG_N} kept"},
                  {"source": "the G6 runner", "read": "how the worker ended" if runner_stop or python_error or killed is True
                   else "called after runner and worker had gone"}],
              "records_opened": "a verdict had been run on this folder" if facts["verdict_was_run"] else
              "no verdict had been run on this folder when this file was written"}
        name = f"{k[0]}__{k[1]}__attempt{n}.json"
        data = json.dumps(ev, indent=1, sort_keys=True).encode()
        d.mkdir(parents=True, exist_ok=True)
        with open(d / name, "xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        lines.append(append(RUN_INTERRUPTION, exp=k[0], tid=k[1], attempt=n, start=line.get("start"), file=name,
                            evidence_sha256=hashlib.sha256(data).hexdigest(), cause=what, reason=why, decision=step))
        done.append(ev)
    return done


def problems(out: Path, begun: list[dict], records: set, lines: list[dict], attempt_id, n_starts: int) -> list[str]:
    """Everything that must never lead to a pass: a missing or altered attempt or evidence file, a cause that its own facts do not
    give, a restart without proof, a third attempt, a start after an interruption that ends the run."""
    p, d = [], folder(out)
    by, logged = _attempts(begun), _attempts(_of(lines, attempt_id, RUN_BEGUN))
    for k in sorted(set(by) | set(logged), key=str):
        a, b = [x.get("start") for x in by.get(k, [])], [x.get("start") for x in logged.get(k, [])]
        if a != b:
            p.append(f"{k}: attempts in BEGUN.txt (starts {a}) differ from the attempt registry (starts {b}): an attempt is missing or was "
                     "altered")
    for (k, n, x) in unsettled(begun, records, lines, attempt_id):
        p.append(f"{k} attempt {n} (start {x.get('start')}) ended without a record and has no evidence file: the run cannot be resumed or "
                 "judged. Write it with: g6_exec.py interruption --out DIR --trials FILE")
    ev_by: dict = {}
    for x in _of(lines, attempt_id, RUN_INTERRUPTION):
        k, n = _key(x), x.get("attempt")
        tag = f"{k} attempt {n}"
        if n in ev_by.setdefault(k, {}):
            p.append(f"{tag}: two evidence lines")
            continue
        ev_by[k][n] = x
        xs = by.get(k, [])
        if not isinstance(n, int) or not 1 <= n <= len(xs):
            p.append(f"{tag}: evidence for an attempt that BEGUN.txt does not hold")
            continue
        if n == len(xs) and k in records:
            p.append(f"{tag}: evidence says interrupted, but this attempt has a record")
        f = d / str(x.get("file"))
        try:
            data = f.read_bytes()
            ev = json.loads(data)
            again = cause(**{q: ev[q] for q in FACTS})
        except (OSError, ValueError, KeyError, TypeError) as e:
            p.append(f"{tag}: evidence file {x.get('file')} is missing or unreadable ({type(e).__name__})")
            continue
        if hashlib.sha256(data).hexdigest() != x.get("evidence_sha256"):
            p.append(f"{tag}: evidence file differs from its SHA-256 in the attempt registry")
        want = {"of_attempt": attempt_id, "exp": k[0], "tid": k[1], "attempt": n, "start": xs[n - 1].get("start"),
                "begun": xs[n - 1].get("machine")}
        p += [f"{tag}: evidence {q} does not match BEGUN.txt or the run" for q, v in want.items() if ev.get(q) != v]
        if not ev.get("sources"):
            p.append(f"{tag}: the evidence names no source")
        if again != (ev.get("cause"), ev.get("reason")) or again != (x.get("cause"), x.get("reason")):
            p.append(f"{tag}: the stated cause is not what the recorded facts give ({again[0]})")
        if again[0] != "external" and n_starts > (xs[n - 1].get("start") or 0):
            p.append(f"{tag}: the run was started again although the cause is {again[0]} ({again[1]})")
    for k, xs in by.items():
        if len(xs) > MAX_ATTEMPTS:
            p.append(f"{k}: {len(xs)} attempts, at most {MAX_ATTEMPTS} are allowed")
        for n in range(1, len(xs)):
            e = ev_by.get(k, {}).get(n)
            if e is not None and e.get("decision") != "restart":
                p.append(f"{k}: started again after attempt {n} although the decision was {e.get('decision')!r}")
    known = {str(x.get("file")) for x in _of(lines, attempt_id, RUN_INTERRUPTION)} | {MEMORY_LOG, OPENED_LOG}
    if d.is_dir():
        p += [f"file {f.name} in {d.name} is not in the attempt registry" for f in sorted(d.iterdir()) if f.name not in known]
    return p


def not_resumable(lines: list[dict], attempt_id) -> list[str]:
    """An interruption that is not proven to come from outside ends the run."""
    return [f"{_key(x)} attempt {x.get('attempt')}: {x.get('cause')} ({x.get('reason')}): the run is not resumed; its other solves count as "
            "failures once the run is judged" for x in _of(lines, attempt_id, RUN_INTERRUPTION) if x.get("cause") != "external"]


def failed_for_good(lines: list[dict], attempt_id) -> set:
    return {_key(x) for x in _of(lines, attempt_id, RUN_INTERRUPTION) if x.get("decision") != "restart"}


def ended(lines: list[dict], attempt_id, without_record: set) -> bool:
    """No further start can add a record: the run is not resumable, or every solve without a record has failed for good."""
    return bool(not_resumable(lines, attempt_id)) or bool(without_record) and without_record <= failed_for_good(lines, attempt_id)


def mark_opened(out: Path) -> None:
    """A verdict is about to open the records; evidence written later proves nothing."""
    _append(folder(out) / OPENED_LOG, {"time": _now(), "by": "g6_exec.run_verdict"})


def report(out: Path, begun: list[dict], records: set, lines: list[dict], attempt_id) -> dict:
    """Part of every verdict: each interrupted attempt with time, cause and sources, and the pauses."""
    rows = []
    for x in _of(lines, attempt_id, RUN_INTERRUPTION):
        try:
            ev = json.loads((folder(out) / str(x.get("file"))).read_bytes())
        except (OSError, ValueError):
            ev = {}
        rows.append({**{q: x.get(q) for q in ("exp", "tid", "attempt", "start", "cause", "reason", "decision", "file",
                                             "evidence_sha256")}, "begun_at": ev.get("begun_at"), "written": ev.get("written"),
                     "sources": [s.get("source") for s in ev.get("sources") or []]})
    again = sorted(str(k[1]) for k, xs in _attempts(begun).items() if len(xs) > 1 and k in records)
    mem = _lines(folder(out) / MEMORY_LOG)
    return {"rule": RULE, "attempts": rows, "records_from_a_restart": again,
            "pauses": sum(1 for x in mem if x.get("act") == "pause"), "memory_readings": len(mem),
            "lowest_free_gb": min((x["free_gb"] for x in mem if x.get("free_gb") is not None), default=None),
            "statement": f"{len(rows)} interrupted attempt(s): "
                         + ("; ".join(f"{r['tid']} attempt {r['attempt']}: {r['cause']}, {r['decision']}" for r in rows) or "none")
                         + f". Solves whose record comes from a restart: {again or 'none'}. Whether an interrupted attempt had "
                           "already failed is unknown."}
