"""D62, pressing (P): starts the jobs of one step one after another, keeps the sum of hours, and shows no value (PROPOSAL; UNSCORED; 2026-12-24).

  python -B press_launch.py --step NAME --dry-run                   checks everything, starts nothing
  python -B press_launch.py --step NAME --approval P-NNN            in the foreground; steps in this order: trial, settings, whole-1, twist-1, twist-2, whole-2
Stop: Ctrl-C. The same command again goes on: finished jobs are skipped; an interrupted one begins from its start, what it left is renamed "__interrupted_<time>", unread. The third interruption of a job pauses the work.
It refuses: without the approved row, while another run of this project is active, below 5000 MB, before the step before it is complete and read, after a hard stop or "GIVE UP", or if a job could end above 60 hours.
Shown are only names, times, "complete", "hard stop: yes or no". Readings go to files (READ_<step>.json), made by ``press_read.py`` after settings, twist-1, twist-2 and whole-2.
Exit codes: 0 done; 2 refused; 3 stopped from outside; 4 one more try; 5 program error; 6 hard stop or the reading ends the work; 7 something could not be saved or read.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import press_rule as P  # noqa: E402

PART_1_H, MIN_MB, TRIES = 0.1, 5000, 3
ENDS = ("STOP", "GIVE UP", "INCOMPLETE")
RUNS = re.compile(r"(^|[ /])(run|seq_tour|replay[a-z0-9_]*|x_t18_variants|straight_cube_tests|press_replay|make_tour_gif|calib[a-z_]*|render[a-z_]*)\.py|run_pilot\.sh|after_pilot_queue\.sh|run_candidate\.sh")


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def approved(row: str | None, log: Path) -> str | None:
    """None if the log has exactly one row of that number that names this page and has the status APPROVED (USER DECISION date); otherwise what is wrong."""
    if not re.fullmatch(r"P-\d+", row or ""):
        return "needs --approval P-NNN"
    lines = [x for x in log.read_text(encoding="utf-8").splitlines() if x.startswith(f"| {row} |")]
    if len(lines) != 1:
        return f"{log} does not have exactly one row {row}"
    if "DESIGN_V4.md" not in lines[0]:
        return f"{row} does not name DESIGN_V4.md"
    if not re.search(r"\| \*\*APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)\*\* \|\s*$", lines[0]):
        return f"the status of {row} is not **APPROVED (USER DECISION yyyy-mm-dd)**"
    if re.search(r"not approved|<[^>]*>", lines[0], re.I):
        return f'{row} says "not approved" or has an unfilled <...>'
    return None


def others(proc: Path = Path("/proc"), me: int | None = None) -> list[str]:
    """Other running simulations of this project. Unit tests and reports do not count; other projects are left alone."""
    me = os.getpid() if me is None else me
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
            where = os.readlink(d / "cwd") if (d / "cwd").is_symlink() else ""
            maps = (d / "maps").read_text(errors="replace") if (d / "maps").exists() else ""
        except OSError:
            continue
        if cmd and "rubiknetic" in (cmd + " " + where).lower() and ("python" in cmd or ".sh" in cmd) and ("libmujoco" in maps or RUNS.search(cmd)):
            out.append(f"{d.name} {cmd[:110]}")
    return out


def available_mb(info: Path = Path("/proc/meminfo")) -> int:
    return int(re.search(r"MemAvailable:\s*(\d+)", info.read_text())[1]) // 1024


class Hours:
    """One line per start and per end. A start without an end counts up to the last sign of life of its log file."""

    def __init__(self, out: Path):
        self.file, self.out = out / "HOURS.jsonl", out

    def add(self, **kw) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.file, "a", encoding="utf-8") as f:
            f.write(json.dumps(kw) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def used(self) -> float:
        total, open_ = PART_1_H * 3600, None
        for line in self.file.read_text(encoding="utf-8").splitlines() if self.file.is_file() else []:
            e = json.loads(line)
            if "begin" in e:
                total += self._lost(open_)
                open_ = e
            else:
                total += e["seconds"]
                open_ = None
        return (total + self._lost(open_)) / 3600

    def _lost(self, e) -> float:
        if e is None:
            return 0.0
        log = self.out / e["log"]
        return max(60.0, (log.stat().st_mtime if log.is_file() else e["begin"]) - e["begin"] + 60)


class Launch:
    def __init__(self, a, plan: dict):
        self.a, self.plan, self.out, self.hours, self.child = a, plan, a.out, Hours(a.out), None

    def python(self, script: str, *args: str) -> list[str]:
        return [self.a.python, "-B", "-u", str(HERE / script), *args]

    def tools(self) -> list[str]:
        return ["--code", str(self.a.code), "--out", str(self.out)]

    def before(self, step: str) -> str | None:
        """What stands against starting this step."""
        names = list(self.plan["steps"])
        for s in names[:names.index(step)]:
            miss = [j for j in self.plan["steps"][s] if not (self.out / f"{j}.ok").is_file()]
            if miss:
                return f"step {s} is not finished: {miss[0]}"
            if s in self.plan["read_after"]:
                f = self.out / f"READ_{s}.json"
                if not f.is_file():
                    return f"step {s} has not been read"
                w = json.loads(f.read_bytes())["word"]
                if w.startswith(ENDS):
                    return f"the reading after step {s} ends the work"
        if (self.out / "HARD_STOP").exists():
            return "a hard stop has ended the work"
        if (self.out / "PAUSE").exists():
            return "the trial refuted the force model: the work pauses until model and settings have been looked at again (then rename PAUSE to PAUSE_LOOKED_AT)"
        return None

    def ready(self, job: str) -> str | None:
        if (o := others()):
            return "another run of this project is active: " + "; ".join(o)
        if (mb := available_mb()) < MIN_MB:
            return f"only {mb} MB available"
        used = self.hours.used()
        if not P.may_start(used, self.plan["jobs"][job]["sim_s"]):
            return f"{job} could end above {P.CAP_H:g} hours ({used:.1f} used)"
        n = len(list(self.out.glob(f"{job}__interrupted_*.log")))
        if n >= TRIES:
            return f"{job} was interrupted {n} times: the work pauses for a report"
        return None

    def aside(self, job: str) -> None:
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        for old, new in ((self.out / job, f"{job}__interrupted_{stamp}"), (self.out / f"{job}.log", f"{job}__interrupted_{stamp}.log")):
            if old.exists():
                old.rename(self.out / new)
                print(f"moved aside unread: {new}", flush=True)

    def stop(self, *_):
        if self.child and self.child.poll() is None:
            os.killpg(self.child.pid, signal.SIGTERM)
        raise KeyboardInterrupt

    def simulate(self, job: str) -> int:
        work = self.out / "_work"
        work.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONPATH": str(self.a.code / "src")}
        t0 = time.time()
        self.hours.add(job=job, begin=t0, log=f"{job}.log", at=now())
        code = None
        with open(self.out / f"{job}.log", "ab") as log:
            self.child = subprocess.Popen(["nice", "-n", "15", *self.python("press_replay.py", "run", "--job", job, *self.tools())], stdout=log, stderr=log, stdin=subprocess.DEVNULL, cwd=work, env=env, start_new_session=True)
            try:
                code = self.child.wait(timeout=max(60.0, (P.CAP_H - self.hours_before) * 3600))
            except subprocess.TimeoutExpired:
                os.killpg(self.child.pid, signal.SIGTERM)
                self.child.wait()
                code = 2
            finally:
                self.hours.add(job=job, end=time.time(), seconds=time.time() - t0, code=code, at=now())
        return code

    def go(self, step: str) -> int:
        signal.signal(signal.SIGTERM, self.stop)
        signal.signal(signal.SIGINT, self.stop)
        for job in self.plan["steps"][step]:
            if (self.out / f"{job}.ok").is_file():
                print(f"{now()} {job}: done already", flush=True)
                continue
            if (why := self.ready(job)):
                print(f"REFUSED: {why}")
                return 2
            self.aside(job)
            print(f"{now()} {job}: START", flush=True)
            self.hours_before = self.hours.used()
            try:
                code = self.simulate(job)
            except KeyboardInterrupt:
                print("STOPPED FROM OUTSIDE; the same command goes on")
                return 3
            print(f"{now()} {job}: END {code}; {self.hours.used():.1f} of {P.CAP_H:g} hours used", flush=True)
            if code is not None and (code < 0 or code == 4):
                print(f"{job} was killed from outside; give the same command again")
                return 4
            if code != 0:
                print(f"STOPPED: {job} ended with {code}; see its log. Nothing further is started")
                return code
            c = subprocess.run(self.python("press_read.py", "check", "--job", job, *self.tools()), capture_output=True, text=True, stdin=subprocess.DEVNULL)
            print("  " + (c.stdout.strip().replace("\n", "\n  ") or f"the check failed: {c.stderr.strip()[-200:]}"), flush=True)
            if c.returncode not in (0, 3):
                return 7
            (self.out / f"{job}.ok").write_text(now() + "\n", encoding="utf-8")
            if "force model: REFUTED" in c.stdout:
                (self.out / "PAUSE").write_text(now() + "\n", encoding="utf-8")
            if c.returncode == 3:
                (self.out / "HARD_STOP").write_text(f"{job}\n", encoding="utf-8")
                self.read(step)
                print("HARD STOP: the work ends here; the reading is written")
                return 6
        return self.read(step) if step in self.plan["read_after"] else 0

    def read(self, step: str) -> int:
        f = self.out / f"READ_{step}.json"
        if f.is_file():
            print(f"{f.name} is there already")
        else:
            c = subprocess.run(self.python("press_read.py", "read", "--step", self.plan["read_after"].get(step, "all"), *self.tools()), capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if c.returncode != 0:
                print(f"THE READING FAILED: {c.stderr.strip()[-300:]}")
                return 7
            part = f.with_suffix(".part")
            part.write_text(c.stdout, encoding="utf-8")
            os.replace(part, f)
            print(f"reading written: {f.name}")
        ends = json.loads(f.read_bytes())["word"].startswith(ENDS)
        print("the work goes on: " + ("no" if ends else "yes"))
        return 6 if ends else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--step", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--approval")
    ap.add_argument("--code", type=Path, default=Path("/mnt/c/dev/Rubiknetic"))
    ap.add_argument("--out", type=Path, default=HERE / "out")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--plan", type=Path, default=HERE / "press_plan.json")
    ap.add_argument("--decisions", type=Path, default=Path("/mnt/c/dev/Rubiknetic/docs/DECISION_LOG.md"))
    a = ap.parse_args(argv)
    plan = json.loads(a.plan.read_bytes())
    if a.step not in plan["steps"]:
        print(f"REFUSED: steps are {list(plan['steps'])}")
        return 2
    L = Launch(a, plan)
    why = approved(a.approval, a.decisions) if not a.dry_run or a.approval else None
    why = why or L.before(a.step)
    if a.dry_run:
        first = next((j for j in plan["steps"][a.step] if not (a.out / f"{j}.ok").is_file()), None)
        why = why or (L.ready(first) if first else None)
        c = subprocess.run(L.python("press_replay.py", "dry", "--code", str(a.code)), stdin=subprocess.DEVNULL)
        if c.returncode == 0 and not why:                            # the real program, loaded with its real constants; a step raises an error
            c = subprocess.run(["nice", "-n", "15", *L.python("press_replay.py", "load", "--code", str(a.code))], stdin=subprocess.DEVNULL, cwd="/tmp", env={**os.environ, "OMP_NUM_THREADS": "1", "PYTHONPATH": str(a.code / "src")})
        print(f"approval: {'checked' if a.approval else 'NOT CHECKED'}; hours used: {L.hours.used():.1f}; next job: {first}")
        print("READY" if not why and c.returncode == 0 else f"NOT READY: {why or 'inputs'}")
        return 0 if not why and c.returncode == 0 else 2
    if why:
        print(f"REFUSED: {why}")
        return 2
    a.out.mkdir(parents=True, exist_ok=True)
    try:
        import fcntl
        lock = open(a.out / ".lock", "w")  # noqa: SIM115
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("REFUSED: this program is already running")
        return 2
    return L.go(a.step)


if __name__ == "__main__":
    sys.exit(main())
