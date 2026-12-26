"""D62, aiming step 3 (P-260, page DESIGN_AIM_V3.md): starts one thing after another, counts the hours, shows no value (DEVELOPMENT; UNSCORED).

  python -B aim3_launch.py --step trial|plans|tours --dry-run                                                  starts nothing
  python -B aim3_launch.py --step trial  --approval P-260 --reviewed SUM                                       first
  python -B aim3_launch.py --step plans  --approval P-260 --reviewed SUM                                       ten plans, angles, gaps; writes aim3_fixed.json and aim3_plans/, which are then committed
  python -B aim3_launch.py --step tours  --approval P-260 --reviewed SUM --fixed SHA                           the ten tours, the check after the third, the look after the fifth, the report
SUM: checksum of the program files (``--dry-run`` prints the present one). It must also stand in the reader's page on the branch g4-decision-audit as a line of its own: AGREED SUM. SHA: sha256 of aim3_fixed.json.
Stop: Ctrl-C, or close the window. The same command goes on: what is finished is skipped, an interrupted flight begins from its start, its old files are renamed, unread. The third interruption of a flight pauses the work.
All hours count against 48: plans, trial, tours, failed and cut-off starts. Time in which the computer slept, or in which this program only waits for memory, does not. If this program is killed, the kernel ends the flight and its copy.
Exit codes: 0 done; 2 refused, or not now; 3 stopped from outside; 4 a flight was killed from outside: same command again; 5 program error or not equal to the record; 6 STOP; 7 something could not be saved or read; 8 the test is over without being complete.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.modules.setdefault("mujoco", None)
import aim3_table as T3  # noqa: E402
import aim_next_numbers_v2 as V  # noqa: E402
import aim_replay as A  # noqa: E402
import press_launch as L  # noqa: E402    (other simulations, memory)
import press_replay as J  # noqa: E402

ROW, STEPS, TRIES, PULSE, ASLEEP = "P-260", ("trial", "plans", "tours"), 3, 15.0, 300.0
SIM, BRANCH, READER, READER_PAGE = "replay_aim_tours.py", "g4-repair-design", "g4-decision-audit", "docs/REVIEW_AIM_V3_PROGRAMS.md"
FOLDER = "experiments/D62_g4_repairs"
FILES = ("aim3_plan.json", "aim3_table.py", "aim3_read.py", "aim3_launch.py", "replay_aim_tours.py", "aim_next_numbers.py", "aim_next_numbers_v2.py", "aim_data.py", "straight_cube_rule.py", "aim_table.py", "aim_table.json", "aim_hand.py", "seq_tour_aim.py",
         "aim_replay.py", "aim_read.py", "clearance_remeasure.py", "press_files.py", "press_replay.py", "press_read.py", "press_launch.py", "press_rule.py", "press_blobs_49cac47f.tsv", "results/aim_data_2026-12-26.json",
         "../D61_g6_long_plans/core_rotation_study.py", "../D61_g6_long_plans/arm_b_last_joint.py", "../D61_g6_long_plans/joint_kinematics.py")


def checksum(here: Path = HERE) -> str:
    h = hashlib.sha256()
    for f in FILES:
        h.update(f.encode() + b"\0" + hashlib.sha256((here / f).read_bytes().replace(b"\r\n", b"\n")).digest())
    return h.hexdigest()[:16]


# ---- may it start? ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def approved(row: str | None, log: Path) -> str | None:
    if row != ROW:
        return f"needs --approval {ROW}"
    lines = [x for x in log.read_text(encoding="utf-8").splitlines() if x.startswith(f"| {ROW} |")]
    if len(lines) != 1:
        return f"{log} does not have exactly one row {ROW}"
    if "DRAFT_AIM_V3_NEW_TOURS_V2.md" not in lines[0] or "aiming step 3 approved" not in lines[0]:
        return f"{ROW} does not name the page and aiming step 3"
    if not re.search(r"\| \*\*APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)\*\* \|\s*$", lines[0]):
        return f"the status of {ROW} is not **APPROVED (USER DECISION yyyy-mm-dd)**"
    return None


def git(code: Path, *args: str) -> bytes | None:
    """Reads from the project's store; changes nothing."""
    c = subprocess.run(["git", "--no-optional-locks", f"--git-dir={code / '.git'}", *args], capture_output=True, stdin=subprocess.DEVNULL)
    return c.stdout if c.returncode == 0 else None


def agreed(code: Path, reviewed: str | None, ask=git) -> str | None:
    """The reader's agreement to exactly these programs."""
    now = checksum()
    if reviewed != now:
        return "--reviewed is not the checksum of the present program files"
    pages = [ask(code, "show", f"{b}:{READER_PAGE}") for b in (READER, f"origin/{READER}")]
    if not any(p is not None and f"AGREED {now}" in [x.strip().strip("*`") for x in p.decode("utf-8", "replace").splitlines()] for p in pages):
        return f"{READER_PAGE} on {READER} has no line AGREED {now}"
    return None


def committed(code: Path, fixed: str | None, ask=git) -> str | None:
    """The fixed file is the named one, and it and all plans lie on the branch exactly as on disk."""
    if not T3.FIXED.is_file():
        return "aim3_fixed.json is missing: the step plans comes first"
    data = T3.FIXED.read_bytes()
    if fixed != T3.sha(data.replace(b"\r\n", b"\n")):
        return "--fixed is not the sha256 of aim3_fixed.json"
    for f in (T3.FIXED, *(T3.PLANS / f"seq_{t['number']}.json" for t in json.loads(data)["tours"])):
        there = ask(code, "rev-parse", f"{BRANCH}:{FOLDER}/{f.relative_to(HERE).as_posix()}") if f.is_relative_to(HERE) else None
        if there is None or there.decode().strip() != J.blob(f.read_bytes()):
            return f"{f.name} is not committed on {BRANCH} as it is on disk"
    return None


def left_behind(proc: Path = Path("/proc")) -> list[str]:
    """Flights of this work that still run, whoever started them. Asked only when none of this launcher runs."""
    out = []
    for d in proc.glob("[0-9]*"):
        try:
            cmd = (d / "cmdline").read_bytes().split(b"\0")
            state = (d / "stat").read_text().rsplit(")", 1)[1].split()[0]
        except (OSError, IndexError):
            continue
        if state != "Z" and any(c.endswith(SIM.encode()) for c in cmd) and any(c in (b"plan", b"gaps", b"trial", b"tour") for c in cmd):
            out.append(d.name)
    return sorted(out, key=int)


# ---- hours --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
class Hours:
    """One line per start and per end in HOURS.jsonl; while a job runs, the seconds so far stand in <job>.alive (the sign of life). A start without an end counts with those seconds and one pulse more."""

    def __init__(self, out: Path):
        self.out, self.file = out, out / "HOURS.jsonl"

    def lines(self) -> list:
        return [json.loads(x) for x in self.file.read_text(encoding="utf-8").splitlines()] if self.file.is_file() else []

    def add(self, **kw) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        with open(self.file, "a", encoding="utf-8") as f:
            f.write(json.dumps(kw) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def alive(self, job: str, seconds: float) -> None:
        part = self.out / f"{job}.alive.part"
        part.write_text(f"{seconds:.1f}\n", encoding="utf-8")
        os.replace(part, self.out / f"{job}.alive")

    def open_job(self) -> dict | None:
        x = self.lines()
        return x[-1] if x and "begin" in x[-1] else None

    def lost(self, e: dict | None) -> float:
        if e is None:
            return 0.0
        try:
            return float((self.out / f"{e['job']}.alive").read_text()) + PULSE
        except (OSError, ValueError):
            return PULSE

    def used(self) -> float:
        return (sum(x["seconds"] for x in self.lines() if "seconds" in x) + self.lost(self.open_job())) / 3600

    def of(self, job: str) -> float:
        """Hours of a job's last start, the one that finished it."""
        return [x["seconds"] for x in self.lines() if x.get("job") == job and "seconds" in x][-1] / 3600

    def interrupted(self, job: str) -> int:
        """Starts of a job that something from outside ended: Ctrl-C, a closed window, a kill. A program error is not one."""
        return sum(x.get("job") == job and "seconds" in x and (x.get("code") is None or x["code"] == 4 or x["code"] < 0) for x in self.lines())

    def close(self) -> None:
        if (e := self.open_job()):
            s = self.lost(e)
            self.add(job=e["job"], seconds=round(s, 1), code=None, at=L.now(), note="cut off without an end; counted up to the last sign of life")
            print(f"{e['job']}: its last start was cut off; {s / 3600:.2f} hours are counted", flush=True)


# ---- the work ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
class Launch:
    def __init__(self, code: Path, out: Path, python: str, patience: float = 60.0):
        self.code, self.out, self.exe, self.hours, self.child, self.plan, self.patience, self.flew = code, out, python, Hours(out), None, T3.plan(), patience, False

    def python(self, script: str, *args: str) -> list[str]:
        return [self.exe, "-B", "-u", str(HERE / script), *args]

    def tools(self) -> list[str]:
        return ["--code", str(self.code), "--out", str(self.out)]

    def ok(self, job: str) -> bool:
        return (self.out / f"{job}.ok").is_file()

    def flown(self, job: str) -> bool:
        """The flight is finished and saved (its last file is there), even if this program was killed before it could note that. It is not flown again."""
        return (self.out / job / "flight.json").is_file()

    def over(self, reason: str) -> int:
        """The test ends without being complete; the values stay closed."""
        (self.out / "NOT_COMPLETE").write_text(reason + "\n", encoding="utf-8")
        print(f"NOT COMPLETE: {reason}. By the page the word is NOT DECIDED; the sealed files stay closed. Report it", flush=True)
        return 8

    def before(self, step: str) -> str | None:
        if step not in STEPS:
            return "the steps are trial, plans and tours"
        if (self.out / "STOP").exists():
            return "a STOP has ended the test"
        if (self.out / "NOT_COMPLETE").exists():
            return "the test is over: " + (self.out / "NOT_COMPLETE").read_text(encoding="utf-8").strip()
        if (self.out / "BROKEN").exists() and (self.out / "BROKEN").read_text(encoding="utf-8").strip() == checksum():
            return "a flight ended with a program error under exactly these programs; the same start would end the same way. Repair, new checksum, new look by the reader"
        if (self.out / "REPORT.json").exists():
            return "the test is done and reported; the work stops here"
        if step == "plans" and T3.FIXED.is_file():
            return "aim3_fixed.json exists: plans and angles are never made twice"
        if step == "tours" and not self.ok("trial"):
            return "the trial is not done"
        return None

    def busy(self) -> str | None:
        """What stands against a start right now but may pass."""
        if (o := L.others()):
            return "another simulation of this project is active: " + "; ".join(o)
        if (mb := L.available_mb()) < self.plan["available_mb_at_least"]:
            return f"only {mb} MB available, {self.plan['available_mb_at_least']} are needed"
        return None

    def ready(self, job: str) -> int | None:
        """None if the job may start. The first flight of a command is refused at once if the memory is short or another simulation runs; between flights this program waits for a while."""
        if (o := left_behind()):
            print(f"REFUSED: a flight was left behind and still runs (process {', '.join(o)}); it uses hours. End it (kill {o[0]}) and give the same command again")
            return 2
        if self.hours.used() >= V.CAP:
            return self.over(f"the {V.CAP:g} hours are used up")
        if self.hours.interrupted(job) >= TRIES:
            print(f"PAUSE: {job} was interrupted {TRIES} times. The work pauses for a report")
            return 2
        waited = 0.0
        while (why := self.busy()):
            if not self.flew or waited >= 60 * self.plan["wait_minutes_between_flights"]:
                print(f"NOT NOW: {why}. Nothing is lost; give the same command again later")
                return 2
            if waited == 0:
                print(f"{L.now()} waiting (not counted): {why}", flush=True)
            time.sleep(self.patience)
            waited += self.patience
        return None

    aside = L.Launch.aside

    def end_child(self) -> None:
        if self.child and self.child.poll() is None:
            for sig, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 30)):
                try:
                    os.killpg(self.child.pid, sig)
                    self.child.wait(timeout=wait)
                    return
                except subprocess.TimeoutExpired:
                    continue
                except ProcessLookupError:
                    return

    def stop(self, *_):
        raise KeyboardInterrupt

    def run(self, job: str, *args: str) -> int:
        """One start of the simulation program, watched and counted. Ends it at 48 hours (code -2 is never given by a program)."""
        work, me = self.out / "_work", os.getpid()
        work.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONPATH": str(self.code / "src")}
        left, counted, slept, code = (V.CAP - self.hours.used()) * 3600, 0.0, 0.0, None
        self.hours.alive(job, 0.0)
        self.hours.add(job=job, begin=time.time(), at=L.now())
        last = time.time()

        def tick() -> None:
            nonlocal counted, slept, last
            now = time.time()
            d, last = max(0.0, now - last), now
            if d > ASLEEP:
                slept += d
            else:
                counted += d
            self.hours.alive(job, counted)
        try:
            with open(self.out / f"{job}.log", "ab") as log:
                self.child = subprocess.Popen(["nice", "-n", "15", *self.python(SIM, *args, *self.tools())], stdout=log, stderr=log, stdin=subprocess.DEVNULL, cwd=work, env=env, start_new_session=True, preexec_fn=lambda: A.die_with(me))
                while code is None:
                    try:
                        code = self.child.wait(timeout=max(0.1, min(PULSE, left - counted)))
                    except subprocess.TimeoutExpired:
                        tick()
                        if counted >= left:
                            self.end_child()
                            code = 98
        finally:
            self.end_child()
            tick()
            self.hours.add(job=job, seconds=round(counted, 1), code=code, at=L.now(), **({"slept_s": round(slept)} if slept else {}))
        self.flew = True
        return code

    def fly(self, job: str, *args: str, fine=(0,)) -> int:
        """0 when the job is finished; otherwise the launcher's exit code."""
        self.hours.close()
        if (c := self.ready(job)) is not None:
            return c
        self.aside(job)
        print(f"{L.now()} {job}: START", flush=True)
        try:
            code = self.run(job, *args)
        except KeyboardInterrupt:
            print("STOPPED FROM OUTSIDE; the same command goes on")
            return 3
        print(f"{L.now()} {job}: END {code}; {self.hours.used():.2f} of {V.CAP:g} hours used", flush=True)
        if code in fine:
            return 0
        if code == 98:
            return self.over(f"the {V.CAP:g} hours were used up during {job}")
        if code < 0 or code == 4:
            print(f"{job} was killed from outside (memory?); give the same command again")
            return 4
        if code == 6:
            return self.halt(job, "main line and copy disturb each other")
        print(f"STOPPED: {job} ended with {code}; see its log. Nothing further is started")
        if code in (5, 7):
            (self.out / "BROKEN").write_text(checksum() + "\n", encoding="utf-8")
        return code

    def halt(self, job: str, kinds: str) -> int:
        (self.out / "STOP").write_text(f"{job}: {kinds}\n", encoding="utf-8")
        print(f"STOP ({job}: {kinds}): the test ends here and is reported by kind; the sealed files stay closed", flush=True)
        return 6

    def reader(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(self.python("aim3_read.py", *args, *self.tools()), capture_output=True, text=True, stdin=subprocess.DEVNULL)

    def mark(self, job: str) -> None:
        (self.out / f"{job}.ok").write_text(L.now() + "\n", encoding="utf-8")

    # -- steps
    def go(self, step: str) -> int:
        for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(s, self.stop)
        try:
            return {"trial": self.trial, "plans": self.plans, "tours": self.tours}[step]()
        except KeyboardInterrupt:
            print("STOPPED FROM OUTSIDE; the same command goes on")
            return 3

    def trial(self) -> int:
        if self.ok("trial"):
            print("trial: done already")
            return 0
        if not self.flown("trial") and (c := self.fly("trial", "trial")):
            return c
        if not self.flown("trial"):
            return 7
        self.mark("trial")
        print("trial: done, main line and copy equal the record bit for bit")
        return 0

    def plans(self) -> int:
        """One place of the ten after the other. A number that gives no plan, or whose targets are out of reach or closer than 10 mm, hands its place to the next one."""
        history, gaps, used = [], {}, []
        for first in self.plan["tours"]:
            place, n = [], first
            while True:
                job = f"plan_{n}"
                made, none, gap = (self.out / "plans" / f"{x}_{n}.json" for x in ("seq", "none", "gaps"))
                if not made.is_file() and not none.is_file() and (c := self.fly(job, "plan", "--number", str(n), fine=(0, 3))):
                    return c
                why = "no plan" if none.is_file() else None
                if why is None:
                    if not gap.is_file() and (c := self.fly(f"gaps_{n}", "gaps", "--number", str(n), fine=(0, 3))):
                        return c
                    gaps[n] = json.loads(gap.read_bytes())
                    why = None if gaps[n]["ok"] else "a target is out of reach or a gap below 10 mm"
                place.append({"number": n, "why": why})
                if why is None:
                    break
                n = T3.next_after(used)
                used.append(n)
                print(f"{place[-1]['number']}: {why}; {n} takes its place", flush=True)
            history.append(place)
        data = T3.as_bytes(T3.make(self.out / "plans", gaps, history))
        T3.PLANS.mkdir(exist_ok=True)
        for t in json.loads(data)["tours"]:
            shutil.copyfile(self.out / "plans" / f"seq_{t['number']}.json", T3.PLANS / f"seq_{t['number']}.json")
        part = T3.FIXED.with_suffix(".part")
        part.write_bytes(data)
        os.replace(part, T3.FIXED)
        bad = T3.same_again(self.code)
        if bad:
            print("NOT THE SAME when made again: " + "; ".join(bad))
            return 7
        print(f"plans, angles, seconds and gaps are fixed: {T3.FIXED.name}, sha256 {T3.sha(data)}\nNow commit it together with aim3_plans/. No tour starts before that.")
        return 0

    def tours(self) -> int:
        T = json.loads(T3.FIXED.read_bytes())["tours"]
        self.hours.close()
        for i, t in enumerate(T):
            job = f"d{t['number']}"
            if self.ok(job):
                print(f"{L.now()} {job}: done already", flush=True)
            else:
                if not self.flown(job) and (c := self.fly(job, "tour", "--number", str(t["number"]))):
                    return c
                r = self.reader("check", "--number", str(t["number"]))
                print("  " + (r.stdout.strip().replace("\n", "\n  ") or "the check itself failed"), flush=True)
                if r.returncode == 3:
                    return self.halt(job, r.stdout.strip().splitlines()[-1].removeprefix("STOP: YES: "))
                if r.returncode != 0:
                    return 7
                self.mark(job)
            if i + 1 == self.plan["time_check_after"] and not (self.out / "TIME_CHECK").is_file() and (c := self.time_check(T)):
                return c
            if i + 1 == self.plan["look_after"]:
                f = self.out / "LOOK"
                if not f.is_file():
                    r = self.reader("look")
                    if r.returncode != 0 or r.stdout.strip() not in ("go on", "end"):
                        print("THE LOOK FAILED: " + (r.stderr.strip().splitlines() or ["no reason given"])[-1][:200])
                        return 7
                    f.write_text(r.stdout.strip() + "\n", encoding="utf-8")
                word = f.read_text(encoding="utf-8").strip()
                print(f"{L.now()} the look after five tours: {word}", flush=True)
                if word == "end":
                    return self.report("--ended")
        return self.report()

    def time_check(self, T: list) -> int:
        """Page, section 7: hours per simulated second of the three flights, times the seconds of the other seven, plus all hours used."""
        n = self.plan["time_check_after"]
        flown = [json.loads((self.out / f"d{t['number']}/flight.json").read_bytes()) for t in T[:n]]
        three, sim = sum(self.hours.of(f"d{t['number']}") for t in T[:n]), sum(x["sim_s"] + sum(x["copies_sim_s"].values()) for x in flown)
        rest = sum(t["seconds"] + sum(t["seconds_copies"].values()) for t in T[n:])
        good, used = V.fits(self.hours.used(), three, sim, rest), self.hours.used()
        print(f"{L.now()} after {n} tours: {used:.1f} hours used, {three / sim * rest:.1f} more to be expected, limit {V.CAP:g}: " + ("go on" if good else "ten tours do not fit"), flush=True)
        if not good:
            return self.over("after the third tour: ten tours do not fit into the hours")
        (self.out / "TIME_CHECK").write_text("go on\n", encoding="utf-8")
        return 0

    def report(self, *how: str) -> int:
        f = self.out / "REPORT.json"
        c = self.reader("report", *how)
        if c.returncode != 0:
            print("THE REPORT FAILED: " + (c.stderr.strip().splitlines() or ["no reason given"])[-1][:200])
            return 7
        part = f.with_suffix(".part")
        part.write_text(json.dumps({**json.loads(c.stdout), "machine_hours": round(self.hours.used(), 2), "starts": [{k: x.get(k) for k in ("job", "code", "seconds", "slept_s", "note") if x.get(k) is not None} for x in self.hours.lines() if "seconds" in x]}, indent=1) + "\n", encoding="utf-8")
        os.replace(part, f)
        print(f"the test is done; report: {f}\nThe work stops here. The report is committed unchanged, and the user decides.")
        return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--step", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--approval")
    ap.add_argument("--reviewed")
    ap.add_argument("--fixed")
    ap.add_argument("--code", type=Path, default=Path("/mnt/c/dev/Rubiknetic"))
    ap.add_argument("--out", type=Path, default=HERE / "out" / "aim3")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--decisions", type=Path, default=Path("/mnt/c/dev/Rubiknetic/docs/DECISION_LOG.md"))
    a = ap.parse_args(argv)
    x = Launch(a.code, a.out, a.python)
    why = x.before(a.step)
    if a.dry_run:
        notes = [why, approved(ROW, a.decisions), agreed(a.code, checksum()), committed(a.code, a.fixed) if a.step == "tours" else None, x.busy(), f"left behind: {left_behind()}" if left_behind() else None]
        c = subprocess.run(x.python(SIM, "dry", "--code", str(a.code)), stdin=subprocess.DEVNULL).returncode
        if c == 0 and not x.busy():                                                                 # loads the real robot program; a simulation step would raise an error
            c = subprocess.run(["nice", "-n", "15", *x.python(SIM, "load", "--code", str(a.code))], stdin=subprocess.DEVNULL, cwd="/tmp", env={**os.environ, "OMP_NUM_THREADS": "1", "PYTHONPATH": str(a.code / "src")}).returncode
        print(f"hours used: {x.hours.used():.2f} of {V.CAP:g}; checksum of the programs: {checksum()}")
        for n in filter(None, notes):
            print(f"  still missing or in the way: {n}")
        good = c == 0 and not any(notes)
        print("READY" if good else "NOT READY")
        return 0 if good else 2
    why = why or approved(a.approval, a.decisions) or agreed(a.code, a.reviewed) or (committed(a.code, a.fixed) if a.step == "tours" else None)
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
    return x.go(a.step)


if __name__ == "__main__":
    sys.exit(main())
