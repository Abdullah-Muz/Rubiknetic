"""Memory and restart rule of the G6 runner (draft v3.1 §5.4, §6.3, as revised after REVIEW_V31_CODE.md; UNSCORED; PROPOSAL; NOT IN
FORCE). Standard library only. On for a list whose config says ``interruption_rule: "v3.1"``.

MEMORY. Before a solve: ``START_FREE_GB`` available without a break for ``START_STABLE_S``. During it one reading every ``SAMPLE_S``
seconds, every ``FAST_S`` seconds below ``FAST_BELOW_GB``: available memory, free swap, the system's counter of memory kills, boot id, and
the worker's size, resident and swapped memory. Each reading is one line of ``memory.jsonl``, chained by SHA-256; the last hash goes
into the attempt registry when a solve ends. Below ``PAUSE_BELOW_GB`` the worker is halted, at ``START_FREE_GB`` it goes on; below
``STOP_BELOW_GB``, or after ``PAUSE_MAX_S`` of pause, the runner ends its own solve. A guarded process that the worker has started (the compiler of a
camera solve, ``g6_guard.py``) belongs to the solve: its memory is counted with the worker's, it is halted, continued and ended with it, and each reading
says what the runner saw of it (``guarded``).

WHAT PROVES AN OUTSIDE CRASH (``cause``). Only what the RUNNER ITSELF saw, from its own memory and not from the file, logged in the
registry (``run_ended``) before anything else is written:
  * the runner ended the solve itself, and its last reading was below ``STOP_BELOW_GB`` or the pause had reached its limit; or
  * the worker ended by signal 9, not sent by the runner, AND within the last ``WINDOW_S`` seconds the counter of memory kills
    rose, the last reading was below ``PAUSE_BELOW_GB``, and our worker was not larger than planned.
A worker that ends by a crash signal, an exit code or an exception broke by itself ("internal"). Everything else is "unproven": also a
runner that died too, and also a restart of the machine or of WSL, because nobody can tell from inside whether it was deliberate.
WORDING. That our worker was the victim of the memory kill is an INFERENCE from signal, time and size: the kernel's own line needs
administrator rights. ``INFERENCE_NOTE`` is part of every report.

CONSEQUENCE. External: the solve starts again ONCE, from its beginning. Internal, unproven, or a second interruption: that solve is
failed and is not started again. The run goes on in every case; every attempt stays in BEGUN.txt, the registry and every report.

PAUSE AND PHYSICS (code reading; the bitwise proof is due AFTER PR3). The operating system halts the whole worker, wherever it is, also
inside mj_step, and later continues with the next machine instruction. Only code that reads the wall clock could notice.
``seq_tour.run`` and what it calls read none (test); MuJoCo's compiled code was not read. Logged pauses are not counted against the
compute cap.

LIMITS. The files cannot show whether a person opened a record by hand. The registry and its heads file can be rewritten together.
A runner that is killed together with its worker leaves no proof: the solve is failed even if the cause was outside.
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
FAST_BELOW_GB, FAST_S = 3.0, 5
PAUSE_MAX_S = 6 * 3600.0
WINDOW_S = 60.0                                         # the proof covers the last logged minute before the worker's end
LOW_LOG_N = 10                                          # readings shown in the evidence
OWN_LEAK_FACTOR = 1.5                                   # our own memory (with swap) above this multiple of the plan: our fault
MAX_ATTEMPTS = 2                                        # the first and one restart
# attempt-registry lines (never counted as run attempts)
RUN_BEGUN, RUN_ALIVE, RUN_ENDED = "run_begun", "run_alive", "run_ended"
RUN_INTERRUPTION, RUN_NOT_BEGUN = "run_interruption", "run_not_begun"
RUN_MEMORY, RUN_OPENED = "run_memory", "run_opened"
KINDS = (RUN_BEGUN, RUN_ALIVE, RUN_ENDED, RUN_INTERRUPTION, RUN_NOT_BEGUN, RUN_MEMORY, RUN_OPENED)
SCHEMA = "g6-interruption-v2"
MEMORY_LOG, OPENED_LOG = "memory.jsonl", "opened.jsonl"
FACTS = ("seen_by_runner", "runner_stop", "killed", "exit_signal", "python_error", "free_log_gb", "window", "paused_s",
         "own_peak_gb", "planned_peak_gb", "verdict_was_run", "stop_reason")
# Why the runner ended its own solve. "time" (a time limit, G-32) is not used by any code yet: it is always our own cause, whatever the memory was.
STOP_MEMORY, STOP_PAUSE, STOP_TIME = "memory", "pause", "time"
CRASH_SIGNALS = (3, 4, 5, 6, 7, 8, 11, 31)              # a program that broke by itself (segmentation fault, abort, bus error, ...)
INFERENCE_NOTE = ("'External' after a kill is an inference: that our worker was the victim follows from signal 9, the time and its "
                  "normal size, not from the kernel's own record.")
PROC, OWN_PROC = Path("/proc"), Path("/proc")


def required(doc) -> bool:
    cfg = doc.get("config") if isinstance(doc, dict) else None
    return isinstance(cfg, dict) and cfg.get("interruption_rule") == RULE


def folder(out: Path) -> Path:
    """Beside the run folder, not in it: the frozen G4 file checks accept no other file inside."""
    out = Path(out)
    return out.with_name(out.name + "_interruptions")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _write(path: Path, raw: bytes, mode: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, mode) as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def _append(path: Path, obj: dict) -> None:
    _write(Path(path), (json.dumps(obj, sort_keys=True) + "\n").encode(), "ab")


def _raw_lines(path: Path) -> list[bytes]:
    return path.read_bytes().splitlines(keepends=True) if path.exists() else []


def _lines(path: Path) -> list[dict]:
    """Every line that parses."""
    out = []
    for raw in _raw_lines(Path(path)):
        try:
            x = json.loads(raw)
        except ValueError:
            continue
        if isinstance(x, dict):
            out.append(x)
    return out


# ---- machine facts --------------------------------------------------------------------------------------------------------
def _table(path: Path) -> dict:
    """``name:  123 kB`` (meminfo, status) or ``name 123`` (vmstat) as {name: first value}."""
    out = {}
    for x in path.read_text().splitlines():
        w = x.replace(":", " ", 1).split()
        if len(w) >= 2:
            out[w[0]] = w[1]
    return out


def snapshot(proc: Path | None = None) -> dict:
    """Machine facts (no privileges needed). ``swap_free_gb`` is None if the system has no swap line."""
    proc = Path(proc or PROC)
    mem = _table(proc / "meminfo")
    swap = mem.get("SwapFree")
    return {"boot_id": (proc / "sys/kernel/random/boot_id").read_text().strip(), "oom_kill": int(_table(proc / "vmstat")["oom_kill"]),
            "free_gb": round(int(mem["MemAvailable"]) / 1024 ** 2, 3),
            "swap_free_gb": None if swap is None else round(int(swap) / 1024 ** 2, 3)}


def own_state(pids, proc: Path | None = None) -> dict:
    """Size, resident and swapped memory of our worker processes, summed, in GB (None: no readable process)."""
    tot = {"VmSize": 0, "VmRSS": 0, "VmSwap": 0}
    seen = False
    for p in pids:
        try:
            t = _table(Path(proc or OWN_PROC) / str(p) / "status")
            if "VmRSS" in t:                           # a process that has ended (zombie) has no such line
                seen = True
                for k in tot:
                    tot[k] += int(t.get(k, 0))
        except (OSError, ValueError):
            pass
    return {n: round(tot[k] / 1024 ** 2, 3) if seen else None
            for n, k in (("size_gb", "VmSize"), ("rss_gb", "VmRSS"), ("swap_gb", "VmSwap"))}


GUARD_CHILD = b"g6_guard_child.py"


def guarded(pids, proc: Path | None = None) -> list[dict]:
    """The guarded processes that our workers have started and that still live, as the kernel shows them; nothing is asked of the worker. ``bound``: it has a filter of system calls that its worker has not. That
    comes after its order to the kernel to end it together with the worker, so from then on it may be halted: before, a halted one could stay behind for good if the worker died (P-229)."""
    root, out = Path(proc or OWN_PROC), []
    filters = {}
    for p in pids:
        try:
            filters[int(p)] = int(_table(root / str(p) / "status").get("Seccomp_filters", 0))
        except (OSError, ValueError):
            pass
    for d in root.glob("[0-9]*") if filters else ():
        try:
            state, parent = (d / "stat").read_text().rpartition(")")[2].split()[:2]
            if int(parent) not in filters or GUARD_CHILD not in (d / "cmdline").read_bytes():
                continue
            t = _table(d / "status")
            if "VmRSS" in t:
                out.append({"pid": int(d.name), "gb": round((int(t["VmRSS"]) + int(t.get("VmSwap", 0))) / 1024 ** 2, 3), "halted": state == "T",
                            "bound": int(t.get("Seccomp_filters", 0)) > filters[int(parent)]})
        except (OSError, ValueError):                 # it ended while we looked
            continue
    return sorted(out, key=lambda g: g["pid"])


def own_memory_gb(pids, proc: Path | None = None) -> float | None:
    """Resident plus swapped memory of our worker processes (review A4: a leak can sit in swap)."""
    s = own_state(pids, proc)
    return None if s["rss_gb"] is None else round(s["rss_gb"] + s["swap_gb"], 3)


def during_solve(free_gb: float) -> str:
    return "stop" if free_gb < STOP_BELOW_GB else "pause" if free_gb < PAUSE_BELOW_GB else "run"


def wait_stable(need_gb: float, *, mem_available, sleep=None, clock=None, log=print, poll_s: float = 30,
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
            return None, (f"less than {need_gb} GB free without a break of {START_STABLE_S} s for {t - t0:.0f} s (last reading "
                          f"{free})")
        if len(polls) == 1 or not ok:
            log(f"MEMORY waiting for {need_gb} GB free over {START_STABLE_S} s; now {free} GB, waited {t - t0:.0f} s")
        sleep(poll_s)


class MemoryWatch:
    """The check during a solve. ``readings`` is the runner's own memory of what it saw; the file is its copy for the reader."""

    def __init__(self, out: Path, *, mem_available, pids, clock=None, kill=None, log=print, alive=None):
        self.path, self.mem, self.pids = folder(out) / MEMORY_LOG, mem_available, pids
        self.clock, self.kill, self.log, self.alive = clock or time.monotonic, kill or os.kill, log, alive or (lambda: None)
        self.who, self.readings, self.paused_at, self.pause_sum, self.stopped, self.free = {}, [], None, 0.0, False, None
        self.stop_reason = None
        self.n_lines, self.chain = None, hashlib.sha256()      # over every byte of the file so far

    # ---- the chained file
    def _log(self, line: dict) -> None:
        if self.n_lines is None:                      # continue an existing file; a line cut by a crash is closed, not repaired
            raw = _raw_lines(self.path)
            if raw and not raw[-1].endswith(b"\n"):
                _write(self.path, b"\n", "ab")
                raw[-1] += b"\n"
            self.n_lines = len(raw)
            self.chain.update(b"".join(raw))
        raw = (json.dumps({**line, "prev_sha256": self.chain.hexdigest()}, sort_keys=True) + "\n").encode()
        _write(self.path, raw, "ab")
        self.n_lines += 1
        self.chain.update(raw)

    def anchor(self) -> dict:
        return {"n_lines": self.n_lines or 0, "file_sha256": self.chain.hexdigest(), "paused_s": round(self.total_pause(), 3)}

    def total_pause(self) -> float:
        return self.pause_sum + (self.clock() - self.paused_at if self.paused_at is not None else 0.0)

    # ---- one solve
    def begin(self, exp, tid, attempt) -> None:
        self.who = {"exp": exp, "tid": tid, "attempt": attempt}
        self.readings, self.paused_at, self.pause_sum, self.stopped, self.free = [], None, 0.0, False, None
        self.stop_reason = None
        self._log({"time": _now(), **self.who, "act": "begin"})

    def end(self, how: str, exit_signal=None) -> None:
        self._log({"time": _now(), **self.who, "act": "end", "how": how, "exit_signal": exit_signal})

    def interval(self) -> float:
        return min(FAST_S, SAMPLE_S) if self.free is not None and self.free < FAST_BELOW_GB else SAMPLE_S

    def _send(self, sig, inner=()) -> None:
        """To the workers first: a worker that sees its guarded process end would write a record of a failed start."""
        for p in (*self.pids(), *(g["pid"] for g in inner)):
            try:
                self.kill(p, sig)
            except OSError:
                pass

    def _halt_guarded(self, inner: list[dict]) -> None:
        for g in inner:
            if g["bound"] and not g["halted"]:
                try:
                    self.kill(g["pid"], signal.SIGSTOP)
                except OSError:
                    pass

    def tick(self) -> str:
        free, act = self.mem(), "run"
        self.free = free if free is not None else self.free
        why = STOP_MEMORY
        if free is not None:
            act = during_solve(free)
        if self.paused_at is not None and act != "stop":
            if self.clock() - self.paused_at >= PAUSE_MAX_S:
                act, why = "stop", STOP_PAUSE
            else:
                act = "resume" if free is not None and free >= START_FREE_GB else "paused"
        pids = list(self.pids())
        inner = guarded(pids)
        own = own_state([*pids, *(g["pid"] for g in inner)])
        try:
            m = snapshot()
        except (OSError, ValueError, KeyError):
            m = {"boot_id": None, "oom_kill": None, "swap_free_gb": None}
        r = {"free_gb": free, "swap_free_gb": m["swap_free_gb"], "oom_kill": m["oom_kill"], "boot_id": m["boot_id"], "pids": pids, "guarded": inner, **own,
             "own_gb": None if own["rss_gb"] is None else round(own["rss_gb"] + own["swap_gb"], 3), "act": act}
        if not self.readings:
            self.alive()                              # registry line: this attempt did run (it cannot be declared "never begun")
        self.readings.append({**r, "t": self.clock()})
        self._log({"time": _now(), **self.who, **r})
        if act == "pause":
            self._send(signal.SIGSTOP)
            self._halt_guarded(inner)
            self.paused_at = self.clock()
        elif act == "paused":
            self._halt_guarded(inner)                 # one that was still starting when the pause began
        elif act == "resume":
            self.release()
        elif act == "run":
            for g in inner:                           # nobody else halts it in a solve: it was missed when the pause ended (review 267d8fa6, B2)
                if g["halted"]:
                    try:
                        self.kill(g["pid"], signal.SIGCONT)
                    except OSError:
                        pass
        elif act == "stop":
            self.stopped, self.stop_reason = True, self.stop_reason or why      # logged first, then the solve is ended; the first reason stays
            self._send(signal.SIGKILL, inner)
        if act != "run":
            self.log(f"MEMORY {act}: {free} GB free, solve {self.who.get('tid')} attempt {self.who.get('attempt')}")
        return act

    def release(self) -> None:
        """Continue a halted worker (also before the pool is closed, which would wait for it forever)."""
        if self.paused_at is not None:
            self._send(signal.SIGCONT, guarded(list(self.pids())))
            self.pause_sum += self.clock() - self.paused_at
            self.paused_at = None

    def facts(self) -> dict:
        """What the runner saw, for ``cause``: the last readings, and those of the last logged minute with their age."""
        end = self.clock()
        own = [r["own_gb"] for r in self.readings if r["own_gb"] is not None]
        return {"seen_by_runner": True, "runner_stop": self.stopped, "stop_reason": self.stop_reason, "free_log_gb": [r["free_gb"] for r in self.readings][-LOW_LOG_N:],
                "window": [{"age_s": round(end - r["t"], 1),
                            **{k: r[k] for k in ("free_gb", "swap_free_gb", "oom_kill", "own_gb", "act")}}
                           for r in self.readings if end - r["t"] <= WINDOW_S],
                "paused_s": round(self.total_pause(), 1), "own_peak_gb": max(own) if own else None}


# ---- the rule ---------------------------------------------------------------------------------------------------------------
def cause(begun: dict, now: dict, *, runner_stop: bool = False, killed: bool = False, python_error=None, free_log_gb=None,
          own_peak_gb=None, planned_peak_gb=None, verdict_was_run: bool = False, seen_by_runner: bool = False, exit_signal=None,
          window=None, paused_s=None, stop_reason=None) -> tuple:
    """("external" | "internal" | "unproven", reason)."""
    if stop_reason == STOP_TIME:
        return "internal", "our runner ended the solve at its own time limit"
    if own_peak_gb is not None and planned_peak_gb is not None and own_peak_gb > OWN_LEAK_FACTOR * planned_peak_gb:
        return "internal", "our own solve used more than 1.5 times its planned memory"
    if python_error:
        return "internal", "the solve ended with an error of its own"
    if exit_signal in CRASH_SIGNALS:
        return "internal", f"our own program broke (signal {exit_signal})"
    if verdict_was_run:
        return "unproven", "a verdict had opened this run's records before the evidence was written"
    if runner_stop:
        if stop_reason is None and paused_s is not None:      # the live runner always says why; without a reason nothing is proven
            return "unproven", "the runner ended the solve and did not say why"
        read = [x for x in free_log_gb or [] if x is not None]
        if stop_reason in (None, STOP_MEMORY) and read and read[-1] < STOP_BELOW_GB:
            return "external", "the runner ended its own solve at low memory, last reading logged"
        if paused_s is not None:
            long = stop_reason == STOP_PAUSE and paused_s >= PAUSE_MAX_S
        else:                                         # no pause length given: a full set of readings, none high enough to go on
            long = len(free_log_gb or []) == LOW_LOG_N and len(read) > LOW_LOG_N // 2 and all(x < START_FREE_GB for x in read)
        return ("external", "the runner ended a solve that had been halted for the longest time allowed") if long else (
            "unproven", "the runner ended the solve, but its last reading was not low")
    if begun.get("boot_id") != now.get("boot_id"):
        return "unproven", "the machine or WSL was restarted; it cannot be told whether on purpose"
    if not seen_by_runner:
        return "unproven", "the runner was gone too and saw nothing"
    if not killed or exit_signal != 9:
        return "unproven", f"the worker did not end by the kill signal 9 (signal: {exit_signal})"
    w = window or []
    counts = [x["oom_kill"] for x in w if x["oom_kill"] is not None]
    size = [x["own_gb"] for x in w if x["own_gb"] is not None]
    if not w or w[-1]["free_gb"] is None or w[-1]["free_gb"] >= PAUSE_BELOW_GB:
        return "unproven", "free memory was not low at the last reading before the end"
    if not counts or now["oom_kill"] <= min(counts):
        return "unproven", "the system's counter of memory kills did not rise in the last logged minute"
    if not size or planned_peak_gb is None:
        return "unproven", "the size of our own worker in the last logged minute is not known"
    return "external", ("killed by signal 9 in a minute in which memory was low and the counter of memory kills rose; our size was "
                        "normal")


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


def _of(lines: list[dict], attempt_id, *kinds: str) -> list[dict]:
    return [x for x in lines if x.get("kind") in kinds and attempt_id is not None and x.get("of_attempt") == attempt_id]


def _attempts(begun: list[dict]) -> dict:
    out: dict = {}
    for x in begun:
        out.setdefault(_key(x), []).append(x)
    return out


def _registered_begins(lines: list[dict], attempt_id) -> dict:
    """{key: starts} of the ``run_begun`` lines, without those declared "not begun" (``void_begins``)."""
    out: dict = {}
    for x in _of(lines, attempt_id, RUN_BEGUN, RUN_NOT_BEGUN):
        s = out.setdefault(_key(x), [])
        if x["kind"] == RUN_BEGUN:
            s.append(x.get("start"))
        elif s and s[-1] == x.get("start"):
            s.pop()
        else:
            s.append(("not begun?", x.get("start")))   # a declaration that fits nothing never matches BEGUN.txt
    return out


def void_begins(out: Path, begun: list[dict], records: set, lines: list[dict], attempt_id, append) -> list[dict]:
    """Review C1: the runner died after the registry line and before the BEGUN line, so nothing was simulated. Allowed only for the
    LAST begin of the run, without any trace of the solve: no reading, no end, no record, no file."""
    mine = _of(lines, attempt_id, *KINDS)
    begins = [x for x in mine if x["kind"] == RUN_BEGUN]
    if not begins:
        return []
    x = begins[-1]
    k, after = _key(x), mine[mine.index(x) + 1:]
    files = [f for f in Path(out).glob(f"{k[0]}/*") if f.name.lstrip(".").startswith(f"{k[1]}.")]
    mem = [m for m in _lines(folder(out) / MEMORY_LOG)
           if _key(m) == k and m.get("attempt") == x.get("attempt") and m.get("act") != "begin"]
    starts = [b.get("start") for b in begun if _key(b) == k]
    if x.get("start") in starts or [y for y in after if _key(y) == k] or files or mem or k in records:
        return []
    lines.append(append(RUN_NOT_BEGUN, exp=k[0], tid=k[1], attempt=x.get("attempt"), start=x.get("start"),
                        reason="the runner died before the solve was begun: no reading, no end, no file"))
    return [lines[-1]]


def unsettled(begun: list[dict], records: set, lines: list[dict], attempt_id) -> list[tuple]:
    """[(key, attempt number, BEGUN line)] of attempts that ended without a record and have no evidence line."""
    known = {(_key(x), x.get("attempt")) for x in _of(lines, attempt_id, RUN_INTERRUPTION)}
    res = []
    for k, xs in _attempts(begun).items():
        for n, x in enumerate(xs, 1):
            if not (n == len(xs) and k in records) and (k, n) not in known:
                res.append((k, n, x))
    return res


def _ended(lines: list[dict], attempt_id, k: tuple, n: int) -> dict | None:
    return next((x for x in _of(lines, attempt_id, RUN_ENDED) if _key(x) == k and x.get("attempt") == n), None)


def was_opened(out: Path, lines: list[dict], attempt_id) -> bool:
    return bool(_of(lines, attempt_id, RUN_OPENED)) or bool(_lines(folder(out) / OPENED_LOG))


def settle(out: Path, begun: list[dict], records: set, lines: list[dict], attempt_id, append, *,
           planned_gb: dict | None = None) -> list[dict]:
    """Writes one evidence file (never overwritten) and one registry line (``append(kind, **fields)``) for every unsettled attempt. The
    facts are those of the runner's own ``run_ended`` line; without one the runner was gone and nothing is proven."""
    d, done = folder(out), []
    for k, n, line in unsettled(begun, records, lines, attempt_id):
        end = _ended(lines, attempt_id, k, n)
        if end is not None:
            facts, now = {q: end["facts"].get(q) for q in FACTS}, end["now"]
        else:
            facts = {**dict.fromkeys(FACTS), "seen_by_runner": False, "runner_stop": False, "killed": False,
                     "free_log_gb": [x.get("free_gb") for x in _lines(d / MEMORY_LOG)
                                     if _key(x) == k and x.get("attempt") == n and "free_gb" in x][-LOW_LOG_N:],
                     "planned_peak_gb": (planned_gb or {}).get(k[1]), "verdict_was_run": was_opened(out, lines, attempt_id)}
            now = snapshot()
        what, why = cause(line.get("machine") or {}, now, **facts)
        earlier = [(x.get("cause"), x.get("reason")) for x in _of(lines, attempt_id, RUN_INTERRUPTION) if _key(x) == k]
        step, text = next_step(earlier + [(what, why)])
        seen = end is not None
        ev = {"schema": SCHEMA, "of_attempt": attempt_id, "exp": k[0], "tid": k[1], "attempt": n, "start": line.get("start"),
              "begun_at": line.get("time"), "written": _now(), "begun": line.get("machine"), "now": now, **facts,
              "cause": what, "reason": why, "decision": step, "statement": text, "note": INFERENCE_NOTE,
              "sources": [
                  {"source": "/proc/sys/kernel/random/boot_id, /proc/vmstat (oom_kill), /proc/meminfo",
                   "read": "when the solve began (BEGUN.txt), at every reading, and at its end"},
                  {"source": "the G6 runner" if seen else "no witness",
                   "read": "exit signal of the worker, its size and the last readings, logged in the attempt registry (run_ended)"
                   if seen else "runner and worker were gone; the memory file alone proves nothing"},
                  {"source": f"{d.name}/{MEMORY_LOG}", "read": "copy of the readings, for the reader"}],
              "records_opened": "a verdict had been run on this unfinished run" if facts["verdict_was_run"] else
              "no verdict had been run on this unfinished run when the solve ended"}
        name = f"{k[0]}__{k[1]}__attempt{n}.json"
        data = json.dumps(ev, indent=1, sort_keys=True).encode()
        _write(d / name, data, "xb")
        lines.append(append(RUN_INTERRUPTION, exp=k[0], tid=k[1], attempt=n, start=line.get("start"), file=name,
                            evidence_sha256=_sha(data), cause=what, reason=why, decision=step))
        done.append(ev)
    return done


def memory_problems(out: Path, lines: list[dict], attempt_id) -> list[str]:
    """The memory file: there once a solve has ended, its chain unbroken, and equal to every hash logged when a solve ended."""
    anchors = _of(lines, attempt_id, RUN_MEMORY, RUN_ENDED)
    raw, p, h, upto = _raw_lines(folder(out) / MEMORY_LOG), [], hashlib.sha256(), [""]
    if not raw:
        return [f"{MEMORY_LOG} is missing although solves ended"] if anchors else []
    for n, x in enumerate(raw, 1):
        try:
            given = json.loads(x).get("prev_sha256")
        except (ValueError, AttributeError):          # a line cut by a crash: the next line's hash covers it
            given = h.hexdigest()
        if given != h.hexdigest():
            p.append(f"{MEMORY_LOG} line {n}: chain broken (a line before it was changed, added or removed)")
            break
        h.update(x)
        upto.append(h.hexdigest())
    for a in anchors:
        n = a.get("n_lines") or 0
        if n and (n >= len(upto) or upto[n] != a.get("file_sha256")):
            p.append(f"{MEMORY_LOG} differs from the hash logged when {a.get('tid')} ended")
    return p


def problems(out: Path, begun: list[dict], records: set, lines: list[dict], attempt_id, n_starts: int) -> list[str]:
    """Everything that must never lead to a pass: a missing or altered attempt, reading or evidence file, a cause that its own facts
    do not give, a restart without proof or before the evidence, a third attempt."""
    p, d = memory_problems(out, lines, attempt_id), folder(out)
    by, logged = _attempts(begun), _registered_begins(lines, attempt_id)
    for k in sorted(set(by) | set(logged), key=str):
        a, b = [x.get("start") for x in by.get(k, [])], logged.get(k, [])
        if a != b:
            p.append(f"{k}: attempts in BEGUN.txt (starts {a}) differ from the attempt registry (starts {b}): an attempt is missing or "
                     "was altered (if the runner died just before the solve began: g6_exec.py interruption --out DIR --trials FILE)")
    for (k, n, x) in unsettled(begun, records, lines, attempt_id):
        p.append(f"{k} attempt {n} (start {x.get('start')}) ended without a record and has no evidence file: the run cannot be resumed "
                 "or judged. Write it with: g6_exec.py interruption --out DIR --trials FILE")
    ev_by: dict = {}
    for i, x in enumerate(lines):
        if x not in _of([x], attempt_id, RUN_INTERRUPTION):
            continue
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
        if len(xs) > n and not [y for y in _of(lines[i + 1:], attempt_id, RUN_BEGUN) if _key(y) == k]:
            p.append(f"{tag}: the evidence was written after the solve had been started again")
        try:
            data = (d / str(x.get("file"))).read_bytes()
            ev = json.loads(data)
            again = cause(ev["begun"] or {}, ev["now"], **{q: ev[q] for q in FACTS})
        except (OSError, ValueError, KeyError, TypeError) as e:
            p.append(f"{tag}: evidence file {x.get('file')} is missing or unreadable ({type(e).__name__})")
            continue
        if _sha(data) != x.get("evidence_sha256"):
            p.append(f"{tag}: evidence file differs from its SHA-256 in the attempt registry")
        want = {"of_attempt": attempt_id, "exp": k[0], "tid": k[1], "attempt": n, "start": xs[n - 1].get("start"),
                "begun": xs[n - 1].get("machine")}
        p += [f"{tag}: evidence {q} does not match BEGUN.txt or the run" for q, v in want.items() if ev.get(q) != v]
        end = _ended(lines, attempt_id, k, n)
        if (end is None and ev["seen_by_runner"]) or end is not None and (
                {q: end["facts"].get(q) for q in FACTS} != {q: ev[q] for q in FACTS} or end.get("now") != ev["now"]):
            p.append(f"{tag}: the evidence is not what the runner logged when the solve ended")
        if not ev.get("sources"):
            p.append(f"{tag}: the evidence names no source")
        if again != (ev.get("cause"), ev.get("reason")) or again != (x.get("cause"), x.get("reason")):
            p.append(f"{tag}: the stated cause is not what the recorded facts give ({again[0]})")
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


def failed_for_good(lines: list[dict], attempt_id) -> set:
    return {_key(x) for x in _of(lines, attempt_id, RUN_INTERRUPTION) if x.get("decision") != "restart"}


def ended(lines: list[dict], attempt_id, without_record: set) -> bool:
    """No further start can add a record: every solve without a record has failed for good."""
    return bool(without_record) and without_record <= failed_for_good(lines, attempt_id)


def paused_s(lines: list[dict], attempt_id) -> float:
    """Logged pauses of the recorded solves (review C4: not counted against the compute cap)."""
    return sum(float(x.get("paused_s") or 0.0) for x in _of(lines, attempt_id, RUN_MEMORY))


def mark_opened(out: Path, append=None) -> None:
    """A verdict is about to open the records of an unfinished run; evidence written later proves nothing. The mark is a registry line,
    so deleting the file changes nothing (review B3)."""
    if append is not None:
        append(RUN_OPENED, by="g6_exec.run_verdict")
    _append(folder(out) / OPENED_LOG, {"time": _now(), "by": "g6_exec.run_verdict"})


def _longest_gap_s(mem: list[dict]) -> float:
    """Between two neighbouring lines of one attempt."""
    gap = 0.0
    for a, b in zip(mem, mem[1:]):
        if b.get("act") != "begin":
            try:
                gap = max(gap, (datetime.fromisoformat(b["time"]) - datetime.fromisoformat(a["time"])).total_seconds())
            except (KeyError, ValueError, TypeError):
                pass
    return gap


def report(out: Path, begun: list[dict], records: set, lines: list[dict], attempt_id) -> dict:
    """Part of every verdict: each interrupted attempt with time, cause and sources, the pauses, and gaps in the readings."""
    rows = []
    for x in _of(lines, attempt_id, RUN_INTERRUPTION):
        try:
            ev = json.loads((folder(out) / str(x.get("file"))).read_bytes())
        except (OSError, ValueError):
            ev = {}
        rows.append({**{q: x.get(q) for q in ("exp", "tid", "attempt", "start", "cause", "reason", "decision", "file",
                                             "evidence_sha256")}, "begun_at": ev.get("begun_at"), "written": ev.get("written"),
                     "exit_signal": ev.get("exit_signal"), "sources": [s.get("source") for s in ev.get("sources") or []]})
    again = sorted(str(k[1]) for k, xs in _attempts(begun).items() if len(xs) > 1 and k in records)
    mem = _lines(folder(out) / MEMORY_LOG)
    reads = [x for x in mem if "free_gb" in x]
    return {"rule": RULE, "attempts": rows, "records_from_a_restart": again,
            "declared_not_begun": [x.get("tid") for x in _of(lines, attempt_id, RUN_NOT_BEGUN)],
            "pauses": sum(1 for x in mem if x.get("act") == "pause"), "paused_s": round(paused_s(lines, attempt_id), 1),
            "memory_readings": len(reads), "longest_gap_between_readings_s": _longest_gap_s(mem),
            "lowest_free_gb": min((x["free_gb"] for x in reads if x["free_gb"] is not None), default=None), "note": INFERENCE_NOTE,
            "statement": f"{len(rows)} interrupted attempt(s): "
                         + ("; ".join(f"{r['tid']} attempt {r['attempt']}: {r['cause']}, {r['decision']}" for r in rows) or "none")
                         + f". Solves whose record comes from a restart: {again or 'none'}. Whether an interrupted attempt had "
                           f"already failed is unknown. {INFERENCE_NOTE}"}
