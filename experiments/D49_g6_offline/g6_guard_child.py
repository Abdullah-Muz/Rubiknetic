"""The inside of G6's guarded process, second version after the review 2d477d62 (UNSCORED; PROPOSAL; NOT IN FORCE; 2026-12-24). Started only by ``g6_guard.py``.
Standard library only.

  python3.12 -S -s -P -B g6_guard_child.py       settings on standard input; "ready" on standard output; then the input; then the reply. Refusals on standard error

**Every barrier is up before the first line of the program is run.** "Program" = reader, solver, planner: everything on the list of files. Not meant by it: this file, the
Python library, numpy, scipy. Those are loaded first, by step 4, while there are still files.
  1. restart with fixed addresses, a fixed hash seed and time zone; no other environment
  2. read the settings; read the program's files into memory, compare each with its SHA-256; close every file descriptor but 0, 1, 2
  3. namespaces (user, mount, network, IPC, host name); a new read-only root that holds only the Python runtime; no capabilities; no way to more rights; limits; the
     clock stands still: empty pages in the place of the kernel's clock pages, the calls for the time fail, the time instruction ends the process
  4. load the library modules and packages that the program names. One that is missing ends the process
  5. the filter for system calls: a short list of ALLOWED calls, everything else ends the process. No file, process, signal, network, clock, random numbers, limits;
     no new machine code; no single request for more memory than the limit
     For a program that needs real files while it loads (``disk``; the compiler, because of MuJoCo): its files are also written into the new root in step 3, and step 5 has two halves. While the
     program loads, reading files is allowed as well, and the kernel's clock answers, because MuJoCo asks it when it is imported and for every model and ends itself without an answer; before
     "ready" the short list alone holds, and the clock is refused. The caller counts the filters from outside (G6_COMPILER_GUARD_2026-12-24.md)
  6. load the program from memory; "ready"; only then the caller sends the input; one call; one reply; wait until the caller has measured the memory; end
Each setting of steps 1 and 3 is asked for its result, and read back where the kernel can tell it. If one is missing, nothing runs.

Beside the barriers there are CHECKS in Python (steps 5 and 6: an audit hook, own ``open``, ``os.stat`` and importer). They say in words what was refused and serve the listed files
from memory. A program could switch them off; the barriers do not depend on them.
"""
import sys

if __name__ != "__main__":
    raise ImportError("g6_guard_child.py is the inside of a process of its own, not a module")

import builtins  # noqa: E402
import ctypes  # noqa: E402
import errno  # noqa: E402
import hashlib  # noqa: E402
import importlib  # noqa: E402
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import random  # noqa: E402
import resource  # noqa: E402
import stat  # noqa: E402
import struct  # noqa: E402
import time  # noqa: E402

libc = ctypes.CDLL(None, use_errno=True)
libc.syscall.restype = libc.mmap.restype = ctypes.c_long
libc.getauxval.restype = ctypes.c_ulong
FIXED_ADDRESSES = 0x0040000
READY = b"\0ready\0\0"
END, FAILED, REFUSED, NO_BARRIER = 0, 4, 5, 6


def say(kind: str, text: str) -> None:
    os.write(2, (json.dumps({kind: text[:400]}) + "\n").encode())


def leave(kind: str, text: str, code: int):
    say(kind, text)
    os._exit(code)


def need(ok, what: str) -> None:
    if not ok:
        leave("no_barrier", what, NO_BARRIER)


def must(result: int, what: str) -> int:
    n = ctypes.get_errno()
    need(result >= 0, f"{what}: {errno.errorcode.get(n, n)}")
    return result


def read_exactly(n: int) -> bytes:
    parts = []
    while n:
        b = os.read(0, min(n, 1 << 20))
        if not b:
            leave("failed", "the input ended too early", FAILED)
        parts.append(b)
        n -= len(b)
    return b"".join(parts)


def frame() -> bytes:
    return read_exactly(struct.unpack(">Q", read_exactly(8))[0])


# ---- 1 ----------------------------------------------------------------------------------------------------------------------------------
need(platform.machine() == "x86_64" and sys.platform == "linux", "only Linux on x86_64 is known here")
if sys.argv[1:] != ["again"]:
    must(libc.personality(ctypes.c_ulong(FIXED_ADDRESSES)), "fixed addresses")
    os.execve(sys.executable, [sys.executable, "-S", "-s", "-P", "-B", os.path.abspath(__file__), "again"], {"PYTHONHASHSEED": "0", "TZ": "UTC"})
need(must(libc.personality(ctypes.c_ulong(0xFFFFFFFF)), "fixed addresses") & FIXED_ADDRESSES, "fixed addresses")
need(not sys.flags.hash_randomization and time.tzname == ("UTC", "UTC"), "fixed hash seed and time zone")
os.environ.clear()

# ---- 2 ----------------------------------------------------------------------------------------------------------------------------------
S = json.loads(frame())
FILES = {}                                                             # {"/program/<name>": bytes}
for rel, (path, sha) in S.pop("files").items():
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        leave("refused", f"program file {rel}: {type(e).__name__}", REFUSED)
    if hashlib.sha256(raw.replace(b"\r\n", b"\n") if S["text_line_ends"] else raw).hexdigest() != sha:
        leave("refused", f"program file {rel} is not the pinned one", REFUSED)
    FILES[f"/program/{rel}"] = raw
with open("/proc/self/maps") as f:
    CLOCK_PAGES = [tuple(int(x, 16) for x in line.split()[0].split("-")) for line in f if line.split()[-1] in ("[vvar]", "[vvar_vclock]")]
os.closerange(3, 1 << 16)

# ---- 3 ----------------------------------------------------------------------------------------------------------------------------------
PR_SET_PDEATHSIG, PR_GET_PDEATHSIG, PR_GET_DUMPABLE, PR_SET_DUMPABLE, PR_SET_SECCOMP, PR_CAPBSET_READ, PR_CAPBSET_DROP = 1, 2, 3, 4, 22, 23, 24
PR_GET_TSC, PR_SET_TSC, PR_SET_NO_NEW_PRIVS, PR_GET_NO_NEW_PRIVS = 25, 26, 38, 39
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_NOEXEC, MS_REMOUNT, MS_BIND, MS_REC, MS_PRIVATE = 1, 2, 4, 8, 32, 4096, 16384, 1 << 18


def prctl_int(what: int) -> int:
    n = ctypes.c_int(-1)
    libc.prctl(what, ctypes.byref(n), 0, 0, 0)
    return n.value


caller = os.getppid()
must(libc.prctl(PR_SET_PDEATHSIG, 9, 0, 0, 0), "end together with the caller")
need(prctl_int(PR_GET_PDEATHSIG) == 9 and os.getppid() == caller, "end together with the caller")
uid, gid = os.getuid(), os.getgid()
try:
    os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNS | os.CLONE_NEWNET | os.CLONE_NEWIPC | os.CLONE_NEWUTS)
    for name, text in (("setgroups", "deny"), ("uid_map", f"0 {uid} 1"), ("gid_map", f"0 {gid} 1")):
        with open(f"/proc/self/{name}", "w") as f:
            f.write(text)
except OSError as e:
    leave("no_barrier", f"namespaces: {errno.errorcode.get(e.errno, e.errno)}", NO_BARRIER)


def mount(src, dst, kind, flags, data=None):
    must(libc.mount(src and src.encode(), dst.encode(), kind and kind.encode(), ctypes.c_ulong(flags), data and data.encode()), f"mount {dst}")


mount(None, "/", None, MS_REC | MS_PRIVATE)
base = next((d for d in ("/srv", "/media", "/opt") if os.path.isdir(d)), None)
need(base, "no folder to build the new root on")
DISK = S.pop("disk")                                                   # the compiler: MuJoCo reads the model with its own C code, so the program's files must really be there while it loads
ROOT = f"size={(sum(map(len, FILES.values())) >> 20) * 2 + 2 if DISK else 1}m,mode=755"
mount("none", base, "tmpfs", MS_NOSUID | MS_NODEV, ROOT)
for src, inside in S["runtime"]:                                       # folders of the Python installation, read-only
    if not os.path.isdir(src):
        leave("refused", f"package folder {os.path.basename(src)} is missing", REFUSED)
    dst = base + inside
    os.makedirs(dst, exist_ok=True)
    mount(src, dst, None, MS_BIND)
    keep = os.statvfs(dst).f_flag & MS_NOEXEC                          # of the old mount; may not be taken away
    mount(None, dst, None, MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV | keep)
    need(os.statvfs(dst).f_flag & MS_RDONLY, f"read-only {inside}")
for link, target in (("lib", "usr/lib"), ("lib64", "usr/lib64")):
    os.symlink(target, f"{base}/{link}")
os.makedirs(f"{base}/work")
if DISK:                                                               # what was read once and compared, and nothing else; the root is read-only from here on
    for name, raw in FILES.items():
        os.makedirs(os.path.dirname(base + name), exist_ok=True)
        with open(base + name, "xb") as f:
            f.write(raw)
os.chdir(base)
must(libc.syscall(155, b".", b"."), "pivot_root")
must(libc.umount2(b".", 2), "leaving the old root")
os.chdir("/")
mount(None, "/", None, MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV, ROOT)
need(os.statvfs("/").f_flag & MS_RDONLY and set(os.listdir("/")) <= {"usr", "lib", "lib64", "site", "work"} | ({"program"} if DISK else set()), "the new root")
os.chdir("/work")
for what, soft in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 0), (resource.RLIMIT_NOFILE, 256), (resource.RLIMIT_CPU, S.pop("seconds") + 5)):
    try:
        resource.setrlimit(what, (soft, soft))
    except (OSError, ValueError):
        need(False, "limits")
    need(resource.getrlimit(what) == (soft, soft), "limits")
for cap in range(64):
    if libc.prctl(PR_CAPBSET_DROP, cap, 0, 0, 0) < 0:
        need(cap > 30 and ctypes.get_errno() == errno.EINVAL, "rights that cannot come back")
        break                                                          # the kernel knows no such right
    need(libc.prctl(PR_CAPBSET_READ, cap, 0, 0, 0) == 0, "rights that cannot come back")
must(libc.capset(struct.pack("Ii", 0x20080522, 0), bytes(24)), "giving up capabilities")
caps = ctypes.create_string_buffer(24)
must(libc.capget(struct.pack("Ii", 0x20080522, 0), caps), "giving up capabilities")
need(caps.raw == bytes(24), "giving up capabilities")
must(libc.prctl(PR_SET_DUMPABLE, 0, 0, 0, 0), "no dump")
need(libc.prctl(PR_GET_DUMPABLE, 0, 0, 0, 0) == 0, "no dump")
must(libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0), "no new rights")
need(libc.prctl(PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) == 1, "no new rights")
need(prctl_int(PR_GET_PDEATHSIG) == 9, "end together with the caller")  # changing the rights takes this one away in some kernels
ctypes.memset(ctypes.c_void_p(libc.getauxval(25)), 0, 16)              # 16 random bytes that every process gets at its start

# review R2: the C library keeps the number of the processor in memory and the kernel renews it. That is switched off; other ways to ask always get the same number, because the
# process stays on one processor
one = {min(os.sched_getaffinity(0))}
os.sched_setaffinity(0, one)
need(os.sched_getaffinity(0) == one, "one processor")
libc.pthread_self.restype = ctypes.c_ulong
if ctypes.c_uint.in_dll(libc, "__rseq_size").value:
    at = libc.pthread_self() + ctypes.c_long.in_dll(libc, "__rseq_offset").value
    must(libc.syscall(334, ctypes.c_void_p(at), 32, 1, 0x53053053), "the number of the processor")
    need(ctypes.c_int32.from_address(at + 4).value < 0, "the number of the processor")

ALLOW, KILL, QUIET = 0x7FFF0000, 0x80000000, 0x00050000 | errno.EPERM
CLOCKS = (96, 201, 228)                                                # gettimeofday, time, clock_gettime: fail without a signal, because every lock of Python asks for the time
PLACES = (204, 237, 239, 309)                                          # which processors, which memory bank: the numeric libraries ask and go on without an answer
WORK = (0, 1, 3, 11, 13, 14, 15, 24, 28, 60, 131, 202, 219, 231)   # read write close munmap sigaction sigprocmask sigreturn yield madvise exit sigaltstack futex restart exit_group


READ_ONLY = (4, 5, 6, 8, 16, 17, 21, 32, 72, 79, 89, 217, 262, 267, 269, 332, 439)      # while a program with files loads: stat fstat lstat lseek ioctl pread access dup fcntl getcwd readlink getdents newfstatat readlinkat faccessat statx faccessat2
NAME = (186,)                                                          # gettid, for a program with files: refused without a signal, in both halves. C++ asks for it at the first use of a static variable and compares it only
                                                                       # with itself; there is one thread, so "no answer" is as good as a number
OPEN = {2: 24, 257: 32}                                                # open, openat: the place of the argument that says for what


def answer(value: int) -> tuple:
    return (0x06, 0, 0, value)


def length(at: int, most: int) -> list:
    """The 64-bit argument at offset ``at`` may be at most ``most``."""
    return [(0x20, 0, 0, at + 4), (0x15, 1, 0, 0), answer(KILL), (0x20, 0, 0, at), (0x25, 0, 1, most), answer(KILL)]


def at_most(at: int, most: int) -> list:
    """The same for an address, which may need more than 32 bits."""
    high, low = most >> 32, most & 0xFFFFFFFF
    return [(0x20, 0, 0, at + 4), (0x25, 3, 0, high), (0x15, 0, 3, high), (0x20, 0, 0, at), (0x25, 0, 1, low), answer(KILL)]


def bits(at: int, forbidden: int) -> list:
    return [(0x20, 0, 0, at), (0x45, 0, 1, forbidden), answer(KILL)]


NO_CODE = [(0x20, 0, 0, 32), (0x45, 0, 1, 4), answer(KILL)]            # third argument: memory may not be made executable


def filter_calls(allowed, special: dict, quiet, others: int) -> None:
    code = [(0x20, 0, 0, 4), (0x15, 1, 0, 0xC000003E), answer(KILL),   # another architecture
            (0x20, 0, 0, 0), (0x35, 0, 1, 0x40000000), answer(KILL)]   # the x32 numbers
    for numbers, value in ((quiet, QUIET), (allowed, ALLOW)):
        for n in numbers:
            code += [(0x15, 0, 1, n), answer(value)]
    for n, tests in special.items():
        block = [*tests, answer(ALLOW)]
        code += [(0x15, 0, len(block), n), *block]
    code.append(answer(others))
    raw = ctypes.create_string_buffer(b"".join(struct.pack("HBBI", *c) for c in code))
    prog = ctypes.create_string_buffer(struct.pack("HxxxxxxP", len(code), ctypes.addressof(raw)))
    must(libc.prctl(PR_SET_SECCOMP, 2, prog, 0, 0), "filter of system calls")


need(CLOCK_PAGES, "the kernel's clock pages were not found")
for a, b in CLOCK_PAGES:                                               # empty pages mean "no fast clock here, ask the kernel", and the filter says no. Python takes that for time 0
    must(libc.mmap(ctypes.c_void_p(a), ctypes.c_size_t(b - a), 1, 0x32, -1, ctypes.c_long(0)), "taking the clock pages away")
must(libc.prctl(PR_SET_TSC, 2, 0, 0, 0), "switching the time instruction off")
need(prctl_int(PR_GET_TSC) == 2, "switching the time instruction off")
if DISK:                                                               # refused from "ready" on (step 6)
    need(libc.clock_gettime(1, ctypes.create_string_buffer(16)) == 0, "the clock that MuJoCo needs while it loads")
else:
    filter_calls((), {}, CLOCKS, ALLOW)
    need(libc.time(None) in (0, -1) and libc.clock_gettime(0, ctypes.create_string_buffer(16)) == -1, "the clock stands still")
for n in ("time", "monotonic", "perf_counter", "process_time", "thread_time"):          # the solver looks at the clock and compares it with "never"
    setattr(time, n, lambda: 0.0)
    setattr(time, n + "_ns", lambda: 0)

# ---- 4 ----------------------------------------------------------------------------------------------------------------------------------
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")       # read by numpy's library while it is loaded
sys.path[:] = S["python_path"]
sys.path_importer_cache.clear()
for name in S["preload"]:
    try:
        importlib.import_module(name)
    except Exception as e:  # noqa: BLE001
        leave("refused", f"library module {name}: {type(e).__name__}", REFUSED)
b"".decode("latin1"), "".encode("ascii"), "".encode("utf-16")
random.seed(0)
if "numpy" in sys.modules:
    sys.modules["numpy"].random.seed(0)
os.environ.clear()
libc.clearenv()

# ---- the checks in words, and the listed files from memory --------------------------------------------------------------------------------
WHERE = "loading"
FOLDERS = {"/", "/work", "/program"} | {p.rsplit("/", n)[0] for p in FILES for n in range(1, p.count("/"))}
NEVER_EVENTS = ("open", "os.listdir", "os.scandir", "subprocess.", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty", "socket.", "os.link", "os.symlink",
                "os.rename", "os.remove", "os.mkdir", "os.rmdir", "os.truncate", "os.chmod", "os.chown", "os.utime", "os.kill", "shutil.", "tempfile.", "urllib.", "http.", "ftplib.",
                "pty.", "mmap.", "signal.", "resource.", "sys.addaudithook")


def full(p) -> str:
    return os.path.normpath(os.path.join("/work", os.fsdecode(p)))


def refuse(what: str):
    leave("refused", f"{WHERE}: {what}", REFUSED)


def hook(event, args):
    if WHERE != "over" and (event.startswith(NEVER_EVENTS) or (WHERE == "working" and event.startswith("ctypes."))):
        first = args[0] if args and isinstance(args[0], (str, bytes, os.PathLike)) else ""
        refuse(f"open {full(first)}" if event == "open" and first else f"list {full(first or '.')}" if event in ("os.listdir", "os.scandir") else f"{event} {first}")


def program_open(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
    if isinstance(file, int):
        refuse(f"open descriptor {file}")
    p = full(file)
    if p not in FILES or set(mode) & set("wax+"):
        refuse(f"open {p}")
    b = io.BytesIO(FILES[p])
    return b if "b" in mode else io.TextIOWrapper(b, encoding="utf-8" if encoding in (None, "locale") else encoding, errors=errors, newline=newline)


def program_stat(path, *, dir_fd=None, follow_symlinks=True):
    if isinstance(path, int):
        refuse(f"ask about descriptor {path}")
    p = full(path)
    if p not in FILES and p not in FOLDERS:
        refuse(f"ask about {p}")
    return os.stat_result((stat.S_IFREG | 0o444 if p in FILES else stat.S_IFDIR | 0o555, 0, 0, 1, 0, 0, len(FILES.get(p, b"")), 0, 0, 0))


class FromMemory(importlib.machinery.SourceFileLoader):
    def get_data(self, path):
        if path in FILES:
            return FILES[path]
        raise OSError(path)                                            # stored bytecode: there is none

    def path_stats(self, path):
        return {"mtime": 0, "size": len(self.get_data(path))}


class Program:
    """Modules of the program: the folders of ``sys.path`` that lie under /program. Any other module that is not loaded yet ends the process."""

    @staticmethod
    def find_spec(name, path=None, target=None):
        tail = name.rpartition(".")[2]
        for folder in (path if path is not None else sys.path):
            for f, inside in ((f"{folder}/{tail}/__init__.py", [f"{folder}/{tail}"]), (f"{folder}/{tail}.py", None)):
                if f in FILES:
                    return importlib.util.spec_from_file_location(name, f, loader=FromMemory(name, f), submodule_search_locations=inside)
        refuse(f"import {name}")


class Nowhere:                                                         # the program may print; nobody reads it
    encoding, errors = "utf-8", "strict"

    def write(self, s):
        return len(s)

    def flush(self):
        pass

    def isatty(self):
        return False


module, wanted, limit = S.pop("module"), S.pop("part"), S.pop("megabytes") << 20
sys.path[:] = [f"/program/{p}".rstrip("/") for p in S.pop("program_path")]
checks, with_filter = S.pop("checks"), S.pop("filter")
S.clear()
sys.argv, sys.orig_argv, sys.stdout, sys.stderr = [""], [], Nowhere(), Nowhere()
del __file__
if checks:
    sys.meta_path[:] = [importlib.machinery.BuiltinImporter, importlib.machinery.FrozenImporter, Program]
    importlib.machinery.SourceFileLoader.get_data, importlib.machinery.SourceFileLoader.path_stats = FromMemory.get_data, FromMemory.path_stats
    builtins.open = io.open = program_open
    os.stat, os.lstat, os.getcwd = program_stat, program_stat, lambda: "/work"
    sys.addaudithook(hook)
else:                                                                  # only for the tests that ask what the barriers do alone
    sys.meta_path.insert(0, type("P", (), {"find_spec": staticmethod(lambda name, path=None, target=None: Program.find_spec(name, path) if f"/program/{name}.py" in FILES else None)}))

# ---- 5: from here on the kernel allows the short list only -------------------------------------------------------------------------------
def lists(most: int) -> dict:
    return {9: length(24, most) + NO_CODE, 10: NO_CODE, 12: at_most(16, libc.syscall(12, ctypes.c_long(0)) + most), 25: length(32, most)}


def second_filter(most: int):
    return lambda: filter_calls(WORK, lists(most), CLOCKS + PLACES + NAME, KILL)


close_files = second_filter(limit) if DISK and with_filter else None
if with_filter and DISK:                                               # phase 1: the same list, reading files and the clock; and the one call that sets the second filter
    filter_calls(WORK + READ_ONLY + CLOCKS, {**lists(limit), **{n: bits(at, 0o1 | 0o2 | 0o100 | 0o1000 | 0o2000) for n, at in OPEN.items()}, 157: [(0x20, 0, 0, 16), (0x15, 1, 0, PR_SET_SECCOMP), answer(KILL)]}, PLACES + NAME, KILL)
elif with_filter:
    filter_calls(WORK, lists(limit), CLOCKS + PLACES, KILL)
# review R1: nothing of the caller and no limit stays in this module: every plain value goes, but for the names that are still needed (S is empty)
KEEP = (*(("WORK", "CLOCKS", "PLACES", "NAME", "KILL", "ALLOW", "QUIET", "NO_CODE", "PR_SET_SECCOMP") if DISK else ()), "FILES", "FOLDERS", "NEVER_EVENTS", "WHERE", "READY", "END", "FAILED", "REFUSED", "NO_BARRIER", "module", "wanted", "KEEP", "S")
for n in [n for n, v in globals().items() if isinstance(v, (int, float, str, bytes, tuple, list, dict, set)) and n not in KEEP and not n.startswith("__")]:
    del globals()[n]
globals().pop("n", None)

# ---- 6 ----------------------------------------------------------------------------------------------------------------------------------
try:
    part = importlib.import_module(module).prepare()[wanted]
except Exception as e:  # noqa: BLE001
    leave("failed", f"loading: {type(e).__name__}: {e}", FAILED)
if close_files is not None:                                            # phase 2, before the input exists: no files any more, no clock any more
    close_files()
    need(libc.clock_gettime(1, ctypes.create_string_buffer(16)) == -1, "the clock stands still")
os.write(1, READY)
head = json.loads(frame())
blobs = [frame() for _ in range(head["blobs"])]
WHERE = "working"


def put_back(x):
    if isinstance(x, dict):
        return blobs[x["$bytes"]] if set(x) == {"$bytes"} else {k: put_back(v) for k, v in x.items()}
    return [put_back(v) for v in x] if isinstance(x, list) else x


try:
    reply = json.dumps(part(*put_back(head["inputs"])), sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()
except BaseException as e:  # noqa: BLE001
    WHERE = "over"
    leave("failed", f"{type(e).__name__}: {e}", FAILED)
WHERE = "over"
raw = struct.pack(">Q", len(reply)) + hashlib.sha256(reply).digest() + reply
while raw:
    raw = raw[os.write(1, raw):]
os.read(0, 1)                                                          # until the caller has measured and closes the pipe
os._exit(END)
