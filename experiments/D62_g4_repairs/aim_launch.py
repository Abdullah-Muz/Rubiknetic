"""D62, aiming (P-243): starts the trial and step 1, one replay after another, keeps the sum of hours, shows no value (DEVELOPMENT; UNSCORED; 2026-12-24).

  python -B aim_launch.py --step trial --dry-run
  python -B aim_launch.py --step trial --approval P-243 --reviewed SUM
  python -B aim_launch.py --step step1 --approval P-243 --reviewed SUM
SUM: the checksum over all program files that the reviewer has read; ``--dry-run`` prints the present one. A changed file needs a new look.
Only ``trial`` and ``step1`` exist. It refuses without row P-243, without the reviewed checksum, while another simulation of this project runs, below 5000 MB, before the trial is complete, after a hard stop, and if a job
could end above 5.0 hours, counted from the trial on, failed starts too, reckoned at 22 s per simulated second.
Stop: Ctrl-C. The same command goes on: finished jobs are skipped, an interrupted one begins from its start, its old files are renamed, unread. The third interruption pauses the work.
Exit codes: 0 done; 2 refused; 3 stopped from outside; 4 one more try; 5 program error or not equal to the record; 6 hard stop; 7 something could not be saved or read.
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
import press_launch as L  # noqa: E402    (processes, memory, hours)

ROW, PAGE, STEPS, TRIES = "P-243", "DESIGN_AIM_V2.md", ("trial", "step1"), 3
FILES = ("aim_table.py", "aim_table.json", "aim_table.sha256", "aim_hand.py", "aim_plan.json", "seq_tour_aim.py", "aim_replay.py", "aim_read.py", "aim_launch.py", "press_files.py", "press_replay.py", "press_read.py", "press_launch.py",
         "press_rule.py", "press_blobs_49cac47f.tsv", "../D61_g6_long_plans/core_rotation_study.py", "../D61_g6_long_plans/arm_b_last_joint.py", "../D61_g6_long_plans/joint_kinematics.py")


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
    if PAGE not in lines[0] or "step 1" not in lines[0]:
        return f"{ROW} does not name {PAGE} and step 1"
    if not re.search(r"\| \*\*APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)\*\* \|\s*$", lines[0]):
        return f"the status of {ROW} is not **APPROVED (USER DECISION yyyy-mm-dd)**"
    return None


class Hours(L.Hours):
    def used(self) -> float:
        return super().used() - L.PART_1_H                       # nothing is counted from before the trial


class Launch:
    def __init__(self, code: Path, out: Path, python: str, plan: dict):
        self.code, self.out, self.exe, self.plan, self.hours, self.child, self.stopped = code, out, python, plan, Hours(out), None, False

    def python(self, script: str, *args: str) -> list[str]:
        return [self.exe, "-B", "-u", str(HERE / script), *args]

    def tools(self) -> list[str]:
        return ["--code", str(self.code), "--out", str(self.out)]

    def before(self, step: str) -> str | None:
        if step not in STEPS or set(self.plan["steps"]) != set(STEPS):
            return f"only {' and '.join(STEPS)} can be started; step 2 is not covered by {ROW}"
        if (self.out / "HARD_STOP").exists():
            return "a hard stop has ended the work"
        if step == "step1" and not (self.out / "trial.ok").is_file():
            return "the trial is not complete"
        if step == "step1" and (self.out / "REPORT_step1.json").exists():
            return "step 1 is done and reported; the work stops here"
        return None

    def ready(self, job: str) -> str | None:
        if (o := L.others()):
            return "another simulation of this project is active: " + "; ".join(o)
        if (mb := L.available_mb()) < L.MIN_MB:
            return f"only {mb} MB available"
        used, cap = self.hours.used(), self.plan["cap_hours"]
        if used + self.plan["jobs"][job]["sim_s"] * self.plan["seconds_per_simulated_second_reckoned_with"] / 3600 > cap:
            return f"{job} could end above {cap:g} hours ({used:.2f} used)"
        if len(list(self.out.glob(f"{job}__interrupted_*.log"))) >= TRIES:
            return f"{job} was interrupted {TRIES} times: the work pauses for a report"
        return None

    aside = L.Launch.aside

    def stop(self, *_):
        if self.child and self.child.poll() is None:
            os.killpg(self.child.pid, signal.SIGTERM)
        raise KeyboardInterrupt

    def simulate(self, job: str) -> int:
        work = self.out / "_work"
        work.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONPATH": str(self.code / "src")}
        t0, left, code = time.time(), (self.plan["cap_hours"] - self.hours.used()) * 3600, None
        self.hours.add(job=job, begin=t0, log=f"{job}.log", at=L.now())
        with open(self.out / f"{job}.log", "ab") as log:
            self.child = subprocess.Popen(["nice", "-n", "15", *self.python("aim_replay.py", "run", "--job", job, *self.tools())], stdout=log, stderr=log, stdin=subprocess.DEVNULL, cwd=work, env=env, start_new_session=True)
            try:
                code = self.child.wait(timeout=max(1.0, left))
            except subprocess.TimeoutExpired:
                os.killpg(self.child.pid, signal.SIGTERM)
                self.child.wait()
                code = 2
                print(f"{job}: the hours are used up; stopped", flush=True)
            finally:
                self.hours.add(job=job, end=time.time(), seconds=time.time() - t0, code=code, at=L.now())
        return code

    def go(self, step: str) -> int:
        signal.signal(signal.SIGTERM, self.stop)
        signal.signal(signal.SIGINT, self.stop)
        for job in self.plan["steps"][step]:
            if (self.out / f"{job}.ok").is_file():
                print(f"{L.now()} {job}: done already", flush=True)
                continue
            if (why := self.ready(job)):
                print(f"REFUSED: {why}")
                return 2
            self.aside(job)
            print(f"{L.now()} {job}: START", flush=True)
            try:
                code = self.simulate(job)
            except KeyboardInterrupt:
                print("STOPPED FROM OUTSIDE; the same command goes on")
                return 3
            print(f"{L.now()} {job}: END {code}; {self.hours.used():.2f} of {self.plan['cap_hours']:g} hours used", flush=True)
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
                print("HARD STOP: the work ends here and is reported")
                return 6
        return self.report() if step == "step1" else 0

    def report(self) -> int:
        f = self.out / "REPORT_step1.json"
        c = subprocess.run(self.python("aim_read.py", "step1", *self.tools()), capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if c.returncode != 0:
            print("THE REPORT FAILED: " + (c.stderr.strip().splitlines() or ["no reason given"])[-1][:200])
            return 7
        part = f.with_suffix(".part")
        part.write_text(json.dumps({**json.loads(c.stdout), "machine_hours": round(self.hours.used(), 2)}, indent=1) + "\n", encoding="utf-8")
        os.replace(part, f)
        print(f"step 1 is done; report: {f}\nThe work stops here. Step 2 needs the user's own word; the sealed files stay closed.")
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
        print(f"hours used: {x.hours.used():.2f} of {x.plan['cap_hours']:g}; next job: {first}; checksum of the programs: {checksum()}")
        print("READY" if not why and c.returncode == 0 else f"NOT READY: {why or 'inputs'}")
        return 0 if not why and c.returncode == 0 else 2
    why = why or approved(a.approval, a.decisions) or (None if a.reviewed == checksum() else "--reviewed is not the checksum of the present program files")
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
