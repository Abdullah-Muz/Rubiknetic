"""D47 step 24 (DEVELOPMENT; UNSCORED): takes several camera setups through one after the other, by itself: pictures (three parts), verdict, score, then the next rig. Every step is a process of its own; this one only
watches. It goes on where it was stopped, and it never makes a verdict twice. Rules: STEP24_R6_PROTOCOL.md sections 5 and 6. Started by run_rigs.sh.

  python step24_run.py R6 --approval P-NNN [P-MMM] --reader-agreed COMMIT        exit 0: finished, or ended by a rule (see the summary)   1: a step failed   3: not now   4: not allowed   5: a limit is reached
  python step24_run.py R6 --status

Kept in <folder>/journal.jsonl, one line per event, each with the checksum of the line before. A step counts as done only if its files are the ones whose checksums stand there."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import step24_plan as PL  # noqa: E402

STEPS = ("pictures-0", "pictures-1", "pictures-2", "verdict", "score")
SECONDS = {"pictures-0": 900, "pictures-1": 900, "pictures-2": 300, "verdict": 900, "score": 600}     # about five times the time in R5
NOT_NOW, BEAT = 3, 10.0
DONE, FAILED, LATER, REFUSED, LIMIT = 0, 1, 3, 4, 5


class Stop(Exception):
    def __init__(self, code: int, why: str):
        super().__init__(why)
        self.code = code


class Journal:
    """Events of one trial. A line that was changed, taken out or added by hand is noticed; a last line that was cut off by a power failure is dropped.
    ``look``: only read, for the status beside a running trial."""

    def __init__(self, path: Path, look: bool = False):
        self.path, self.rows, self.last = path, [], "0" * 64
        if not look:
            path.parent.mkdir(parents=True, exist_ok=True)
        raw = path.read_bytes() if path.exists() else b""
        good = raw[:raw.rfind(b"\n") + 1]
        for line in good.splitlines():
            x = json.loads(line)
            if x.pop("before") != self.last:
                raise Stop(REFUSED, f"the journal is damaged after line {len(self.rows)}")
            self.rows.append(x)
            self.last = hashlib.sha256(line).hexdigest()
        if good != raw and not look:
            with open(path, "r+b") as f:
                f.truncate(len(good))

    def write(self, **x) -> None:
        line = json.dumps({**x, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "before": self.last}).encode()
        with open(self.path, "ab") as f:
            f.write(line + b"\n")
            f.flush()
            os.fsync(f.fileno())
        self.last = hashlib.sha256(line).hexdigest()
        x = json.loads(line)
        x.pop("before")
        self.rows.append(x)

    def of(self, event: str) -> list[dict]:
        return [x for x in self.rows if x["event"] == event]


def outputs(step: str) -> list[str]:
    return PL.saved(int(step[-1])) if step.startswith("pictures") else [PL.VERDICT if step == "verdict" else PL.SCORE]


def last_file(step: str) -> str:
    """The file that a step writes last: with it the step is complete, even if nobody noted it."""
    return f"{PL.stem(int(step[-1]))}_inputs.json" if step.startswith("pictures") else outputs(step)[0]


def commands(trial: PL.Trial, n: int, step: str) -> list[str]:
    name, part = ("step24_render.py", [step[-1]]) if step.startswith("pictures") else (f"step24_{step}.py", [])
    return [sys.executable, "-B", str(HERE / name), trial.name, str(n), *part]


class Runner:
    def __init__(self, trial: PL.Trial, code: str, command=commands, seconds: dict | None = None, beat: float = BEAT, look: bool = False):
        self.trial, self.code, self.command, self.seconds, self.beat = trial, code, command, seconds or SECONDS, beat
        self.j = Journal(trial.folder / "journal.jsonl", look)
        self.alive = trial.folder / "alive.json"

    # ------------------------------------------------------------------------------------------- what is there
    def done(self, n: int, step: str) -> dict | None:
        rows = [x for x in self.j.of("done") if (x["rig"], x["step"]) == (n, step)]
        return rows[-1] if rows else None

    def check_files(self) -> None:
        """Every file of a finished step is still the one that was noted."""
        for x in self.j.of("done"):
            for name, h in x["files"].items():
                f = self.trial.rig(x["rig"]) / name
                if not f.exists() or PL.sha256(f) != h:
                    raise Stop(REFUSED, f"rig {x['rig']}: {name} is not the file that was saved")

    def used(self) -> float:
        """Working time so far in seconds, lost time included."""
        return sum(x.get("seconds", 0.0) for x in self.j.rows)

    def note_done(self, n: int, step: str, seconds: float, **more) -> None:
        home = self.trial.rig(n)
        missing = [x for x in outputs(step) if not (home / x).exists()]
        if missing:
            self.j.write(event="failed", rig=n, step=step, seconds=round(seconds, 1), why=f"files are missing: {missing}", code=self.code)
            raise Stop(FAILED, f"rig {n}, {step}: files are missing: {missing}")
        self.j.write(event="done", rig=n, step=step, seconds=round(seconds, 1), files={x: PL.sha256(home / x) for x in outputs(step)}, code=self.code, **more)

    # ------------------------------------------------------------------------------------------- start
    def begin(self) -> None:
        self.check_files()
        if self.j.of("end"):
            raise Stop(REFUSED, "this trial is finished; its results are final")
        open_step = self.j.rows[-1] if self.j.rows and self.j.rows[-1]["event"] == "begin" else None
        if open_step:                                                    # the last start was cut off: its time counts up to the last sign of life
            t = json.loads(self.alive.read_text())["seconds"] if self.alive.exists() else 0.0
            self.j.write(event="lost", rig=open_step["rig"], step=open_step["step"], seconds=round(t, 1))
        broken = self.j.of("failed")
        if broken and broken[-1]["code"] == self.code:
            raise Stop(REFUSED, f"rig {broken[-1]['rig']}, {broken[-1]['step']} has failed with this code ({broken[-1]['why']}): repair it and let the second reader read it again")
        if len({x["code"] for x in broken}) >= 2:
            raise Stop(REFUSED, "a repair was made once already and failed too; there is no second one")
        if len(self.j.of("start")) >= self.trial.max_starts:
            raise Stop(LIMIT, f"{self.trial.max_starts} starts are used up")
        self.j.write(event="start", number=len(self.j.of("start")) + 1, code=self.code, lists=PL.sha256(self.trial.poses))
        if len({x["lists"] for x in self.j.of("start")}) != 1:
            raise Stop(REFUSED, "the pose lists are not those of the first start")

    # ------------------------------------------------------------------------------------------- one step
    def step(self, n: int, step: str) -> None:
        home = self.trial.rig(n)
        if (home / last_file(step)).exists():                            # finished, but the note is missing: take it as it is. Never a second verdict
            self.note_done(n, step, 0.0, found=True)
            return
        left = 3600 * self.trial.max_hours - self.used()
        if left <= 0:
            raise Stop(LIMIT, f"{self.trial.max_hours} hours are used up")
        limit = min(self.seconds[step], left)
        home.mkdir(parents=True, exist_ok=True)
        self.j.write(event="begin", rig=n, step=step)
        t0, why = time.monotonic(), None
        with open(home / f"{step}.log", "ab") as log:
            p = subprocess.Popen(self.command(self.trial, n, step), stdout=log, stderr=subprocess.STDOUT, cwd=str(HERE.parents[1]))
            try:
                while True:
                    self.sign(time.monotonic() - t0)
                    try:
                        rc = p.wait(timeout=min(self.beat, max(0.05, limit - (time.monotonic() - t0))))
                        break
                    except subprocess.TimeoutExpired:
                        if time.monotonic() - t0 >= limit:
                            why = f"longer than {limit:.0f} s"
                            self.end(p)
                            rc = -1
                            break
            except KeyboardInterrupt:
                self.end(p)
                self.j.write(event="stopped", rig=n, step=step, seconds=round(time.monotonic() - t0, 1), why="stopped by hand")
                raise Stop(LATER, "stopped by hand; the same command goes on") from None
        sec = time.monotonic() - t0
        if rc == 0 or (home / last_file(step)).exists():                 # a verdict that was written counts, whatever came after it
            self.note_done(n, step, sec, **({} if rc == 0 else {"exit": rc}))
            return
        if rc == NOT_NOW:
            self.j.write(event="later", rig=n, step=step, seconds=round(sec, 1))
            raise Stop(LATER, f"rig {n}, {step}: not now (see {step}.log)")
        killed = rc < 0 and why is None                                  # ended from outside, for example for lack of memory: may be started again
        why = why or f"exit {rc}"
        self.j.write(event="stopped" if killed else "failed", rig=n, step=step, seconds=round(sec, 1), why=why, code=self.code)
        raise Stop(LATER if killed else FAILED, f"rig {n}, {step}: {why} (see {step}.log)")

    def sign(self, seconds: float) -> None:
        self.alive.write_text(json.dumps({"seconds": seconds}))

    @staticmethod
    def end(p: subprocess.Popen) -> None:
        """Ends the process that this program has started, and only that."""
        p.send_signal(signal.SIGTERM)
        try:
            p.wait(timeout=15)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()

    # ------------------------------------------------------------------------------------------- all rigs
    def outcome(self, n: int) -> dict | None:
        f = self.trial.rig(n) / PL.SCORE
        return json.loads(f.read_text(encoding="utf-8")) if self.done(n, "score") else None

    def run(self, summary) -> dict:
        self.begin()
        for n in range(len(self.trial.seeds)):
            for s in STEPS:
                if not self.done(n, s):
                    self.step(n, s)
                    print(f"rig {n}: {s} done, {self.used() / 60:.1f} minutes in all", flush=True)
            if self.outcome(n)["outcome"] == "FAIL, SERIOUS":
                break                                                    # rule of the protocol: nothing more is drawn after a bad setup was accepted
        per = [self.outcome(n) for n in range(len(self.trial.seeds))]
        times = [{s: self.done(n, s)["seconds"] for s in STEPS if self.done(n, s)} for n in range(len(self.trial.seeds))]
        r = summary(self.trial, per, {"seconds_per_rig": times, "minutes_in_all": round(self.used() / 60, 1), "starts": len(self.j.of("start")), "steps_lost_or_repeated": len(self.j.of("lost")) + len(self.j.of("stopped")) + len(self.j.of("failed")),
                                      "codes": sorted({x["code"] for x in self.j.of("start")})})
        if not self.trial.summary.exists():
            tmp = self.trial.summary.with_suffix(".tmp")
            tmp.write_text(json.dumps(r, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
            os.replace(tmp, self.trial.summary)
        self.j.write(event="end", outcome=r["outcome"], summary=PL.sha256(self.trial.summary))
        return r


def status(trial: PL.Trial) -> None:
    r = Runner(trial, "", look=True)
    print(f"{len(r.j.of('start'))} of {trial.max_starts} starts, {r.used() / 60:.1f} of {60 * trial.max_hours:.0f} minutes, finished: {bool(r.j.of('end'))}")
    for n in range(len(trial.seeds)):                                    # steps only; verdicts and outcomes are not shown before the end
        print(f"rig {n}:", ", ".join(s for s in STEPS if r.done(n, s)) or "nothing yet")
    print("last:", {k: v for k, v in r.j.rows[-1].items() if k != "files"} if r.j.rows else None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("trial", choices=sorted(PL.TRIALS))
    ap.add_argument("--approval", nargs="+", default=[])
    ap.add_argument("--reader-agreed", default="", metavar="COMMIT")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args()
    trial = PL.TRIALS[a.trial]
    try:
        if a.status:
            status(trial)
            return DONE
        import step24_gate as G
        import step24_score as SC
        code, why, read = G.gate(trial, a.approval, a.reader_agreed)
        print({0: "GO", LATER: "NOT NOW", REFUSED: "NOT ALLOWED"}[code], *why, sep="\n  ", flush=True)
        if code:
            return code
        r = Runner(trial, read).run(SC.summary)
        print("FINISHED:", r["outcome"], "-", r["words"], "|", r["outcomes"])
        return DONE
    except Stop as e:
        print({LATER: "STOPPED, may go on later:", FAILED: "STEP FAILED, change nothing, report:", REFUSED: "NOT ALLOWED:", LIMIT: "LIMIT REACHED, report:"}[e.code], e)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
