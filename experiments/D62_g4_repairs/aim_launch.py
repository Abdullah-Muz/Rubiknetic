"""D62, aiming: starts step 2 (P-246), one replay after another, keeps its own sum of hours, shows no value (DEVELOPMENT; UNSCORED; 2026-12-25). The trial and step 1 (P-243) are done and cannot be started any more.

  python -B aim_launch.py --step step2 --dry-run
  python -B aim_launch.py --step step2 --approval P-246 --reviewed SUM
SUM: the checksum over all program files that the reviewer has read; ``--dry-run`` prints the present one. A changed file needs a new look.
It refuses every other step; without row P-246; without the reviewed checksum; before step 1 is complete and reported with the word REPORT; while another simulation of this project runs or a replay was left behind; below
5000 MB; after a hard stop; and if a job could end above 10.0 hours of step 2, failed and cut-off starts counted, reckoned at 22 s per simulated second. At 10.0 hours a running job is ended.
Stop: Ctrl-C. The same command goes on: finished jobs are skipped, an interrupted one begins from its start, its old files are renamed, unread. The third interruption of a job pauses the work.
If this program is killed, the replay and its branch are ended by the kernel, and the time counts up to the last sign of life (every 15 s).
Exit codes: 0 done; 2 refused, or the hours are used up; 3 stopped from outside; 4 one more try; 5 program error or not equal to the record; 6 hard stop; 7 something could not be saved or read.
"""
from __future__ import annotations

import argparse
import hashlib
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
import aim_replay as A  # noqa: E402
import press_launch as L  # noqa: E402    (processes, memory, hours)

ROW, PAGE, STEP, TRIES, PULSE = "P-246", "DESIGN_AIM_V2.md", "step2", 3, 15.0
FILES = ("aim_table.py", "aim_table.json", "aim_table.sha256", "aim_table_step2.py", "aim_table_step2.json", "aim_table_step2.sha256", "aim_hand.py", "aim_plan.json", "seq_tour_aim.py", "aim_replay.py", "aim_read.py", "aim_launch.py",
         "press_files.py", "press_replay.py", "press_read.py", "press_launch.py", "press_rule.py", "press_blobs_49cac47f.tsv", "results/aim_numbers_2026-12-24.json", "../D61_g6_long_plans/core_rotation_study.py",
         "../D61_g6_long_plans/arm_b_last_joint.py", "../D61_g6_long_plans/joint_kinematics.py")


def checksum(here: Path = HERE) -> str:
    h = hashlib.sha256()
    for f in FILES:
        h.update(f.encode() + b"\0" + hashlib.sha256((here / f).read_bytes().replace(b"\r\n", b"\n")).digest())
    return h.hexdigest()[:16]


def approved(row: str | None, log: Path) -> str | None:
    if row != ROW:
        return f"needs --approval {ROW}"
    lines = [x for x in log.read_text(encoding="utf-8").splitlines() if x.startswith(f"| {ROW} |")]
    if len(lines) != 1:
        return f"{log} does not have exactly one row {ROW}"
    if PAGE not in lines[0] or "step 2" not in lines[0]:
        return f"{ROW} does not name {PAGE} and step 2"
    if not re.search(r"\| \*\*APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)\*\* \|\s*$", lines[0]):
        return f"the status of {ROW} is not **APPROVED (USER DECISION yyyy-mm-dd)**"
    return None


def left_behind(proc: Path = Path("/proc")) -> list[str]:
    """Replays of this work that still run, whoever started them. Asked only when no replay of this launcher runs."""
    out = []
    for d in proc.glob("[0-9]*"):
        try:
            cmd = (d / "cmdline").read_bytes().split(b"\0")
            state = (d / "stat").read_text().rsplit(")", 1)[1].split()[0]
        except (OSError, IndexError):
            continue
        if state != "Z" and any(c.endswith(b"aim_replay.py") for c in cmd) and b"run" in cmd:
            out.append(d.name)
    return sorted(out, key=int)


class Hours(L.Hours):
    """Step 2 has a file of its own: nothing of P-243 is counted here, and nothing of step 2 there."""

    def __init__(self, out: Path):
        super().__init__(out)
        self.file = out / "HOURS_step2.jsonl"

    def alive(self, job: str) -> Path:
        return self.out / f"{job}.alive"

    def used(self) -> float:
        return super().used() - L.PART_1_H

    def _lost(self, e) -> float:
        """A start without an end: up to the last sign of life, and one pulse more."""
        if e is None:
            return 0.0
        seen = [p.stat().st_mtime for p in (self.alive(e["job"]), self.out / e["log"]) if p.is_file()]
        return max(0.0, max([e["begin"], *seen]) - e["begin"]) + PULSE

    def open_job(self) -> dict | None:
        """The last line, if it is a start."""
        lines = [json.loads(x) for x in self.file.read_text(encoding="utf-8").splitlines()] if self.file.is_file() else []
        return lines[-1] if lines and "begin" in lines[-1] else None

    def close(self) -> None:
        """A start that was cut off gets its end line before anything new begins, so that later signs of life are not taken for its own."""
        if (e := self.open_job()):
            s = self._lost(e)
            self.add(job=e["job"], end=e["begin"] + s, seconds=s, code=None, at=L.now(), note="cut off without an end; counted up to the last sign of life")
            print(f"{e['job']}: its last start was cut off; {s / 3600:.2f} hours are counted", flush=True)


class Launch:
    def __init__(self, code: Path, out: Path, python: str, plan: dict):
        self.code, self.out, self.exe, self.plan, self.hours, self.child, self.cap = code, out, python, plan, Hours(out), None, plan["cap_hours"][STEP]

    def python(self, script: str, *args: str) -> list[str]:
        return [self.exe, "-B", "-u", str(HERE / script), *args]

    def tools(self) -> list[str]:
        return ["--code", str(self.code), "--out", str(self.out)]

    def before(self, step: str) -> str | None:
        if step != STEP:
            return f"only {STEP} can be started; the trial and step 1 are done, nothing else is covered by {ROW}"
        if (self.out / "HARD_STOP").exists():
            return "a hard stop has ended the work"
        report = self.out / "REPORT_step1.json"
        if any(not (self.out / f"{j}.ok").is_file() for s in ("trial", "step1") for j in self.plan["steps"][s]) or not report.is_file():
            return "step 1 is not complete and reported"
        if json.loads(report.read_bytes()).get("word") != "REPORT":
            return "the word after step 1 was not REPORT"
        for s in ("step1",):                                                     # the sealed files must be there; they are not opened
            for j in self.plan["steps"][s]:
                for t in self.plan["jobs"][j]["tags"]:
                    if any(not (f := self.out / j / f"{A.name_of(t, 'aimed')}{e}").is_file() or not f.stat().st_size for e in (".json", ".npz")):
                        return f"a sealed file of {j} is missing"
        if (self.out / "REPORT_step2.json").exists():
            return "step 2 is done and reported; the work stops here"
        return None

    def ready(self, job: str) -> str | None:
        if (o := left_behind()):
            if (j := self.hours.open_job()):
                self.hours.alive(j["job"]).touch()                                     # it still uses hours: they count up to now
            return f"a replay was left behind and still runs (process {', '.join(o)}); it uses hours. End it (kill {o[0]}) and give the same command again"
        if (o := L.others()):
            return "another simulation of this project is active: " + "; ".join(o)
        if (mb := L.available_mb()) < L.MIN_MB:
            return f"only {mb} MB available"
        used = self.hours.used()
        if used + self.plan["jobs"][job]["sim_s"] * self.plan["seconds_per_simulated_second_reckoned_with"] / 3600 > self.cap:
            return f"{job} could end above {self.cap:g} hours ({used:.2f} used). The sealed files stay closed; report it"
        if len(list(self.out.glob(f"{job}__interrupted_*.log"))) >= TRIES:
            return f"{job} was interrupted {TRIES} times: the work pauses for a report"
        return None

    aside = L.Launch.aside

    def end_child(self) -> None:
        """Ends the replay with its branch: first asked, after 10 s forced."""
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

    def simulate(self, job: str) -> int:
        work = self.out / "_work"
        work.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONPATH": str(self.code / "src")}
        left, t0, code, me = (self.cap - self.hours.used()) * 3600, time.time(), None, os.getpid()
        pulse = self.hours.alive(job)
        self.hours.add(job=job, begin=t0, log=f"{job}.log", at=L.now())
        pulse.touch()
        try:
            with open(self.out / f"{job}.log", "ab") as log:
                self.child = subprocess.Popen(["nice", "-n", "15", *self.python("aim_replay.py", "run", "--job", job, *self.tools())], stdout=log, stderr=log, stdin=subprocess.DEVNULL, cwd=work, env=env, start_new_session=True,
                                              preexec_fn=lambda: A.die_with(me))
                while code is None:
                    try:
                        code = self.child.wait(timeout=max(0.1, min(PULSE, left - (time.time() - t0))))
                    except subprocess.TimeoutExpired:
                        pulse.touch()
                        if time.time() - t0 >= left:
                            self.end_child()
                            code = 2
                            print(f"{job}: the {self.cap:g} hours are used up; the job was ended. The sealed files stay closed; report it", flush=True)
        finally:
            self.end_child()
            self.hours.add(job=job, end=time.time(), seconds=time.time() - t0, code=code, at=L.now())
        return code

    def go(self, step: str) -> int:
        for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(s, self.stop)
        for job in self.plan["steps"][step]:
            if (self.out / f"{job}.ok").is_file():
                print(f"{L.now()} {job}: done already", flush=True)
                continue
            if (why := self.ready(job)):
                print(f"REFUSED: {why}")
                return 2
            self.hours.close()
            self.aside(job)
            print(f"{L.now()} {job}: START", flush=True)
            try:
                code = self.simulate(job)
            except KeyboardInterrupt:
                print("STOPPED FROM OUTSIDE; the same command goes on")
                return 3
            print(f"{L.now()} {job}: END {code}; {self.hours.used():.2f} of {self.cap:g} hours used", flush=True)
            if code < 0 or code == 4:
                print(f"{job} was killed from outside; give the same command again")
                return 4
            if code != 0:
                print(f"STOPPED: {job} ended with {code}; see its log. Nothing further is started")
                return code
            c = subprocess.run(self.python("aim_read.py", "check", "--job", job, *self.tools()), capture_output=True, text=True, stdin=subprocess.DEVNULL)
            print("  " + (c.stdout.strip().replace("\n", "\n  ") or "the check itself failed"), flush=True)
            if c.returncode not in (0, 3):
                return 7
            (self.out / f"{job}.ok").write_text(L.now() + "\n", encoding="utf-8")
            if c.returncode == 3:
                (self.out / "HARD_STOP").write_text(f"{job}\n", encoding="utf-8")
                print("HARD STOP: the work ends here and is reported; the sealed files stay closed")
                return 6
        return self.report()

    def report(self) -> int:
        """Only now are the sealed files opened, by the reading program. Shown is where the report lies, not what it says."""
        f = self.out / "REPORT_step2.json"
        c = subprocess.run(self.python("aim_read.py", "step2", *self.tools()), capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if c.returncode != 0:
            print("THE REPORT FAILED: " + (c.stderr.strip().splitlines() or ["no reason given"])[-1][:200])
            return 7
        part = f.with_suffix(".part")
        part.write_text(json.dumps({**json.loads(c.stdout), "machine_hours_of_step_2": round(self.hours.used(), 2)}, indent=1) + "\n", encoding="utf-8")
        os.replace(part, f)
        print(f"step 2 is done; report: {f}\nThe work stops here. The report is committed unchanged, and the user decides.")
        return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--step", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--approval")
    ap.add_argument("--reviewed")
    ap.add_argument("--code", type=Path, default=Path("/mnt/c/dev/Rubiknetic"))
    ap.add_argument("--out", type=Path, default=HERE / "out" / "aim")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--decisions", type=Path, default=Path("/mnt/c/dev/Rubiknetic/docs/DECISION_LOG.md"))
    a = ap.parse_args(argv)
    x = Launch(a.code, a.out, a.python, json.loads((HERE / "aim_plan.json").read_bytes()))
    why = x.before(a.step)
    if a.dry_run:
        why = why or approved(ROW, a.decisions)
        first = None if why else next((j for j in x.plan["steps"][a.step] if not (a.out / f"{j}.ok").is_file()), None)
        why = why or (x.ready(first) if first else None)
        c = subprocess.run(x.python("aim_replay.py", "dry", "--code", str(a.code)), stdin=subprocess.DEVNULL)
        if c.returncode == 0 and not why:
            c = subprocess.run(["nice", "-n", "15", *x.python("aim_replay.py", "load", "--code", str(a.code))], stdin=subprocess.DEVNULL, cwd="/tmp", env={**os.environ, "OMP_NUM_THREADS": "1", "PYTHONPATH": str(a.code / "src")})
        print(f"hours of step 2 used: {x.hours.used():.2f} of {x.cap:g}; next job: {first}; checksum of the programs: {checksum()}")
        print("READY" if not why and c.returncode == 0 else f"NOT READY: {why or 'inputs'}")
        return 0 if not why and c.returncode == 0 else 2
    why = why or approved(a.approval, a.decisions) or (None if a.reviewed == checksum() else "--reviewed is not the checksum of the present program files")
    if why:
        print(f"REFUSED: {why}")
        return 2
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
