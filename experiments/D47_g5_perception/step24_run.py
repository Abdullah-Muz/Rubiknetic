"""D47 step 24 (DEVELOPMENT; UNSCORED): takes several camera setups through one after the other, by itself: pictures (three parts), verdict, score, then the next rig. Every step is a process of its own; this one only
watches. It goes on where it was stopped, and it never makes a verdict twice. Rules: STEP24_R6_PROTOCOL.md sections 5 and 6. Started by run_rigs.sh.

  python step24_run.py R6 --approval P-NNN [P-MMM] --reader-agreed COMMIT        exit 0: finished, or ended by a rule (see the summary)   1: a step failed   3: not now   4: not allowed   5: a limit is reached
  python step24_run.py R6 --status
  python step24_run.py R6 --close [--because TEXT]      works out the outcome from what exists and ends the trial for good. The program does this by itself when it can never go on (a limit, a second failure, pictures that are
                                                        not valid); by hand it is for a failure that nobody repairs. While the trial could still go on, a reason has to be given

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
NOT_NOW, INVALID, BEAT = 3, 6, 10.0
OUTSIDE = (signal.SIGKILL, signal.SIGTERM, signal.SIGINT, signal.SIGHUP)      # only these come from somebody else; a crash (SIGSEGV, SIGABRT, SIGBUS, SIGFPE, ...) is the program's own fault
DONE, FAILED, LATER, REFUSED, LIMIT = 0, 1, 3, 4, 5


class Stop(Exception):
    """``final``: the trial can never go on, so its outcome is worked out from what exists."""

    def __init__(self, code: int, why: str, final: bool = False):
        super().__init__(why)
        self.code, self.final = code, final


def memory() -> dict:
    """What the system says about memory. A SIGKILL does not name its sender; if the kernel has ended processes for lack of memory during the step, its counter has gone up."""
    try:
        v = dict(x.split() for x in Path("/proc/vmstat").read_text().splitlines())
        m = next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable"))
        return {"oom_kills": int(v.get("oom_kill", 0)), "available_mb": int(m) // 1024}
    except (OSError, ValueError, StopIteration):
        return {}


def head() -> str:
    import step20_code_state as CS
    return CS._git("rev-parse", "HEAD").strip()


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
        with PL.patient(lambda: open(self.path, "ab")) as f:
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
    def __init__(self, trial: PL.Trial, code: str, command=commands, seconds: dict | None = None, beat: float = BEAT, look: bool = False, commit=lambda: ""):
        self.trial, self.code, self.command, self.seconds, self.beat, self.commit = trial, code, command, seconds or SECONDS, beat, commit
        self.j = Journal(trial.folder / "journal.jsonl", look)
        self.alive = trial.folder / "alive.json"

    # ------------------------------------------------------------------------------------------- what is there
    def done(self, n: int, step: str) -> dict | None:
        rows = [x for x in self.j.of("done") if (x["rig"], x["step"]) == (n, step)]
        return rows[-1] if rows else None

    def changed(self) -> list[tuple]:
        """(rig, step, file) of every file of a finished step that is no longer the one that was noted."""
        out = []
        for x in self.j.of("done"):
            for name, h in x["files"].items():
                f = self.trial.rig(x["rig"]) / name
                if not f.exists() or PL.sha256(f) != h:
                    out.append((x["rig"], x["step"], name))
        return out

    def check_files(self) -> None:
        if x := self.changed():
            raise Stop(REFUSED, f"rig {x[0][0]}: {x[0][2]} is not the file that was saved")

    def used(self) -> float:
        """Working time so far in seconds, lost time included."""
        return sum(x.get("seconds", 0.0) for x in self.j.rows)

    def note_done(self, n: int, step: str, seconds: float, **more) -> None:
        home = self.trial.rig(n)
        missing = [x for x in outputs(step) if not (home / x).exists()]
        if missing:
            second = bool(self.j.of("failed"))
            self.j.write(event="failed", rig=n, step=step, seconds=round(seconds, 1), why=f"files are missing: {missing}", code=self.code)
            raise Stop(FAILED, f"rig {n}, {step}: files are missing: {missing}", final=second)
        self.j.write(event="done", rig=n, step=step, seconds=round(seconds, 1), files={x: PL.sha256(home / x) for x in outputs(step)}, code=self.code, **more)

    def starts(self) -> int:
        """Starts that count toward the limit. One that ended with a harmless "not now", or because of a commit, does not."""
        n = 0
        for x in self.j.rows:
            n += (x["event"] == "start") - (x["event"] in ("later", "commit"))
        return n

    # ------------------------------------------------------------------------------------------- start
    def lost_time(self) -> None:
        """The last start was cut off inside a step: its time counts up to the last sign of life; if that cannot be read, the full limit of the step counts."""
        x = self.j.rows[-1] if self.j.rows else {}
        if x.get("event") != "begin":
            return
        try:
            t, how = float(json.loads(self.alive.read_text(encoding="utf-8"))["seconds"]), {}
        except (OSError, ValueError, KeyError, TypeError):
            t, how = float(self.seconds[x["step"]]), {"time_unknown": True}
        self.j.write(event="lost", rig=x["rig"], step=x["step"], seconds=round(t, 1), **how)

    def begin(self) -> None:
        self.check_files()
        if self.j.of("end"):
            raise Stop(REFUSED, "this trial is finished; its results are final")
        self.lost_time()
        if x := self.j.of("invalid"):                                    # noted, but the program died before it could end the trial
            raise Stop(FAILED, f"rig {x[-1]['rig']}: no valid pictures", final=True)
        broken = self.j.of("failed")
        if broken and broken[-1]["code"] == self.code:
            raise Stop(REFUSED, f"rig {broken[-1]['rig']}, {broken[-1]['step']} has failed with this code ({broken[-1]['why']}): repair it and let the second reader read it again")
        if len({x["code"] for x in broken}) >= 2:
            raise Stop(REFUSED, "a repair was made once already and failed too; there is no second one", final=True)
        if self.starts() >= self.trial.max_starts:
            raise Stop(LIMIT, f"{self.trial.max_starts} starts are used up", final=True)
        self.at = self.commit()
        self.j.write(event="start", number=len(self.j.of("start")) + 1, code=self.code, commit=self.at, lists=PL.sha256(self.trial.poses))
        if len({x["lists"] for x in self.j.of("start")}) != 1:
            raise Stop(REFUSED, "the pose lists are not those of the first start")

    # ------------------------------------------------------------------------------------------- one step
    def step(self, n: int, step: str, closing: bool = False) -> None:
        """``closing``: the score of an existing verdict before the trial ends; no limit of the trial stops it."""
        home = self.trial.rig(n)
        if (home / last_file(step)).exists():                            # finished, but the note is missing: take it as it is. Never a second verdict
            self.note_done(n, step, 0.0, found=True)
            return
        left = 3600 * self.trial.max_hours - self.used()
        if left <= 0 and not closing:
            raise Stop(LIMIT, f"{self.trial.max_hours} hours are used up", final=True)
        if not closing and self.commit() != self.at:
            self.j.write(event="commit", rig=n, step=step)
            raise Stop(LATER, "a commit was made while the trial ran; the same command looks at the programs again and goes on")
        limit = self.seconds[step] if closing else min(self.seconds[step], left)
        home.mkdir(parents=True, exist_ok=True)
        self.j.write(event="begin", rig=n, step=step)
        t0, why, before = time.monotonic(), None, memory()
        with open(home / f"{step}.log", "ab") as log:
            p = subprocess.Popen(self.command(self.trial, n, step), stdout=log, stderr=subprocess.STDOUT, cwd=str(HERE.parents[1]))
            try:
                while True:
                    self.sign(time.monotonic() - t0, log)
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
            except BaseException:                                        # whatever goes wrong here: no step runs on without its watcher
                self.end(p)
                raise
        sec, after = time.monotonic() - t0, memory()
        if rc == 0 or (home / last_file(step)).exists():                 # a verdict that was written counts, whatever came after it
            self.note_done(n, step, sec, **({} if rc == 0 else {"exit": rc}))
            return
        if rc == NOT_NOW:
            self.j.write(event="later", rig=n, step=step, seconds=round(sec, 1))
            raise Stop(LATER, f"rig {n}, {step}: not now (see {step}.log)")
        if rc == INVALID:
            self.j.write(event="invalid", rig=n, step=step, seconds=round(sec, 1), code=self.code)
            raise Stop(FAILED, f"rig {n}: no valid pictures (see {step}.log)", final=True)
        if why and limit < self.seconds[step]:                           # not the step was too slow; the hours of the trial ended in it
            self.j.write(event="hours", rig=n, step=step, seconds=round(sec, 1))
            raise Stop(LIMIT, f"{self.trial.max_hours} hours are used up", final=True)
        if why is None and rc < 0 and -rc in OUTSIDE:                    # ended by somebody else: may be started again
            oom = after.get("oom_kills", 0) - before.get("oom_kills", 0)
            why = f"signal {signal.Signals(-rc).name}" + (", the system had no memory left" if oom > 0 else "")
            self.j.write(event="stopped", rig=n, step=step, seconds=round(sec, 1), why=why, available_mb=after.get("available_mb"), code=self.code)
            raise Stop(LATER, f"rig {n}, {step}: {why} (see {step}.log)")
        why = why or (f"crash, signal {signal.Signals(-rc).name}" if rc < 0 else f"exit {rc}")
        second = bool(self.j.of("failed"))
        self.j.write(event="failed", rig=n, step=step, seconds=round(sec, 1), why=why, code=self.code)
        raise Stop(FAILED, f"rig {n}, {step}: {why} (see {step}.log)" + ("; the one repair is used up" if second else ""), final=second)

    def sign(self, seconds: float, log=None) -> None:
        """Sign of life. Written beside and exchanged, so that a power failure never leaves half a file. If that is refused for a moment, the next beat tries again; one missed beat is harmless."""
        tmp = self.alive.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps({"seconds": seconds}), encoding="utf-8")
            os.replace(tmp, self.alive)
        except OSError as e:
            if log is not None:
                log.write(f"[watcher] the sign of life at {seconds:.0f} s could not be written ({type(e).__name__}); tried again at the next beat\n".encode())
                log.flush()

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
    def standing(self, n: int) -> dict | None:
        """Outcome of one rig from what exists: its score; or its verdict alone, if the scoring never ended (protocol section 5); or nothing."""
        home, bad = self.trial.rig(n), {x[:2] for x in self.changed()}
        if self.done(n, "score") and (n, "score") not in bad:
            return json.loads((home / PL.SCORE).read_text(encoding="utf-8"))
        if not self.done(n, "verdict") or (n, "verdict") in bad:
            return None
        v = json.loads((home / PL.VERDICT).read_text(encoding="utf-8"))
        good = v["status"] == "CALIBRATED"
        return {"outcome": "NO READING" if good else "FAIL", "not_scored": True, "good": None, "d5": {k: v.get(k) for k in ("status", "reasons", "values")}, "plan_camera_lines_decide_nothing": {"all_met": None},
                "words": "accepted, never scored: it is not known whether this accepted calibration was good; until it is known, d5 is not used further" if good else "refused, never scored: a refusal is a FAIL, whether or not the scoring ends"}

    def unscored(self) -> list[int]:
        """Rigs with a verdict that nobody has scored. Files that were written but not noted, because the program died in between, are noted first."""
        rigs = range(len(self.trial.seeds))
        for n in rigs:
            for s in ("verdict", "score"):
                if not self.done(n, s) and (self.trial.rig(n) / last_file(s)).exists():
                    self.note_done(n, s, 0.0, found=True)
        bad = {x[:2] for x in self.changed()}
        return [n for n in rigs if self.done(n, "verdict") and (n, "verdict") not in bad and not self.done(n, "score")]

    def score_rest(self, by_hand: bool = False) -> None:
        """Before the trial ends: a verdict that can be scored is scored, whatever limit is reached. Otherwise an accepted bad setup could end unseen. Left out only if the scoring itself has failed: with these programs, or for
        the second time, or if a person closes instead of repairing. If the scoring is ended from outside, the trial stays open and the next start tries again."""
        for n in self.unscored():
            f = [x["code"] for x in self.j.of("failed") if (x["rig"], x["step"]) == (n, "score")]
            if f and (by_hand or self.code in f or len(self.j.of("failed")) >= 2):
                continue
            print(f"rig {n}: its verdict is scored before the trial ends", flush=True)
            try:
                self.step(n, "score", closing=True)
            except Stop as e:
                if not e.final:                                          # ended from outside, or a first failure that can be repaired: the trial stays open
                    raise

    def finish(self, summary, why: str | None = None) -> dict:
        """Writes the summary by the table of the protocol from whatever exists, and ends the trial for good."""
        rigs = range(len(self.trial.seeds))
        self.unscored()
        times = [{s: self.done(n, s)["seconds"] for s in STEPS if self.done(n, s)} for n in rigs]
        r = summary(self.trial, [self.standing(n) for n in rigs],
                    {"ended_early": why, "files_changed_after_they_were_saved": [f"rig {n}: {name}" for n, _, name in self.changed()], "seconds_per_rig": times, "minutes_in_all": round(self.used() / 60, 1), "starts": len(self.j.of("start")), "steps_lost_or_repeated": sum(len(self.j.of(x)) for x in ("lost", "stopped", "failed")),
                     "failed_steps": [{k: x[k] for k in ("rig", "step", "why", "code")} for x in self.j.of("failed")], "codes": sorted({x["code"] for x in self.j.of("start")})})
        if not self.trial.summary.exists():
            tmp = self.trial.summary.with_suffix(".tmp")
            tmp.write_text(json.dumps(r, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
            PL.patient(lambda: os.replace(tmp, self.trial.summary))
        self.j.write(event="end", outcome=r["outcome"], why=why, summary=PL.sha256(self.trial.summary))
        return r

    def close(self, summary, because: str | None = None) -> dict:
        """By hand. Without a reason only if the trial cannot go on as it is."""
        if self.j.of("end"):
            raise Stop(REFUSED, "this trial is finished; its results are final")
        if not self.j.of("start"):
            raise Stop(REFUSED, "nothing was started")
        if not because:
            self.check_files()
        self.lost_time()
        failed = [x for x in self.j.of("failed") + self.j.of("invalid") if not self.done(x["rig"], x["step"])]
        why = f"rig {failed[-1]['rig']}, {failed[-1]['step']} failed and was not repaired" if failed else None
        if self.starts() >= self.trial.max_starts:
            why = why or f"{self.trial.max_starts} starts are used up"
        if self.used() >= 3600 * self.trial.max_hours:
            why = why or f"{self.trial.max_hours} hours are used up"
        if not why and not because:
            raise Stop(REFUSED, "the trial can still go on with the same command; to give it up, say why: --because TEXT")
        self.score_rest(by_hand=True)
        return self.finish(summary, "; ".join(x for x in (why, because and f"given up: {because}") if x))

    def run(self, summary) -> dict:
        try:
            self.begin()
            self.rigs()
        except Stop as e:
            if e.final:
                self.score_rest()
                r = self.finish(summary, str(e))
                print(f"The trial ends here: {r['outcome']} - {r['words']}", flush=True)
            raise
        return self.finish(summary)

    def rigs(self) -> None:
        for n in range(len(self.trial.seeds)):
            for s in STEPS:
                if not self.done(n, s):
                    self.step(n, s)
                    print(f"rig {n}: {s} done, {self.used() / 60:.1f} minutes in all", flush=True)
            if self.standing(n)["outcome"] == "FAIL, SERIOUS":
                return                                                   # rule of the protocol: nothing more is drawn after a bad setup was accepted


def status(trial: PL.Trial) -> None:
    r = Runner(trial, "", look=True)
    print(f"{r.starts()} of {trial.max_starts} starts, {r.used() / 60:.1f} of {60 * trial.max_hours:.0f} minutes, finished: {bool(r.j.of('end'))}")
    for n in range(len(trial.seeds)):                                    # steps only; verdicts and outcomes are not shown before the end
        print(f"rig {n}:", ", ".join(s for s in STEPS if r.done(n, s)) or "nothing yet")
    print("last:", {k: v for k, v in r.j.rows[-1].items() if k != "files"} if r.j.rows else None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("trial", choices=sorted(PL.TRIALS))
    ap.add_argument("--approval", nargs="+", default=[])
    ap.add_argument("--reader-agreed", default="", metavar="COMMIT")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--close", action="store_true")
    ap.add_argument("--because", default=None, metavar="TEXT")
    a = ap.parse_args()
    trial = PL.TRIALS[a.trial]
    try:
        if a.status:
            status(trial)
            return DONE
        import step24_gate as G
        import step24_score as SC
        if a.close:
            if alive := G.steps_alive():                                 # other runs do not matter here: nothing is drawn
                raise Stop(LATER, f"a step of this trial is still running: {alive}")
            r = Runner(trial, "")
            begun = r.j.of("start")
            if begun and r.unscored() and (x := G.G23.uncommitted() + G.programs_since(begun[-1]["code"])):
                raise Stop(REFUSED, f"a verdict still has to be scored, and with the programs that were read: {x}")
            r = r.close(SC.summary, a.because)
            print("CLOSED:", r["outcome"], "-", r["words"], "|", r["outcomes"])
            return DONE
        code, why, read = G.gate(trial, a.approval, a.reader_agreed)
        print({0: "GO", LATER: "NOT NOW", REFUSED: "NOT ALLOWED"}[code], *why, sep="\n  ", flush=True)
        if code:
            return code
        for x in G.heavy():                                              # only shown here, written nowhere: names of other programs are nobody's business
            print("  WARNING, another program is busy:", x, flush=True)
        r = Runner(trial, read, commit=head).run(SC.summary)
        print("FINISHED:", r["outcome"], "-", r["words"], "|", r["outcomes"])
        return DONE
    except Stop as e:
        print({LATER: "STOPPED, may go on later:", FAILED: "STEP FAILED, change nothing, report:", REFUSED: "NOT ALLOWED:", LIMIT: "LIMIT REACHED, report:"}[e.code], e)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
