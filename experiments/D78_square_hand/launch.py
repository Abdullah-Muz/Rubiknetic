"""D78: starts the two flights one after another, counts the hours, shows no value (DEVELOPMENT; UNSCORED; prepared, never run).

  python -B launch.py --check                                         every check; no flight, nothing is written; the robot model is loaded only if nothing else is flying
  python -B launch.py --approval P-NNN --programs SUM                 the run; after a break the same command goes on
  python -B launch.py --approval P-NNN --programs SUM --end "why"     given up by hand: what is there is closed, then read
SUM: checksum of the program files and the rules; --check prints it. Built after D62's aim3_launch.py and press_launch.py.
Exit codes: 0 done and read; 2 refused, or not now; 3 stopped from outside; 4 a flight was killed from outside: same command again; 5 program error, or not equal to the record: nothing further; 7 something could not be saved.
"""
from __future__ import annotations

import argparse
import ctypes
import datetime as dt
import hashlib
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1]
OUT = HERE / "out"
LOG = CODE / "docs/DECISION_LOG.md"
BRANCH = "g4-square-run"                                                                            # the run clone's branch (make_clone.sh)
TOURS = Path("/mnt/c/dev/Rubiknetic_d3_run/experiments/E9_scored_g4/fault_smoke_d3/logs")      # the practice tours' own marks; only looked for, never opened
sys.path.insert(0, str(HERE))
import files as F  # noqa: E402

PLAN = json.loads((HERE / "plan.json").read_bytes())
PROGRAMS = ("plan.json", "moves.py", "files.py", "replay_square.py", "read.py", "launch.py", "py_blobs_pr4.tsv", "READING_RULES.md")
TRIES, PULSE, ASLEEP = 3, 15.0, 300.0
RUNS = re.compile(r"(^|[ /])(run|seq_tour|compile|compile_[a-z_]+|replay[a-z0-9_]*|proof_run_[ab]|straight_cube_tests|x_t18_variants|make_tour_gif|calib[a-z_]*|render[a-z_]*)\.py|(run_pilot|run_smoke|run_scored|compile_plans|measure_gaps|run_candidate|after_pilot_queue)\.sh")


def programs() -> str:
    h = hashlib.sha256()
    for f in PROGRAMS:
        h.update(f.encode() + b"\0" + hashlib.sha256((HERE / f).read_bytes().replace(b"\r\n", b"\n")).digest())
    return h.hexdigest()[:16]


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def right_place(code: Path = CODE) -> str | None:
    """Only the run clone flies: a folder with a .git of its own, on the run branch."""
    try:
        head = (code / ".git/HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        head = ""
    return None if head == f"ref: refs/heads/{BRANCH}" else f"{code} is not the run clone (branch {BRANCH}, make_clone.sh)"


def approved(row: str | None, log: Path = LOG) -> str | None:
    """What is wrong with the row, or None. It must name the checksum of the present files, and no other."""
    if not re.fullmatch(r"P-\d+", row or ""):
        return "needs --approval P-NNN"
    lines = [x for x in log.read_text(encoding="utf-8").splitlines() if x.startswith(f"| {row} |")]
    if len(lines) != 1:
        return f"the decision log does not have exactly one row {row}"
    if "experiments/D78_square_hand/READING_RULES.md" not in lines[0]:
        return f"{row} does not name the reading rules of D78"
    if re.search(r"<[^>]*>|not approved", lines[0], re.I):
        return f"{row} has an unfilled <...> or says not approved"
    if not re.search(r"\| APPROVED by the user 20\d\d-\d\d-\d\d \|\s*$", lines[0]):
        return f"the status of {row} is not: APPROVED by the user yyyy-mm-dd"
    if not (named := re.findall(r"(?<![0-9A-Za-z])[0-9a-f]{16}(?![0-9A-Za-z])", lines[0])):
        return f"{row} names no checksum of the programs (launch.py --check prints it)"
    if any(x != programs() for x in named):
        return f"{row} names another checksum than the present files have: they were changed after the approval"
    return None


def others(proc: Path = Path("/proc"), me: int | None = None) -> list:
    """Any other simulation or plan making of this project, whoever started it. Tests and readers do not count."""
    me = me or os.getpid()
    own, p = {me}, me
    while p > 1:
        try:
            p = int(re.search(r"^PPid:\s*(\d+)", (proc / str(p) / "status").read_text(), re.M)[1])
        except (OSError, TypeError):
            break
        own.add(p)
    out = []
    for d in proc.glob("[0-9]*"):
        if int(d.name) in own:
            continue
        try:
            cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
            place = os.readlink(d / "cwd") if (d / "cwd").is_symlink() else ""
            maps = (d / "maps").read_text(errors="replace") if (d / "maps").exists() else ""
        except OSError:
            continue
        if cmd and "rubiknetic" in f"{cmd} {place}".lower() and ("python" in cmd or ".sh" in cmd) and ("libmujoco" in maps or RUNS.search(cmd)):
            out.append(f"{d.name} {Path(cmd.split()[1]).name if len(cmd.split()) > 1 else cmd}")
    return out


def tours_open(logs: Path = TOURS) -> str | None:
    """The practice tours go first. No mark that they have ended: not now. Without their folder nobody can tell: not now either."""
    if not logs.parent.exists():
        return f"the folder of the practice tours is not there, so nobody can tell whether they have ended: {logs.parent}"
    if not any((logs / m).exists() for m in ("PILOT_DONE", "PILOT_INCOMPLETE")):
        return "the practice tours have not ended"
    return None


def free_mb(info: Path = Path("/proc/meminfo")) -> int:
    return int(re.search(r"MemAvailable:\s*(\d+)", info.read_text())[1]) // 1024


def die_with(parent: int) -> None:
    ctypes.CDLL(None, use_errno=True).prctl(1, int(signal.SIGKILL), 0, 0, 0)
    if os.getppid() != parent:
        os._exit(4)


def alone(out: Path = OUT) -> socket.socket | None:
    """Only one launcher per folder: a name that the kernel takes back when the process ends, however it ends. Without it a second start would count the running flight as broken off."""
    s = socket.socket(socket.AF_UNIX)
    try:
        s.bind(b"\0d78_square_hand_" + hashlib.sha256(str(Path(out).resolve()).encode()).hexdigest()[:16].encode())
        return s
    except OSError:
        s.close()
        return None


class Launch:
    def __init__(self, out: Path = OUT, code: Path = CODE, script: Path = HERE / "replay_square.py", pulse: float = PULSE):
        self.out, self.code, self.script, self.pulse, self.child = out, code, script, pulse, None
        self.hours = out / "HOURS.jsonl"

    # -- hours: a line per start and per end; <job>.alive holds the seconds so far
    def lines(self) -> list:
        return [json.loads(x) for x in self.hours.read_text(encoding="utf-8").splitlines()] if self.hours.is_file() else []

    def note(self, **k) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        with open(self.hours, "a", encoding="utf-8") as f:
            f.write(json.dumps({**k, "at": now()}) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def alive(self, job: str) -> float:
        try:
            return float((self.out / f"{job}.alive").read_text()) + self.pulse
        except (OSError, ValueError):
            return self.pulse

    def close(self) -> None:
        """A start without an end was cut off: counted up to its last sign of life."""
        x = self.lines()
        if x and "begin" in x[-1]:
            self.note(job=x[-1]["job"], seconds=round(self.alive(x[-1]["job"]), 1), code=None)

    def used(self) -> float:
        return sum(x.get("seconds", 0.0) for x in self.lines()) / 3600

    def broken_off(self, job: str) -> int:
        return sum(x.get("job") == job and "seconds" in x and (x["code"] is None or x["code"] in (4,) or x["code"] < 0) for x in self.lines())

    def say(self, text: str) -> None:
        """The screen and PROGRESS.txt: names and times only."""
        line = f"{now()} {text}"
        print(line, flush=True)
        self.out.mkdir(parents=True, exist_ok=True)
        with open(self.out / "PROGRESS.txt", "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def finished(self, job: str) -> bool:
        return (self.out / job / "main_line.json").is_file()

    def aside(self, job: str) -> None:
        stamp = now().replace(":", "").replace("-", "")
        for p in (self.out / job, self.out / f"{job}.log"):
            if p.exists():
                p.rename(p.with_name(f"{job}__broken_off_{stamp}{p.suffix}"))

    def end_child(self) -> None:
        if self.child and self.child.poll() is None:
            for s, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 30)):
                try:
                    os.killpg(self.child.pid, s)
                    self.child.wait(timeout=wait)
                    return
                except subprocess.TimeoutExpired:
                    continue
                except ProcessLookupError:
                    return

    def fly(self, job: str) -> int | None:
        """One flight. Its exit code; 98 = the hours are used up; None = stopped from outside."""
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONPATH": str(self.code / "src")}
        me, counted, code, last, left = os.getpid(), 0.0, None, time.time(), PLAN["cap_h"] * 3600 - self.used() * 3600
        (self.out / f"{job}.alive").unlink(missing_ok=True)
        self.note(job=job, begin=time.time())

        def tick() -> None:
            nonlocal counted, last
            t = time.time()
            counted, last = counted + (d if (d := max(0.0, t - last)) <= ASLEEP else 0.0), t            # the time in which the computer slept is not counted
            part = self.out / f"{job}.alive.part"
            part.write_text(f"{counted:.1f}\n")
            os.replace(part, self.out / f"{job}.alive")
        try:
            with open(self.out / f"{job}.log", "ab") as log:
                self.child = subprocess.Popen([sys.executable, "-B", "-u", str(self.script), "run", "--job", job, "--code", str(self.code), "--out", str(self.out)], stdout=log, stderr=log, stdin=subprocess.DEVNULL, cwd=self.out, env=env, start_new_session=True, preexec_fn=lambda: die_with(me))
                while code is None:
                    try:
                        code = self.child.wait(timeout=self.pulse)
                    except subprocess.TimeoutExpired:
                        tick()
                        if counted >= left:
                            self.end_child()
                            code = 98
        except KeyboardInterrupt:
            code = None
        finally:
            self.end_child()
            tick()
            self.note(job=job, seconds=round(counted, 1), code=code)
        return code

    def read(self, why: str) -> int:
        if not (self.out / "ENDED").exists():                                                          # the first reason stays, also if the power went before the reading was done
            F.write(self.out / "ENDED", f"{now()} {why}\n".encode())
        r = subprocess.run([sys.executable, "-B", str(HERE / "read.py"), "--out", str(self.out)], capture_output=True, text=True)
        print(r.stdout + r.stderr)
        return 0 if r.returncode == 0 else 7

    def go(self, not_now=None) -> int:
        for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(s, self.stop)
        self.close()
        for job in PLAN["jobs"]:
            if self.finished(job):
                continue
            if (why := not_now()) if not_now else None:
                print(f"NOT NOW: {why}. Nothing is lost; the same command later")
                return 2
            if self.broken_off(job) >= TRIES:
                print(f"PAUSE: {job} was broken off {TRIES} times from outside. Report it")
                return 2
            if self.used() >= PLAN["cap_h"]:
                return self.read(f"the {PLAN['cap_h']:g} hours are used up before {job}")
            self.aside(job)
            self.say(f"{job} ({', '.join(PLAN['jobs'][job]['tags'])}): start")
            c = self.fly(job)
            self.say(f"{job}: end {c}; {self.used():.2f} of {PLAN['cap_h']:g} hours used")
            if c == 98:
                return self.read(f"the {PLAN['cap_h']:g} hours were used up during {job}")
            if c is None:
                return 3
            if c < 0 or c == 4:
                print("killed from outside (memory?); the same command goes on")
                return 4
            if c != 0 or not self.finished(job):
                (self.out / "BROKEN").write_text(f"{job}: {c}\n", encoding="utf-8")
                print(f"STOP: {job} ended with {c}; see {job}.log. Nothing further is started, and no sealed file is opened. Report it")
                return c if c in (2, 5, 7) else 5
        return self.read("both flights are complete")

    def stop(self, *_):
        raise KeyboardInterrupt


def flying() -> str | None:
    if (w := tours_open()):
        return w
    return "another program of this project is running: " + "; ".join(o) if (o := others()) else None


def check(script: Path, code: Path = CODE, flying=flying, not_now=None, run=subprocess.run) -> int:
    """Every check. MuJoCo ("load") only if nothing else is flying."""
    print(f"programs: {programs()}")
    bad, busy = [], flying()
    for what in ("dry",) if busy else ("dry", "load"):
        r = run([sys.executable, "-B", str(script), what, "--code", str(code)], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(code / "src"), "OMP_NUM_THREADS": "1"})
        print((r.stdout + r.stderr[-800:]).strip())
        bad += [what] if r.returncode else []
    for w in (right_place(code), (not_now or globals()["not_now"])()):
        if w:
            print(f"not now: {w}")
    print("CHECK: " + ("NOT in order" if bad else "NOT COMPLETE: the robot model was not loaded, because of the line above; the same command later" if busy else "the programs and inputs are in order; nothing was started"))
    return 2 if bad or busy else 0


def not_now() -> str | None:
    if (w := flying()):
        return w
    if (mb := free_mb()) < PLAN["available_mb_at_least"]:
        return f"only {mb} MB are free, {PLAN['available_mb_at_least']} are needed"
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--approval")
    ap.add_argument("--programs")
    ap.add_argument("--end")
    a = ap.parse_args()
    L = Launch()
    if a.check:
        return check(L.script)
    for why in (right_place(), approved(a.approval), None if a.programs == programs() else "--programs is not the checksum of the present files", "the work stopped with an error under these programs: " + (L.out / "BROKEN").read_text().strip() if (L.out / "BROKEN").exists() else None,
                "it has ended and is read: " + str(L.out / "REPORT.json") if (L.out / "REPORT.json").exists() else None):
        if why:
            print(f"REFUSED: {why}")
            return 2
    if not (only := alone(L.out)):                                                                    # kept until the end of this process
        print("REFUSED: another window is already flying or reading this run")
        return 2
    if (L.out / "ENDED").exists():
        return L.read("")                                                                               # broken off during the reading: read, nothing is flown
    if a.end:
        L.close()
        return L.read(f"given up by hand: {a.end}")
    return L.go(not_now)


if __name__ == "__main__":
    sys.exit(main())
