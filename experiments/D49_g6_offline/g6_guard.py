"""The guarded separate process for reader, solver and planner of G6's camera route: the caller's side (UNSCORED; PROPOSAL; NOT IN FORCE; 2026-12-24).

Draft v3.1 section 3.4; ``G6_CAMERA_ROUTE_RUNNER_DESIGN.md`` sections 6 and 7; text and limits of this part: ``G6_GUARDED_PROCESS_2026-12-24.md``.

  program = Program(module, files, program_path, packages)       what may run, with the SHA-256 of every file
  run = make_run_guarded(program, Limits(seconds, megabytes))     run(part, inputs) has the form of ``g6_camera_g5.run_guarded``

**Not connected.** ``g6_camera_g5.run_guarded`` still refuses, and nothing here changes a switch. Each call is a new process that knows its input and nothing of the
solve. Whatever goes wrong after the call began, a refused access, a limit, a crash, an error of the program or a reply in another form, raises ``GuardFailed``. That
is a plain ``RuntimeError`` on purpose: for the runner it is an error of our own program, a failing record, and never the machine's fault.

``compile_plan`` needs a program with ``disk=True`` (two phases: G6_COMPILER_GUARD_2026-12-24.md). Built with a stand-in; the real compiler has never been started in it.
Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import selectors
import signal
import struct
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

CHILD = Path(__file__).resolve().parent / "g6_guard_child.py"
# the guard's own files, compared before every use (review W3); a test compares the values with the files
CHILD_SHA256 = "5c711c0d79556bc7df6eb87ac6435f2b135b50cdf371ce6155a41785cb509da3"
PROBE_SHA256 = "a3933906b7771dde2723277d1c0e305296d3be920b9b6913c0bd429b4f354182"
MADE_UP = CHILD.parent / "results/guard_made_up_readings_2026-12-24.json"      # pinned; tried before a start (review W1)
TRIAL_TURNS = 4
READING_SCHEMA = "g6-start-reading-v1"                                    # of ``g6_camera_run``
PYTHON = "/usr/bin/python3.12"
STDLIB, LIBRARIES = "/usr/lib/python3.12", ("/usr/lib/x86_64-linux-gnu", "/usr/lib64")
MAX_INPUT, MAX_REPLY = 64 << 20, 16 << 20
READY = b"\0ready\0\0"
# Loaded before the barriers go up, because afterwards there are no files. A program that needs another library module names it in ``Program.preload``; one that is
# not there, or not named, ends the process: there is no "without it" (review M5).
STANDARD = ("__future__", "abc", "argparse", "array", "ast", "base64", "bisect", "collections.abc", "contextlib", "copy", "csv", "dataclasses", "datetime", "decimal", "enum", "fractions", "functools", "gc",
            "heapq", "inspect", "itertools", "locale", "logging", "math", "numbers", "operator", "pathlib", "pickle", "pprint", "re", "statistics", "string", "textwrap", "threading",
            "traceback", "types", "typing", "unicodedata", "warnings", "weakref", "zlib", "encodings.ascii", "encodings.latin_1", "encodings.utf_8", "encodings.utf_16", "encodings.idna")
WITH_PACKAGE = {"numpy": ("numpy", "numpy.fft", "numpy.lib.stride_tricks", "numpy.linalg", "numpy.ma", "numpy.polynomial", "numpy.random"),
                "scipy": ("scipy", "scipy.interpolate", "scipy.ndimage", "scipy.optimize", "scipy.spatial", "scipy.spatial.transform", "scipy.special", "scipy.stats")}
POLL_S = 0.02
HALT_S = 1.0                            # the caller looks every POLL_S; a longer gap means that it stood still (halted by the runner when memory is short)
PARTS = {"read_view": (bytes, list), "finish_reading": (list,), "plan_from_reading": (bytes,), "compile_plan": (bytes,), "loaded": ()}      # "loaded": asks only whether the program can be loaded
# what no input may name: it leads to the solve, the list or a file (draft section 3.4: only a random ticket). Wider than exact names, as ``g6_compile.TELLS`` (review L5)
TELLS = re.compile(r"scrambl|seed|draw|trial|stage|recolour|registry|attempt|solution|cubie|plan_?path|run_?(dir|folder|path)|^(r|tid|exp|length|run|out|path|draw)$", re.I)
_PATH = re.compile(r"(^|[\s\"'=(,;])(/[A-Za-z0-9_.-]+(/|$)|\\\\|[A-Za-z]:[\\/]|~[/\\]|\.\.?[\\/])")


class GuardFailed(RuntimeError):
    """The solve has failed. ``kind``: refused / barrier / time / memory / program / reply / input / not_available."""

    def __init__(self, kind: str, text: str, said: str = ""):
        super().__init__(f"guarded process: {kind}: {text}")
        self.kind, self.said = kind, said                   # ``said``: what the process wrote on its error output before a signal ended it. Not in the text, so in no record: it may name a private file


@dataclass(frozen=True)
class Limits:
    seconds: float                          # for the whole process, loading included: wall time without halts of the caller, and in any case processor time
    megabytes: int                          # largest resident memory, as the kernel counts it (VmHWM)


@dataclass(frozen=True)
class Pause:
    """When memory gets short, the caller halts the guarded process and lets it go on later. Halting frees nothing; it only stops the process from taking more. Off unless given."""
    below_mb: int                           # halted below this much available memory
    again_mb: int                           # goes on from here
    stop_mb: int                            # ended below this
    longest_s: float                        # ended after so much halted time in all


@dataclass(frozen=True)
class Program:
    """``files``: {name inside the guard: (path here, SHA-256)}; nothing else of the project exists inside. ``program_path``: the folders inside that Python searches.
    ``packages``: folders of the Python installation beside the standard library, for example numpy; the modules in WITH_PACKAGE are loaded with them. ``module`` has ``prepare() -> {part: function}``."""
    module: str
    files: dict
    program_path: tuple = ("",)
    packages: tuple = ()
    preload: tuple = ()                     # library modules beyond STANDARD and WITH_PACKAGE
    text_line_ends: bool = True             # hashes with line ends as LF, as everywhere in G6
    disk: bool = False                      # the files are really there while the program loads, read-only: the compiler (G6_COMPILER_GUARD_2026-12-24.md)


def sha256(p: Path, text: bool = True) -> str:
    b = Path(p).read_bytes()
    return hashlib.sha256(b.replace(b"\r\n", b"\n") if text else b).hexdigest()


def pinned(names, root: Path) -> dict:
    """{name: (path, SHA-256 now)}: for tests. A real start takes the hashes from the pinned list, not from the files."""
    return {n: (str(Path(root) / n), sha256(Path(root) / n)) for n in names}


def package_folders(*names: str) -> tuple:
    """Folders of installed packages and of the libraries they bring along (``numpy``, ``numpy.libs``)."""
    import importlib.util
    out = []
    for n in names:
        home = Path(importlib.util.find_spec(n).origin).resolve().parent
        out += [str(d) for d in (home, home.parent / f"{n}.libs") if d.is_dir()]
    return tuple(out)


# ---- input and reply -------------------------------------------------------------------------------------------------------------------------
def _walk(x):
    if isinstance(x, dict):
        for k, v in x.items():
            yield "name", k
            yield from _walk(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _walk(v)
    else:
        yield "value", x


def input_problems(part: str, inputs: list) -> list[str]:
    """The form of the input, and nothing in it that names the solve. This is a check, and only of names and paths: that the values do not hold the scramble is searched by
    ``g6_camera_start.leaks`` before."""
    want = PARTS.get(part)
    if want is None or not isinstance(inputs, list) or len(inputs) != len(want) or not all(isinstance(x, t) for x, t in zip(inputs, want)):
        return [f"{part} with this input is not known"]
    if part == "read_view" and not (inputs[1] and all(isinstance(p, bytes) for p in inputs[1])):
        return ["pictures must be bytes"]
    out, texts = [], []
    for x in inputs[:1]:
        try:
            texts.append(json.loads(x) if isinstance(x, bytes) else json.loads(json.dumps(x, allow_nan=False)))
        except (ValueError, TypeError, RecursionError):
            return ["the input is not JSON"]
    for kind, v in _walk(texts):
        if kind == "name" and (not isinstance(v, str) or TELLS.search(v) and not (part == "compile_plan" and v in ("solution", "length"))):      # a planning result holds the solver's own
            out.append(f"the input names {v!r}")
        if isinstance(v, str) and _PATH.search(v):
            out.append("the input holds a path")
    return out


def _pack(inputs: list) -> list[bytes]:
    blobs: list[bytes] = []

    def out(x):
        if isinstance(x, bytes):
            blobs.append(x)
            return {"$bytes": len(blobs) - 1}
        return {k: out(v) for k, v in x.items()} if isinstance(x, dict) else [out(v) for v in x] if isinstance(x, (list, tuple)) else x
    tree = out(inputs)
    return [json.dumps({"inputs": tree, "blobs": len(blobs)}).encode(), *blobs]


def _once(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("a name twice")
    return d


def _no(x):
    raise ValueError(x)


def reply_problems(part: str, r) -> list[str]:
    """The reply has the form that ``g6_camera_run`` reads, and nothing more where the form is closed."""
    if not isinstance(r, dict):
        return ["no object"]
    if part == "read_view":
        ok = set(r) == {"known", "raw"} and isinstance(r["known"], bool)
    elif part == "finish_reading":
        ok = set(r) == {"fields", "raw"} and isinstance(r["fields"], dict)
    elif part == "loaded":
        ok = r.get("loaded") is True
    elif part == "compile_plan":
        ok = isinstance(r.get("meta"), dict) and isinstance(r["meta"].get("moves"), str) and isinstance(r.get("ops"), list) and "fail" in r \
            and (r.get("g6") or {}).get("status") != "COMPILED"                # that word is given outside only (``g6_compile.checked_outside``)
    else:
        s, p = r.get("solver"), r.get("plan")
        ok = r.get("action") in ("PLAN", "SAFE_STOP") and isinstance(r.get("reason"), str) and isinstance(s, dict) and "solution" in s and (s["solution"] is None or isinstance(s["solution"], str)) \
            and "plan" in r and (isinstance(p, dict) and s["solution"] is not None if r["action"] == "PLAN" else p is None)
    return [] if ok else [f"not the form of {part}"]


# ---- the process -------------------------------------------------------------------------------------------------------------------------------
def _frame(b: bytes) -> bytes:
    return struct.pack(">Q", len(b)) + b


def _peak_mb(pid: int) -> float | None:
    """The kernel's own high-water mark of the resident memory."""
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmHWM:"):
                return int(line.split()[1]) / 1024
    except OSError:
        pass
    return None


def _processor_s(pid: int) -> float:
    try:
        f = Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()
        return (int(f[11]) + int(f[12])) / os.sysconf("SC_CLK_TCK")
    except (OSError, IndexError, ValueError):
        return 0.0


class _Clock:
    """Time used, without the halts of the caller (review W4). The program inside runs on during such a halt; what it uses then is counted as processor time."""

    def __init__(self):
        self.begin = self.last = time.monotonic()
        self.halted = 0.0

    def used(self) -> float:
        now = time.monotonic()
        if now - self.last >= HALT_S:
            self.halted += now - self.last
        self.last = now
        return now - self.begin - self.halted


def _available_mb() -> int | None:
    try:
        return int(re.search(r"^MemAvailable:\s*([0-9]+)", Path("/proc/meminfo").read_text(), re.M).group(1)) // 1024
    except (OSError, AttributeError):
        return None


class _Halt:
    """Looks at the memory once a second. It halts the process only after "ready" (some seconds after the start): before, the process may not yet have asked the kernel to end it together with its caller, and a
    process that was halted then would stay behind for good if the caller died (found by a test; P-229). From "ready" on a halted process ends with its caller and at the caller's word: both are SIGKILL."""

    def __init__(self, pause: Pause | None, pid: int, clock: _Clock):
        self.pause, self.pid, self.clock = pause, pid, clock
        self.on, self.times, self.seconds, self.at, self.next = False, 0, 0.0, time.monotonic(), 0.0

    def look(self, ready: bool) -> None:
        if self.pause is None:
            return
        now, gone = time.monotonic(), time.monotonic() - self.at
        self.at = now
        if self.on and gone < HALT_S:                                          # a longer gap is a halt of the caller; the clock leaves that out itself
            self.clock.halted += gone
            self.seconds += gone
        if self.on and self.seconds > self.pause.longest_s:
            raise GuardFailed("memory", f"halted for more than {self.pause.longest_s:g} s because memory was short")
        if now < self.next:
            return
        self.next, mb = now + 1.0, _available_mb()
        if mb is None:
            return
        if mb < self.pause.stop_mb:
            raise GuardFailed("memory", f"only {mb} MB were left on the machine")
        if not self.on and ready and mb < self.pause.below_mb:
            os.kill(self.pid, signal.SIGSTOP)
            self.on, self.times = True, self.times + 1
        elif self.on and mb >= self.pause.again_mb:
            os.kill(self.pid, signal.SIGCONT)
            self.on = False


def _settings(program: Program, part: str, limits: Limits, without: tuple = ()) -> bytes:
    runtime = [(STDLIB, STDLIB), *((d, d) for d in LIBRARIES if os.path.isdir(d)), *((p, f"/site/{Path(p).name}") for p in program.packages)]
    names = [Path(p).name for p in program.packages if not p.endswith(".libs")]
    preload = [*STANDARD, *(m for n in names for m in WITH_PACKAGE.get(n, (n,))), *program.preload]
    return json.dumps({"files": {k: list(v) for k, v in program.files.items()}, "runtime": runtime, "python_path": [STDLIB, f"{STDLIB}/lib-dynload", "/site"], "preload": preload,
                       "program_path": list(program.program_path), "module": program.module, "part": part, "seconds": int(limits.seconds) + 1, "megabytes": int(limits.megabytes),
                       "text_line_ends": program.text_line_ends, "disk": program.disk, "checks": "checks" not in without, "filter": "filter" not in without}).encode()


@dataclass
class Answer:
    reply: dict
    seconds: float
    peak_mb: float
    halted: float = 0.0                     # seconds in which the caller stood still, or halted the process (``Pause``); not in ``seconds``
    pauses: int = 0                         # how often the process was halted because memory was short


def call(part: str, inputs: list, program: Program, limits: Limits, *, pause: Pause | None = None, tell=None, _without: tuple = ()) -> Answer:
    """One guarded call. ``pause``: halt the process when memory is short. ``tell(seconds used, peak MB, halted now)`` is called about once a minute. ``_without``: "checks" switches the Python checks inside off, "filter" the filter for system calls; only for the tests that show what each layer
    does alone. Every failure is a ``GuardFailed``."""
    if part == "compile_plan" and not (isinstance(program, Program) and program.disk):
        raise GuardFailed("not_available", "the compiler needs MuJoCo and a guarded process of its own, which is not connected")
    probs = input_problems(part, inputs)
    if probs:
        raise GuardFailed("input", "; ".join(sorted(set(probs))[:3]))
    p, clock = None, _Clock()
    try:
        if sha256(CHILD) != CHILD_SHA256:
            raise GuardFailed("refused", "the guard's own inside is not the pinned file")
        settings, todo = _frame(_settings(program, part, limits, _without)), b"".join(map(_frame, _pack(inputs)))
        if len(todo) > MAX_INPUT:
            raise GuardFailed("input", "too large")
        p = subprocess.Popen([PYTHON, "-S", "-s", "-P", "-B", str(CHILD)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={}, cwd="/", close_fds=True,
                             start_new_session=True, bufsize=0)
        return _talk(p, part, settings, todo, limits, clock, program.disk and "filter" not in _without, _Halt(pause, p.pid, clock), tell)
    except GuardFailed:
        raise
    except Exception as e:  # noqa: BLE001  (OSError, MemoryError, ValueError: none of them may look like an interruption or go up as something else; review L4)
        raise GuardFailed("program" if p else "not_available", f"{type(e).__name__} on the caller's side") from None
    finally:
        if p is not None:
            if p.poll() is None:
                p.kill()
            p.wait()
            for f in (p.stdin, p.stdout, p.stderr):
                f.close()


def _words(err: bytes) -> dict:
    """The first line on standard error in the child's own form; anything else there is not looked at."""
    for line in err.splitlines():
        try:
            x = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if isinstance(x, dict) and len(x) == 1:
            return x
    return {}


CALL_NAMES = {0: "read", 1: "write", 2: "open", 4: "stat", 5: "fstat", 9: "mmap", 10: "mprotect", 12: "brk", 16: "ioctl", 20: "writev", 25: "mremap", 35: "nanosleep", 39: "getpid", 41: "socket", 56: "clone",
              57: "fork", 59: "execve", 62: "kill", 63: "uname", 72: "fcntl", 83: "mkdir", 87: "unlink", 89: "readlink", 97: "getrlimit", 98: "getrusage", 99: "sysinfo", 102: "getuid", 110: "getppid", 137: "statfs",
              157: "prctl", 186: "gettid", 200: "tkill", 203: "sched_setaffinity", 217: "getdents64", 218: "set_tid_address", 230: "clock_nanosleep", 234: "tgkill", 257: "openat", 262: "newfstatat", 273: "set_robust_list",
              290: "eventfd2", 302: "prlimit64", 318: "getrandom", 319: "memfd_create", 332: "statx", 334: "rseq", 435: "clone3"}


def forbidden_call(since: float) -> str:
    """Which call ended the process, from the kernel's own log; nothing inside the guard is changed for it. ``since``: when the call began (time of day). The number of the process does not help: inside WSL it
    is another one than in the log. If more than one process was ended so in this time, all calls are named; if the log does not say, that is said."""
    for _ in range(6):                                                         # the line may come a moment later
        try:
            log = subprocess.run(["/usr/bin/dmesg"], capture_output=True, text=True, errors="replace", timeout=5, env={}).stdout[-400_000:]
        except (OSError, subprocess.SubprocessError):
            break
        found = {(pid, int(n)) for t, pid, n in re.findall(r"\btype=1326 audit\(([0-9.]+):[0-9]+\):.*?\bpid=([0-9]+) .*?\bsig=31 .*?\bsyscall=([0-9]+)", log) if float(t) >= since - 0.01}
        if found:
            names = sorted({f"call {n} ({CALL_NAMES.get(n, 'no name here')})" for _, n in found})
            itself = "; a program that ends itself, for example with abort(), ends with this call" if {n for _, n in found} & {39, 186, 200, 234} else ""
            return ", ".join(names) + itself + (" (more than one process was ended in this time)" if len(found) > 1 else "")
        time.sleep(0.05)
    return "the kernel's log does not say which"


def _said(err: bytes) -> str:
    """The first lines on standard error that are not the child's own form."""
    lines = [x.strip() for x in err.decode("utf-8", "replace").splitlines() if x.strip() and not x.startswith("{")]
    return "\n".join(lines[:5])[:600]


def _filters(pid: int) -> int:
    """How many filters for system calls the kernel holds for this process."""
    try:
        return int(re.search(r"^Seccomp_filters:\s*([0-9]+)", Path(f"/proc/{pid}/status").read_text(), re.M).group(1))
    except (OSError, AttributeError):
        return 0


def _talk(p, part: str, settings: bytes, inputs: bytes, limits: Limits, clock: _Clock, two_phases: bool = False, halt: _Halt | None = None, tell=None) -> Answer:
    """The input is sent only after the child has said that its barriers are up and the program is loaded (review M2)."""
    def in_time():
        if clock.used() > limits.seconds:
            raise GuardFailed("time", f"more than {limits.seconds:g} s")
    since = time.time()
    out, err, peak, whole, ready, todo = bytearray(), bytearray(), 0.0, None, False, memoryview(settings)
    sel = selectors.DefaultSelector()
    for f, what in ((p.stdin, selectors.EVENT_WRITE), (p.stdout, selectors.EVENT_READ), (p.stderr, selectors.EVENT_READ)):
        os.set_blocking(f.fileno(), False)
        sel.register(f, what)
    writing, open_ = True, {p.stdout, p.stderr}
    halt, minute = halt or _Halt(None, p.pid, clock), 1
    while open_:
        in_time()
        halt.look(ready)
        if tell is not None and clock.used() + halt.seconds >= 60 * minute:
            minute += 1
            tell(clock.used(), peak, halt.on)
        for key, _ in sel.select(POLL_S):
            f = key.fileobj
            if f is p.stdin:
                try:
                    todo = todo[os.write(f.fileno(), todo[:1 << 16]):]
                except BrokenPipeError:
                    todo = todo[:0]
                if not todo:
                    sel.unregister(f)                                  # stays open: closing it is the sign to end
                    writing = False
                continue
            b = os.read(f.fileno(), 1 << 16)
            if not b:
                sel.unregister(f)
                open_.discard(f)
            elif f is p.stdout:
                out += b
            else:
                err += b[:4096 - len(err)]
        now = _peak_mb(p.pid)
        if _processor_s(p.pid) > limits.seconds:
            raise GuardFailed("time", f"more than {limits.seconds:g} s of processor time")
        peak = max(peak, now or 0.0)
        if peak > limits.megabytes:
            raise GuardFailed("memory", f"more than {limits.megabytes} MB")
        if not ready and len(out) >= len(READY):
            if out[:len(READY)] != READY or writing:
                raise GuardFailed("reply", "words before the reply")
            if two_phases and _filters(p.pid) != 2:                    # loading, working: looked at from outside, before the input is sent
                raise GuardFailed("barrier", "the filter that closes the files is not on")
            del out[:len(READY)]
            ready, writing, todo = True, True, memoryview(inputs)
            sel.register(p.stdin, selectors.EVENT_WRITE)
        if ready and whole is None and len(out) >= 8:
            whole = 40 + struct.unpack(">Q", out[:8])[0]
        if len(out) > MAX_REPLY or (whole or 0) > MAX_REPLY:
            raise GuardFailed("reply", "too large")
        if whole is not None and len(out) >= whole and not p.stdin.closed:
            if now is None:
                raise GuardFailed("program", "the process ended before its memory could be measured")
            if writing:
                raise GuardFailed("reply", "a reply before the input was read")
            p.stdin.close()
    while p.poll() is None:                                            # a reply counts only if the process has ended in time as well (review L3)
        in_time()
        time.sleep(POLL_S)
    seconds = clock.used()
    word = _words(bytes(err))
    if p.returncode:
        if p.returncode < 0:
            n = -p.returncode
            name = signal.Signals(n).name if n in signal.valid_signals() else str(n)
            raise GuardFailed("barrier", {"SIGSYS": "SIGSYS: a system call, a memory request or machine code that is not allowed" + (f": {forbidden_call(since)}" if n == signal.SIGSYS else ""), "SIGSEGV": "SIGSEGV: memory that is not there; also the clock and the time instruction end so",
                                          "SIGKILL": "SIGKILL: ended from outside, or processor time used up"}.get(name, name), _said(bytes(err)))
        kind = next(iter(word), "failed")
        raise GuardFailed({"refused": "refused", "no_barrier": "not_available"}.get(kind, "program"), str(word.get(kind, f"ended with code {p.returncode}")))
    if not ready or whole is None or len(out) != whole or hashlib.sha256(out[40:]).digest() != out[8:40]:
        raise GuardFailed("reply", "not one reply in the fixed frame")
    try:
        reply = json.loads(bytes(out[40:]), object_pairs_hook=_once, parse_constant=_no)
    except (ValueError, RecursionError):
        raise GuardFailed("reply", "not JSON") from None
    probs = reply_problems(part, reply)
    if probs:
        raise GuardFailed("reply", probs[0])
    return Answer(reply, seconds, peak, clock.halted, halt.times)


class RunGuarded:
    """``run_guarded(part, inputs)`` in the form of ``g6_camera_g5``. Nothing else is taken for the guard there (review W2)."""

    def __init__(self, program: Program, limits: Limits, log, reading, pictures, compiler: tuple | None = None):
        self.program, self.limits, self.log, self.reading, self.pictures, self.compiler = program, limits, log, reading, pictures, compiler

    def __call__(self, part: str, inputs: list) -> dict:
        program, limits = self.compiler if part == "compile_plan" and self.compiler else (self.program, self.limits)
        a = call(part, list(inputs), program, limits)
        self.log(part, a)
        return a.reply if part != "compile_plan" else self._checked(a.reply, inputs[0])

    @staticmethod
    def _checked(plan: dict, raw: bytes) -> dict:
        """The only way in which a compiled plan leaves the guard: through the static gate, with the word COMPILED or with its fault (review 27331c66, W1)."""
        try:
            import g6_compile
            return g6_compile.checked_outside(plan, raw)
        except Exception as e:  # noqa: BLE001  (a check that cannot be made is a failure of our own program, like every other failure here)
            raise GuardFailed("reply", f"the check of the compiled plan: {type(e).__name__}: {e}"[:400]) from None

    def start_problems(self, reader: bool, compiler: bool = False) -> list[str]:
        """Asked before every start (review W1): the barriers, and then the real program once, with the limits of a solve, on something made up. ``reader``: G5 has delivered it;
        then made-up pictures are needed, before that a made-up reading is enough. ``compiler``: the compiler is connected; then it must load in its own guarded process (review 27331c66, W2)."""
        if not isinstance(self.program, Program):
            return ["there is no program for the guarded process"]
        p = barriers_missing()
        if p:
            return p
        if reader and self.pictures is None:
            return ["no made-up pictures to try the reader with"]
        if compiler and self.compiler is None:
            return ["there is no program for the compiler's guarded process"]
        try:
            if compiler:
                call("loaded", [], *self.compiler)
            for what, reading, want in self._readings(reader):
                r = call("plan_from_reading", [reading], self.program, self.limits).reply
                if r["action"] != "PLAN":
                    p.append(f"trial with {what}: no plan ({r['reason'][:80]})")
                elif want is not None and hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != want:
                    p.append(f"trial with {what}: another plan than outside the guard")
        except GuardFailed as e:
            p.append(f"trial before the start: {e}")
        except Exception as e:  # noqa: BLE001  (a start is refused, whatever is wrong here)
            p.append(f"trial before the start: {type(e).__name__}")
        return p

    def _readings(self, reader: bool):
        """(what, bytes of a reading, SHA-256 of the reply outside the guard or None)"""
        yield ("a made-up reading", *(self.reading or made_up_reading()))
        if reader:
            request, pictures = self.pictures
            view = call("read_view", [request, list(pictures)], self.program, self.limits).reply
            if not view["known"]:
                raise GuardFailed("reply", "the reader does not know the made-up pictures")
            r = call("finish_reading", [[view]], self.program, self.limits).reply
            d = {"schema": READING_SCHEMA, "pictures": [hashlib.sha256(x).hexdigest() for x in pictures], "fields": r["fields"], "raw": r["raw"]}
            yield "made-up pictures", (json.dumps(d, sort_keys=True, separators=(",", ":")) + "\n").encode(), None


def made_up_reading() -> tuple[bytes, str]:
    r = next(x for x in json.loads(MADE_UP.read_text(encoding="utf-8"))["readings"] if x["turns"] == TRIAL_TURNS)
    return r["record"].encode(), r["reply_outside_sha256"]


def make_run_guarded(program: Program, limits: Limits, log=lambda part, answer: None, *, reading: tuple | None = None, pictures: tuple | None = None, compiler: tuple | None = None) -> RunGuarded:
    """``reading`` = (bytes, SHA-256 of the reply or None) and ``pictures`` = (request, [bytes]): what is tried before a start; without ``reading`` the pinned made-up one.
    ``compiler`` = (Program with ``disk=True``, Limits): the compiler has a process, files and limits of its own."""
    return RunGuarded(program, limits, log, reading, pictures, compiler)


def barriers_missing() -> list[str]:
    """Empty if this machine gives every barrier; asked before a start, so that no solve is begun without them."""
    try:
        call("finish_reading", [[{"probe": 1}]], Program("g6_guard_probe", {"g6_guard_probe.py": (str(Path(__file__).with_name("g6_guard_probe.py")), PROBE_SHA256)}), Limits(20, 200))
    except GuardFailed as e:
        return [str(e)]
    return []
