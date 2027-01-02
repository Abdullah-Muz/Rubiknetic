"""Reader, solver and planner of a G5 tour in a process that cannot open the hidden turns (runtime side; PROPOSAL; DEVELOPMENT; UNSCORED; 2027-01-01). No MuJoCo.

Plan v3 section 7.1; D63 duty 9: what a broken tour leaves holds the whole first part, like the file with the hidden turns, and the same tour may be flown again.

  call("module:function", request, hidden=[folders], paths=[folders for imports], files=[data files], seconds=...) -> bytes        the function gets the bytes and gives bytes

The process may read: the Python installation, ``src/rubiknetic``, program files (``.py``) of this folder and of ``paths``, and ``files``. **Nothing else**, and nothing under ``hidden``, whatever else would allow it. It may not
write, start a process or open a connection. A refused access is counted even if the function swallows the error: then ``Opened`` is raised here and no answer is believed. The environment is emptied.

Limits, as in ``plan_worker.py`` (``FACT``): the guard sees Python's own accesses only, not a C library that opens files itself, and does not hide that a file exists, **nor its size and time** (``os.stat`` tells Python nothing that could be refused; the size of a plan file differs from scramble to scramble).
It is a guard against mistakes, not against hostile code.
"""
from __future__ import annotations

import ctypes
import json
import os
import signal
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
REFUSED = 5
EVENTS = ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty", "socket.connect", "socket.bind", "os.link", "os.symlink", "os.rename", "os.remove", "os.rmdir",
          "os.mkdir", "shutil.", "urllib.", "ftplib.", "http.",
          "os.truncate", "os.chmod", "os.chown", "os.utime", "os.setxattr", "os.removexattr", "os.kill", "signal.pthread_kill", "socket.send", "socket.get", "sqlite3.connect")      # review of 2027-01-01: these got through
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC


class Opened(RuntimeError):
    """Reader, solver or planner tried to open what they may not."""


def _in(path: str, root: str) -> bool:
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


class Guard:
    def __init__(self, hidden: list[str], paths: list[str], files: list[str]):
        real = os.path.realpath
        self.hidden, self.code, self.files = [real(p) for p in hidden], [HERE, *map(real, paths)], {real(f) for f in files}
        self.roots = [real(p) for p in {sys.prefix, sys.base_prefix, sys.exec_prefix, os.path.dirname(os.__file__)}] + [os.path.join(REPO, "src", "rubiknetic")]
        self.folders = {*self.code, *map(os.path.dirname, self.files), os.path.join(REPO, "src")}            # Python lists them to import
        self.refused: list[str] = []
        self.on = True

    def _refuse(self, what: str):
        self.refused.append(what)
        raise PermissionError(f"sealed process: {what}")

    def may_read(self, p: str) -> bool:
        if any(_in(p, h) for h in self.hidden):
            return False
        return p in self.files or any(_in(p, r) for r in self.roots) or (p.endswith(".py") and os.path.dirname(p) in self.code) or p in ("/dev/null", "/dev/urandom")

    def hook(self, event: str, args) -> None:
        if not self.on:
            return
        if event == "open":
            path, mode, flags = args
            if not isinstance(path, (str, bytes, os.PathLike)):
                return                                       # an already open file descriptor
            p = os.path.realpath(os.fsdecode(path))
            if (isinstance(mode, str) and set(mode) & set("wax+")) or (isinstance(flags, int) and flags & WRITE_FLAGS):
                self._refuse(f"write {p}")
            if p.endswith(".pyc") and not any(_in(p, h) for h in self.hidden) and (_in(p, REPO) or any(_in(p, c) for c in self.code)):
                raise PermissionError("stored bytecode of our programs is not used")                         # not counted: Python asks for it by itself
            if not self.may_read(p):
                self._refuse(f"read {p}")
        elif event in ("os.listdir", "os.scandir"):
            p = os.path.realpath(os.fsdecode(args[0] if args[0] is not None else "."))
            if any(_in(p, h) for h in self.hidden) or (p not in self.folders and not any(_in(p, r) for r in self.roots)):
                self._refuse(f"list {p}")
        elif any(event.startswith(e) for e in EVENTS):
            self._refuse(f"event {event}")


def call(what: str, request: bytes, *, hidden, paths=(), files=(), seconds: float | None = None) -> bytes:
    """Raises ``Opened``, or RuntimeError if the function failed or was still at work after ``seconds`` (then its process is ended)."""
    job = json.dumps({"call": what, "hidden": [str(h) for h in hidden], "paths": [str(p) for p in paths], "files": [str(f) for f in files]}).encode()
    env = {k: os.environ[k] for k in ("PATH", "LANG") if k in os.environ} | {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONHASHSEED": "0"}
    try:
        r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "sealed.py")], input=job + b"\n" + request, capture_output=True, env=env, cwd="/", timeout=seconds)
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"reader and planner were not ready after {seconds:g} s") from e
    said = r.stderr.decode(errors="replace").strip()[-400:]
    if r.returncode == REFUSED:
        raise Opened(said)
    if r.returncode:
        raise RuntimeError(f"reader and planner failed with code {r.returncode}: {said}")
    return r.stdout


def main() -> int:
    sys.modules["mujoco"] = None
    sys.dont_write_bytecode = True
    try:                                                     # a planner that nobody waits for any more must not go on beside the next start
        ctypes.CDLL(None).prctl(1, signal.SIGKILL)           # PR_SET_PDEATHSIG
    except (OSError, AttributeError):
        pass
    job, _, request = sys.stdin.buffer.read().partition(b"\n")
    job = json.loads(job)
    out = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)                                            # print() goes to stderr
    guard = Guard(job["hidden"], job["paths"], job["files"])
    sys.path[:] = [HERE, *job["paths"], os.path.join(REPO, "src"), *(p for p in sys.path[1:] if p)]
    import importlib
    sys.addaudithook(guard.hook)
    try:
        module, _, name = job["call"].partition(":")
        answer = getattr(importlib.import_module(module), name)(request)
    except BaseException as e:  # noqa: BLE001
        guard.on = False
        print("\n".join(["REFUSED " + x for x in guard.refused] or [f"{type(e).__name__}: {e}"]), file=sys.stderr)
        return REFUSED if guard.refused else 1
    guard.on = False
    if guard.refused:
        print("\n".join("REFUSED " + x for x in guard.refused), file=sys.stderr)
        return REFUSED
    out.write(answer)
    out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
