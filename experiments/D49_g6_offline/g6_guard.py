"""The guarded separate process for reader, solver and planner of G6's camera route: the caller's side (UNSCORED; PROPOSAL; NOT IN FORCE; 2026-12-24).

Draft v3.1 section 3.4; ``G6_CAMERA_ROUTE_RUNNER_DESIGN.md`` sections 6 and 7; text and limits of this part: ``G6_GUARDED_PROCESS_2026-12-24.md``.

  program = Program(module, files, program_path, packages)       what may run, with the SHA-256 of every file
  run = make_run_guarded(program, Limits(seconds, megabytes))     run(part, inputs) has the form of ``g6_camera_g5.run_guarded``

**Not connected.** ``g6_camera_g5.run_guarded`` still refuses, and nothing here changes a switch. Each call is a new process that knows its input and nothing of the
solve. Whatever goes wrong after the call began, a refused access, a limit, a crash, an error of the program or a reply in another form, raises ``GuardFailed``. That
is a plain ``RuntimeError`` on purpose: for the runner it is an error of our own program, a failing record, and never the machine's fault.

``compile_plan`` is refused here: the compiler needs MuJoCo and a second guard (design only, section 6 of the text).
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
PARTS = {"read_view": (bytes, list), "finish_reading": (list,), "plan_from_reading": (bytes,)}
# what no input may name: it leads to the solve, the list or a file (draft section 3.4: only a random ticket). Wider than exact names, as ``g6_compile.TELLS`` (review L5)
TELLS = re.compile(r"scrambl|seed|draw|trial|stage|recolour|registry|attempt|solution|cubie|plan_?path|run_?(dir|folder|path)|^(r|tid|exp|length|run|out|path|draw)$", re.I)
_PATH = re.compile(r"(^|[\s\"'=(,;])(/[A-Za-z0-9_.-]+(/|$)|\\\\|[A-Za-z]:[\\/]|~[/\\]|\.\.?[\\/])")


class GuardFailed(RuntimeError):
    """The solve has failed. ``kind``: refused / barrier / time / memory / program / reply / input / not_available."""

    def __init__(self, kind: str, text: str):
        super().__init__(f"guarded process: {kind}: {text}")
        self.kind = kind


@dataclass(frozen=True)
class Limits:
    seconds: float                          # of wall time for the whole process, loading included
    megabytes: int                          # largest resident memory, as the kernel counts it (VmHWM)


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
        if kind == "name" and (not isinstance(v, str) or TELLS.search(v)):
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


def _settings(program: Program, part: str, limits: Limits, without: tuple = ()) -> bytes:
    runtime = [(STDLIB, STDLIB), *((d, d) for d in LIBRARIES if os.path.isdir(d)), *((p, f"/site/{Path(p).name}") for p in program.packages)]
    names = [Path(p).name for p in program.packages if not p.endswith(".libs")]
    preload = [*STANDARD, *(m for n in names for m in WITH_PACKAGE.get(n, (n,))), *program.preload]
    return json.dumps({"files": {k: list(v) for k, v in program.files.items()}, "runtime": runtime, "python_path": [STDLIB, f"{STDLIB}/lib-dynload", "/site"], "preload": preload,
                       "program_path": list(program.program_path), "module": program.module, "part": part, "seconds": int(limits.seconds) + 1, "megabytes": int(limits.megabytes),
                       "text_line_ends": program.text_line_ends, "checks": "checks" not in without, "filter": "filter" not in without}).encode()


@dataclass
class Answer:
    reply: dict
    seconds: float
    peak_mb: float


def call(part: str, inputs: list, program: Program, limits: Limits, *, _without: tuple = ()) -> Answer:
    """One guarded call. ``_without``: "checks" switches the Python checks inside off, "filter" the filter for system calls; only for the tests that show what each layer
    does alone. Every failure is a ``GuardFailed``."""
    if part == "compile_plan":
        raise GuardFailed("not_available", "the compiler needs MuJoCo and a guarded process of its own, which is not built")
    probs = input_problems(part, inputs)
    if probs:
        raise GuardFailed("input", "; ".join(sorted(set(probs))[:3]))
    p, t0 = None, time.monotonic()
    try:
        settings, todo = _frame(_settings(program, part, limits, _without)), b"".join(map(_frame, _pack(inputs)))
        if len(todo) > MAX_INPUT:
            raise GuardFailed("input", "too large")
        p = subprocess.Popen([PYTHON, "-S", "-s", "-P", "-B", str(CHILD)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={}, cwd="/", close_fds=True,
                             start_new_session=True, bufsize=0)
        return _talk(p, part, settings, todo, limits, t0)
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


def _talk(p, part: str, settings: bytes, inputs: bytes, limits: Limits, t0: float) -> Answer:
    """The input is sent only after the child has said that its barriers are up and the program is loaded (review M2)."""
    def in_time():
        if time.monotonic() - t0 > limits.seconds:
            raise GuardFailed("time", f"more than {limits.seconds:g} s")
    out, err, peak, whole, ready, todo = bytearray(), bytearray(), 0.0, None, False, memoryview(settings)
    sel = selectors.DefaultSelector()
    for f, what in ((p.stdin, selectors.EVENT_WRITE), (p.stdout, selectors.EVENT_READ), (p.stderr, selectors.EVENT_READ)):
        os.set_blocking(f.fileno(), False)
        sel.register(f, what)
    writing, open_ = True, {p.stdout, p.stderr}
    while open_:
        in_time()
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
        peak = max(peak, now or 0.0)
        if peak > limits.megabytes:
            raise GuardFailed("memory", f"more than {limits.megabytes} MB")
        if not ready and len(out) >= len(READY):
            if out[:len(READY)] != READY or writing:
                raise GuardFailed("reply", "words before the reply")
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
    seconds = time.monotonic() - t0
    word = _words(bytes(err))
    if p.returncode:
        if p.returncode < 0:
            n = -p.returncode
            name = signal.Signals(n).name if n in signal.valid_signals() else str(n)
            raise GuardFailed("barrier", {"SIGSYS": "SIGSYS: a system call, a memory request or machine code that is not allowed", "SIGSEGV": "SIGSEGV: memory that is not there; also the clock and the time instruction end so",
                                          "SIGKILL": "SIGKILL: ended from outside, or processor time used up"}.get(name, name))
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
    return Answer(reply, seconds, peak)


def make_run_guarded(program: Program, limits: Limits, log=lambda part, answer: None):
    """``run_guarded(part, inputs)`` in the form of ``g6_camera_g5``."""
    def run_guarded(part: str, inputs: list) -> dict:
        a = call(part, list(inputs), program, limits)
        log(part, a)
        return a.reply
    run_guarded.barriers_missing = barriers_missing          # ``g6_camera_g5.missing`` asks before every start
    return run_guarded


def barriers_missing() -> list[str]:
    """Empty if this machine gives every barrier; asked before a start, so that no solve is begun without them."""
    try:
        call("finish_reading", [[{"probe": 1}]], Program("g6_guard_probe", {"g6_guard_probe.py": (str(CHILD.with_name("g6_guard_probe.py")), sha256(CHILD.with_name("g6_guard_probe.py")))}), Limits(20, 200))
    except GuardFailed as e:
        return [str(e)]
    return []
