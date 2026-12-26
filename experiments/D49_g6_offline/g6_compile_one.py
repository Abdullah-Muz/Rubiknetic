"""Run A and B: does the guarded compiler make the same plan as the ordinary one? (UNSCORED; PROPOSAL; outcomes and limits: G6_COMPILE_ONE_PLAN_2026-12-26.md)

  python -B g6_compile_one.py --model CHECKOUT                        checks everything and starts nothing (dry run)
  python -B g6_compile_one.py --model CHECKOUT --rehearse             the same, and the way of the start with stand-ins for MuJoCo and the planner
  python -B g6_compile_one.py --model CHECKOUT --run --approval P-NNN [--plan 528164]     THE RUN: one plan, about a quarter of an hour. Needs the user's yes in row P-NNN on main

  python -B g6_compile_one.py --model CHECKOUT --plan 528164 --kept FILE                  compares a finished plan that was kept in runs/compile_one/ once more; compiles nothing, no try

Exit code: 0 SAME, 41 DIFFERENT, 42 NOT FINISHED, 43 REFUSED (the try is not used), 44 PROGRAM ERROR, 45 a dry run (its last lines say whether a run could begin).
A run must be started in a window of its own (page, section 7): without a terminal it is refused. If the window is closed, the run and its guarded process end; if only its output is not read, it goes on.

The stored plan stays out of the guarded process: its file is not among the files handed in, and the input holds only the turns and the planner's steps, which the planner inside must find again itself.
Before the start the input is searched for every number of the stored operations. The stored operations are read for the comparison only after the process has answered and ended."""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import signal
import struct
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_compiler_start as CS  # noqa: E402
import g6_guard as GU  # noqa: E402

REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
STORED = "experiments/D28_g4_planner/results/compiled/pilot_r3/seq_{}.json"
START_FILE = "experiments/D49_g6_offline/g6_compile_one_inside.py"
RUN_A = 528164
PLANS = {  # SHA-256 as in the manifest of round 3
    528163: "f97911e562244eee9486464b469982bf210a9b2ae62b1f91e46a5953373cfb22",
    528164: "26505ce6a3ab5b1d4a8eb655b80091ebb44bcc101501552b4aa7b8c3d9c4ddda",
    528165: "df8dc97ae2f8e67373909a446789c7c922208018e276073de60dada696fdd960",
    528166: "644a6f70810c53fa298136d7ee0daf74cca55943ec18038d3d5bd382e158be6c",
    528167: "98876e45a3aad66bf29bafb6b179cf5f5520ca9deee179c3acb16a8a071d6e61",
    528168: "e915862a825cf9c6e97b81eb91021f44301af627352d617a69450748c77c99eb",
    528169: "1b0f98726dfb2b1e6027122edb8da7bcf84aedcd15775871132a39ea17cf7bb6",
    528170: "108c1ac54cb1d7a86ae3e01f81743727f67cf2e77ec2d58925cd99ac3e9122d0",
    528171: "f59d233c55448c42595a4498f0f8e084382179bebcf022a45b2174ae52cfb0ba",
    528172: "a59ac9dce280359afee1843e5cad9c35da34c23f9f381e4122de04ba63b6905a",
}
LIMITS, PAUSE = GU.Limits(3600, 1500), GU.Pause(below_mb=2500, again_mb=4000, stop_mb=1000, longest_s=3600)
WINDOWS_FREE_MB = 5000
IDLE, IDLE_S = 0.70, 5.0                                          # the processor that the guarded process gets must have been idle for this share of so many seconds
SAME, DIFFERENT, NOT_FINISHED, REFUSED, PROGRAM_ERROR, DRY = 0, 41, 42, 43, 44, 45
WORD = {SAME: "SAME", DIFFERENT: "DIFFERENT", NOT_FINISHED: "NOT FINISHED", REFUSED: "REFUSED", PROGRAM_ERROR: "PROGRAM ERROR"}
TRIES = 5                                                              # for a file that the disk refuses, with two seconds between
RESULTS, RAW = HERE / "results", HERE / "runs/compile_one"            # runs/ is not followed by git
META = ("moves", "allowed")
ENDS = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)                  # HUP: the window was closed
PLANNER_DIFFERS = ("the frozen planner plans other steps", "cost, counts or edges of the plan are not those of its steps")        # words of g6_compile.compile_inside


class Refused(RuntimeError):
    pass


# One rule for every window (review 267d8fa6, A). Printed at its end, whatever the reason was.
REPORT = ("\nREPORT THIS, and do not go on by hand. Only two exceptions, in which the same command is given again:\n"
          "  - the window was closed, or the run was cut off from outside (the result says \"ended from outside\");\n"
          "  - REFUSED because another program or window is at work, or because memory or processors are taken: wait until that is over.")
ASK_AGAIN_S, BETWEEN_S = 600.0, 20.0                                   # how long a later step of a sequence asks again for what passes by itself, and how often


AGAIN = "may begin again after a stop"                                 # these words in the row allow it, and only for run B
MOST_STOPS = 3


def write_down(path: Path, text: str, tries: int = 1, wait_s: float = 2.0) -> str | None:
    """None, or why the disk did not take it. In one move: a file with this name is whole, or it is not there (review 00312fa5, A4)."""
    for i in range(tries):
        if i:
            time.sleep(wait_s)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            part = path.with_name(path.name + ".part")
            with open(part, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            os.replace(part, path)
            return None
        except OSError as e:
            why = type(e).__name__
    return why


def kept_well(path: Path, sha: str | None = None) -> bool:
    """Is there a whole kept plan, and the one with this checksum, if one was written down?"""
    try:
        raw = path.read_bytes()
        json.loads(raw)
    except (OSError, ValueError):
        return False
    return sha is None or hashlib.sha256(raw).hexdigest() == sha


class Stopped(BaseException):
    """Ended from outside. No ``Exception``, so that nobody on the way takes it for an error; the guarded process is ended on the way out."""


def say(text: str) -> None:
    """Prints, and does not mind if nobody reads it any more."""
    try:
        print(text, flush=True)
    except (OSError, ValueError):
        sys.stdout = open(os.devnull, "w", encoding="utf-8")                  # otherwise Python tries again at its end


def window() -> bool:
    """Is there a terminal that this program belongs to? After the window was closed there is none."""
    try:
        os.close(os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY))
        return True
    except OSError:
        return False


# ---- one window only, and other programs of this project (review 8a0f205d, N1) -----------------------------------------------------------------------------------------------------------
LOCKS, KINDS, HELD = Path("/tmp"), ("sequence", "step"), set()         # "sequence": the program that gives the order (g6_run_b, g6_compile_long --sequence); "step": the one that works
OTHERS = re.compile(r"(^|[ /])(run|seq_tour|replay[a-z0-9_]*|x_t18_variants|straight_cube_tests|make_tour_gif|calib[a-z_]*|render[a-z_]*|[a-z0-9_]*_launch)\.py|run_pilot\.sh|after_pilot_queue\.sh|run_candidate\.sh")


def _lock_file(kind: str) -> Path:
    return LOCKS / f"rubiknetic_g6_compile_{kind}.lock"


def holder(kind: str) -> int | None:
    """The process that holds this lock now. Only asks; takes nothing. Never opens a file whose lock this process holds itself: closing it would give the lock up."""
    if kind in HELD:
        return os.getpid()
    try:
        with open(_lock_file(kind), "rb") as f:
            kind_of, *_, pid = struct.unpack("hhqqi", fcntl.fcntl(f, fcntl.F_GETLK, struct.pack("hhqqi", fcntl.F_WRLCK, 0, 0, 0, 0)))
    except FileNotFoundError:
        return None
    return None if kind_of == fcntl.F_UNLCK else pid


@contextmanager
def only_one(kind: str):
    """A lock of the kernel, held by this living process: it is gone the moment the process ends, however it ends. The file stays, and means nothing without the lock. ``Refused`` if another window of these
    programs works; nothing is written then, so no try is used. A step is let through if it was started by the sequence that holds the other lock."""
    with open(_lock_file(kind), "ab") as f:
        try:
            fcntl.lockf(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Refused(f"another window of these programs is at work (process {holder(kind)}); no try is used") from None
        HELD.add(kind)
        try:
            other = holder(next(k for k in KINDS if k != kind))                # first take, then ask: of two that begin together at most one gets through
            if other not in (None, os.getppid() if kind == "step" else None):
                raise Refused(f"another window of these programs is at work (process {other}); no try is used")
            yield
        finally:
            HELD.discard(kind)


def at_work() -> str:
    """For --status and the dry run: "BEGUN, NO END" alone does not tell a running try from one that was cut off."""
    pids = sorted({p for p in map(holder, KINDS) if p and p != os.getpid()})
    return f"AT WORK NOW in another window: process {', '.join(map(str, pids))}" if pids else ""


def other_programs(proc: Path = Path("/proc"), me: int | None = None) -> list[str]:
    """Runs and launchers of this project by their names, as the launchers of G4 and D62 look for them (``press_launch.others``), and those launchers themselves: between two flights only the launcher lives, and
    ``CS.busy`` sees only what has MuJoCo in its memory. This program and the ones that started it do not count. ``proc`` and ``me``: another list of processes, for tests; real processes with such names
    would disturb the other launchers (review 267d8fa6, A1)."""
    own, p, out = set(), me or os.getpid(), []
    while p > 1 and p not in own:
        own.add(p)
        try:
            p = int(re.search(r"^PPid:\s*([0-9]+)", (proc / str(p) / "status").read_text(), re.M).group(1))
        except (OSError, AttributeError):
            break
    for d in proc.glob("[0-9]*"):
        try:
            cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
        except OSError:
            continue
        try:
            where = os.readlink(d / "cwd")
        except OSError:
            where = ""
        if int(d.name) not in own and "rubiknetic" in f"{cmd} {where}".lower() and ("python" in cmd or ".sh" in cmd) and (m := OTHERS.search(cmd)):
            out.append(f"another program of this project runs: {m.group(0).strip(' /')} (process {d.name})")
    return sorted(out)


def in_the_way() -> list[str]:
    return [x for x in (CS.busy(), *other_programs()) if x]


def what_passes(patience: float = 0.0) -> tuple[list[str], int | None, int, float]:
    """(what stands in the way now and passes by itself, MB free in Windows, best processor, its idle share). With ``patience`` it asks again for so many seconds: a command that only reads a file named like a run
    is gone in a moment, and a night must not be lost by it (review 267d8fa6, A2). Nothing is written meanwhile and no try is used."""
    end = time.monotonic() + patience
    while True:
        why, win = in_the_way(), windows_free_mb()
        why += [] if win is not None and win >= WINDOWS_FREE_MB else [f"Windows has {win} MB free, {WINDOWS_FREE_MB} are needed"]
        cpu, idle = best_processor(idle_shares(IDLE_S))
        why += [] if idle >= IDLE else [f"all processors are busy: the best one, {cpu}, was idle for {idle:.0%} of {IDLE_S:.0f} s, {IDLE:.0%} are needed"]
        left = end - time.monotonic()
        if not why or left <= 0:
            return why, win, cpu, idle
        say(f"  {time.strftime('%H:%M:%S')}: not begun yet, asked again for {left / 60:.0f} more minutes: {'; '.join(why)}")
        time.sleep(min(BETWEEN_S, left))


# ---- the processor ------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def idle_shares(seconds: float, stat: Path = Path("/proc/stat")) -> dict:
    """{processor: share of the time in which it was idle}, of those this program may use."""
    def read():
        return {int(x.split()[0][3:]): [int(v) for v in x.split()[1:9]] for x in stat.read_text().splitlines() if re.match(r"cpu[0-9]", x)}
    a = read()
    time.sleep(seconds)
    b, out = read(), {}
    for n in sorted(os.sched_getaffinity(0) & a.keys() & b.keys()):
        d = [q - p for p, q in zip(a[n], b[n])]
        out[n] = (d[3] + d[4]) / sum(d) if sum(d) else 1.0
    return out


def neighbour(n: int) -> set:
    """The processors that share a core with this one."""
    try:
        text = Path(f"/sys/devices/system/cpu/cpu{n}/topology/thread_siblings_list").read_text().strip()
        return {i for part in text.split(",") for lo, _, hi in [part.partition("-")] for i in range(int(lo), int(hi or lo) + 1)} - {n}
    except (OSError, ValueError):
        return set()


def best_processor(idle: dict) -> tuple[int, float]:
    """The one that was idle most; among nearly equal ones, that whose neighbour on the same core was idle most, and then the lowest."""
    n = max(idle, key=lambda c: (round(idle[c], 1), min([round(idle.get(k, 1.0), 1) for k in neighbour(c)], default=1.0), -c))
    return n, idle[n]


def give_processor(n: int) -> None:
    """The guard binds its process to the LOWEST processor that its caller may use (``g6_guard_child.py``, unchanged). So this program gives up those below ``n``; it may itself still run on the higher ones.
    For run A and B only: the process can read this number (an instruction, no call to the kernel), so for real solves it would be one thing more that it can know."""
    os.sched_setaffinity(0, {c for c in os.sched_getaffinity(0) if c >= n})


# ---- the input: made from the stored plan, without its operations ------------------------------------------------------------------------------------------------------------
def planning_result(stored: dict) -> bytes:
    """What the camera route would hand to the compiler for these turns. No reading stands behind it; the hashes of the reading are those of a sentence that says so."""
    import g6_compile as GC
    from g6_camera_run import canon
    from rubiknetic.cube_logic import SOLVED, invert, parse
    from rubiknetic.cube_solve.facelets import cubie_to_facelets
    sol, steps = stored["meta"]["moves"], stored["steps"]
    nobody = hashlib.sha256(b"no reading: the turns are those of a stored plan of round 3").hexdigest()
    return canon({"schema": GC.READING_PLAN_SCHEMAS[0], "reading_sha256": nobody, "result": {
        "schema": GC.READING_PLAN_SCHEMAS[1], "g6_reading_sha256": nobody, "logged_reading_sha256": nobody, "action": "PLAN", "reason": "planned_from_reading", "used": "view1", "compiled": "NOT_COMPILED", "files": {},
        "read_state": "".join(cubie_to_facelets(SOLVED.apply_all(invert(parse(sol))))),
        "plan": {"start_grasp": GC.START_GRASP, "already_done": None, "cost": stored["plan_cost"], "steps": steps, "unrun_edges": stored["unrun_edges"], "turns": sol.split(), "edge_set": GC.EDGE_SET,
                 "counts": GC._plan_counts(steps), "hold": GC.PLAN_HOLD},
        "solver": {"status": "SOLVED", "solution": sol, "length": len(sol.split()), "steps": 0, "short_steps": 0, "long_steps": 0, "short_limit_reached": False, "direction": None, "short_limit": 1, "long_limit": 1}}})


def numbers(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from numbers(v)
    elif isinstance(x, list):
        for v in x:
            yield from numbers(v)
    elif isinstance(x, float):
        yield x


def told(raw: bytes, stored: dict, files: dict) -> list[str]:
    """What the guarded process could copy from: nothing may be found."""
    out = [f"{n} is handed in" for n, (f, h) in files.items() if "compiled/" in n or h in PLANS.values()]
    mine = {x for x in numbers(stored["ops"]) if len(repr(abs(x)).replace(".", "").lstrip("0")) >= 8}                  # results of computing; short numbers such as 0.04 are constants of the compiler
    given = set(numbers(json.loads(raw)))
    if len(mine) < 500:
        out.append("the stored plan has too few numbers to search for")
    return out + [f"{len(mine & given)} numbers of the stored operations stand in the input"] * bool(mine & given)


# ---- the comparison ------------------------------------------------------------------------------------------------------------------------------------------------------------------
def differences(a, b, at: str = "") -> list[tuple]:
    """[(place, stored, made, size or None)]: size only where both are numbers of the same kind."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted({*a, *b}) for x in (differences(a[k], b[k], f"{at}.{k}") if k in a and k in b else [(f"{at}.{k}", "missing" if k not in a else "there", "missing" if k not in b else "there", None)])]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in differences(p, q, f"{at}[{i}]")]
    if json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True):
        return []
    return [(at, a, b, abs(a - b) if type(a) is type(b) is float else None)]


def compare(stored: dict, made: dict) -> dict:
    """{"same", "fields": {field: number of places that differ}, ...}. Every field of the stored plan but ``meta``, of which only the turns and the allowed edges count; no field may be new but ``g6``."""
    fields, places = {}, []
    for k in sorted({*stored, *made} - {"meta", "g6"}):
        d = differences(stored.get(k, "no such field"), made.get(k, "no such field"), k)
        fields[k] = len(d)
        places += d
    d = differences({k: stored["meta"].get(k) for k in META}, {k: (made.get("meta") or {}).get(k) for k in META}, "meta")
    fields["meta: " + ", ".join(META)], places = len(d), places + d
    sizes = [s for *_, s in places if s is not None]
    return {"same": not places, "values_compared": sum(1 for _ in _leaves({k: v for k, v in stored.items() if k != "meta"})) + len(META), "places_that_differ": {k: v for k, v in fields.items() if v}, "largest_difference": max(sizes, default=0.0),
            "decisions_differ": sum(s is None for *_, s in places), "first_places": [[p, a if not isinstance(a, (dict, list)) else "...", b if not isinstance(b, (dict, list)) else "...", s] for p, a, b, s in places[:12]]}


def _leaves(x):
    if isinstance(x, (dict, list)):
        for v in x.values() if isinstance(x, dict) else x:
            yield from _leaves(v)
    else:
        yield x


# ---- before the run --------------------------------------------------------------------------------------------------------------------------------------------------------------------
def git(*a) -> str:
    exe, root = ("git.exe", subprocess.run(["wslpath", "-w", str(REPO)], capture_output=True, text=True, check=True).stdout.strip()) if str(REPO).startswith("/mnt/") else ("git", str(REPO))
    return subprocess.run([exe, "--no-optional-locks", "-c", "safe.directory=*", "-C", root, *a], capture_output=True, check=True, timeout=60).stdout.decode("utf-8", "replace")


def code_problems() -> tuple[list[str], str]:
    """The code of a run is a commit that is on the server."""
    head = git("rev-parse", "HEAD").strip()
    p = ["files that git follows are changed"] if git("status", "--porcelain", "--untracked-files=no").strip() else []
    if not re.search(r"^\s*origin/", git("branch", "-r", "--contains", head), re.M):
        p.append("the commit is not on the server")
    return p + [f"{n} is not in git" for n in (START_FILE, "experiments/D49_g6_offline/g6_compile_one.py", "experiments/D49_g6_offline/replay_g6_compile.py") if not git("ls-files", "--", n).strip()], head


def windows_free_mb() -> int | None:
    """WSL's own number does not know how much the rest of the machine has left."""
    try:
        t = subprocess.run(["/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe", "-NoProfile", "-NonInteractive", "-Command", "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                           capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL).stdout.strip()
        return int(t) // 1024
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def rows_of(pid: str | None) -> list[str]:
    return [x for x in git("show", "origin/main:docs/DECISION_LOG.md").splitlines() if x.startswith(f"| {pid} |")] if pid and re.fullmatch(r"P-[0-9]+", pid) else []


def approval_problems(pid: str | None, seed: int) -> list[str]:
    """The user's yes must stand on main, in a row of its own that names this plan. Read only."""
    if not pid or not re.fullmatch(r"P-[0-9]+", pid):
        return ["--approval P-NNN is needed: the row on main with the user's yes to this plan"]
    rows = rows_of(pid)
    if len(rows) != 1:
        return [f"{pid} stands {len(rows)} times on main"]
    last = rows[0].rstrip().rstrip("|").rpartition("|")[2]
    return ([] if "APPROVED (USER DECISION" in last and "NOT APPROVED" not in last else [f"{pid} is not a yes of the user"]) + ([] if re.search(rf"\bseq_{seed}\b", rows[0]) else [f"{pid} does not name seq_{seed}"])


def tried_before(seed: int, pid: str | None, again: bool = False) -> list[str]:
    """One try for each plan and row. ``again`` (run B, if the row says so): a try that was cut off from outside, before there was any answer, may be begun again; three tries in all. Nobody has seen a
    result then, so nothing can be chosen. A try that ended at a limit of its own is never repeated so."""
    out, stops = [], 0
    for f in sorted(RESULTS.glob(f"g6_compile_one_{seed}_*.json")):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            r = {}
        if r.get("exit_code") == REFUSED or r.get("approval", pid) != pid:
            continue
        cut_off = r.get("result") == "BEGUN, NO END" or r.get("exit_code") == NOT_FINISHED and r.get("kind") == "stopped"
        if f.with_name(f.stem + "_compared.json").is_file():                   # counted there
            continue
        if cut_off and kept_well(RAW / f.name.removeprefix("g6_compile_one_"), r.get("made_plan_sha256")):          # a torn file is no plan
            out.append(f"{f.name} was cut off after its plan was finished: compare the kept plan (--kept), no new compile")
        elif not cut_off or not again:
            out.append(f"a try with this approval was made already: {f.name}")
        else:
            stops += 1
    return out + ([f"cut off {stops} times already"] if stops >= MOST_STOPS else [])


def run_a_problems(seed: int) -> list[str]:
    """The nine others wait for run A."""
    if seed == RUN_A:
        return []
    for f in RESULTS.glob(f"g6_compile_one_{RUN_A}_*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        if r.get("exit_code") == SAME and r.get("inside_sha256") == GU.CHILD_SHA256 and r.get("list_sha256") == GU.sha256(CS.LIST):
            return []
    return [f"run A (seq_{RUN_A}) is not SAME with today's guard and list"]


def ready(model: Path, seed: int) -> tuple[GU.Program, bytes, dict, dict]:
    """(program, input, list, all files); ``Refused`` if anything does not fit. Starts nothing."""
    d = json.loads(CS.LIST.read_text(encoding="utf-8"))
    try:
        p = CS.program(d, model)
    except (OSError, ValueError, StopIteration) as e:
        raise Refused(str(e)) from None
    bad = CS.reach_problems(d)
    if bad:
        raise Refused("; ".join(bad[:3]))
    f = model / STORED.format(seed)
    if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != PLANS[seed]:
        raise Refused(f"the stored plan seq_{seed} is missing or not that of round 3")
    stored = json.loads(f.read_bytes())
    files = {**p.files, START_FILE: (str(REPO / START_FILE), GU.sha256(REPO / START_FILE))}
    p = GU.Program("g6_compile_one_inside", files, p.program_path, p.packages, p.preload, disk=True)
    raw = planning_result(stored)
    bad = told(raw, stored, files) + GU.input_problems("compile_plan", [raw])
    if bad:
        raise Refused("; ".join(bad))
    return p, raw, d, files


def judge(said: dict, reply: dict, raw: bytes, model: Path, seed: int, clean) -> int:
    """Compares and asks the check outside; writes both into ``said``."""
    import g6_compile as GC
    c = said["comparison"] = compare(json.loads((model / STORED.format(seed)).read_bytes()), reply)
    checked = GC.checked_outside(json.loads(json.dumps(reply)), raw)
    said["check_outside"] = checked["g6"]["status"] if checked["fail"] is None else {"status": checked["g6"]["status"], "fail": clean(json.dumps(checked["fail"]))[:400]}
    return DIFFERENT if not c["same"] else SAME if said["check_outside"] == "COMPILED" else PROGRAM_ERROR


def compare_kept(name: str, raw: bytes, d: dict, files: dict, seed: int, model: Path) -> int:
    """A finished plan whose run was cut off before the comparison. Writes a result of its own beside the old one."""
    kept, old = RAW / name, RESULTS / f"g6_compile_one_{name}"
    clean = lambda t: CS.clean(t, d, files, model)  # noqa: E731
    begun = json.loads(old.read_text(encoding="utf-8"))
    said = {**{k: v for k, v in begun.items() if k not in ("result", "exit_code", "kind", "text")}, "what": f"plan seq_{seed}, finished in a run that was cut off, compared afterwards; nothing was compiled (UNSCORED)",
            "from": old.name, "made_plan_sha256": hashlib.sha256(kept.read_bytes()).hexdigest() if kept.is_file() else None}
    if begun.get("input_sha256") != hashlib.sha256(raw).hexdigest():
        raise Refused("the kept plan was made from another input")
    if not kept_well(kept, begun.get("made_plan_sha256")):
        raise Refused("the kept plan is torn, or not the one whose checksum was written down")
    code = judge(said, json.loads(kept.read_text(encoding="utf-8")), raw, model, seed, clean)
    said["result"], said["exit_code"] = WORD[code], code
    text = json.dumps(said, indent=1)
    if write_down(old.with_name(old.stem + "_compared.json"), (text if clean(text) == text else clean(text)) + "\n", TRIES):
        say("THE RESULT COULD NOT BE WRITTEN. It stands here only:")
    say(text)
    return code


# ---- the run ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def run(p: GU.Program, raw: bytes, d: dict, seed: int, model: Path, about: dict, out: Path, keep: Path) -> int:
    clean = lambda t: CS.clean(t, d, p.files, model)  # noqa: E731
    said = {"what": f"plan seq_{seed} of round 3 compiled in the guarded process and compared with the stored one; no simulation step (UNSCORED)", "begun": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **about,
            "stored_plan_sha256": PLANS[seed], "input_sha256": hashlib.sha256(raw).hexdigest(), "mujoco": d["mujoco"], "list_sha256": GU.sha256(CS.LIST), "guard_sha256": GU.sha256(Path(GU.__file__)), "inside_sha256": GU.CHILD_SHA256,
            "limits": {"seconds": LIMITS.seconds, "megabytes": LIMITS.megabytes, "halted_below_mb": PAUSE.below_mb}}
    with open(out, "x", encoding="utf-8", newline="\n") as f:                 # before the start: a run that is stopped leaves the trace of its try
        f.write(json.dumps({**said, "result": "BEGUN, NO END"}, indent=1) + "\n")
    made = ""
    began, code, answer, seen, had_window, log = time.monotonic(), PROGRAM_ERROR, None, [0.0], window(), keep.with_suffix(".log")

    def tell(used, peak, halted):
        seen[0] = max(seen[0], peak)
        line = f"  {time.strftime('%H:%M:%S')}: {used / 60:.0f} min, at most {peak:.0f} MB{', halted: memory is short' if halted else ''}; {GU._available_mb()} MB available"
        try:
            log.parent.mkdir(parents=True, exist_ok=True)
            with open(log, "a", encoding="utf-8", newline="\n") as f:
                f.write(line + "\n")
        except OSError:
            pass
        say(line)
        if had_window and not window():                                       # the signal should have come before; here in case it did not
            raise Stopped("the window is gone")

    def stop(number, _frame):
        for s in ENDS:
            signal.signal(s, signal.SIG_IGN)                                  # the result is still written
        raise Stopped(signal.Signals(number).name)
    before = {s: signal.signal(s, stop) for s in ENDS}
    try:
        answer = GU.call("compile_plan", [raw], p, LIMITS, pause=PAUSE, tell=tell)
        said.update(seconds=round(answer.seconds, 1), halted_s=round(answer.halted, 1), halts=answer.pauses, peak_mb=round(answer.peak_mb))
        made = json.dumps(answer.reply, sort_keys=True)                       # as it came, for looking at a difference; git does not follow its folder
        said["made_plan_sha256"] = hashlib.sha256(made.encode()).hexdigest()
        write_down(keep, made)                                                # at once; if the disk refuses it, the comparison is made all the same, and it is written later (review ef438732)
        write_down(out, json.dumps({**said, "result": "BEGUN, NO END"}, indent=1) + "\n")                                  # with the checksum, in case this is the last thing that is written
        code = judge(said, answer.reply, raw, model, seed, clean)
    except GU.GuardFailed as e:
        code = NOT_FINISHED if e.kind in ("time", "memory") or re.search(r"barrier: SIG(KILL|TERM|HUP|INT|QUIT)\b", str(e)) else PROGRAM_ERROR
        if any(w in str(e) for w in PLANNER_DIFFERS):
            said["read_as"] = "DIFFERENT, the planner's part: the planner inside plans something else than the stored plan (page, section 3)"
        said.update(kind=e.kind, text=clean(str(e)), error_output=clean(e.said).splitlines(), seconds_in_all=round(time.monotonic() - began, 1), peak_mb_at_least=round(seen[0]))
    except (Stopped, KeyboardInterrupt) as e:
        code = NOT_FINISHED                                                    # if the compile was over already, the plan is kept beside the log, and the comparison can be made again
        said.update(kind="stopped", text=f"ended from outside: {e or 'Ctrl-C'}", seconds_in_all=round(time.monotonic() - began, 1), peak_mb_at_least=round(seen[0]))
    except Exception as e:  # noqa: BLE001  (an error in the comparison is not a difference)
        said.update(kind="comparison", text=clean(f"{type(e).__name__}: {e}")[:400])
    for s in ENDS:                                                            # from here on only seconds are missing: the result is written
        signal.signal(s, signal.SIG_IGN)
    if answer is not None:                                                    # a signal in the moment of writing must not lose a finished plan (review 8a0f205d, N3)
        made = made or json.dumps(answer.reply, sort_keys=True)
        said["made_plan_sha256"] = hashlib.sha256(made.encode()).hexdigest()
    if answer is not None and not kept_well(keep, said["made_plan_sha256"]):
        lost = write_down(keep, made, TRIES)
        said["kept_plan"] = f"could not be written ({lost})" if lost else "written at a later try"
    said["result"], said["exit_code"] = WORD[code], code
    text = json.dumps(said, indent=1)
    if clean(text) != text:                                                   # the places that differ may hold a name
        said["comparison"].pop("first_places", None)
        text = clean(json.dumps(said, indent=1))
    if write_down(out, text + "\n", TRIES):
        say("THE RESULT COULD NOT BE WRITTEN. It stands here only:")
    say(text)
    for s, h in before.items():                                               # only now: a closing window can send its signal twice
        signal.signal(s, h)
    say(f"written to {out.name}")
    return code


def main(argv=None) -> int:
    a = arguments(argv)
    if not (a.run or a.kept):
        return work(a)
    try:
        with only_one("step"):
            code, alone = work(a), holder("sequence") is None
    except Refused as e:                                                      # before anything was written
        say(f"REFUSED: {e}")
        code, alone = REFUSED, holder("sequence") != os.getppid()
    if code != SAME and alone:                                                # in a sequence the sequence says it, once
        say(REPORT)
    return code


def arguments(argv) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", type=Path, required=True, help="the checkout with the robot model and round 3's plans; only read")
    ap.add_argument("--plan", type=int, choices=sorted(PLANS), default=RUN_A)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--approval", metavar="P-NNN")
    ap.add_argument("--kept", metavar="FILE", help="name of a kept plan in runs/compile_one/")
    ap.add_argument("--patient", action="store_true", help="from a sequence: asks again for some minutes for what passes by itself")
    return ap.parse_args(argv)


def work(a: argparse.Namespace) -> int:
    model = a.model.resolve()
    try:
        p, raw, d, files = ready(model, a.plan)
        print(f"seq_{a.plan}: {len(files)} files are the pinned ones; the input ({len(raw)} bytes) holds no number of the stored operations")
        if a.kept:
            return compare_kept(Path(a.kept).name, raw, d, files, a.plan, model)
        if a.rehearse or a.run:
            bad, _ = CS.rehearse(d, {n: v for n, v in files.items() if n != START_FILE})
            if bad:
                raise Refused("; ".join(CS.clean(x, d, files, model) for x in bad))
            print("rehearsal with stand-ins: nothing is missing")
        why = [x for x in (at_work(),) if x and not a.run]
        probs, head = code_problems()
        why += probs + tried_before(a.plan, a.approval, a.plan != RUN_A and any(AGAIN in x for x in rows_of(a.approval))) + run_a_problems(a.plan) + approval_problems(a.approval, a.plan)
        if a.run and not window():
            why.append("a run needs a window of its own (page, section 7): started from a session it could be ended before it is over, and the try would be used")
        passing, win, cpu, idle = what_passes(ASK_AGAIN_S if a.patient and not why else 0.0)                               # last: it waits only if nothing else is wrong
        why += passing
    except (Refused, OSError, subprocess.SubprocessError) as e:
        print("REFUSED:", e)
        return REFUSED
    if not a.run:
        print(f"Windows has {win} MB free; commit {head[:8]}; processor {cpu} was idle for {idle:.0%}. DRY RUN: nothing was compiled. " + ("A run would be refused now:\n  " + "\n  ".join(why) if why else "A run could begin."))
        return DRY
    if why:
        print("REFUSED:\n  " + "\n  ".join(why))
        return REFUSED
    name = f"{a.plan}_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    give_processor(cpu)
    say(f"begins on processor {cpu}; at most {LIMITS.seconds / 60:.0f} minutes; the ordinary compile took 15 to 28 minutes. Closing this window ends it and uses the try")
    return run(p, raw, d, a.plan, model, {"commit": head, "approval": a.approval, "processor": cpu, "idle_before": round(idle, 2)}, RESULTS / f"g6_compile_one_{name}", RAW / name)


if __name__ == "__main__":
    sys.exit(main())
