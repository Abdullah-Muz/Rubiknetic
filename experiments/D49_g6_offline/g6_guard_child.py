"""The inside of G6's guarded process (UNSCORED; PROPOSAL; NOT IN FORCE; 2026-12-24). Started only by ``g6_guard.py``; standard library only.

  python3.12 -S -s -P -B g6_guard_child.py        settings, then the input, on standard input; the reply on standard output; refusals on standard error

Order. Nothing of the program is imported before step 4, and the input is not read before step 6.
  1. restart with fixed addresses (no random memory layout) and without any environment
  2. read the settings; read the program's files, compare each with its SHA-256; close every file descriptor but 0, 1, 2
  3. BARRIERS of the kernel: own user, mount, network, IPC and host-name namespaces; a new root that holds only the Python runtime (read-only) and copies of
     the listed files; no /proc, /dev, /sys, /home, /mnt; no capabilities; no way back to more rights; a filter for system calls (LOADING)
     The clock stands still: the kernel's clock pages are replaced by empty ones, the calls for the time fail, the time instruction ends the process
  4. load the program: import its module, call its ``prepare()``. Every file open is compared with the list as well (CHECK, audit hook)
  5. the second, much shorter filter (WORKING): no file at all, no process, no network, no clock, no random numbers; only reading and writing what is open, and memory
  6. read the input, call the part, write the reply, wait until the caller has measured the memory, end

A refusal found by a CHECK is reported in words. A refusal by a BARRIER ends the process with a signal; the caller reports the signal.
"""
import sys

if __name__ != "__main__":
    raise ImportError("g6_guard_child.py is the inside of a process of its own, not a module")

import ctypes  # noqa: E402
import errno  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import resource  # noqa: E402
import struct  # noqa: E402

libc = ctypes.CDLL(None, use_errno=True)
libc.syscall.restype = ctypes.c_long
FIXED_ADDRESSES = 0x0040000
END, FAILED, REFUSED, NO_BARRIER = 0, 4, 5, 6


def say(kind: str, text: str) -> None:
    os.write(2, (json.dumps({kind: text[:400]}) + "\n").encode())


def leave(kind: str, text: str, code: int):
    say(kind, text)
    os._exit(code)


def must(result: int, what: str) -> int:
    if result < 0:
        n = ctypes.get_errno()
        leave("no_barrier", f"{what}: {errno.errorcode.get(n, n)}", NO_BARRIER)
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
if platform.machine() != "x86_64" or sys.platform != "linux":
    leave("no_barrier", "only Linux on x86_64 is known here", NO_BARRIER)
if not libc.personality(0xFFFFFFFF) & FIXED_ADDRESSES:
    libc.personality(FIXED_ADDRESSES)
    os.execve(sys.executable, [sys.executable, "-S", "-s", "-P", "-B", os.path.abspath(__file__)], {"PYTHONHASHSEED": "0", "TZ": "UTC"})
import time  # noqa: E402  (now, while the time zone is a constant and not this machine's)

time.tzset()
os.environ.clear()

# ---- 2 ----------------------------------------------------------------------------------------------------------------------------------
S = json.loads(frame())
PROGRAM = {}
for rel, (path, sha) in S["files"].items():
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        leave("refused", f"program file {rel}: {type(e).__name__}", REFUSED)
    if hashlib.sha256(raw.replace(b"\r\n", b"\n") if S["text_line_ends"] else raw).hexdigest() != sha:
        leave("refused", f"program file {rel} is not the pinned one", REFUSED)
    PROGRAM[rel] = raw
S["files"] = None                                                      # the program does not need to know where it came from
with open("/proc/self/maps") as f:
    CLOCK_PAGES = [tuple(int(x, 16) for x in line.split()[0].split("-")) for line in f if line.split()[-1] in ("[vvar]", "[vvar_vclock]")]
os.closerange(3, 1 << 16)

# ---- 3: barriers of the kernel ----------------------------------------------------------------------------------------------------------
PR_SET_PDEATHSIG, PR_SET_DUMPABLE, PR_SET_SECCOMP, PR_CAPBSET_DROP, PR_SET_TSC, PR_SET_NO_NEW_PRIVS = 1, 4, 22, 24, 26, 38
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_REMOUNT, MS_BIND, MS_REC, MS_PRIVATE = 1, 2, 4, 32, 4096, 16384, 1 << 18
uid, gid = os.getuid(), os.getgid()
libc.prctl(PR_SET_PDEATHSIG, 9, 0, 0, 0)                                # the caller dies: so does this process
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
BASE = next((d for d in ("/srv", "/media", "/opt") if os.path.isdir(d)), None) or leave("no_barrier", "no folder to build the new root on", NO_BARRIER)
mount("none", BASE, "tmpfs", MS_NOSUID | MS_NODEV, "size=256m,mode=755")
for src, inside in S["runtime"]:                                       # folders of the Python installation, read-only
    dst = BASE + inside
    os.makedirs(dst, exist_ok=True)
    mount(src, dst, None, MS_BIND)
    keep = os.statvfs(dst).f_flag & 8                                  # "noexec" of the old mount may not be taken away
    mount(None, dst, None, MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV | keep)
for link, target in (("lib", "usr/lib"), ("lib64", "usr/lib64")):
    os.symlink(target, f"{BASE}/{link}")
for rel, raw in PROGRAM.items():
    p = f"{BASE}/program/{rel}"
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(raw)
    os.chmod(p, 0o444)
    os.utime(p, (0, 0))
os.makedirs(f"{BASE}/work")
os.chdir(BASE)
must(libc.syscall(155, b".", b"."), "pivot_root")
must(libc.umount2(b".", 2), "leaving the old root")
os.chdir("/")
mount(None, "/", None, MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV, "size=256m,mode=755")
os.chdir("/work")
for what, soft in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 0), (resource.RLIMIT_NOFILE, 64), (resource.RLIMIT_CPU, S["seconds"] + 5)):
    resource.setrlimit(what, (soft, soft))
for cap in range(64):
    libc.prctl(PR_CAPBSET_DROP, cap, 0, 0, 0)
must(libc.capset(struct.pack("Ii", 0x20080522, 0), bytes(24)), "giving up capabilities")
must(libc.prctl(PR_SET_DUMPABLE, 0, 0, 0, 0), "no dump")
must(libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0), "no new rights")

ALLOW, KILL = 0x7FFF0000, 0x80000000
CLOCKS = (96, 201, 228)                                                # gettimeofday, time, clock_gettime
PLACES = (204, 237, 239, 309)                                          # which processors and which memory bank: the numeric libraries ask and go on without an answer
SOCKETS = (41, 53)                                                     # socket, socketpair. While loading they fail without a signal: a C library asks for the user's name over one
# system calls by number (x86_64)
NEVER = {42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 54, 55, 288, 299, 307,             # sockets
         56, 57, 58, 59, 322, 435,                                                             # clone, fork, vfork, execve, execveat, clone3
         62, 200, 234, 101, 310, 311, 312, 424, 434, 438, 440, 448,                            # kill, tkill, tgkill, ptrace, process_vm_*, kcmp, pidfd_*, process_*
         165, 166, 155, 161, 272, 308, 428, 429, 430, 431, 432, 433, 442,                      # mount, umount, pivot_root, chroot, unshare, setns, new mount calls
         425, 426, 427, 298, 321, 248, 249, 250, 303, 304, 319, 323, 157,                      # io_uring, perf, bpf, keys, file handles, memfd, userfaultfd, prctl
         98, 99, 100, 229, 230, 35, 36, 38, 37, 222, 283, 305,                   # use of time, timers, sleep
         29, 30, 31, 64, 65, 66, 68, 69, 70, 71, 240, 241, 253, 254, 294, 300}                 # shared memory, semaphores, message queues, inotify, fanotify
WORK = {0, 1, 3, 9, 10, 11, 12, 13, 14, 15, 24, 25, 28, 60, 131, 202, 219, 231}                # read write close mmap mprotect munmap brk sigaction sigprocmask sigreturn yield
#                                                                                                mremap madvise exit sigaltstack futex restart exit_group


def filter_calls(numbers, listed: int, others: int, quiet: tuple) -> None:
    """``listed`` for these numbers, ``others`` for the rest; ``quiet`` ones fail without a signal."""
    code = [(0x20, 0, 0, 4), (0x15, 1, 0, 0xC000003E), (0x06, 0, 0, KILL),                      # another architecture
            (0x20, 0, 0, 0), (0x35, 0, 1, 0x40000000), (0x06, 0, 0, KILL)]                      # the x32 numbers
    for n in quiet:
        code += [(0x15, 0, 1, n), (0x06, 0, 0, 0x00050000 | errno.EPERM)]
    for n in sorted(numbers):
        code += [(0x15, 0, 1, n), (0x06, 0, 0, listed)]
    code.append((0x06, 0, 0, others))
    raw = ctypes.create_string_buffer(b"".join(struct.pack("HBBI", *c) for c in code))
    prog = ctypes.create_string_buffer(struct.pack("HxxxxxxP", len(code), ctypes.addressof(raw)))
    must(libc.prctl(PR_SET_SECCOMP, 2, prog, 0, 0), "filter of system calls")


# ---- 4: load, with a check of every opened file -----------------------------------------------------------------------------------------
sys.modules["mujoco"] = None
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")       # constants of this file, read by numpy's library; taken away again below
sys.path[:] = [p for p in S["python_path"]] + [f"/program/{p}" if p else "/program" for p in S["program_path"]]
sys.path_importer_cache.clear()
WHERE = "loading"
LISTED = {f"/program/{rel}" for rel in PROGRAM}
FOLDERS = {"/program", "/site"} | {p.rsplit("/", n)[0] for p in LISTED for n in range(1, p.count("/"))}
RUNTIME = tuple(inside + "/" for _, inside in S["runtime"]) + ("/lib/", "/lib64/")
NEVER_EVENTS = ("subprocess.", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty", "socket.", "os.link", "os.symlink", "os.rename", "os.remove",
                "os.mkdir", "os.rmdir", "os.truncate", "os.chmod", "os.chown", "os.utime", "os.kill", "shutil.", "tempfile.", "urllib.", "http.", "ftplib.", "pty.",
                "mmap.", "signal.", "sys.addaudithook")


def hook(event, args):
    if WHERE == "over":
        return
    if event == "open":
        p = args[0]
        if isinstance(p, int):
            bad = WHERE == "working"
        else:
            p = os.path.normpath(os.path.join("/work", os.fsdecode(p)))
            if WHERE == "loading" and p.startswith("/program/") and p.endswith(".pyc"):
                return                                                 # Python looks for stored bytecode; there is none inside
            wants = args[2] if isinstance(args[2], int) else 0
            bad = WHERE == "working" or bool(wants & (3 | os.O_CREAT | os.O_TRUNC | os.O_APPEND)) or not (p in LISTED or p.startswith(RUNTIME))
        if bad:
            leave("refused", f"{WHERE}: open {p}", REFUSED)
    elif event in ("os.listdir", "os.scandir"):
        p = os.path.normpath(os.path.join("/work", os.fsdecode(args[0] or ".")))
        if WHERE == "working" or not (p in FOLDERS or (p + "/").startswith(RUNTIME)):
            leave("refused", f"{WHERE}: list {p}", REFUSED)
    elif event.startswith(NEVER_EVENTS) or (WHERE == "working" and (event == "import" or event.startswith("ctypes."))):
        leave("refused", f"{WHERE}: {event} {args[0] if args and isinstance(args[0], str) else ''}", REFUSED)


class Nowhere:                                                         # the program may print; nobody reads it
    encoding, errors = "utf-8", "strict"

    def write(self, s):
        return len(s)

    def flush(self):
        pass

    def isatty(self):
        return False


for n in ("time", "monotonic", "perf_counter", "process_time", "thread_time"):          # the solver looks at the clock and compares it with "never": it stands still
    setattr(time, n, lambda: 0.0)
    setattr(time, n + "_ns", lambda: 0)
libc.mmap.restype = ctypes.c_long
for a, b in CLOCK_PAGES:                                               # empty pages in the place of the kernel's: "no fast clock here, ask the kernel", and the filter says no.
    size = ctypes.c_size_t(b - a)                                      # Python takes that for time 0 (every lock looks at the clock, so it cannot be forbidden with a signal)
    must(libc.mmap(ctypes.c_void_p(a), size, 1, 0x32, -1, ctypes.c_long(0)), "taking the clock pages away")
if not CLOCK_PAGES:
    leave("no_barrier", "the kernel's clock pages were not found", NO_BARRIER)
must(libc.prctl(PR_SET_TSC, 2, 0, 0, 0), "switching the time instruction off")
sys.argv, sys.orig_argv = [""], []
filter_calls(NEVER - {157}, KILL, ALLOW, CLOCKS + SOCKETS)                                # prctl is still needed for the second filter
if S["checks"]:
    sys.addaudithook(hook)
sys.stdout = sys.stderr = Nowhere()
try:
    import importlib
    parts = importlib.import_module(S["module"]).prepare()
    part = parts[S["part"]]
except Exception as e:  # noqa: BLE001
    leave("failed", f"loading: {type(e).__name__}: {e}", FAILED)
import random  # noqa: E402

random.seed(0)
if "numpy" in sys.modules:
    sys.modules["numpy"].random.seed(0)

# ---- 5 ----------------------------------------------------------------------------------------------------------------------------------
os.environ.clear()
libc.clearenv()
filter_calls(WORK, ALLOW, KILL, CLOCKS + PLACES)
WHERE = "working"

# ---- 6 ----------------------------------------------------------------------------------------------------------------------------------
head = json.loads(frame())
blobs = [frame() for _ in range(head["blobs"])]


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
